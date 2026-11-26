import frappe

FINANCE_CONTACT_DOCTYPE = "Legal Bill Finance Contact"


def execute():
	"""Move the old single Finance Contact (a User link column) into the new
	Finance Contacts multi-select table."""
	if not (
		frappe.db.table_exists("Legal Bill")
		and frappe.db.table_exists(FINANCE_CONTACT_DOCTYPE)
		and frappe.db.has_column("Legal Bill", "finance_contact")
	):
		return

	rows = frappe.db.sql(
		"""
		SELECT name, finance_contact
		FROM `tabLegal Bill`
		WHERE finance_contact IS NOT NULL
		AND finance_contact != ''
		""",
		as_dict=True,
	)

	for row in rows:
		if frappe.db.exists(
			FINANCE_CONTACT_DOCTYPE,
			{
				"parent": row.name,
				"parenttype": "Legal Bill",
				"parentfield": "finance_contact",
				"user": row.finance_contact,
			},
		):
			continue

		if not frappe.db.exists("User", row.finance_contact):
			continue

		frappe.db.sql(
			f"""
			INSERT INTO `tab{FINANCE_CONTACT_DOCTYPE}`
				(name, creation, modified, modified_by, owner, docstatus, parent, parentfield, parenttype, idx, user)
			VALUES
				(%s, NOW(), NOW(), 'Administrator', 'Administrator', 0, %s, 'finance_contact', 'Legal Bill', 1, %s)
			""",
			(frappe.generate_hash(length=10), row.name, row.finance_contact),
		)

	frappe.clear_cache(doctype="Legal Bill")
