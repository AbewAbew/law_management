import frappe

from law_management.law_management.doctype.case.case import (
	DEFAULT_CURRENCY,
	_calculate_hourly_time_log_entries,
	_get_case_member_rates,
)


def execute():
	if frappe.db.exists("Client Script", "Case Automation"):
		frappe.db.set_value("Client Script", "Case Automation", "enabled", 0, update_modified=False)

	if not (frappe.db.table_exists("Case") and frappe.db.table_exists("Case Time Log")):
		return

	for case_name in frappe.get_all("Case", filters={"billing_type": "Hourly"}, pluck="name"):
		case = frappe.get_doc("Case", case_name)
		entries, _missing_rate_users = _calculate_hourly_time_log_entries(
			case.time_logs,
			_get_case_member_rates(case.name),
			case.minimum_billing_increment_minutes,
		)

		for entry in entries:
			frappe.db.set_value(
				"Case Time Log",
				entry.log_name,
				{
					"currency": DEFAULT_CURRENCY,
					"billing_rate": entry.billing_rate,
					"billable_hours": entry.billable_hours,
					"billing_amount": entry.billing_amount,
				},
				update_modified=False,
			)
