"""Escalation emails only go to a bill's Escalation Contacts. Unpaid bills with none
(e.g. the imported past invoices) would never escalate, so fill in all partners."""

import frappe

from law_management.law_management.doctype.legal_bill.legal_bill import (
	get_default_escalation_contact_users,
)


def execute():
	partners = get_default_escalation_contact_users()
	if not partners:
		return

	bills = frappe.db.sql_list(
		"""
		select b.name from `tabLegal Bill` b
		where b.status != 'Paid'
		and not exists (
			select 1 from `tabLegal Bill Escalation Contact` c
			where c.parent = b.name and c.parenttype = 'Legal Bill' and c.parentfield = 'escalation_contact'
		)
		"""
	)
	for name in bills:
		for idx, user in enumerate(partners, start=1):
			frappe.get_doc(
				{
					"doctype": "Legal Bill Escalation Contact",
					"name": frappe.generate_hash(length=10),
					"parent": name,
					"parenttype": "Legal Bill",
					"parentfield": "escalation_contact",
					"idx": idx,
					"user": user,
				}
			).db_insert()
