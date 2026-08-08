import frappe

from law_management.law_management.doctype.legal_bill.legal_bill import build_billing_source_key


def _get_case_billing_source(items):
	for item in items:
		description = (item.get("description") or "").strip()
		if description.startswith("Retainer Fee for ") and " (" in description:
			return "Retainer Schedule", description.removeprefix("Retainer Fee for ").split(" (", 1)[0]
		if description.startswith("Milestone Payment: "):
			return "Case Milestone", description.removeprefix("Milestone Payment: ").strip()

	return None, None


def _find_child_row(doctype, parent, label_field, label_value):
	return frappe.db.get_value(
		doctype,
		{"parent": parent, label_field: label_value},
		"name",
		order_by="idx asc",
	)


def execute():
	bills = frappe.get_all(
		"Legal Bill",
		filters={
			"reference_doctype": "Case",
			"case_reference": ["is", "set"],
			"billing_source_key": ["is", "not set"],
		},
		fields=["name", "case_reference"],
		order_by="creation asc",
	)

	for bill in bills:
		items = frappe.get_all(
			"Legal Bill Item",
			filters={"parent": bill.name, "parenttype": "Legal Bill", "parentfield": "items"},
			fields=["description"],
			order_by="idx asc",
		)
		source_type, source_label = _get_case_billing_source(items)
		if not source_type:
			continue

		if source_type == "Retainer Schedule":
			child_doctype = "Retainer Schedule"
			label_field = "schedule_name"
		else:
			child_doctype = "Case Milestone"
			label_field = "milestone_name"

		source_reference = _find_child_row(
			child_doctype,
			bill.case_reference,
			label_field,
			source_label,
		)
		if not source_reference:
			continue

		source_key = build_billing_source_key(
			source_type,
			"Case",
			bill.case_reference,
			source_reference,
		)
		frappe.db.set_value(
			"Legal Bill",
			bill.name,
			{
				"billing_source_type": source_type,
				"billing_source_reference": source_reference,
				"billing_source_key": source_key,
			},
			update_modified=False,
		)

		if not frappe.db.get_value(child_doctype, source_reference, "legal_bill"):
			child_values = {"legal_bill": bill.name}
			if source_type == "Case Milestone":
				child_values["status"] = "Invoiced"
			frappe.db.set_value(
				child_doctype,
				source_reference,
				child_values,
				update_modified=False,
			)
