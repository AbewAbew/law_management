"""Each work year now starts fresh at its entitlement (no carry-over).

Automatic joining-date renewals carried the previous year's unused days forward. For
staff whose first year was entered after the fact (no leave recorded), that doubled the
balance (e.g. 16 + 16 = 32). Remove the carried days from those renewal allocations.

Only submitted allocations created from a Joining Date Leave Policy Assignment with
carried days are touched. If the leave already approved in that period exceeds the
fresh entitlement, the allocation is left unchanged and logged for HR.
"""

import frappe
from frappe.utils import flt


def execute():
	assignments = frappe.get_all(
		"Leave Policy Assignment",
		filters={"assignment_based_on": "Joining Date", "docstatus": 1},
		pluck="name",
	)
	if not assignments:
		return

	allocations = frappe.get_all(
		"Leave Allocation",
		filters={
			"docstatus": 1,
			"carry_forward": 1,
			"unused_leaves": (">", 0),
			"leave_policy_assignment": ("in", assignments),
		},
		fields=[
			"name", "employee", "leave_type", "from_date", "to_date",
			"new_leaves_allocated", "unused_leaves", "leave_policy_assignment",
		],
	)

	for allocation in allocations:
		used = _approved_leave_days(allocation)
		if used > flt(allocation.new_leaves_allocated):
			frappe.log_error(
				title=f"Carried leave not removed: {allocation.name}",
				message=(
					f"{allocation.employee} already has {used} approved {allocation.leave_type} days in "
					f"{allocation.from_date} - {allocation.to_date}, more than the fresh entitlement of "
					f"{allocation.new_leaves_allocated}. HR should review."
				),
			)
			continue

		frappe.db.delete(
			"Leave Ledger Entry",
			{
				"transaction_type": "Leave Allocation",
				"transaction_name": allocation.name,
				"is_carry_forward": 1,
			},
		)
		frappe.db.set_value(
			"Leave Allocation",
			allocation.name,
			{
				"carry_forward": 0,
				"unused_leaves": 0,
				"total_leaves_allocated": allocation.new_leaves_allocated,
			},
			update_modified=False,
		)
		frappe.db.set_value(
			"Leave Policy Assignment", allocation.leave_policy_assignment, "carry_forward", 0, update_modified=False
		)

		previous = frappe.get_all(
			"Leave Allocation",
			filters={
				"employee": allocation.employee,
				"leave_type": allocation.leave_type,
				"docstatus": 1,
				"to_date": ("<", allocation.from_date),
			},
			order_by="to_date desc",
			limit=1,
			pluck="name",
		)
		if previous:
			frappe.db.set_value(
				"Leave Allocation", previous[0], "carry_forwarded_leaves_count", 0, update_modified=False
			)


def _approved_leave_days(allocation):
	rows = frappe.get_all(
		"Leave Application",
		filters={
			"employee": allocation.employee,
			"leave_type": allocation.leave_type,
			"status": "Approved",
			"docstatus": 1,
			"from_date": (">=", allocation.from_date),
			"to_date": ("<=", allocation.to_date),
		},
		pluck="total_leave_days",
	)
	return sum(flt(days) for days in rows)
