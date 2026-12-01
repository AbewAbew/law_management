# Copyright (c) 2026, Tbest and contributors
# For license information, please see license.txt

from frappe import _

from law_management.timesheet_export import get_timesheet_report_rows


def execute(filters=None):
	columns = [
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Data", "width": 140},
		{"label": _("Case"), "fieldname": "case", "fieldtype": "Link", "options": "Case", "width": 140},
		{"label": _("EL No. / Reference"), "fieldname": "reference_number", "fieldtype": "Data", "width": 130},
		{"label": _("Case Title"), "fieldname": "case_title", "fieldtype": "Data", "width": 180},
		{"label": _("User"), "fieldname": "user", "fieldtype": "Data", "width": 150},
		{"label": _("Activity Type"), "fieldname": "activity_type", "fieldtype": "Data", "width": 140},
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Int", "width": 70},
		{"label": _("Minutes"), "fieldname": "minutes", "fieldtype": "Int", "width": 80},
		{"label": _("Calculated Hours"), "fieldname": "calculated_hours", "fieldtype": "Float", "precision": 2, "width": 130},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 300},
	]
	return columns, get_timesheet_report_rows(filters)
