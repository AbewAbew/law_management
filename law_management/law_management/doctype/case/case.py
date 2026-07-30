# Copyright (c) 2025, Tbest and contributors
# For license information, please see license.txt

import json
import math

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, cint, flt, getdate, today

STANDARD_BILLING_RATES_USD = {
	"Partner": 250,
	"Senior Associate": 230,
	"Associate": 200,
	"Junior Associate": 150,
}
DEFAULT_CURRENCY = "USD"
SUPPORTED_CASE_CURRENCIES = {"USD", "ETB"}
CASE_LEAD_ROLES = ("Legal Partner", "Legal Associate")
LEGAL_TEAM_ROLES = ("Legal Partner", "Legal Associate", "Legal Paralegal")
CASE_INVOICE_ROLES = {"HR Manager", "Legal Finance", "Legal Partner", "System Manager"}
CASE_READ_ONLY_ROLES = {"HR Manager", "Legal Finance"}
EXCLUDED_USER_LINKS = ("Administrator", "Guest")
LEGAL_DEPARTMENT_NAME = "Legal"


def _get_row_value(row, fieldname, default=None):
	if hasattr(row, "get"):
		return row.get(fieldname, default)
	return getattr(row, fieldname, default)


def _get_document_currency(doc):
	currency = _get_row_value(doc, "currency")
	if currency in SUPPORTED_CASE_CURRENCIES:
		return currency

	return DEFAULT_CURRENCY


def _get_standard_billing_rate(role):
	return flt(STANDARD_BILLING_RATES_USD.get(role))


def _get_member_billing_rate(member):
	custom_rate = flt(_get_row_value(member, "billing_rate"))
	if custom_rate:
		return custom_rate

	return _get_standard_billing_rate(_get_row_value(member, "role"))


def _split_roles(roles):
	if isinstance(roles, str):
		return {role.strip() for role in roles.split(",") if role.strip()}

	return set(roles or [])


def _get_legal_department_case_member_role(designation, roles):
	roles = _split_roles(roles)
	designation = (designation or "").strip().lower()

	if "Legal Partner" in roles or "partner" in designation:
		return "Partner"

	if "senior associate" in designation:
		return "Senior Associate"

	if "junior associate" in designation:
		return "Junior Associate"

	if "Legal Associate" in roles or "associate" in designation:
		return "Associate"

	return ""


def _build_case_member_from_employee(row):
	role = _get_legal_department_case_member_role(row.get("designation"), row.get("roles"))
	if not role:
		return None

	return frappe._dict(
		user=row.user,
		full_name=row.full_name or row.employee_name or row.user,
		role=role,
		currency=DEFAULT_CURRENCY,
		billing_rate=_get_standard_billing_rate(role),
	)


def _get_invalid_time_log_users(team_members, time_logs):
	team_users = {
		_get_row_value(member, "user") for member in (team_members or []) if _get_row_value(member, "user")
	}
	return sorted(
		{
			_get_row_value(log, "user")
			for log in (time_logs or [])
			if _get_row_value(log, "user") and _get_row_value(log, "user") not in team_users
		}
	)


def _ensure_time_log_activity_types(time_logs):
	activity_types = set()

	for log in time_logs or []:
		activity_type = (_get_row_value(log, "activity_type") or "").strip()
		if not activity_type:
			continue

		log.activity_type = activity_type
		activity_types.add(activity_type)

	for activity_type in sorted(activity_types):
		if frappe.db.exists("Activity Type", activity_type):
			continue

		try:
			frappe.get_doc(
				{
					"doctype": "Activity Type",
					"activity_type": activity_type,
				}
			).insert()
		except frappe.DuplicateEntryError:
			# Another request may have created the same shared activity concurrently.
			pass


def _get_case_member_rates(case_name):
	member_rates = {}
	members = frappe.get_all(
		"Case Member",
		filters={
			"parent": case_name,
			"parenttype": "Case",
			"parentfield": "team_members",
		},
		fields=["user", "role", "billing_rate"],
	)

	for member in members:
		member_rates[member.user] = _get_member_billing_rate(member)

	return member_rates


