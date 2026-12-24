"""Fill the new 'All Leave Approvers' line on existing leave requests (display only)."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field

from law_management.leave_approval import get_leave_approver_labels


def execute():
	# Fixtures (which also define this field) are synced after patches, so make sure it exists now.
	if not frappe.db.has_column("Leave Application", "custom_all_leave_approvers"):
		create_custom_field(
			"Leave Application",
			{
				"fieldname": "custom_all_leave_approvers",
				"fieldtype": "Small Text",
				"label": "All Leave Approvers",
				"insert_after": "leave_approver_name",
				"read_only": 1,
				"no_copy": 1,
				"description": "Everyone listed is emailed and can approve or reject this request.",
			},
		)

	for row in frappe.get_all(
		"Leave Application", fields=["name", "employee", "department", "leave_approver"]
	):
		doc = frappe._dict(row, doctype="Leave Application")
		frappe.db.set_value(
			"Leave Application",
			row.name,
			"custom_all_leave_approvers",
			"\n".join(get_leave_approver_labels(doc)),
			update_modified=False,
		)
