"""Fill the Case list title (Reference No., else Case Title) and EL/ELR type on existing Cases.

Only the two new display fields are written; reference numbers themselves are not changed.
"""

import frappe

from law_management.law_management.doctype.case.case import detect_reference_type, get_case_label


def execute():
	frappe.reload_doc("law_management", "doctype", "case")

	for case in frappe.get_all("Case", fields=["name", "reference_number", "reference_type", "case_title"]):
		values = {"case_label": get_case_label(case.reference_number, case.case_title)}
		detected = detect_reference_type(case.reference_number)
		if detected and not case.reference_type:
			values["reference_type"] = detected
		frappe.db.set_value("Case", case.name, values, update_modified=False)