def _check_case_invoice_permission(case, user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))

	if not roles.intersection(CASE_INVOICE_ROLES):
		frappe.throw(
			"Only HR Managers, Legal Finance, Legal Partners, and System Managers can create invoices from a Case.",
			frappe.PermissionError,
		)

	if not case.has_permission("read", user=user):
		frappe.throw("You do not have permission to view this Case.", frappe.PermissionError)

	if not frappe.has_permission("Legal Bill", "create", user=user):
		frappe.throw("You do not have permission to create Legal Bills.", frappe.PermissionError)


def _get_time_log_duration_minutes(log):
	return (cint(_get_row_value(log, "log_hours")) * 60) + cint(_get_row_value(log, "log_minutes"))


def _get_billable_hours(log, minimum_increment_minutes):
	duration_minutes = _get_time_log_duration_minutes(log)
	if duration_minutes <= 0:
		return 0.0

	increment = max(cint(minimum_increment_minutes), 1)
	billable_minutes = math.ceil(duration_minutes / increment) * increment
	return round(billable_minutes / 60.0, 6)


def _calculate_hourly_time_log_entries(
	time_logs,
	member_rates,
	minimum_increment_minutes,
	from_date=None,
	to_date=None,
):
	from_date = getdate(from_date) if from_date else None
	to_date = getdate(to_date) if to_date else None
	entries = []
	missing_rate_users = set()

	for log in sorted(time_logs or [], key=_get_log_sort_key):
		if cint(_get_row_value(log, "is_billed")):
			continue

		log_date_value = _get_row_value(log, "date")
		if not log_date_value:
			continue

		log_date = getdate(log_date_value)
		if from_date and log_date < from_date:
			continue
		if to_date and log_date > to_date:
			continue

		billable_hours = _get_billable_hours(log, minimum_increment_minutes)
		if billable_hours <= 0:
			continue

		user = _get_row_value(log, "user")
		rate = flt(member_rates.get(user))
		if not rate:
			if user:
				missing_rate_users.add(user)
			continue

		entries.append(
			frappe._dict(
				log_name=_get_row_value(log, "name"),
				user=user,
				date=log_date,
				billable_hours=billable_hours,
				billing_rate=rate,
				billing_amount=round(billable_hours * rate, 2),
			)
		)

	return entries, sorted(missing_rate_users)


def _group_hourly_time_log_entries(entries):
	groups = {}

	for entry in entries or []:
		key = (entry.user, entry.billing_rate)
		if key not in groups:
			groups[key] = frappe._dict(
				user=entry.user,
				billing_rate=entry.billing_rate,
				billable_hours=0.0,
				billing_amount=0.0,
				log_count=0,
				from_date=entry.date,
				to_date=entry.date,
			)

		group = groups[key]
		group.billable_hours += entry.billable_hours
		group.billing_amount += entry.billing_amount
		group.log_count += 1
		group.from_date = min(group.from_date, entry.date)
		group.to_date = max(group.to_date, entry.date)

	for group in groups.values():
		group.billable_hours = round(group.billable_hours, 6)
		group.billing_amount = round(group.billing_amount, 2)

	return list(groups.values())


def _is_lawyer_user(user):
	if not user or user in EXCLUDED_USER_LINKS:
		return False

	if not frappe.db.get_value("User", user, "enabled"):
		return False

	return bool(
		frappe.db.exists(
			"Has Role",
			{
				"parent": user,
				"parenttype": "User",
				"role": ["in", CASE_LEAD_ROLES],
			},
		)
	)


def _get_log_sort_key(log):
	log_date = _get_row_value(log, "date")
	return (
		getdate(log_date) if log_date else getdate("1900-01-01"),
		str(_get_row_value(log, "creation") or ""),
		flt(_get_row_value(log, "idx") or 0),
	)


