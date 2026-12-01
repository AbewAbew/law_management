import unittest
from unittest.mock import patch

import frappe

from law_management import timesheet_export


def _log(date, user="a@example.com", hours=1, minutes=30, idx=1, **extra):
	return frappe._dict(
		date=date,
		user=user,
		activity_type="Research",
		log_hours=hours,
		log_minutes=minutes,
		description="Work, with comma",
		idx=idx,
		**extra,
	)


class TestTimesheetExport(unittest.TestCase):
	def test_export_date_uses_day_month_name_year(self):
		self.assertEqual(timesheet_export.format_export_date("2026-12-01"), "01 December 2026")
		self.assertEqual(timesheet_export.format_export_date(None), "")

	def test_logged_hours_include_minutes(self):
		self.assertEqual(timesheet_export.get_logged_hours({"log_hours": 1, "log_minutes": 30}), 1.5)

	def test_case_rows_filter_by_retainer_period_and_sort_by_date(self):
		case_doc = frappe._dict(
			time_logs=[
				_log("2026-02-10", idx=1),
				_log("2026-01-05", idx=2),
				_log("2026-04-01", idx=3),
			],
			retainer_schedules=[
				frappe._dict(schedule_name="Q1", start_date="2026-01-01", end_date="2026-03-31")
			],
		)

		with patch.object(timesheet_export, "_get_user_full_names", return_value={"a@example.com": "Abebe"}):
			rows, period = timesheet_export._get_case_export_rows(case_doc, "Q1")

		self.assertEqual([row["date"] for row in rows], ["05 January 2026", "10 February 2026"])
		self.assertEqual(rows[0]["user"], "Abebe")
		self.assertIn("Q1", period)

	def test_csv_quotes_commas_and_uses_export_dates(self):
		rows = [
			{
				"date": "01 December 2026",
				"user": "Abebe",
				"activity_type": "Research",
				"hours": 1,
				"minutes": 30,
				"calculated_hours": 1.5,
				"description": "Work, with comma",
			}
		]

		content = timesheet_export._build_csv(rows)

		self.assertTrue(content.startswith("﻿Date,User"))
		self.assertIn('01 December 2026,Abebe,Research,1,30,1.50,"Work, with comma"', content)

	def test_report_rows_only_cover_cases_the_user_can_read(self):
		cases = [frappe._dict(name="CASE-1", case_title="Merger", reference_number="EL-001")]

		def fake_get_all(doctype, filters=None, fields=None, order_by=None, **kwargs):
			if doctype == "Case Time Log":
				self.assertEqual(filters["parent"], ["in", ["CASE-1"]])
				return [_log("2026-12-01", parent="CASE-1")]
			return []

		with (
			patch.object(timesheet_export.frappe, "get_list", return_value=cases) as get_list,
			patch.object(timesheet_export.frappe, "get_all", side_effect=fake_get_all),
			patch.object(timesheet_export, "_get_user_full_names", return_value={}),
		):
			rows = timesheet_export.get_timesheet_report_rows({"from_date": "2026-12-01"})

		self.assertEqual(get_list.call_args.args[0], "Case")
		self.assertEqual(rows[0]["case_label"], "EL-001 - Merger")
		self.assertEqual(rows[0]["date"], "01 December 2026")

	def test_report_rows_empty_when_no_accessible_cases(self):
		with patch.object(timesheet_export.frappe, "get_list", return_value=[]):
			self.assertEqual(timesheet_export.get_timesheet_report_rows({}), [])
