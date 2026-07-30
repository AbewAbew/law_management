# Copyright (c) 2025, Tbest and Contributors
# See license.txt

import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.doctype.case import case as case_controller


class TestCase(unittest.TestCase):
	def test_activity_type_options_require_read_permission(self):
		with patch.object(case_controller.frappe, "has_permission", return_value=False):
			self.assertEqual(case_controller._get_activity_type_options(), [])

	def test_activity_type_options_return_active_shared_activities(self):
		with (
			patch.object(case_controller.frappe, "has_permission", return_value=True),
			patch.object(
				case_controller.frappe,
				"get_list",
				return_value=["Client Meeting", "Research"],
			) as get_list,
		):
			options = case_controller._get_activity_type_options()

		self.assertEqual(options, ["Client Meeting", "Research"])
		get_list.assert_called_once_with(
			"Activity Type",
			filters={"disabled": 0},
			pluck="name",
			order_by="name asc",
			limit_page_length=0,
		)

	def test_time_log_activity_types_create_missing_shared_activities(self):
		logs = [
			frappe._dict(activity_type="  Client Meeting  "),
			frappe._dict(activity_type="Client Meeting"),
			frappe._dict(activity_type="Existing Activity"),
			frappe._dict(activity_type=""),
		]
		activity_doc = Mock()
		fake_db = Mock()
		fake_db.exists.side_effect = lambda _doctype, name: name == "Existing Activity"

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(case_controller.frappe, "get_doc", return_value=activity_doc) as get_doc,
		):
			case_controller._ensure_time_log_activity_types(logs)

		self.assertEqual(logs[0].activity_type, "Client Meeting")
		get_doc.assert_called_once_with(
			{
				"doctype": "Activity Type",
				"activity_type": "Client Meeting",
			}
		)
		activity_doc.insert.assert_called_once_with()

	def test_legal_associate_cannot_create_case(self):
		doc = Mock()
		doc.is_new.return_value = True

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Associate"]):
			self.assertFalse(case_controller.has_permission(doc, user="associate@example.com"))

	def test_legal_partner_can_create_case(self):
		doc = Mock()
		doc.is_new.return_value = True

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Partner"]):
			self.assertTrue(case_controller.has_permission(doc, user="partner@example.com"))

	def test_finance_roles_can_read_existing_case(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				doc = Mock()
				doc.is_new.return_value = False

				with patch.object(case_controller.frappe, "get_roles", return_value=[role]):
					self.assertTrue(
						case_controller.has_permission(
							doc,
							ptype="read",
							user="office@example.com",
						)
					)

	def test_finance_roles_cannot_write_case(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				doc = Mock()
				doc.is_new.return_value = False

				with patch.object(case_controller.frappe, "get_roles", return_value=[role]):
					self.assertFalse(
						case_controller.has_permission(
							doc,
							ptype="write",
							user="office@example.com",
						)
					)

	def test_finance_roles_see_all_cases_in_list(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				with patch.object(case_controller.frappe, "get_roles", return_value=[role]):
					self.assertEqual(
						case_controller.get_permission_query_conditions("office@example.com"),
						"",
					)

	def test_finance_roles_can_create_case_invoice(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				case = Mock()
				case.has_permission.return_value = True

				with (
					patch.object(case_controller.frappe, "get_roles", return_value=[role]),
					patch.object(case_controller.frappe, "has_permission", return_value=True),
				):
					case_controller._check_case_invoice_permission(case, "office@example.com")

				case.has_permission.assert_called_once_with("read", user="office@example.com")

	def test_legal_associate_cannot_create_case_invoice(self):
		case = Mock()

		with (
			patch.object(case_controller.frappe, "get_roles", return_value=["Legal Associate"]),
			patch.object(
				case_controller.frappe,
				"throw",
				side_effect=case_controller.frappe.PermissionError,
			),
		):
			with self.assertRaises(case_controller.frappe.PermissionError):
				case_controller._check_case_invoice_permission(case, "associate@example.com")