def _calculate_retainer_schedule_usage(retainer_schedules, time_logs, member_rates):
	usage_by_schedule = {}
	sorted_logs = sorted(time_logs or [], key=_get_log_sort_key)

	for schedule in retainer_schedules or []:
		schedule_name = _get_row_value(schedule, "schedule_name")
		period_start = _get_row_value(schedule, "start_date")
		period_end = _get_row_value(schedule, "end_date")

		usage = frappe._dict(
			used_hours=0.0,
			excess_hours=0.0,
			excess_amount=0.0,
			missing_rate_users=[],
		)

		if not schedule_name:
			continue

		if not (period_start and period_end):
			usage_by_schedule[schedule_name] = usage
			continue

		period_start = getdate(period_start)
		period_end = getdate(period_end)
		allocated = flt(_get_row_value(schedule, "allocated_hours"))
		current_used = 0.0
		missing_rate_users = set()

		for log in sorted_logs:
			log_date = _get_row_value(log, "date")
			if not log_date:
				continue

			log_date = getdate(log_date)
			if not (period_start <= log_date <= period_end):
				continue

			duration = flt(_get_row_value(log, "log_hours")) + (
				flt(_get_row_value(log, "log_minutes")) / 60.0
			)
			if duration <= 0:
				continue

			if current_used >= allocated:
				excess_part = duration
			elif (current_used + duration) > allocated:
				excess_part = (current_used + duration) - allocated
			else:
				excess_part = 0.0

			current_used += duration
			usage.used_hours += duration

			if excess_part > 0:
				usage.excess_hours += excess_part
				user = _get_row_value(log, "user")
				rate = flt(member_rates.get(user))

				if not rate:
					missing_rate_users.add(user)

				usage.excess_amount += excess_part * rate

		usage.missing_rate_users = sorted(user for user in missing_rate_users if user)
		usage_by_schedule[schedule_name] = usage

	return usage_by_schedule


