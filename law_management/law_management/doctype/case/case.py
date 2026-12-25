# Copyright (c) 2025, Tbest and contributors
# For license information, please see license.txt

import json
import math
import re

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, cint, flt, getdate, now_datetime, today

from law_management.law_management.doctype.legal_bill.legal_bill import (
	build_billing_source_key,
	ensure_billing_source_is_available,
	set_billing_source,
)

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
# Finance and HR open Cases and correct them; they cannot delete Cases.
CASE_OFFICE_ROLES = {"Legal Finance", "HR Manager"}
CASE_OFFICE_PTYPES = ("read", "write", "create", "report", "export", "print")
CASE_TEAM_MANAGEMENT_ROLES = {"Legal Partner", "System Manager", "Legal Finance", "HR Manager"}
FIXED_FEE_APPROVAL_ROLES = {"Legal Partner", "System Manager"}
EXCLUDED_USER_LINKS = ("Administrator", "Guest")
LEGAL_DEPARTMENT_NAME = "Legal"
CONTINGENCY_EXPENSE_HANDLING_OPTIONS = {
	"Client Pays Expenses Upfront",
	"Deducted from Settlement (Before Fee)",
	"Deducted from Settlement (After Fee)",
	"Lawyer Advances Expenses",
}


def _get_row_value(row, fieldname, default=None):
	if hasattr(row, "get"):
		return row.get(fieldname, default)
	return getattr(row, fieldname, default)


def _get_document_currency(doc):
	currency = _get_row_value(doc, "currency")
	if currency in SUPPORTED_CASE_CURRENCIES:
		return currency

	return DEFAULT_CURRENCY


def _calculate_contingency_breakdown(
	settlement_amount,
	percentage_of_recovery,
	approved_expenses,
	expense_handling,
	require_settlement=False,
):
	settlement = flt(settlement_amount)
	percentage = flt(percentage_of_recovery)
	expenses = flt(approved_expenses)

	if percentage <= 0 or percentage > 100:
		frappe.throw("Percentage of Recovery must be greater than zero and no more than 100%.")
	if expense_handling not in CONTINGENCY_EXPENSE_HANDLING_OPTIONS:
		frappe.throw("Select a valid Contingency Expense Handling option.")
	if expenses < 0:
		frappe.throw("Approved Case Expenses cannot be negative.")
	if settlement <= 0:
		if require_settlement:
			frappe.throw("Settlement Amount must be greater than zero before contingency invoicing.")
		return frappe._dict(
			fee_base=0.0,
			fee_amount=0.0,
			expense_reimbursement=0.0,
			invoice_total=0.0,
			client_net_recovery=0.0,
		)

	if expense_handling == "Deducted from Settlement (Before Fee)":
		fee_base = settlement - expenses
	else:
		fee_base = settlement

	if fee_base <= 0:
		frappe.throw("Approved Case Expenses must be less than the Settlement Amount.")

	fee_amount = flt(fee_base * percentage / 100, 2)
	expense_reimbursement = expenses if expense_handling == "Lawyer Advances Expenses" else 0.0
	expenses_deducted_from_recovery = (
		0.0 if expense_handling == "Client Pays Expenses Upfront" else expenses
	)
	client_net_recovery = flt(settlement - fee_amount - expenses_deducted_from_recovery, 2)
	if client_net_recovery < 0:
		frappe.throw("The calculated Client Net Recovery cannot be negative.")

	return frappe._dict(
		fee_base=flt(fee_base, 2),
		fee_amount=fee_amount,
		expense_reimbursement=flt(expense_reimbursement, 2),
		invoice_total=flt(fee_amount + expense_reimbursement, 2),
		client_net_recovery=client_net_recovery,
	)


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


def _get_case_team_signature(team_members):
	return sorted(
		(
			_get_row_value(member, "user") or "",
			_get_row_value(member, "role") or "",
			flt(_get_row_value(member, "billing_rate")),
		)
		for member in (team_members or [])
	)


