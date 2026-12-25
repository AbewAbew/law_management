# Copyright (c) 2024, Law Firm and contributors
# For license information, please see license.txt

import frappe
from frappe.contacts.doctype.address.address import get_address_display
from frappe.model.document import Document
from frappe.model.naming import make_autoname
from frappe.utils import add_days, flt, getdate, money_in_words, nowdate

from law_management.ethiopian_calendar import (
	ethiopian_to_gregorian,
	gregorian_to_ethiopian,
)

LEGAL_INVOICE_PREFIX = "TBeST/INV"
# Partners who can sign invoices, with the title printed under the signature.
SIGNING_PARTNERS = {
	"Tibebe Zewdu": "Managing Partner",
	"Sisay Habte": "Partner",
	"Benyam Tafesse": "Partner",
}
LEGAL_INVOICE_DIGITS = 3
LEGAL_INVOICE_MAX_PER_YEAR = 999
DEFAULT_CURRENCY = "USD"
DEFAULT_VAT_RATE = 15.0
DEFAULT_RECEIVING_BANK = "Awash Bank"
BANK_ACCOUNT_HOLDER = "TBeST Law LLP"
BANK_ACCOUNT_HOLDER_TIN = "0081829025"
ACCOUNTS_DEPARTMENT_NAME = "Accounts"
EXCLUDED_USER_LINKS = ("Administrator", "Guest")
SUPPORTED_BILLING_SOURCE_TYPES = {
	"Retainer Schedule",
	"Case Milestone",
	"Fixed Fee",
	"Success Fee",
	"Contingency Fee",
	"IP Stage",
}
FINANCE_REMINDER_DAYS_AFTER_BILL = 15
PARTNER_ESCALATION_DAYS_AFTER_BILL = 30
WIRE_TRANSFER_ACCOUNTS = {
	"Awash Bank": {
		"bank_name_and_address": "AWASH BANK S.C",
		"bank_branch": "Millennium Akababi",
		"bank_swift_code": "AWINETAA XXX",
		"accounts": {
			"USD": ("TBeST Law USD Account", "021141025627100"),
			"ETB": ("TBeST Law Birr Account", "013041025627100"),
		},
	},
	"Sinqee Bank": {
		"bank_name_and_address": "",
		"bank_branch": "",
		"bank_swift_code": "",
		"accounts": {
			"USD": ("TBeST Law USD Account", "2051130081315"),
			"ETB": ("TBeST Law Birr Account", "1051130080113"),
		},
	},
}
ETHIOPIAN_FISCAL_YEAR_START_MONTH = 11  # Hamle
ETHIOPIAN_FISCAL_YEAR_END_MONTH = 10  # Sene
ETHIOPIAN_FISCAL_YEAR_END_DAY = 30


def _get_row_value(row, fieldname, default=None):
	if hasattr(row, "get"):
		return row.get(fieldname, default)
	return getattr(row, fieldname, default)


def build_billing_source_key(source_type, reference_doctype, reference_name, source_reference):
	values = (source_type, reference_doctype, reference_name, source_reference)
	if not all(values):
		frappe.throw("Billing source type, document, name, and reference are all required.")

	if source_type not in SUPPORTED_BILLING_SOURCE_TYPES:
		frappe.throw(f"Unsupported billing source type: {source_type}.")

	return "|".join(str(value) for value in values)


def set_billing_source(invoice, source_type, reference_doctype, reference_name, source_reference):
	invoice.billing_source_type = source_type
	invoice.billing_source_reference = source_reference
	invoice.billing_source_key = build_billing_source_key(
		source_type,
		reference_doctype,
		reference_name,
		source_reference,
	)
	return invoice.billing_source_key


def ensure_billing_source_is_available(source_key):
	existing_invoice = frappe.db.get_value("Legal Bill", {"billing_source_key": source_key}, "name")
	if existing_invoice:
		frappe.throw(
			f"Legal Bill {frappe.bold(existing_invoice)} already exists for this billing source."
		)


def _get_invoice_year(bill_date=None):
	date = getdate(bill_date or nowdate())
	ethiopian_year, ethiopian_month, _ = gregorian_to_ethiopian(date)
	fiscal_end_ethiopian_year = (
		ethiopian_year + 1
		if ethiopian_month >= ETHIOPIAN_FISCAL_YEAR_START_MONTH
		else ethiopian_year
	)
	fiscal_end_date = ethiopian_to_gregorian(
		fiscal_end_ethiopian_year,
		ETHIOPIAN_FISCAL_YEAR_END_MONTH,
		ETHIOPIAN_FISCAL_YEAR_END_DAY,
	)
	return str(fiscal_end_date.year)