class Case(Document):
	def validate(self):
		self.currency = _get_document_currency(self)

		self.set_child_table_currencies()
		self.validate_case_lead()
		self.validate_time_log_users()
		_ensure_time_log_activity_types(self.time_logs)
		self.validate_invoiced_time_logs()

		if self.billing_type == "Hourly":
			self.update_hourly_time_log_billing()

		if self.billing_type == "Retainer":
			# Only regenerate if configuration changes or table is empty
			if (
				not self.retainer_schedules
				or self.has_value_changed("retainer_amount")
				or self.has_value_changed("retainer_duration")
				or self.has_value_changed("payment_frequency")
				or self.has_value_changed("total_retainer_hours")
				or self.has_value_changed("payment_start_date")
			):
				self.generate_retainer_schedule()

		if self.billing_type == "Retainer":
			self.update_retainer_hours_from_logs()

	def validate_time_log_users(self):
		invalid_users = _get_invalid_time_log_users(self.team_members, self.time_logs)
		if invalid_users:
			frappe.throw(
				"Only case team members can log time on this case. Add these users to the Case Team Members table first: {}".format(
					", ".join(invalid_users)
				)
			)

	def validate_invoiced_time_logs(self):
		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous:
			return

		current_logs = {log.name: log for log in self.time_logs or [] if log.name}
		protected_fields = (
			"date",
			"user",
			"activity_type",
			"log_hours",
			"log_minutes",
			"description",
			"billing_rate",
			"billable_hours",
			"billing_amount",
			"is_billed",
			"legal_bill",
		)

		for old_log in previous.time_logs or []:
			if not old_log.is_billed:
				continue

			current_log = current_logs.get(old_log.name)
			if not current_log:
				frappe.throw(
					f"Invoiced time log {old_log.name} cannot be deleted. Delete its linked Legal Bill first."
				)

			if any(
				_get_row_value(current_log, field) != _get_row_value(old_log, field)
				for field in protected_fields
			):
				frappe.throw(
					f"Invoiced time log {old_log.name} cannot be changed. Delete its linked Legal Bill first."
				)

	def update_hourly_time_log_billing(self):
		member_rates = {
			_get_row_value(member, "user"): _get_member_billing_rate(member)
			for member in self.team_members or []
			if _get_row_value(member, "user")
		}
		entries, _missing_rate_users = _calculate_hourly_time_log_entries(
			self.time_logs,
			member_rates,
			self.minimum_billing_increment_minutes,
		)
		entries_by_name = {entry.log_name: entry for entry in entries}

		for log in self.time_logs or []:
			if log.is_billed:
				continue

			entry = entries_by_name.get(log.name)
			log.currency = DEFAULT_CURRENCY
			log.billing_rate = entry.billing_rate if entry else 0
			log.billable_hours = entry.billable_hours if entry else 0
			log.billing_amount = entry.billing_amount if entry else 0

	def update_retainer_hours_from_logs(self):
		if not self.retainer_schedules:
			return

		member_rates = _get_case_member_rates(self.name)
		usage_by_schedule = _calculate_retainer_schedule_usage(
			self.retainer_schedules, self.time_logs, member_rates
		)

		for schedule in self.retainer_schedules:
			usage = usage_by_schedule.get(schedule.schedule_name) or frappe._dict()
			schedule.used_hours = usage.get("used_hours", 0.0)
			schedule.excess_hours = usage.get("excess_hours", 0.0)
			schedule.excess_amount = usage.get("excess_amount", 0.0)

	def set_child_table_currencies(self):
		for member in self.team_members or []:
			member.currency = DEFAULT_CURRENCY

		for schedule in self.retainer_schedules or []:
			schedule.currency = self.currency

		for milestone in self.milestones or []:
			milestone.currency = self.currency

	def validate_case_lead(self):
		if not self.case_lead:
			return

		if not _is_lawyer_user(self.case_lead):
			frappe.throw("Case Lead must be an enabled user with Legal Partner or Legal Associate role.")

	@frappe.whitelist()
	def generate_retainer_schedule(self):
		if not (
			self.retainer_amount
			and self.retainer_duration
			and self.payment_frequency
			and self.payment_start_date
		):
			return

		# Frequency map: (months per period, number of periods per year)
		frequency_map = {"Quarterly": 3, "Semi-Annually": 6, "Annually": 12, "Monthly": 1}

		months_per_period = frequency_map.get(self.payment_frequency)
		if not months_per_period:
			return

		# Calculate total periods
		total_periods = int(self.retainer_duration * (12 / months_per_period))

		# Calculate amounts per period
		amount_per_period = self.retainer_amount / total_periods
		hours_per_period = (self.total_retainer_hours or 0) / total_periods

		# Clear existing schedule to regenerate
		self.retainer_schedules = []

		current_date = getdate(self.payment_start_date)

		for i in range(total_periods):
			end_date = add_months(current_date, months_per_period)
			period_end_date = add_days(end_date, -1)

			self.append(
				"retainer_schedules",
				{
					"schedule_name": f"Period {i+1}",
					"start_date": current_date,
					"end_date": period_end_date,
					"currency": self.currency,
					"amount": amount_per_period,
					"allocated_hours": hours_per_period,
					"used_hours": 0,
					"excess_hours": 0,
					"excess_amount": 0,
				},
			)

			# Update current date for next iteration
			current_date = end_date

		# Set Case Payment End Date to the end of the last period
		if self.retainer_schedules:
			# The last row's end_date is actually what we want.
			last_row = self.retainer_schedules[-1]
			self.payment_end_date = last_row.end_date

		return [d.as_dict() for d in self.retainer_schedules]


@frappe.whitelist()
def get_member_rate(case, user):
	# Helper to fetch rate for Timesheet
	member = frappe.db.get_value(
		"Case Member",
		{"parent": case, "parenttype": "Case", "parentfield": "team_members", "user": user},
		["role", "billing_rate"],
		as_dict=True,
	)

	if not member:
		return 0

	return _get_member_billing_rate(member)


@frappe.whitelist()
def get_standard_billing_rate(role):
	return _get_standard_billing_rate(role)


def _get_activity_type_options():
	if not frappe.has_permission("Activity Type", "read"):
		return []

	return frappe.get_list(
		"Activity Type",
		filters={"disabled": 0},
		pluck="name",
		order_by="name asc",
		limit_page_length=0,
	)


@frappe.whitelist()
def get_activity_type_options():
	return _get_activity_type_options()


