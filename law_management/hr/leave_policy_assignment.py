from html import escape

import frappe
from frappe import _
from frappe.utils import add_days, add_years, cint, flt, getdate, nowdate
from hrms.hr.doctype.leave_policy_assignment.leave_policy_assignment import (
	LeavePolicyAssignment,
)

ETHIOPIAN_ANNUAL_LEAVE_BASE_DAYS = 16
ETHIOPIAN_ANNUAL_LEAVE_INCREMENT_YEARS = 2
JOINING_DATE_ASSIGNMENT = "Joining Date"
RENEWAL_PREVIEW_ROLES = ("HR Manager", "System Manager")


class LawManagementLeavePolicyAssignment(LeavePolicyAssignment):
	def set_dates(self):
		if self.assignment_based_on == JOINING_DATE_ASSIGNMENT:
			as_of_date = getattr(self.flags, "joining_date_renewal_as_of", None)
			self.effective_from, self.effective_to = get_current_work_year_dates(
				self.employee, as_of_date=as_of_date
			)
			return

		super().set_dates()

	def get_new_leaves(self, annual_allocation, leave_details, date_of_joining):
		if is_ethiopian_annual_leave_type(leave_details.name):
			from frappe.model.meta import get_field_precision

			precision = get_field_precision(
				frappe.get_meta("Leave Allocation").get_field("new_leaves_allocated")
			)
			return flt(
				get_ethiopian_annual_leave_entitlement(
					self.employee,
					self.effective_from,
					annual_allocation=annual_allocation,
				),
				precision,
			)

		return super().get_new_leaves(annual_allocation, leave_details, date_of_joining)


@frappe.whitelist()
def get_joining_date_work_year(employee, as_of_date=None):
	effective_from, effective_to = get_current_work_year_dates(employee, as_of_date=as_of_date)
	return {
		"effective_from": effective_from,
		"effective_to": effective_to,
		"work_year": get_work_year_number(employee, effective_from),
	}


@frappe.whitelist()
def preview_joining_date_leave_renewals(as_of_date=None):
	frappe.only_for(RENEWAL_PREVIEW_ROLES)
	return process_joining_date_leave_renewals(as_of_date=as_of_date, dry_run=True)


def renew_joining_date_leave_policy_assignments():
	return process_joining_date_leave_renewals()


def process_joining_date_leave_renewals(as_of_date=None, dry_run=False, notify_hr=True):
	as_of = getdate(as_of_date or getattr(frappe.flags, "current_date", None) or nowdate())
	report = {
		"as_of_date": str(as_of),
		"created": [],
		"due": [],
		"covered": [],
		"blocked": [],
	}

	for employee in _get_renewal_eligible_employees(as_of):
		assessment = _assess_employee_renewal(employee, as_of)
		if assessment["status"] == "covered":
			report["covered"].append(assessment)
			continue
		if assessment["status"] == "blocked":
			report["blocked"].append(assessment)
			continue
		if dry_run:
			report["due"].append(assessment)
			continue

		savepoint = f"leave_renewal_{frappe.scrub(employee)}"[:60]
		try:
			frappe.db.savepoint(savepoint)
			frappe.db.get_value("Employee", employee, "name", for_update=True)
			assessment = _assess_employee_renewal(employee, as_of)
			if assessment["status"] == "covered":
				report["covered"].append(assessment)
				continue
			if assessment["status"] == "blocked":
				report["blocked"].append(assessment)
				continue

			assignment = _create_renewal_assignment(assessment, as_of)
			report["created"].append(
				{
					**assessment,
					"status": "created",
					"assignment": assignment.name,
				}
			)
		except Exception as error:
			frappe.db.rollback(save_point=savepoint)
			failure = {
				**assessment,
				"status": "blocked",
				"reason": str(error),
			}
			report["blocked"].append(failure)
			frappe.log_error(
				title=f"Joining-date leave renewal failed for {employee}",
				message=frappe.get_traceback(),
			)

	if report["blocked"] and notify_hr and not dry_run:
		_notify_hr_about_renewal_failures(report)

	return report