def _get_invoice_series_key(year):
	return f"{LEGAL_INVOICE_PREFIX}/{year}/"


def _get_wire_account_details(receiving_bank, currency):
	bank_details = WIRE_TRANSFER_ACCOUNTS.get(receiving_bank)
	if not bank_details:
		return None

	account_details = bank_details["accounts"].get(currency)
	if not account_details:
		return None

	account_name, account_number = account_details
	return {
		"bank_account_name": account_name,
		"bank_account_number": account_number,
		"bank_name_and_address": bank_details["bank_name_and_address"],
		"bank_branch": bank_details["bank_branch"],
		"bank_swift_code": bank_details["bank_swift_code"],
		"bank_account_holder": BANK_ACCOUNT_HOLDER,
		"bank_account_holder_tin": BANK_ACCOUNT_HOLDER_TIN,
	}


def _get_customer_invoice_details(customer, billing_address=None, attention_contact=None):
	if not customer:
		return {}

	customer_details = frappe.db.get_value(
		"Customer",
		customer,
		[
			"customer_name",
			"customer_primary_address",
			"primary_address",
			"customer_primary_contact",
			"email_id",
		],
		as_dict=True,
	)
	if not customer_details:
		return {}

	billing_address = billing_address or customer_details.customer_primary_address
	attention_contact = attention_contact or customer_details.customer_primary_contact
	address_display = (
		get_address_display(billing_address) if billing_address else customer_details.primary_address
	)

	attention_to = ""
	attention_email = customer_details.email_id or ""
	if attention_contact:
		contact = frappe.get_cached_doc("Contact", attention_contact)
		attention_to = contact.full_name or ""
		attention_email = contact.email_id or attention_email

	return {
		"customer_name": customer_details.customer_name or customer,
		"billing_address": billing_address or "",
		"billing_address_display": address_display or "",
		"attention_contact": attention_contact or "",
		"attention_to": attention_to,
		"attention_email": attention_email,
	}


def _format_invoice_name(year, sequence):
	return f"{LEGAL_INVOICE_PREFIX}/{sequence}/{year}"


def _generate_invoice_name(year):
	series_key = _get_invoice_series_key(year)
	current = frappe.db.get_value("Series", series_key, "current", order_by="name", for_update=True)

	if int(current or 0) >= LEGAL_INVOICE_MAX_PER_YEAR:
		frappe.throw(f"Invoice numbering for {year} has reached {LEGAL_INVOICE_MAX_PER_YEAR}.")

	internal_name = make_autoname(f"{series_key}.{'#' * LEGAL_INVOICE_DIGITS}")
	sequence = internal_name.replace(series_key, "", 1)
	return _format_invoice_name(year, sequence)


def _is_enabled_user(user):
	return bool(user and user not in EXCLUDED_USER_LINKS and frappe.db.get_value("User", user, "enabled"))


def _user_has_role(user, role):
	return bool(
		frappe.db.exists(
			"Has Role",
			{
				"parent": user,
				"parenttype": "User",
				"role": role,
			},
		)
	)


def _get_escalation_contact_users(escalation_contact):
	return _get_contact_table_users(escalation_contact)


def _get_contact_table_users(contact_rows):
	if not contact_rows:
		return []

	if isinstance(contact_rows, str):
		return [contact_rows]

	users = []
	for row in contact_rows:
		user = _get_row_value(row, "user")
		if user and user not in users:
			users.append(user)

	return users


def _get_finance_reminder_recipients(finance_contact=None):
	# The Finance Contacts listed on the bill are exactly who gets the 15-day reminder.
	users = [
		user for user in _get_contact_table_users(finance_contact) if user not in EXCLUDED_USER_LINKS
	]
	if not users:
		return []

	emails = frappe.get_all(
		"User",
		filters={"name": ["in", users], "enabled": 1},
		pluck="email",
	)
	return sorted({email for email in emails if email})


def _get_legal_finance_role_users():
	has_role = frappe.qb.DocType("Has Role")
	user = frappe.qb.DocType("User")

	rows = (
		frappe.qb.from_(has_role)
		.join(user)
		.on(has_role.parent == user.name)
		.select(user.name)
		.distinct()
		.where(
			(has_role.role == "Legal Finance")
			& (has_role.parenttype == "User")
			& (user.enabled == 1)
			& (user.name.notin(EXCLUDED_USER_LINKS))
		)
		.orderby(user.name)
	).run()
	return [row[0] for row in rows]


