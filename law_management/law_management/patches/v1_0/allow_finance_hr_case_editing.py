"""Legal Finance and HR Managers create and edit Cases (including the Team table).

They still cannot delete Cases; Partner-only billing approvals stay in Case.validate().
Only Case permission rows for these two roles are touched; no Case data changes.
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

ROLES = ("Legal Finance", "HR Manager")
CASE_PERMISSIONS = {
	"read": 1,
	"write": 1,
	"create": 1,
	"report": 1,
	"export": 1,
	"print": 1,
	"delete": 0,
	"submit": 0,
	"cancel": 0,
	"amend": 0,
	"share": 0,
	"email": 0,
	"import": 0,
}


def execute():
	# Sites without Role Permission Manager overrides use the DocPerm shipped in case.json.
	if not frappe.db.exists("Custom DocPerm", {"parent": "Case"}):
		frappe.clear_cache(doctype="Case")
		return

	for role in ROLES:
		filters = {"parent": "Case", "role": role, "permlevel": 0, "if_owner": 0}
		if not frappe.db.exists("Custom DocPerm", filters):
			add_permission("Case", role, permlevel=0, ptype="read")
		for permission_type, value in CASE_PERMISSIONS.items():
			update_permission_property("Case", role, 0, permission_type, value, validate=False)

	frappe.clear_cache(doctype="Case")
