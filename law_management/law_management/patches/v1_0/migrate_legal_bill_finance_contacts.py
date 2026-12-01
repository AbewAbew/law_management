import frappe

from law_management.law_management.doctype.legal_bill.legal_bill import get_default_finance_contact_users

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

	default_users = None
	for row in rows:
		if frappe.db.exists(
			FINANCE_CONTACT_DOCTYPE,
			{"parent": row.name, "parenttype": "Legal Bill", "parentfield": "finance_contact"},
		):
			continue

		# Keep the old contact if still an enabled user. Otherwise (disabled/deleted test
		# users) use today's default Finance Contacts so the bill stays valid and the
		# 15-day reminder still reaches someone.
		if frappe.db.get_value("User", row.finance_contact, "enabled"):
			users = [row.finance_contact]
		else:
			if default_users is None:
				default_users = get_default_finance_contact_users()
			users = default_users

		for idx, user in enumerate(users, start=1):
			_insert_finance_contact(row.name, user, idx)

	frappe.clear_cache(doctype="Legal Bill")


def _insert_finance_contact(parent, user, idx):
	frappe.db.sql(
		f"""
		INSERT INTO `tab{FINANCE_CONTACT_DOCTYPE}`
			(name, creation, modified, modified_by, owner, docstatus, parent, parentfield, parenttype, idx, user)
		VALUES
			(%s, NOW(), NOW(), 'Administrator', 'Administrator', 0, %s, 'finance_contact', 'Legal Bill', %s, %s)
		""",
		(frappe.generate_hash(length=10), parent, idx, user),
	)