def get_default_finance_contact_users():
	"""Accounts department users first, then every enabled Legal Finance user."""
	users = []
	for row in _get_accounts_department_user_rows(page_len=500):
		if row[0] not in users:
			users.append(row[0])

	for user in _get_legal_finance_role_users():
		if user not in users:
			users.append(user)

	return users


def get_default_escalation_contact_users():
	"""Every enabled partner (Legal Partner role); Finance can remove any of them on a bill."""
	rows = frappe.db.sql(
		"""
		SELECT DISTINCT u.name
		FROM `tabUser` u
		JOIN `tabHas Role` hr ON hr.parent = u.name AND hr.parenttype = 'User'
		WHERE hr.role = 'Legal Partner' AND u.enabled = 1 AND u.name NOT IN %(excluded)s
		ORDER BY u.full_name ASC
		""",
		{"excluded": EXCLUDED_USER_LINKS},
	)
	return [row[0] for row in rows]


def _get_collection_action(status, bill_date, as_of_date=None):
	if not bill_date:
		return None

	days_since_bill = (getdate(as_of_date or nowdate()) - getdate(bill_date)).days
	if days_since_bill >= PARTNER_ESCALATION_DAYS_AFTER_BILL and status in [
		"Unpaid",
		"Reminder Sent",
	]:
		return "escalate"
	if days_since_bill >= FINANCE_REMINDER_DAYS_AFTER_BILL and status == "Unpaid":
		return "remind"
	return None