def _get_users_with_roles(roles, txt, start, page_len):
	return frappe.db.sql(
		"""
		SELECT distinct t1.name, t1.full_name
		FROM `tabUser` t1, `tabHas Role` t2
		WHERE t2.parent = t1.name
		AND t2.role IN %(roles)s
		AND t1.enabled = 1
		AND t1.name NOT IN %(excluded_users)s
		AND (t1.name LIKE %(txt)s OR t1.full_name LIKE %(txt)s)
		ORDER BY t1.full_name ASC
		LIMIT %(start)s, %(page_len)s
	""",
		{
			"roles": tuple(roles),
			"excluded_users": EXCLUDED_USER_LINKS,
			"txt": "%" + (txt or "") + "%",
			"start": start,
			"page_len": page_len,
		},
	)


@frappe.whitelist()
def get_lawyer_users(doctype, txt, searchfield, start, page_len, filters):
	return _get_users_with_roles(CASE_LEAD_ROLES, txt, start, page_len)


@frappe.whitelist()
def get_legal_team_users(doctype, txt, searchfield, start, page_len, filters):
	return _get_users_with_roles(LEGAL_TEAM_ROLES, txt, start, page_len)


@frappe.whitelist()
def get_legal_department_team_members():
	employees = frappe.db.sql(
		"""
		SELECT
			e.user_id as user,
			u.full_name,
			e.employee_name,
			e.designation,
			GROUP_CONCAT(DISTINCT hr.role) as roles
		FROM `tabEmployee` e
		INNER JOIN `tabUser` u
			ON u.name = e.user_id
		INNER JOIN `tabDepartment` d
			ON d.name = e.department
		INNER JOIN `tabHas Role` hr
			ON hr.parent = u.name
			AND hr.parenttype = 'User'
			AND hr.role IN %(roles)s
		WHERE e.status = 'Active'
			AND e.user_id IS NOT NULL
			AND e.user_id != ''
			AND u.enabled = 1
			AND u.name NOT IN %(excluded_users)s
			AND IFNULL(d.disabled, 0) = 0
			AND (
				d.department_name = %(legal_department)s
				OR d.name = %(legal_department)s
				OR d.name LIKE %(legal_department_prefix)s
			)
		GROUP BY e.user_id, u.full_name, e.employee_name, e.designation
		ORDER BY u.full_name ASC, e.employee_name ASC
	""",
		{
			"roles": tuple(CASE_LEAD_ROLES),
			"excluded_users": EXCLUDED_USER_LINKS,
			"legal_department": LEGAL_DEPARTMENT_NAME,
			"legal_department_prefix": f"{LEGAL_DEPARTMENT_NAME} -%",
		},
		as_dict=True,
	)

	return [member for member in (_build_case_member_from_employee(row) for row in employees) if member]


@frappe.whitelist()
def get_user_role_mapping(user):
	if not user:
		return ""

	roles = frappe.get_roles(user)
	designation = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "designation")

	return _get_legal_department_case_member_role(designation, roles)


@frappe.whitelist()
def get_member_query(doctype, txt, searchfield, start, page_len, filters):
	if isinstance(filters, str):
		filters = json.loads(filters)

	return frappe.db.sql(
		"""
		SELECT t1.user, t2.full_name
		FROM `tabCase Member` t1
		LEFT JOIN `tabUser` t2 ON t1.user = t2.name
		WHERE t1.parent = %(case_name)s
		AND (t1.user LIKE %(txt)s OR t2.full_name LIKE %(txt)s)
	""",
		{"case_name": filters.get("case_name"), "txt": "%" + txt + "%"},
	)