def _validate_case_team_changes(previous_members, current_members, user=None):
	if _get_case_team_signature(previous_members) == _get_case_team_signature(current_members):
		return

	user = user or frappe.session.user
	if user == "Administrator" or CASE_TEAM_MANAGEMENT_ROLES.intersection(frappe.get_roles(user)):
		return

	frappe.throw(
		"Only Legal Partners, Legal Finance, HR Managers, and System Managers can add, remove, or edit Case Team Members.",
		frappe.PermissionError,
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


def _get_time_logs_for_schedule(time_logs, schedule):
	period_start = _get_row_value(schedule, "start_date")
	period_end = _get_row_value(schedule, "end_date")
	if not (period_start and period_end):
		return []

	period_start = getdate(period_start)
	period_end = getdate(period_end)
	return [
		log
		for log in (time_logs or [])
		if _get_row_value(log, "date")
		and period_start <= getdate(_get_row_value(log, "date")) <= period_end
	]


REFERENCE_TYPES = ("ELR", "EL")  # longest first so "ELR" is not read as "EL"
_REFERENCE_TYPE_PATTERN = re.compile(r"(?<![A-Z])(ELR|EL)(?![A-Z])")


def normalize_reference_number(value):
	"""Comparison key for uniqueness: case and whitespace do not matter."""
	return re.sub(r"\s+", "", value or "").upper()


def detect_reference_type(reference_number):
	"""EL / ELR from a reference like TBeST/EL/003/2026, in any reasonable layout."""
	match = _REFERENCE_TYPE_PATTERN.search((reference_number or "").upper())
	return match.group(1) if match else None


def get_case_label(reference_number, case_title=None):
	return (reference_number or "").strip() or (case_title or "").strip()


def _find_duplicate_reference(reference_number, exclude_name=None):
	key = normalize_reference_number(reference_number)
	if not key:
		return None
	rows = frappe.db.sql(
		"""
		SELECT name FROM `tabCase`
		WHERE UPPER(REPLACE(REPLACE(REPLACE(IFNULL(reference_number, ''), ' ', ''), '\t', ''), '\n', '')) = %s
		AND name != %s
		LIMIT 1
		""",
		(key, exclude_name or ""),
	)
	return rows[0][0] if rows else None


def _lock_case(case_name):
	frappe.db.sql("SELECT name FROM `tabCase` WHERE name = %s FOR UPDATE", (case_name,))


class Case(Document):
	def validate(self):
		self.currency = _get_document_currency(self)
		self.validate_reference_number()

		self.set_child_table_currencies()
		self.validate_team_member_changes()
		self.validate_case_lead()
		self.validate_time_log_users()
		_ensure_time_log_activity_types(self.time_logs)
		self.validate_invoiced_time_logs()
		self.validate_invoiced_billing_rows()
		self.validate_fixed_fee_configuration()
		self.validate_success_fee_configuration()
		self.validate_contingency_fee_configuration()

		if self.billing_type == "Hourly":
			self.update_hourly_time_log_billing()

		if self.billing_type == "Retainer":
			# Only regenerate if configuration changes or table is empty
			should_regenerate_schedule = (
				not self.retainer_schedules
				or self.has_value_changed("retainer_amount")
				or self.has_value_changed("retainer_duration")
				or self.has_value_changed("payment_frequency")
				or self.has_value_changed("total_retainer_hours")
				or self.has_value_changed("payment_start_date")
			)
			if should_regenerate_schedule and any(
				schedule.legal_bill for schedule in (self.retainer_schedules or [])
			):
				frappe.throw(
					"Retainer configuration cannot be changed after a period is invoiced. "
					"Delete the linked Legal Bill first."
				)
			if should_regenerate_schedule:
				self.generate_retainer_schedule()

		if self.billing_type == "Retainer":
			self.update_retainer_hours_from_logs()

	def on_update(self):
		# Bills show the Case's reference number in their list; keep them in step.
		if self.has_value_changed("case_label"):
			frappe.db.sql(
				"""update `tabLegal Bill` set case_reference_no = %s
				where case_reference = %s and ifnull(reference_doctype, 'Case') = 'Case'""",
				(self.case_label or "", self.name),
			)

	def validate_reference_number(self):
		self.reference_number = (self.reference_number or "").strip() or None
		changed = self.is_new() or self.has_value_changed("reference_number")

		if changed and not self.reference_number:
			frappe.throw("Reference No. is required. Copy it from the engagement letter, e.g. TBeST/EL/003/2026.")

		detected = detect_reference_type(self.reference_number)
		if detected:
			self.reference_type = detected
		elif changed and not self.reference_type:
			frappe.throw("Select the Reference Type (EL or ELR) for this Reference No.")

		if changed and self.reference_number:
			duplicate = _find_duplicate_reference(self.reference_number, self.name)
			if duplicate:
				duplicate_label = frappe.db.get_value("Case", duplicate, "case_title") or ""
				frappe.throw(
					f"Reference No. {self.reference_number} is already used by another Case"
					f"{': ' + duplicate_label if duplicate_label else ''}."
				)

		self.case_label = get_case_label(self.reference_number, self.case_title)

	def validate_team_member_changes(self):
		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous:
			return

		_validate_case_team_changes(previous.team_members, self.team_members)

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

	def validate_invoiced_billing_rows(self):
		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous:
			return

		for fieldname, protected_fields, label in (
			(
				"retainer_schedules",
				("schedule_name", "start_date", "end_date", "amount", "allocated_hours"),
				"retainer period",
			),
			(
				"milestones",
				("milestone_name", "due_date", "amount"),
				"milestone",
			),
		):
			current_rows = {row.name: row for row in self.get(fieldname) or [] if row.name}
			for old_row in previous.get(fieldname) or []:
				if not old_row.legal_bill:
					continue

				current_row = current_rows.get(old_row.name)
				if not current_row:
					frappe.throw(
						f"Invoiced {label} {old_row.name} cannot be deleted. Delete its linked Legal Bill first."
					)

				if current_row.legal_bill != old_row.legal_bill or any(
					current_row.get(field) != old_row.get(field) for field in protected_fields
				):
					frappe.throw(
						f"Invoiced {label} {old_row.name} cannot be changed. Delete its linked Legal Bill first."
					)

	def validate_fixed_fee_configuration(self):
		if self.billing_type != "Fixed Fee":
			return

		if self.payment_structure == "Milestones":
			if self.fixed_fee_ready_to_bill or self.fixed_fee_legal_bill:
				frappe.throw(
					"Use each milestone's Ready to Bill status for a milestone-based Fixed Fee Case."
				)
			return

		ready_changed = (self.is_new() and cint(self.fixed_fee_ready_to_bill)) or (
			not self.is_new() and self.has_value_changed("fixed_fee_ready_to_bill")
		)
		if ready_changed and not FIXED_FEE_APPROVAL_ROLES.intersection(
			frappe.get_roles(frappe.session.user)
		):
			frappe.throw(
				"Only a Legal Partner or System Manager can change Fixed Fee billing readiness.",
				frappe.PermissionError,
			)

		if self.fixed_fee_ready_to_bill:
			if self.payment_structure not in {"Upfront", "Completion"}:
				frappe.throw("Select Upfront or Completion before marking the Fixed Fee Ready to Bill.")
			if flt(self.total_fee) <= 0:
				frappe.throw("Enter a Fixed Fee greater than zero before marking it Ready to Bill.")

		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous or not previous.fixed_fee_legal_bill:
			return

		protected_fields = (
			"billing_type",
			"client",
			"currency",
			"total_fee",
			"payment_structure",
			"fixed_fee_ready_to_bill",
		)
		if self.fixed_fee_legal_bill != previous.fixed_fee_legal_bill or any(
			self.get(fieldname) != previous.get(fieldname) for fieldname in protected_fields
		):
			frappe.throw(
				"Invoiced Fixed Fee terms cannot be changed. Delete the linked Legal Bill first."
			)

	def validate_success_fee_configuration(self):
		if self.billing_type != "Fixed Fee" or not cint(self.has_success_fee):
			if self.success_fee_legal_bill:
				frappe.throw("Success Fee terms cannot be disabled while a Success Fee invoice is linked.")
			self.success_fee_amount = 0
			self.success_fee_condition_met = 0
			self.success_fee_confirmed_by = None
			self.success_fee_confirmed_on = None
			return

		base = flt(self.success_fee_base)
		percentage = flt(self.success_fee_percentage)
		if base <= 0:
			frappe.throw("Success Fee Base must be greater than zero.")
		if percentage <= 0 or percentage > 100:
			frappe.throw("Success Fee Percentage must be greater than zero and no more than 100%.")
		self.success_fee_amount = flt(base * percentage / 100, 2)

		condition_changed = (self.is_new() and cint(self.success_fee_condition_met)) or (
			not self.is_new() and self.has_value_changed("success_fee_condition_met")
		)
		if condition_changed and not FIXED_FEE_APPROVAL_ROLES.intersection(
			frappe.get_roles(frappe.session.user)
		):
			frappe.throw(
				"Only a Legal Partner or System Manager can change Success Fee confirmation.",
				frappe.PermissionError,
			)

		if condition_changed:
			if self.success_fee_condition_met:
				self.success_fee_confirmed_by = frappe.session.user
				self.success_fee_confirmed_on = now_datetime()
			else:
				self.success_fee_confirmed_by = None
				self.success_fee_confirmed_on = None

		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous or not previous.success_fee_legal_bill:
			return

		protected_fields = (
			"billing_type",
			"client",
			"currency",
			"has_success_fee",
			"success_fee_base",
			"success_fee_percentage",
			"success_fee_amount",
			"success_fee_condition_met",
			"success_fee_confirmed_by",
			"success_fee_confirmed_on",
		)
		if self.success_fee_legal_bill != previous.success_fee_legal_bill or any(
			self.get(fieldname) != previous.get(fieldname) for fieldname in protected_fields
		):
			frappe.throw(
				"Invoiced Success Fee terms cannot be changed. Delete the linked Legal Bill first."
			)

	def validate_contingency_fee_configuration(self):
		if self.billing_type != "Contingency":
			if self.contingency_legal_bill:
				frappe.throw("Contingency terms cannot be disabled while an invoice is linked.")
			self.contingency_fee_base = 0
			self.contingency_fee_amount = 0
			self.contingency_expense_reimbursement = 0
			self.contingency_invoice_total = 0
			self.contingency_client_net_recovery = 0
			self.contingency_outcome_confirmed = 0
			self.contingency_confirmed_by = None
			self.contingency_confirmed_on = None
			return

		breakdown = _calculate_contingency_breakdown(
			self.settlement_amount,
			self.percentage_of_recovery,
			self.approved_contingency_expenses,
			self.expense_handling,
			require_settlement=bool(self.contingency_outcome_confirmed),
		)
		self.contingency_fee_base = breakdown.fee_base
		self.contingency_fee_amount = breakdown.fee_amount
		self.contingency_expense_reimbursement = breakdown.expense_reimbursement
		self.contingency_invoice_total = breakdown.invoice_total
		self.contingency_client_net_recovery = breakdown.client_net_recovery

		confirmation_changed = (self.is_new() and cint(self.contingency_outcome_confirmed)) or (
			not self.is_new() and self.has_value_changed("contingency_outcome_confirmed")
		)
		if confirmation_changed and not FIXED_FEE_APPROVAL_ROLES.intersection(
			frappe.get_roles(frappe.session.user)
		):
			frappe.throw(
				"Only a Legal Partner or System Manager can change Contingency outcome confirmation.",
				frappe.PermissionError,
			)

		if confirmation_changed:
			if self.contingency_outcome_confirmed:
				self.contingency_confirmed_by = frappe.session.user
				self.contingency_confirmed_on = now_datetime()
			else:
				self.contingency_confirmed_by = None
				self.contingency_confirmed_on = None

		if self.is_new():
			return

		previous = self.get_doc_before_save()
		if not previous or not previous.contingency_legal_bill:
			return

		protected_fields = (
			"billing_type",
			"client",
			"currency",
			"percentage_of_recovery",
			"settlement_amount",
			"expense_handling",
			"approved_contingency_expenses",
			"contingency_fee_base",
			"contingency_fee_amount",
			"contingency_expense_reimbursement",
			"contingency_invoice_total",
			"contingency_client_net_recovery",
			"contingency_outcome_confirmed",
			"contingency_confirmed_by",
			"contingency_confirmed_on",
		)
		if self.contingency_legal_bill != previous.contingency_legal_bill or any(
			self.get(fieldname) != previous.get(fieldname) for fieldname in protected_fields
		):
			frappe.throw(
				"Invoiced Contingency terms cannot be changed. Delete the linked Legal Bill first."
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
	_lock_case(case_name)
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
	if not schedule_row.name:
		frappe.throw("Save the Case before invoicing this retainer period.")
	if schedule_row.legal_bill:
		frappe.throw(
			f"Legal Bill {frappe.bold(schedule_row.legal_bill)} already exists for this retainer period."
		)
	source_key = build_billing_source_key(
		"Retainer Schedule",
		"Case",
		case.name,
		schedule_row.name,
	)
	ensure_billing_source_is_available(source_key)

	schedule_logs = _get_time_logs_for_schedule(case.time_logs, schedule_row)
	already_billed_logs = [
		log.name for log in schedule_logs if cint(_get_row_value(log, "is_billed")) and log.name
	]
	if already_billed_logs:
		frappe.throw(
			"This retainer period contains Time Logs that are already invoiced: {}.".format(
				", ".join(already_billed_logs)
			)
		)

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
	set_billing_source(
		invoice,
		"Retainer Schedule",
		"Case",
		case.name,
		schedule_row.name,
	)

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
	frappe.db.set_value(
		"Retainer Schedule",
		schedule_row.name,
		"legal_bill",
		invoice.name,
		update_modified=False,
	)
	for log in schedule_logs:
		if not log.name:
			continue
		frappe.db.set_value(
			"Case Time Log",
			log.name,
			{"is_billed": 1, "legal_bill": invoice.name},
			update_modified=False,
		)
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


def _get_or_create_fixed_fee_service_item():
	service_item_name = "Fixed Fee"
	if frappe.db.exists("Legal Service Item", service_item_name):
		return service_item_name

	try:
		item = frappe.new_doc("Legal Service Item")
		item.service_name = service_item_name
		item.standard_description = "Agreed fixed fee for legal services"
		item.flags.ignore_permissions = True
		item.save()
		return item.name
	except frappe.DuplicateEntryError:
		if frappe.db.exists("Legal Service Item", service_item_name):
			return service_item_name
		raise


@frappe.whitelist()
def create_fixed_fee_invoice(case_name):
	_lock_case(case_name)
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	if case.billing_type != "Fixed Fee":
		frappe.throw("Fixed Fee invoices can only be created for Cases with Fixed Fee billing type.")
	if case.payment_structure == "Milestones":
		frappe.throw("Use the Ready to Bill milestone action for a milestone-based Fixed Fee Case.")
	if case.payment_structure not in {"Upfront", "Completion"}:
		frappe.throw("Select Upfront or Completion as the Fixed Fee Payment Structure.")
	if not cint(case.fixed_fee_ready_to_bill):
		frappe.throw("A Legal Partner must mark the Fixed Fee Ready to Bill before invoicing.")
	if flt(case.total_fee) <= 0:
		frappe.throw("The configured Fixed Fee must be greater than zero.")
	if case.fixed_fee_legal_bill:
		frappe.throw(
			f"Legal Bill {frappe.bold(case.fixed_fee_legal_bill)} already exists for this Fixed Fee."
		)

	source_key = build_billing_source_key("Fixed Fee", "Case", case.name, case.name)
	ensure_billing_source_is_available(source_key)

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = _get_document_currency(case)
	invoice.bill_date = today()
	set_billing_source(invoice, "Fixed Fee", "Case", case.name, case.name)

	invoice.append(
		"items",
		{
			"service": _get_or_create_fixed_fee_service_item(),
			"description": f"Agreed Fixed Fee for {case.case_title or case.name}",
			"qty": 1,
			"currency": invoice.currency,
			"rate": flt(case.total_fee),
			"amount": flt(case.total_fee),
		},
	)

	invoice.save()
	frappe.db.set_value(
		"Case",
		case.name,
		"fixed_fee_legal_bill",
		invoice.name,
		update_modified=False,
	)
	return invoice.name


def _get_or_create_success_fee_service_item():
	service_item_name = "Success Fee"
	if frappe.db.exists("Legal Service Item", service_item_name):
		return service_item_name

	try:
		item = frappe.new_doc("Legal Service Item")
		item.service_name = service_item_name
		item.standard_description = "Contractual success fee for legal services"
		item.flags.ignore_permissions = True
		item.save()
		return item.name
	except frappe.DuplicateEntryError:
		if frappe.db.exists("Legal Service Item", service_item_name):
			return service_item_name
		raise


@frappe.whitelist()
def create_success_fee_invoice(case_name):
	_lock_case(case_name)
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	if case.billing_type != "Fixed Fee" or not cint(case.has_success_fee):
		frappe.throw("This Case does not have an active Success Fee agreement.")
	if not cint(case.success_fee_condition_met):
		frappe.throw("A Legal Partner must confirm the Success Fee condition before invoicing.")
	if not (case.success_fee_confirmed_by and case.success_fee_confirmed_on):
		frappe.throw("Save the Partner's Success Fee confirmation before creating the invoice.")
	if case.success_fee_legal_bill:
		frappe.throw(
			f"Legal Bill {frappe.bold(case.success_fee_legal_bill)} already exists for this Success Fee."
		)

	base = flt(case.success_fee_base)
	percentage = flt(case.success_fee_percentage)
	if base <= 0 or percentage <= 0 or percentage > 100:
		frappe.throw("Success Fee Base and Percentage must contain valid positive values.")
	amount = flt(base * percentage / 100, 2)
	if amount <= 0:
		frappe.throw("The calculated Success Fee must be greater than zero.")

	source_key = build_billing_source_key("Success Fee", "Case", case.name, case.name)
	ensure_billing_source_is_available(source_key)

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = _get_document_currency(case)
	invoice.bill_date = today()
	set_billing_source(invoice, "Success Fee", "Case", case.name, case.name)
	invoice.append(
		"items",
		{
			"service": _get_or_create_success_fee_service_item(),
			"description": (
				f"Success Fee for {case.case_title or case.name}: "
				f"{percentage:g}% of {invoice.currency} {base:,.2f}"
			),
			"qty": 1,
			"currency": invoice.currency,
			"rate": amount,
			"amount": amount,
		},
	)

	invoice.save()
	frappe.db.set_value(
		"Case",
		case.name,
		"success_fee_legal_bill",
		invoice.name,
		update_modified=False,
	)
	return invoice.name


def _get_or_create_contingency_service_item(service_item_name, description):
	if frappe.db.exists("Legal Service Item", service_item_name):
		return service_item_name

	try:
		item = frappe.new_doc("Legal Service Item")
		item.service_name = service_item_name
		item.standard_description = description
		item.flags.ignore_permissions = True
		item.save()
		return item.name
	except frappe.DuplicateEntryError:
		if frappe.db.exists("Legal Service Item", service_item_name):
			return service_item_name
		raise


@frappe.whitelist()
def create_contingency_invoice(case_name):
	_lock_case(case_name)
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	if case.billing_type != "Contingency":
		frappe.throw("Contingency invoices can only be created for Contingency Cases.")
	if not cint(case.contingency_outcome_confirmed):
		frappe.throw("A Legal Partner must confirm the recovery outcome before invoicing.")
	if not (case.contingency_confirmed_by and case.contingency_confirmed_on):
		frappe.throw("Save the Partner's Contingency confirmation before creating the invoice.")
	if case.contingency_legal_bill:
		frappe.throw(
			f"Legal Bill {frappe.bold(case.contingency_legal_bill)} already exists for this Contingency Fee."
		)

	breakdown = _calculate_contingency_breakdown(
		case.settlement_amount,
		case.percentage_of_recovery,
		case.approved_contingency_expenses,
		case.expense_handling,
		require_settlement=True,
	)
	source_key = build_billing_source_key("Contingency Fee", "Case", case.name, case.name)
	ensure_billing_source_is_available(source_key)

	invoice = frappe.new_doc("Legal Bill")
	invoice.customer = case.client
	invoice.reference_doctype = "Case"
	invoice.case_reference = case.name
	invoice.currency = _get_document_currency(case)
	invoice.bill_date = today()
	set_billing_source(invoice, "Contingency Fee", "Case", case.name, case.name)
	invoice.append(
		"items",
		{
			"service": _get_or_create_contingency_service_item(
				"Contingency Fee", "Fee calculated as a percentage of an approved recovery"
			),
			"description": (
				f"Contingency Fee for {case.case_title or case.name}: "
				f"{flt(case.percentage_of_recovery):g}% of {invoice.currency} "
				f"{breakdown.fee_base:,.2f} under '{case.expense_handling}'"
			),
			"qty": 1,
			"currency": invoice.currency,
			"rate": breakdown.fee_amount,
			"amount": breakdown.fee_amount,
		},
	)

	if breakdown.expense_reimbursement > 0:
		invoice.append(
			"items",
			{
				"service": _get_or_create_contingency_service_item(
					"Expense Reimbursement", "Reimbursement of approved case expenses"
				),
				"description": "Reimbursement of Partner-approved case expenses advanced by the firm",
				"qty": 1,
				"currency": invoice.currency,
				"rate": breakdown.expense_reimbursement,
				"amount": breakdown.expense_reimbursement,
			},
		)

	invoice.save()
	frappe.db.set_value(
		"Case",
		case.name,
		"contingency_legal_bill",
		invoice.name,
		update_modified=False,
	)
	return invoice.name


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
	_lock_case(case_name)
	case = frappe.get_doc("Case", case_name)
	_check_case_invoice_permission(case)

	milestone_row = next((m for m in case.milestones if m.milestone_name == milestone_name), None)
	if not milestone_row:
		frappe.throw("Invalid Milestone selected")
	if not milestone_row.name:
		frappe.throw("Save the Case before invoicing this milestone.")
	if milestone_row.legal_bill:
		frappe.throw(
			f"Legal Bill {frappe.bold(milestone_row.legal_bill)} already exists for this milestone."
		)
	source_key = build_billing_source_key(
		"Case Milestone",
		"Case",
		case.name,
		milestone_row.name,
	)
	ensure_billing_source_is_available(source_key)
	if milestone_row.status != "Ready to Bill":
		frappe.throw(
			f"Milestone {frappe.bold(milestone_row.milestone_name)} must be Ready to Bill before invoicing."
		)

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
	set_billing_source(
		invoice,
		"Case Milestone",
		"Case",
		case.name,
		milestone_row.name,
	)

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
	frappe.db.set_value(
		"Case Milestone",
		milestone_row.name,
		{"status": "Invoiced", "legal_bill": invoice.name},
		update_modified=False,
	)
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

	# 2. Legal Finance and HR Managers open Cases and can correct them later,
	# but cannot delete them. Partner-only approvals are checked in validate().
	if CASE_OFFICE_ROLES.intersection(roles):
		return ptype in CASE_OFFICE_PTYPES

	# 3. Non-partner legal team members:
	# - Create: Blocked. Only Legal Partners and System Managers can create cases.
	if doc.is_new():
		return False

	# - Read/Write: Must be a team member
	is_member = frappe.db.exists("Case Member", {"parent": doc.name, "user": user})
	return True if is_member else False
