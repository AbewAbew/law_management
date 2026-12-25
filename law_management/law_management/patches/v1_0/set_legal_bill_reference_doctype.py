"""Case Reference on a Legal Bill only works when the hidden Reference DocType is set.
Bills created by hand or imported had it empty, so no Case could be picked."""

import frappe


def execute():
	frappe.db.sql(
		"""update `tabLegal Bill` set reference_doctype = 'Case'
		where ifnull(reference_doctype, '') = ''"""
	)
