"""Case timesheet (Case Time Log) exports: CSV and PDF, with dates as "01 December 2026"."""

import csv
import io

import frappe
from frappe import _
from frappe.utils import cint, flt, formatdate, getdate, nowdate
from frappe.utils.pdf import get_pdf

EXPORT_DATE_FORMAT = "dd MMMM yyyy"
EXPORT_COLUMNS = (
	"Date",
	"User",
	"Activity Type",
	"Hours",
	"Minutes",
	"Calculated Hours",
	"Description",
)


def format_export_date(value):
	"""Firm export format, e.g. 01 December 2026."""
	if not value:
		return ""
	return formatdate(value, EXPORT_DATE_FORMAT)


def get_logged_hours(row):
	return round(cint(row.get("log_hours")) + cint(row.get("log_minutes")) / 60, 2)


def _get_user_full_names(users):
	users = sorted({user for user in users if user})
	if not users:
		return {}
	return dict(
		frappe.get_all("User", filters={"name": ["in", users]}, fields=["name", "full_name"], as_list=True)
	)


def _get_case_export_rows(case_doc, schedule_name=None):
	logs = list(case_doc.time_logs or [])
	period_label = _("All Periods")

	if schedule_name and schedule_name != "All":
		schedule = next(
			(row for row in case_doc.retainer_schedules or [] if row.schedule_name == schedule_name),
			None,
		)
		if not schedule:
			frappe.throw(_("Retainer period {0} was not found on this Case.").format(schedule_name))

		start, end = getdate(schedule.start_date), getdate(schedule.end_date)
		logs = [row for row in logs if row.date and start <= getdate(row.date) <= end]
		period_label = "{0} ({1} - {2})".format(
			schedule_name, format_export_date(start), format_export_date(end)
		)

	logs.sort(key=lambda row: (getdate(row.date) if row.date else getdate("1900-01-01"), row.idx or 0))
	names = _get_user_full_names(row.user for row in logs)

	rows = [
		{
			"date": format_export_date(row.date),
			"user": names.get(row.user) or row.user or "",
			"activity_type": row.activity_type or "",
			"hours": cint(row.log_hours),
			"minutes": cint(row.log_minutes),
			"calculated_hours": get_logged_hours(row),
			"description": row.description or "",
		}
		for row in logs
	]
	return rows, period_label


def _build_csv(rows):
	buffer = io.StringIO()
	writer = csv.writer(buffer)
	writer.writerow(EXPORT_COLUMNS)
	for row in rows:
		writer.writerow(
			[
				row["date"],
				row["user"],
				row["activity_type"],
				row["hours"],
				row["minutes"],
				f"{row['calculated_hours']:.2f}",
				row["description"],
			]
		)
	# BOM so Excel opens UTF-8 (Amharic names/descriptions) correctly.
	return "﻿" + buffer.getvalue()


PDF_TEMPLATE = """
<style>
	body { font-family: sans-serif; font-size: 11px; color: #222; }
	h2 { margin: 0 0 4px 0; font-size: 16px; }
	.meta { margin-bottom: 12px; }
	.meta td { padding: 1px 12px 1px 0; }
	table.logs { width: 100%; border-collapse: collapse; }
	table.logs th, table.logs td { border: 1px solid #bbb; padding: 4px 6px; vertical-align: top; }
	table.logs th { background: #f0f0f0; text-align: left; }
	.num { text-align: right; white-space: nowrap; }
	.nowrap { white-space: nowrap; }
	tfoot td { font-weight: bold; }
</style>
<h2>{{ title }}</h2>
<table class="meta">
	{% for label, value in meta %}
	<tr><td><b>{{ label }}</b></td><td>{{ value }}</td></tr>
	{% endfor %}
</table>
<table class="logs">
	<thead>
		<tr>
			<th>Date</th>
			{% if show_case %}<th>Case</th>{% endif %}
			<th>User</th>
			<th>Activity Type</th>
			<th class="num">Hours</th>
			<th class="num">Minutes</th>
			<th class="num">Calculated Hours</th>
			<th>Description</th>
		</tr>
	</thead>
	<tbody>
		{% for row in rows %}
		<tr>
			<td class="nowrap">{{ row.date }}</td>
			{% if show_case %}<td>{{ row.case_label }}</td>{% endif %}
			<td>{{ row.user }}</td>
			<td>{{ row.activity_type }}</td>
			<td class="num">{{ row.hours }}</td>
			<td class="num">{{ row.minutes }}</td>
			<td class="num">{{ "%.2f"|format(row.calculated_hours) }}</td>
			<td>{{ row.description }}</td>
		</tr>
		{% else %}
		<tr><td colspan="{{ 8 if show_case else 7 }}">No time logs found.</td></tr>
		{% endfor %}
	</tbody>
	<tfoot>
		<tr>
			<td colspan="{{ 6 if show_case else 5 }}">Total</td>
			<td class="num">{{ "%.2f"|format(total_hours) }}</td>
			<td></td>
		</tr>
	</tfoot>
</table>
"""