@frappe.whitelist()
def create_retainer_invoice(case_name, schedule_name):
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)
	member_rates = _get_case_member_rates(case.name)
	usage_by_schedule = _calculate_retainer_schedule_usage(
		case.retainer_schedules, case.time_logs, member_rates
	)

	for schedule in case.retainer_schedules:
		usage = usage_by_schedule.get(schedule.schedule_name) or frappe._dict()
		schedule.used_hours = usage.get("used_hours", 0.0)
		schedule.excess_hours = usage.get("excess_hours", 0.0)
		schedule.excess_amount = usage.get("excess_amount", 0.0)

	schedule_row = next((s for s in case.retainer_schedules if s.schedule_name == schedule_name), None)
	if not schedule_row:
		frappe.throw("Invalid Schedule Period selected")

	schedule_usage = usage_by_schedule.get(schedule_name) or frappe._dict()
	missing_rate_users = schedule_usage.get("missing_rate_users") or []
	if missing_rate_users:
		frappe.throw(
			"Cannot invoice excess retainer hours because billing rates are missing for: {}. "
			"Set billing rates in the Case Team Members table and try again.".format(
				", ".join(missing_rate_users)
			)
		)

	for schedule in case.retainer_schedules:
		if schedule.name:
			schedule.db_update()

	# 1. Find or Create Default Service Item
	service_item_name = "Retainer Fee"
	if not frappe.db.exists("Legal Service Item", service_item_name):
		try:
			item = frappe.new_doc("Legal Service Item")
			item.service_name = service_item_name
			item.standard_description = "Default Retainer Fee Service"
			item.flags.ignore_permissions = True
			item.save()
		except Exception:
			# Fallback if creation fails (unlikely, but handling race or perms)
			# Try to get ANY item
			service_item_name = frappe.db.get_value("Legal Service Item")
			if not service_item_name:
				frappe.throw(
					"Could not find or auto-create a 'Retainer Fee' Service Item. Please create one manually."
				)

	service_item = service_item_name

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = _get_document_currency(case)
	invoice.bill_date = today()
	invoice.due_date = today()  # Or based on payment terms

	# Add Line Item
	invoice.append(
		"items",
		{
			"service": service_item,
			"description": f"Retainer Fee for {schedule_row.schedule_name} ({schedule_row.start_date} - {schedule_row.end_date})",
			"qty": 1,
			"currency": invoice.currency,
			"rate": schedule_row.amount,
			"amount": schedule_row.amount,
		},
	)

	# Check for Excess Amount
	if flt(schedule_row.excess_amount) > 0:
		excess_item_name = "Retainer Excess Fee"
		if not frappe.db.exists("Legal Service Item", excess_item_name):
			try:
				item = frappe.new_doc("Legal Service Item")
				item.service_name = excess_item_name
				item.standard_description = "Fee for hours used beyond retainer allocation"
				item.flags.ignore_permissions = True
				item.save()
			except Exception:
				pass  # Fallback or skip if fails

		invoice.append(
			"items",
			{
				"service": excess_item_name
				if frappe.db.exists("Legal Service Item", excess_item_name)
				else service_item,
				"description": f"Excess Hours Fee for {schedule_row.schedule_name}",
				"qty": 1,
				"currency": invoice.currency,
				"rate": schedule_row.excess_amount,
				"amount": schedule_row.excess_amount,
			},
		)

	invoice.save()
	return invoice.name


def _get_or_create_hourly_service_item():
	service_item_name = "Hourly Legal Services"
	if frappe.db.exists("Legal Service Item", service_item_name):
		return service_item_name

	item = frappe.new_doc("Legal Service Item")
	item.service_name = service_item_name
	item.standard_description = "Professional legal services billed by timekeeper"
	item.flags.ignore_permissions = True
	item.save()
	return item.name