class LegalBill(Document):
	def autoname(self):
		self.name = _generate_invoice_name(_get_invoice_year(self.bill_date))

	def validate(self):
		self.set_default_currency()
		self.set_customer_invoice_details()
		self.set_wire_transfer_details()
		self.validate_billing_source()
		self.validate_escalation_contact()
		self.validate_finance_contacts()
		self.calculate_due_date()
		self.set_item_currency_and_totals()
		self.set_signatory_title()
		self.set_case_reference_no()

	def set_case_reference_no(self):
		# The list can't show a Dynamic Link's title, so keep the Case's reference number here.
		self.case_reference_no = (
			frappe.db.get_value("Case", self.case_reference, "case_label")
			if self.case_reference and (self.reference_doctype or "Case") == "Case"
			else ""
		) or ""

	def set_payment_confirmed_on(self):
		# Finance moved a past bill out of "To Confirm": reminders start counting today.
		if (
			not self.is_new()
			and self.status != "To Confirm"
			and self.get_doc_before_save()
			and self.get_doc_before_save().status == "To Confirm"
			and not self.payment_confirmed_on
		):
			self.payment_confirmed_on = nowdate()

	def set_signatory_title(self):
		if self.signatory_name and not self.signatory_title:
			self.signatory_title = SIGNING_PARTNERS.get(self.signatory_name, "Partner")

	def before_save(self):
		self.set_payment_confirmed_on()
		self.calculate_days_open()
		self.set_status()
		self.check_overdue_on_save()

	def before_insert(self):
		if not self.finance_contact:
			for user in get_default_finance_contact_users():
				self.append("finance_contact", {"user": user})
		if not self.escalation_contact:
			for user in get_default_escalation_contact_users():
				self.append("escalation_contact", {"user": user})

	def on_trash(self):
		frappe.db.sql(
			"""
			UPDATE `tabCase Time Log`
			SET is_billed = 0, legal_bill = NULL
			WHERE legal_bill = %s
			""",
			(self.name,),
		)

		linked_bill = None
		if self.billing_source_type == "Case Milestone" and self.billing_source_reference:
			linked_bill = frappe.db.get_value(
				"Case Milestone", self.billing_source_reference, "legal_bill"
			)
		if linked_bill == self.name:
			frappe.db.set_value(
				"Case Milestone",
				self.billing_source_reference,
				{"status": "Ready to Bill", "legal_bill": None},
				update_modified=False,
			)
		linked_bill = None
		if self.billing_source_type == "Retainer Schedule" and self.billing_source_reference:
			linked_bill = frappe.db.get_value(
				"Retainer Schedule", self.billing_source_reference, "legal_bill"
			)
		if linked_bill == self.name:
			frappe.db.set_value(
				"Retainer Schedule",
				self.billing_source_reference,
				"legal_bill",
				None,
				update_modified=False,
			)
		if self.billing_source_type == "Fixed Fee" and self.case_reference:
			linked_bill = frappe.db.get_value("Case", self.case_reference, "fixed_fee_legal_bill")
			if linked_bill == self.name:
				frappe.db.set_value(
					"Case",
					self.case_reference,
					"fixed_fee_legal_bill",
					None,
					update_modified=False,
				)
		if self.billing_source_type == "Success Fee" and self.case_reference:
			linked_bill = frappe.db.get_value("Case", self.case_reference, "success_fee_legal_bill")
			if linked_bill == self.name:
				frappe.db.set_value(
					"Case",
					self.case_reference,
					"success_fee_legal_bill",
					None,
					update_modified=False,
				)
		if self.billing_source_type == "Contingency Fee" and self.case_reference:
			linked_bill = frappe.db.get_value("Case", self.case_reference, "contingency_legal_bill")
			if linked_bill == self.name:
				frappe.db.set_value(
					"Case",
					self.case_reference,
					"contingency_legal_bill",
					None,
					update_modified=False,
				)

	def validate_billing_source(self):
		source_fields = (
			self.billing_source_type,
			self.billing_source_reference,
			self.billing_source_key,
		)
		if not any(source_fields):
			return

		source_values = (
			self.billing_source_type,
			self.reference_doctype,
			self.case_reference,
			self.billing_source_reference,
		)
		if not all(source_values):
			frappe.throw("Billing source fields must either all be set or all be empty.")

		expected_key = build_billing_source_key(*source_values)
		if self.billing_source_key and self.billing_source_key != expected_key:
			frappe.throw("Billing source fields cannot be changed independently.")

		self.billing_source_key = expected_key

	def calculate_days_open(self):
		if self.bill_date:
			self.days_open = (getdate(nowdate()) - getdate(self.bill_date)).days
		else:
			self.days_open = 0

	def set_default_currency(self):
		if not self.currency:
			self.currency = DEFAULT_CURRENCY

		if not self.conversion_rate:
			self.conversion_rate = 1.0

		if self.vat_rate is None:
			self.vat_rate = DEFAULT_VAT_RATE

	def set_customer_invoice_details(self):
		"""Fill client name, address and Attn from the client's records, but keep edits.

		Refreshed when the client, address or contact is changed; otherwise only empty
		fields are filled (past invoices keep the details printed on the paper).
		"""
		refresh = self.is_new() and not self.flags.keep_printed_details
		if not self.is_new():
			refresh = any(
				self.has_value_changed(f) for f in ("customer", "billing_address", "attention_contact")
			)
		for fieldname, value in _get_customer_invoice_details(
			self.customer,
			self.billing_address,
			self.attention_contact,
		).items():
			if refresh or not self.get(fieldname):
				setattr(self, fieldname, value)

	def set_wire_transfer_details(self):
		"""Fill the firm's account for the bank/currency, but keep edits.

		New bill: only empty fields are filled. Existing bill: refilled only when the
		bank or currency changes. Past invoices keep the account printed on the paper.
		"""
		if not self.receiving_bank:
			self.receiving_bank = DEFAULT_RECEIVING_BANK

		account_details = _get_wire_account_details(self.receiving_bank, self.currency) or {}
		refill = not self.is_new() and (
			self.has_value_changed("receiving_bank") or self.has_value_changed("currency")
		)
		for fieldname, value in account_details.items():
			if refill or not self.get(fieldname):
				setattr(self, fieldname, value)

		if not self.bank_account_number:
			frappe.throw(
				f"No wire transfer account is configured for {self.receiving_bank} in {self.currency}. "
				"Enter the bank account details, or use USD or ETB."
			)

	def set_item_currency_and_totals(self):
		subtotal = 0.0
		items = self.get("items") if hasattr(self, "get") else getattr(self, "items", None)
		for item in items or []:
			item.currency = self.currency

			if item.amount is None and item.rate is not None:
				item.amount = (item.qty or 1) * item.rate

			if item.rate is None and item.amount is not None:
				item.rate = item.amount

			item.etb_amount = (item.amount or 0) * (self.conversion_rate or 1.0)
			subtotal += item.amount or 0

		self.subtotal = flt(subtotal, 2)
		self.vat_amount = flt(self.subtotal * flt(self.vat_rate) / 100, 2) if self.apply_vat else 0.0
		self.grand_total = flt(self.subtotal + self.vat_amount, 2)
		self.in_words = money_in_words(self.grand_total, self.currency)

	def validate_finance_contacts(self):
		invalid_users = [
			user for user in _get_contact_table_users(self.finance_contact) if not _is_enabled_user(user)
		]
		if invalid_users:
			frappe.throw(
				"Finance Contacts must only contain enabled users: {}".format(", ".join(invalid_users))
			)

	def validate_escalation_contact(self):
		escalation_users = _get_escalation_contact_users(self.escalation_contact)
		if not escalation_users:
			return

		invalid_users = [
			user
			for user in escalation_users
			if not (_is_enabled_user(user) and _user_has_role(user, "Legal Partner"))
		]

		if invalid_users:
			frappe.throw(
				"Escalation Contacts must only contain enabled users with the Legal Partner role: {}".format(
					", ".join(invalid_users)
				)
			)

	def calculate_due_date(self):
		if self.bill_date:
			expected_due = add_days(self.bill_date, 15)
			if getdate(self.due_date) != getdate(expected_due):
				self.due_date = expected_due

	def set_status(self):
		if self.status == "Paid":
			self.workflow_state = "Settled"
			return
		if self.status == "To Confirm":
			self.workflow_state = "Payment to be confirmed by Finance"
			return

		today = getdate(nowdate())
		due = getdate(self.due_date)

		if today > due:
			overdue_days = (today - due).days
			self.workflow_state = f"Overdue by {overdue_days} days"
		else:
			self.workflow_state = "Pending"

	def check_overdue_on_save(self):
		action = _get_collection_action(self.status, self.payment_confirmed_on or self.bill_date)
		if action == "escalate":
			self.status = "Escalated"
			self.notify_partners()
		elif action == "remind":
			self.status = "Reminder Sent"
			self.send_reminder_email()

	def send_reminder_email(self):
		# Day-15 reminder: the bill's Finance Contact plus every enabled Legal Finance
		# user (e.g. the HR/Office Manager who shares finance duties).
		recipients = _get_finance_reminder_recipients(self.finance_contact)
		if not recipients:
			return

		sender = frappe.db.get_value("Email Account", {"default_outgoing": 1}, "email_id")
		frappe.sendmail(
			recipients=recipients,
			sender=sender,
			subject=f"[Action Required] Invoice {self.name}: 15-Day Client Reminder",
			message=(
				f"Invoice {self.name} for {self.customer} remains unpaid 15 days after its invoice date. "
				"Please send a payment reminder to the client."
			),
			reference_doctype=self.doctype,
			reference_name=self.name,
		)

	def notify_partners(self):
		# Logic to notify partners or specific escalation contact
		recipients = []
		for user in _get_escalation_contact_users(self.escalation_contact):
			email = frappe.db.get_value("User", user, "email")
			if email:
				recipients.append(email)

		recipients = sorted(set(recipients))

		if recipients:
			sender = frappe.db.get_value("Email Account", {"default_outgoing": 1}, "email_id")
			frappe.sendmail(
				recipients=recipients,
				sender=sender,
				subject=f"Escalation: Invoice {self.name}: 30-Day Client Reminder",
				message=(
					f"Invoice {self.name} for {self.customer} remains unpaid 30 days after its invoice date. "
					"Please send an escalated payment reminder to the client."
				),
				reference_doctype=self.doctype,
				reference_name=self.name,
			)


