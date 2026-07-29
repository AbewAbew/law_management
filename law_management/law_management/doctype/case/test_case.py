# Copyright (c) 2025, Tbest and Contributors
# See license.txt

import unittest
from unittest.mock import Mock, patch

from law_management.law_management.doctype.case import case as case_controller


class TestCase(unittest.TestCase):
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

	def test_legal_finance_can_read_existing_case(self):
		doc = Mock()
		doc.is_new.return_value = False

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]):
			self.assertTrue(
				case_controller.has_permission(
					doc,
					ptype="read",
					user="finance@example.com",
				)
			)

	def test_legal_finance_cannot_write_case(self):
		doc = Mock()
		doc.is_new.return_value = False

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]):
			self.assertFalse(
				case_controller.has_permission(
					doc,
					ptype="write",
					user="finance@example.com",
				)
			)

	def test_legal_finance_sees_all_cases_in_list(self):
		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]):
			self.assertEqual(
				case_controller.get_permission_query_conditions("finance@example.com"),
				"",
			)

	def test_legal_finance_can_create_case_invoice(self):
		case = Mock()
		case.has_permission.return_value = True

		with (
			patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]),
			patch.object(case_controller.frappe, "has_permission", return_value=True),
		):
			case_controller._check_case_invoice_permission(case, "finance@example.com")

		case.has_permission.assert_called_once_with("read", user="finance@example.com")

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