def _get_renewal_eligible_employees(as_of_date):
	assigned_employees = frappe.get_all(
		"Leave Policy Assignment",
		filters={
			"assignment_based_on": JOINING_DATE_ASSIGNMENT,
			"docstatus": 1,
		},
		pluck="employee",
	)
	if not assigned_employees:
		return []

	return frappe.get_all(
		"Employee",
		filters={
			"name": ("in", sorted(set(assigned_employees))),
			"status": "Active",
			"date_of_joining": ("<=", as_of_date),
		},
		order_by="name",
		pluck="name",
	)


def _assess_employee_renewal(employee, as_of_date):
	effective_from, effective_to = get_current_work_year_dates(employee, as_of_date=as_of_date)
	base = {
		"employee": employee,
		"effective_from": str(effective_from),
		"effective_to": str(effective_to),
		"work_year": get_work_year_number(employee, effective_from),
	}

	overlapping_assignments = frappe.get_all(
		"Leave Policy Assignment",
		filters={
			"employee": employee,
			"docstatus": ("<", 2),
			"effective_to": (">=", effective_from),
			"effective_from": ("<=", effective_to),
		},
		fields=["name", "docstatus", "effective_from", "effective_to", "leave_policy"],
		order_by="docstatus desc, effective_from desc",
	)
	for assignment in overlapping_assignments:
		if (
			assignment.docstatus == 1
			and getdate(assignment.effective_from) <= effective_from
			and getdate(assignment.effective_to) >= effective_to
		):
			return {
				**base,
				"status": "covered",
				"assignment": assignment.name,
				"leave_policy": assignment.leave_policy,
			}

	if overlapping_assignments:
		assignment = overlapping_assignments[0]
		state = "draft" if assignment.docstatus == 0 else "submitted"
		return {
			**base,
			"status": "blocked",
			"reason": _(
				"Overlapping {0} Leave Policy Assignment {1} requires HR review."
			).format(state, assignment.name),
		}

	template = frappe.db.get_value(
		"Leave Policy Assignment",
		{
			"employee": employee,
			"assignment_based_on": JOINING_DATE_ASSIGNMENT,
			"docstatus": 1,
			"effective_from": ("<", effective_from),
		},
		["name", "leave_policy", "carry_forward"],
		order_by="effective_from desc",
		as_dict=True,
	)
	if not template:
		return {
			**base,
			"status": "blocked",
			"reason": _("No earlier submitted joining-date assignment is available as a template."),
		}

	blocking_allocation = _get_blocking_allocation(
		employee,
		template.leave_policy,
		effective_from,
		effective_to,
	)
	if blocking_allocation:
		reason = blocking_allocation.get("reason") or _(
			"Leave Allocation {0} for {1} conflicts with the renewal period."
		).format(blocking_allocation.name, blocking_allocation.leave_type)
		return {
			**base,
			"status": "blocked",
			"reason": reason,
		}

	return {
		**base,
		"status": "due",
		"template_assignment": template.name,
		"leave_policy": template.leave_policy,
		# Each work year starts fresh at its entitlement; unused days are not carried over.
		"carry_forward": 0,
	}


def _get_blocking_allocation(employee, leave_policy, effective_from, effective_to):
	leave_types = frappe.get_all(
		"Leave Policy Detail",
		filters={"parent": leave_policy},
		pluck="leave_type",
	)
	if not leave_types:
		return frappe._dict(
			reason=_("Leave Policy {0} has no configured Leave Types.").format(leave_policy)
		)

	overlapping = frappe.get_all(
		"Leave Allocation",
		filters={
			"employee": employee,
			"leave_type": ("in", leave_types),
			"docstatus": 1,
			"to_date": (">=", effective_from),
			"from_date": ("<=", effective_to),
		},
		fields=["name", "leave_type"],
		order_by="from_date",
		limit=1,
	)
	if overlapping:
		return overlapping[0]

	future_carry_forward = frappe.get_all(
		"Leave Allocation",
		filters={
			"employee": employee,
			"leave_type": ("in", leave_types),
			"docstatus": 1,
			"carry_forward": 1,
			"from_date": (">", effective_to),
		},
		fields=["name", "leave_type"],
		order_by="from_date",
		limit=1,
	)
	return future_carry_forward[0] if future_carry_forward else None


