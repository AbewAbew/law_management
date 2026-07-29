import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.doctype.case import case as case_module
from law_management.law_management.doctype.case.case import (
	Case,
	_calculate_hourly_time_log_entries,
	_get_billable_hours,
	_group_hourly_time_log_entries,
	create_hourly_invoice,
)


def _time_log(name, date, user, hours=0, minutes=0, is_billed=0):
	return frappe._dict(
		name=name,
		date=date,
		user=user,
		log_hours=hours,
		log_minutes=minutes,
		is_billed=is_billed,
		creation="",
		idx=1,
	)


class TestHourlyBilling(unittest.TestCase):
	def test_minimum_increment_rounds_each_time_log_up(self):
		log = _time_log("LOG-1", "2026-07-01", "associate@example.com", hours=1, minutes=1)

		self.assertEqual(_get_billable_hours(log, 6), 1.1)

	def test_hourly_entries_use_each_staff_members_rate(self):
		entries, missing_users = _calculate_hourly_time_log_entries(
			[
				_time_log("LOG-1", "2026-07-01", "partner@example.com", hours=1),
				_time_log("LOG-2", "2026-07-02", "associate@example.com", minutes=30),
			],
			{
				"partner@example.com": 250,
				"associate@example.com": 200,
			},
			6,
		)

		self.assertEqual(missing_users, [])
		self.assertEqual([entry.billing_rate for entry in entries], [250, 200])
		self.assertEqual([entry.billing_amount for entry in entries], [250, 100])

	def test_hourly_entries_only_include_uninvoiced_logs_in_period(self):
		entries, missing_users = _calculate_hourly_time_log_entries(
			[
				_time_log("BEFORE", "2026-06-30", "partner@example.com", hours=1),
				_time_log("IN-RANGE", "2026-07-01", "partner@example.com", hours=1),
				_time_log("BILLED", "2026-07-02", "partner@example.com", hours=1, is_billed=1),
			],
			{"partner@example.com": 250},
			6,
			"2026-07-01",
			"2026-07-31",
		)

		self.assertEqual(missing_users, [])
		self.assertEqual([entry.log_name for entry in entries], ["IN-RANGE"])

	def test_missing_staff_rate_is_reported(self):
		entries, missing_users = _calculate_hourly_time_log_entries(
			[_time_log("LOG-1", "2026-07-01", "missing@example.com", hours=1)],
			{},
			6,
		)

		self.assertEqual(entries, [])
		self.assertEqual(missing_users, ["missing@example.com"])

	def test_hourly_entries_are_grouped_by_timekeeper_and_rate(self):
		entries, _missing_users = _calculate_hourly_time_log_entries(
			[
				_time_log("LOG-1", "2026-07-01", "associate@example.com", minutes=30),
				_time_log("LOG-2", "2026-07-02", "associate@example.com", hours=1),
			],
			{"associate@example.com": 200},
			6,
		)

		groups = _group_hourly_time_log_entries(entries)

		self.assertEqual(len(groups), 1)
		self.assertEqual(groups[0].billable_hours, 1.5)
		self.assertEqual(groups[0].billing_amount, 300)
		self.assertEqual(groups[0].log_count, 2)

	def test_hourly_case_populates_uninvoiced_log_billing_details(self):
		case = frappe._dict(
			team_members=[
				frappe._dict(user="senior@example.com", role="Senior Associate", billing_rate=230),
			],
			time_logs=[
				_time_log("LOG-1", "2026-07-01", "senior@example.com", hours=1, minutes=1),
			],
			minimum_billing_increment_minutes=6,
		)

		Case.update_hourly_time_log_billing(case)

		self.assertEqual(case.time_logs[0].billable_hours, 1.1)
		self.assertEqual(case.time_logs[0].billing_rate, 230)
		self.assertEqual(case.time_logs[0].billing_amount, 253)

	def test_hourly_invoice_creates_one_line_per_staff_rate_and_marks_logs(self):
		case = frappe._dict(
			name="CASE-TEST-HOURLY",
			billing_type="Hourly",
			client="TEST-CUSTOMER",
			currency="USD",
			minimum_billing_increment_minutes=6,
			time_logs=[
				_time_log("LOG-1", "2026-07-01", "partner@example.com", hours=1),
				_time_log("LOG-2", "2026-07-02", "associate@example.com", minutes=30),
			],
		)
		case.check_permission = Mock()

		invoice = frappe._dict(name="TBeST/INV/001/2019", line_items=[])
		invoice.append = lambda _fieldname, values: invoice.line_items.append(frappe._dict(values))
		invoice.save = Mock()

		fake_db = Mock()
		fake_db.get_value.side_effect = lambda doctype, name, fieldname: {
			"partner@example.com": "Test Partner",
			"associate@example.com": "Test Associate",
		}.get(name)

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(frappe.local, "flags", frappe._dict(in_test=True), create=True),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module.frappe, "new_doc", return_value=invoice),
			patch.object(case_module, "_check_case_invoice_permission"),
			patch.object(
				case_module,
				"_get_case_member_rates",
				return_value={
					"partner@example.com": 250,
					"associate@example.com": 200,
				},
			),
			patch.object(
				case_module, "_get_or_create_hourly_service_item", return_value="Hourly Legal Services"
			),
			patch.object(case_module, "today", return_value="2026-07-29"),
		):
			invoice_name = create_hourly_invoice("CASE-TEST-HOURLY", "2026-07-01", "2026-07-31")

		self.assertEqual(invoice_name, "TBeST/INV/001/2019")
		self.assertEqual([item.rate for item in invoice.line_items], [250, 200])
		self.assertEqual([item.amount for item in invoice.line_items], [250, 100])
		self.assertEqual(fake_db.set_value.call_count, 2)
		for call in fake_db.set_value.call_args_list:
			self.assertEqual(call.args[2]["is_billed"], 1)
			self.assertEqual(call.args[2]["legal_bill"], invoice.name)


if __name__ == "__main__":
	unittest.main()
