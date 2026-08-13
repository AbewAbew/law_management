import frappe
from frappe.permissions import add_permission, update_permission_property

CUSTOMER_PERMISSIONS = {
	"read": 1,
	"create": 1,
	"write": 1,
	"export": 1,
	"report": 0,
	"print": 0,
	"delete": 0,
	"submit": 0,
	"cancel": 0,
	"amend": 0,
	"share": 0,
	"email": 0,
	"import": 0,
}

REFERENCE_MASTER_PERMISSIONS = {
	"read": 1,
	"create": 0,
	"write": 0,
	"export": 0,
	"report": 0,
	"print": 0,
	"delete": 0,
	"submit": 0,
	"cancel": 0,
	"amend": 0,
	"share": 0,
	"email": 0,
	"import": 0,
}


def execute():
	_apply_permissions("Customer", CUSTOMER_PERMISSIONS)
	for doctype in ("Customer Group", "Territory"):
		_apply_permissions(doctype, REFERENCE_MASTER_PERMISSIONS)


def _apply_permissions(doctype, permissions):
	filters = {
		"parent": doctype,
		"role": "Legal Finance",
		"permlevel": 0,
		"if_owner": 0,
	}
	if not frappe.db.exists("Custom DocPerm", filters):
		add_permission(doctype, "Legal Finance", permlevel=0, ptype="read")

	for permission_type, value in permissions.items():
		update_permission_property(
			doctype,
			"Legal Finance",
			0,
			permission_type,
			value,
			validate=False,
		)

	frappe.clear_cache(doctype=doctype)