def _create_renewal_assignment(assessment, as_of_date):
	assignment = frappe.new_doc("Leave Policy Assignment")
	assignment.employee = assessment["employee"]
	assignment.assignment_based_on = JOINING_DATE_ASSIGNMENT
	assignment.leave_policy = assessment["leave_policy"]
	assignment.carry_forward = 0  # no carry-over between work years
	assignment.effective_from = assessment["effective_from"]
	assignment.effective_to = assessment["effective_to"]
	assignment.flags.joining_date_renewal_as_of = as_of_date
	assignment.flags.ignore_permissions = True
	assignment.insert(ignore_permissions=True)
	assignment.submit()
	return assignment


def _notify_hr_about_renewal_failures(report):
	role_users = frappe.get_all(
		"Has Role",
		filters={"role": "HR Manager", "parenttype": "User"},
		pluck="parent",
	)
	recipients = frappe.get_all(
		"User",
		filters={"name": ("in", sorted(set(role_users))), "enabled": 1},
		pluck="email",
	) if role_users else []
	if not recipients:
		frappe.log_error(
			title="Joining-date leave renewal exceptions have no HR recipient",
			message=str(report["blocked"]),
		)
		return

	rows = "".join(
		"<tr>"
		f"<td>{escape(str(row['employee']))}</td>"
		f"<td>{escape(str(row['effective_from']))} to {escape(str(row['effective_to']))}</td>"
		f"<td>{escape(str(row['reason']))}</td>"
		"</tr>"
		for row in report["blocked"]
	)
	frappe.sendmail(
		recipients=recipients,
		subject=f"[HR Action Required] Leave anniversary renewal exceptions - {report['as_of_date']}",
		message=(
			"<p>LPMS could not renew the following joining-date leave assignments. "
			"No conflicting records were changed.</p>"
			"<table border='1' cellpadding='5' cellspacing='0'>"
			"<thead><tr><th>Employee</th><th>Period</th><th>Reason</th></tr></thead>"
			f"<tbody>{rows}</tbody></table>"
		),
	)


@frappe.whitelist()
def get_ethiopian_annual_leave_entitlement(employee, effective_from=None, annual_allocation=None):
	work_year = get_work_year_number(employee, effective_from)
	base_days = max(flt(annual_allocation), ETHIOPIAN_ANNUAL_LEAVE_BASE_DAYS)
	service_increments = max(work_year - 1, 0) // ETHIOPIAN_ANNUAL_LEAVE_INCREMENT_YEARS
	return base_days + service_increments


def get_current_work_year_dates(employee, as_of_date=None):
	date_of_joining = frappe.db.get_value("Employee", employee, "date_of_joining")
	if not date_of_joining:
		frappe.throw(_("Date of Joining is required for Employee {0}.").format(frappe.bold(employee)))

	joining_date = getdate(date_of_joining)
	as_of = getdate(as_of_date or getattr(frappe.flags, "current_date", None) or nowdate())

	if joining_date > as_of:
		return joining_date, getdate(add_days(add_years(joining_date, 1), -1))

	years_elapsed = as_of.year - joining_date.year
	effective_from = getdate(add_years(joining_date, years_elapsed))
	if effective_from > as_of:
		years_elapsed -= 1
		effective_from = getdate(add_years(joining_date, years_elapsed))

	next_anniversary = getdate(add_years(joining_date, years_elapsed + 1))
	effective_to = getdate(add_days(next_anniversary, -1))
	return effective_from, effective_to


def get_work_year_number(employee, effective_from=None):
	date_of_joining = frappe.db.get_value("Employee", employee, "date_of_joining")
	if not date_of_joining:
		return None

	joining_date = getdate(date_of_joining)
	effective_from = getdate(effective_from) if effective_from else get_current_work_year_dates(employee)[0]
	return max(effective_from.year - joining_date.year + 1, 1)


def is_ethiopian_annual_leave_type(leave_type):
	return (leave_type or "").strip().lower().startswith("annual leave")