def build_timesheet_pdf(title, meta, rows, show_case=False):
	html = frappe.render_template(
		PDF_TEMPLATE,
		{
			"title": title,
			"meta": meta,
			"rows": rows,
			"show_case": show_case,
			"total_hours": sum(flt(row["calculated_hours"]) for row in rows),
		},
	)
	return get_pdf(html, {"orientation": "Landscape"})


def _safe_filename_part(value):
	return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in (value or "")).strip("_") or "Case"


@frappe.whitelist()
def download_case_timesheets(case, schedule_name=None, file_format="pdf"):
	case_doc = frappe.get_doc("Case", case)
	case_doc.check_permission("read")

	rows, period_label = _get_case_export_rows(case_doc, schedule_name)
	file_format = (file_format or "pdf").lower()
	base_name = "Timesheets_{0}_{1}".format(
		_safe_filename_part(case_doc.get("case_title") or case_doc.name),
		_safe_filename_part(schedule_name or "All"),
	)

	if file_format == "csv":
		frappe.response["filename"] = base_name + ".csv"
		frappe.response["filecontent"] = _build_csv(rows)
		frappe.response["type"] = "download"
		return

	if file_format != "pdf":
		frappe.throw(_("Unsupported export format: {0}").format(file_format))

	meta = [
		(_("Reference No."), case_doc.get("reference_number") or ""),
		(_("Case Title"), case_doc.get("case_title") or ""),
		(_("Client"), case_doc.get("client") or case_doc.get("customer") or ""),
		(_("Period"), period_label),
		(_("Generated"), format_export_date(nowdate())),
	]
	meta = [(label, value) for label, value in meta if value]

	frappe.response["filename"] = base_name + ".pdf"
	frappe.response["filecontent"] = build_timesheet_pdf(_("Case Timesheets"), meta, rows)
	frappe.response["type"] = "pdf"


def get_timesheet_report_rows(filters=None):
	"""Case Time Logs across every Case the current user may read (Case permissions apply)."""
	filters = frappe._dict(filters or {})

	case_filters = {}
	if filters.get("case"):
		case_filters["name"] = filters.case
	if filters.get("reference_type"):
		case_filters["reference_type"] = filters.reference_type
	cases = frappe.get_list(
		"Case",
		filters=case_filters,
		fields=["name", "case_title", "reference_number", "reference_type"],
		limit_page_length=0,
	)
	if not cases:
		return []
	case_info = {case.name: case for case in cases}

	log_filters = {"parenttype": "Case", "parent": ["in", list(case_info)]}
	if filters.get("user"):
		log_filters["user"] = filters.user
	if filters.get("from_date") and filters.get("to_date"):
		log_filters["date"] = ["between", [filters.from_date, filters.to_date]]
	elif filters.get("from_date"):
		log_filters["date"] = [">=", filters.from_date]
	elif filters.get("to_date"):
		log_filters["date"] = ["<=", filters.to_date]

	logs = frappe.get_all(
		"Case Time Log",
		filters=log_filters,
		fields=["parent", "date", "user", "activity_type", "log_hours", "log_minutes", "description", "idx"],
		order_by="date asc, parent asc, idx asc",
	)
	names = _get_user_full_names(log.user for log in logs)

	rows = []
	for log in logs:
		case = case_info[log.parent]
		rows.append(
			{
				"date": format_export_date(log.date),
				"case": log.parent,
				"reference_number": case.reference_number or "",
				"case_title": case.case_title or "",
				# The internal Case ID is never shown; fall back to the title only.
				"case_label": " - ".join(part for part in (case.reference_number, case.case_title) if part),
				"user": names.get(log.user) or log.user or "",
				"activity_type": log.activity_type or "",
				"hours": cint(log.log_hours),
				"minutes": cint(log.log_minutes),
				"calculated_hours": get_logged_hours(log),
				"description": log.description or "",
			}
		)
	return rows


@frappe.whitelist()
def download_timesheet_report_pdf(filters=None):
	filters = frappe._dict(frappe.parse_json(filters) if filters else {})
	rows = get_timesheet_report_rows(filters)

	meta = [
		(_("From"), format_export_date(filters.get("from_date"))),
		(_("To"), format_export_date(filters.get("to_date"))),
		(
			_("Case"),
			(frappe.db.get_value("Case", filters.case, "case_label") if filters.get("case") else None)
			or _("All accessible Cases"),
		),
		(_("Reference Type"), filters.get("reference_type") or ""),
		(_("User"), filters.get("user") or _("All")),
		(_("Generated"), format_export_date(nowdate())),
	]
	meta = [(label, value) for label, value in meta if value]

	frappe.response["filename"] = "Timesheets_{0}.pdf".format(nowdate())
	frappe.response["filecontent"] = build_timesheet_pdf(_("Timesheets"), meta, rows, show_case=True)
	frappe.response["type"] = "pdf"