def check_automation_rules():
	"""
	Scheduled job to check for overdue bills and send reminders.
	"""
	bills = frappe.get_all(
		"Legal Bill",
		filters={"status": ["in", ["Unpaid", "Reminder Sent"]]},
		fields=["name", "due_date", "status", "customer", "bill_date"],
	)

	for bill_data in bills:
		# One bad bill (e.g. a disabled contact) must not stop reminders for the rest.
		try:
			_apply_collection_action(bill_data.name)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(
				title=f"Legal Bill reminder failed: {bill_data.name}",
				reference_doctype="Legal Bill",
				reference_name=bill_data.name,
			)


def _apply_collection_action(bill_name):
	bill = frappe.get_doc("Legal Bill", bill_name)
	action = _get_collection_action(bill.status, bill.payment_confirmed_on or bill.bill_date)
	if action == "escalate":
		bill.status = "Escalated"
		bill.save(ignore_permissions=True)
		bill.notify_partners()
	elif action == "remind":
		bill.status = "Reminder Sent"
		bill.save(ignore_permissions=True)
		bill.send_reminder_email()


def _get_legal_finance_role_user():
	has_role = frappe.qb.DocType("Has Role")
	user = frappe.qb.DocType("User")

	query = (
		frappe.qb.from_(has_role)
		.join(user)
		.on(has_role.parent == user.name)
		.select(user.name)
		.where(
			(has_role.role == "Legal Finance")
			& (user.enabled == 1)
			& (user.name != "Legal Desk")
			& (user.first_name != "Legal Desk")  # Check names too just in case
		)
		.limit(1)
	)

	result = query.run()
	if result:
		return result[0][0]
	return None


