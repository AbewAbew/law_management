import frappe
from frappe.permissions import add_permission, update_permission_property


def execute():
	# Sites without Role Permission Manager overrides use the DocPerm shipped in case.json.
	if not frappe.db.exists("Custom DocPerm", {"parent": "Case"}):
		frappe.clear_cache(doctype="Case")
		return

	filters = {
		"parent": "Case",
		"role": "Legal Finance",
		"permlevel": 0,
		"if_owner": 0,
	}
	if not frappe.db.exists("Custom DocPerm", filters):
		add_permission("Case", "Legal Finance", permlevel=0, ptype="read")

	permissions = {
		"read": 1,
		"report": 1,
		"export": 1,
		"print": 1,
		"create": 0,
		"write": 0,
		"delete": 0,
		"submit": 0,
		"cancel": 0,
		"amend": 0,
		"share": 0,
		"email": 0,
		"import": 0,
	}
	for permission_type, value in permissions.items():
		update_permission_property(
			"Case",
			"Legal Finance",
			0,
			permission_type,
			value,
			validate=False,
		)

	frappe.clear_cache(doctype="Case")
