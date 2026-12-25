"""Fill the new Case Reference No. column (shown in the Legal Bill list) from linked Cases."""

import frappe


def execute():
	frappe.reload_doc("law_management", "doctype", "legal_bill")
	frappe.db.sql(
		"""
		update `tabLegal Bill` b
		join `tabCase` c on c.name = b.case_reference
		set b.case_reference_no = c.case_label
		where ifnull(b.case_reference, '') != '' and ifnull(b.reference_doctype, 'Case') = 'Case'
		"""
	)