def _get_accounts_department_user_rows(txt="", start=0, page_len=20):
	if not (
		frappe.db.table_exists("Employee")
		and frappe.db.table_exists("Department")
		and frappe.db.has_column("Employee", "user_id")
		and frappe.db.has_column("Employee", "department")
	):
		return []

	txt = txt or ""
	return frappe.db.sql(
		"""
		SELECT DISTINCT u.name, u.full_name
		FROM `tabEmployee` e
		INNER JOIN `tabUser` u
			ON u.name = e.user_id
		LEFT JOIN `tabDepartment` d
			ON d.name = e.department
		WHERE e.status = 'Active'
			AND e.user_id IS NOT NULL
			AND e.user_id != ''
			AND u.enabled = 1
			AND u.name NOT IN ('Administrator', 'Guest')
			AND (
				d.department_name = %(department)s
				OR d.name = %(department)s
				OR d.name LIKE %(department_prefix)s
				OR e.department = %(department)s
				OR e.department LIKE %(department_prefix)s
			)
			AND (
				%(txt)s = ''
				OR u.name LIKE %(like_txt)s
				OR u.full_name LIKE %(like_txt)s
				OR e.employee_name LIKE %(like_txt)s
			)
		ORDER BY u.full_name ASC, u.name ASC
		LIMIT %(start)s, %(page_len)s
		""",
		{
			"department": ACCOUNTS_DEPARTMENT_NAME,
			"department_prefix": f"{ACCOUNTS_DEPARTMENT_NAME} -%",
			"txt": txt,
			"like_txt": f"%{txt}%",
			"start": start,
			"page_len": page_len,
		},
	)


@frappe.whitelist()
def get_customer_invoice_details(customer, billing_address=None, attention_contact=None):
	frappe.get_doc("Customer", customer).check_permission("read")
	return _get_customer_invoice_details(customer, billing_address, attention_contact)


@frappe.whitelist()
def get_accounts_department_finance_user():
	accounts_users = _get_accounts_department_user_rows(page_len=1)
	if accounts_users:
		return accounts_users[0][0]

	return _get_legal_finance_role_user()


@frappe.whitelist()
def get_default_finance_contacts():
	return get_default_finance_contact_users()


@frappe.whitelist()
def get_default_escalation_contacts():
	return get_default_escalation_contact_users()


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_finance_contact_users(doctype, txt, searchfield, start, page_len, filters):
	txt = (txt or "").lower()
	users = get_default_finance_contact_users()
	full_names = dict(
		frappe.get_all("User", filters={"name": ["in", users or [""]]}, fields=["name", "full_name"], as_list=True)
	)
	rows = [
		(user, full_names.get(user) or "")
		for user in users
		if not txt or txt in user.lower() or txt in (full_names.get(user) or "").lower()
	]
	start = int(start or 0)
	return rows[start : start + int(page_len or 20)]


@frappe.whitelist()
def get_legal_finance_user():
	return get_accounts_department_finance_user()


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_accounts_department_users(doctype, txt, searchfield, start, page_len, filters):
	return _get_accounts_department_user_rows(txt=txt, start=start, page_len=page_len)


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_legal_partner_users(doctype, txt, searchfield, start, page_len, filters):
	return frappe.db.sql(
		"""
		SELECT DISTINCT u.name, u.full_name
		FROM `tabUser` u
		JOIN `tabHas Role` hr ON hr.parent = u.name
		WHERE hr.role = 'Legal Partner'
		AND hr.parenttype = 'User'
		AND u.enabled = 1
		AND (u.name LIKE %(txt)s OR u.full_name LIKE %(txt)s)
		ORDER BY u.full_name ASC
		LIMIT %(start)s, %(page_len)s
	""",
		{
			"txt": "%" + (txt or "") + "%",
			"start": start,
			"page_len": page_len,
		},
	)
