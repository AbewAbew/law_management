import frappe
from frappe.permissions import add_permission, update_permission_property

# Legal Finance may open new Cases. Write is required for the new-Case form to be
# editable. (Saved Cases are now editable too: see allow_finance_hr_case_editing.)
CASE_PERMISSIONS = {
	"read": 1,
	"create": 1,
	"write": 1,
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
	filters = {
		"parent": "Case",
		"role": "Legal Finance",
		"permlevel": 0,
		"if_owner": 0,
	}
	if not frappe.db.exists("Custom DocPerm", filters):
		add_permission("Case", "Legal Finance", permlevel=0, ptype="read")

	for permission_type, value in CASE_PERMISSIONS.items():
		update_permission_property(
			"Case",
			"Legal Finance",
			0,
			permission_type,
			value,
			validate=False,
		)

	frappe.clear_cache(doctype="Case")