@frappe.whitelist()
def create_hourly_invoice(case_name, from_date, to_date):
	if not (from_date and to_date):
		frappe.throw("Select both Billing Period From and To dates.")

	frappe.db.sql("SELECT name FROM `tabCase` WHERE name = %s FOR UPDATE", (case_name,))
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	if case.billing_type != "Hourly":
		frappe.throw("Hourly invoices can only be created for Cases with Hourly billing type.")

	invoice_currency = _get_document_currency(case)
	if invoice_currency != DEFAULT_CURRENCY:
		frappe.throw(
			"Staff hourly billing rates are configured in USD. Set the Case Currency to USD before creating "
			"an hourly invoice."
		)

	from_date = getdate(from_date)
	to_date = getdate(to_date)
	if from_date > to_date:
		frappe.throw("Billing Period From Date cannot be after To Date.")

	member_rates = _get_case_member_rates(case.name)
	entries, missing_rate_users = _calculate_hourly_time_log_entries(
		case.time_logs,
		member_rates,
		case.minimum_billing_increment_minutes,
		from_date,
		to_date,
	)

	if missing_rate_users:
		frappe.throw(
			"Cannot create the hourly invoice because billing rates are missing for: {}. "
			"Set each rate in the Case Team Members table and try again.".format(
				", ".join(missing_rate_users)
			)
		)

	if not entries:
		frappe.throw("No uninvoiced time logs were found in the selected billing period.")

	service_item = _get_or_create_hourly_service_item()
	user_names = {
		user: frappe.db.get_value("User", user, "full_name") or user
		for user in {entry.user for entry in entries}
	}

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = invoice_currency
	invoice.bill_date = today()

	for group in _group_hourly_time_log_entries(entries):
		timekeeper = user_names.get(group.user, group.user)
		description = ("{}: {} billable hours at {} {:.2f}/hour " "for {} time entr{} ({} to {}).").format(
			timekeeper,
			group.billable_hours,
			invoice.currency,
			group.billing_rate,
			group.log_count,
			"y" if group.log_count == 1 else "ies",
			group.from_date,
			group.to_date,
		)
		invoice.append(
			"items",
			{
				"service": service_item,
				"description": description,
				"qty": group.billable_hours,
				"currency": invoice.currency,
				"rate": group.billing_rate,
				"amount": group.billing_amount,
			},
		)

	invoice.save()

	for entry in entries:
		frappe.db.set_value(
			"Case Time Log",
			entry.log_name,
			{
				"currency": DEFAULT_CURRENCY,
				"billing_rate": entry.billing_rate,
				"billable_hours": entry.billable_hours,
				"billing_amount": entry.billing_amount,
				"is_billed": 1,
				"legal_bill": invoice.name,
			},
			update_modified=False,
		)

	return invoice.name


@frappe.whitelist()
def create_milestone_invoice(case_name, milestone_name):
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	milestone_row = next((m for m in case.milestones if m.milestone_name == milestone_name), None)
	if not milestone_row:
		frappe.throw("Invalid Milestone selected")

	# 1. Find or Create Default Service Item
	service_item_name = "Milestone Fee"
	if not frappe.db.exists("Legal Service Item", service_item_name):
		try:
			item = frappe.new_doc("Legal Service Item")
			item.service_name = service_item_name
			item.standard_description = "Default Milestone Fee Service"
			item.flags.ignore_permissions = True
			item.save()
		except Exception:
			service_item_name = frappe.db.get_value("Legal Service Item")

	service_item = service_item_name

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = _get_document_currency(case)
	invoice.bill_date = today()
	invoice.due_date = today()

	# Add Line Item
	invoice.append(
		"items",
		{
			"service": service_item,
			"description": f"Milestone Payment: {milestone_row.milestone_name}",
			"qty": 1,
			"currency": invoice.currency,
			"rate": milestone_row.amount,
			"amount": milestone_row.amount,
		},
	)

	invoice.save()
	return invoice.name


def get_permission_query_conditions(user):
	if not user:
		user = frappe.session.user

	# Partners, finance, and System Managers see every Case.
	roles = frappe.get_roles(user)
	if CASE_INVOICE_ROLES.intersection(roles):
		return ""

	# 2. Non-partner legal team members see only cases where they are a member
	return f"""(`tabCase`.name in (select parent from `tabCase Member` where user = '{user}'))"""


def has_permission(doc, ptype="read", user=None, debug=False):
	if not user:
		user = frappe.session.user
	roles = frappe.get_roles(user)

	# 1. Partners and System Managers have full access
	if "Legal Partner" in roles or "System Manager" in roles:
		return True

	# 2. Finance and HR Managers can view all Cases but cannot create, edit, or delete them.
	if CASE_READ_ONLY_ROLES.intersection(roles):
		return ptype == "read" and not doc.is_new()

	# 3. Non-partner legal team members:
	# - Create: Blocked. Only Legal Partners and System Managers can create cases.
	if doc.is_new():
		return False

	# - Read/Write: Must be a team member
	is_member = frappe.db.exists("Case Member", {"parent": doc.name, "user": user})
	return True if is_member else False
