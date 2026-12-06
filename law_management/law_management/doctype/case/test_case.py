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

	def test_legal_finance_can_create_case(self):
		doc = Mock()
		doc.is_new.return_value = True

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]):
			for ptype in ("create", "read", "write"):
				with self.subTest(ptype=ptype):
					self.assertTrue(
						case_controller.has_permission(doc, ptype=ptype, user="finance@example.com")
					)
			self.assertFalse(
				case_controller.has_permission(doc, ptype="delete", user="finance@example.com")
			)

	def test_hr_manager_can_create_case(self):
		doc = Mock()
		doc.is_new.return_value = True

		with patch.object(case_controller.frappe, "get_roles", return_value=["HR Manager"]):
			self.assertTrue(
				case_controller.has_permission(doc, ptype="create", user="hr@example.com")
			)

	def test_finance_roles_cannot_delete_existing_case(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				doc = Mock()
				doc.is_new.return_value = False

				with patch.object(case_controller.frappe, "get_roles", return_value=[role]):
					self.assertFalse(
						case_controller.has_permission(doc, ptype="delete", user="office@example.com")
					)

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

	def test_finance_roles_can_edit_existing_case(self):
		for role in ("Legal Finance", "HR Manager"):
			with self.subTest(role=role):
				doc = Mock()
				doc.is_new.return_value = False

				with patch.object(case_controller.frappe, "get_roles", return_value=[role]):
					self.assertTrue(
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

	def test_unchanged_case_team_is_allowed_for_associate(self):
		previous = [frappe._dict(user="associate@example.com", role="Associate", billing_rate=200)]
		current = [frappe._dict(user="associate@example.com", role="Associate", billing_rate="200")]

		with patch.object(case_controller.frappe, "get_roles") as get_roles:
			case_controller._validate_case_team_changes(
				previous,
				current,
				"associate@example.com",
			)

		get_roles.assert_not_called()

	def test_associate_cannot_add_remove_or_edit_case_team_members(self):
		original = [frappe._dict(user="associate@example.com", role="Associate", billing_rate=200)]
		changes = {
			"add": [
				*original,
				frappe._dict(user="junior@example.com", role="Junior Associate", billing_rate=150),
			],
			"remove": [],
			"role": [frappe._dict(user="associate@example.com", role="Senior Associate", billing_rate=200)],
			"rate": [frappe._dict(user="associate@example.com", role="Associate", billing_rate=230)],
		}

		for change_type, changed_team in changes.items():
			with self.subTest(change_type=change_type):
				with (
					patch.object(
						case_controller.frappe,
						"get_roles",
						return_value=["Legal Associate"],
					),
					patch.object(
						case_controller.frappe,
						"throw",
						side_effect=case_controller.frappe.PermissionError,
					),
				):
					with self.assertRaises(case_controller.frappe.PermissionError):
						case_controller._validate_case_team_changes(
							original,
							changed_team,
							"associate@example.com",
						)

	def test_partner_system_manager_and_administrator_can_change_case_team(self):
		previous = [frappe._dict(user="associate@example.com", role="Associate", billing_rate=200)]
		current = []

		for user, roles in (
			("partner@example.com", ["Legal Partner"]),
			("manager@example.com", ["System Manager"]),
			("Administrator", []),
		):
			with self.subTest(user=user):
				with patch.object(case_controller.frappe, "get_roles", return_value=roles):
					case_controller._validate_case_team_changes(previous, current, user)


class TestCaseTeamManagementByFinanceAndHR(unittest.TestCase):
	def test_finance_and_hr_can_add_remove_and_edit_case_team_members(self):
		original = [frappe._dict(user="associate@example.com", role="Associate", billing_rate=200)]
		changes = {
			"add": [*original, frappe._dict(user="junior@example.com", role="Junior Associate", billing_rate=150)],
			"remove": [],
			"rate": [frappe._dict(user="associate@example.com", role="Associate", billing_rate=230)],
		}
		for roles in (["Legal Finance"], ["HR Manager"]):
			for change_type, changed_team in changes.items():
				with self.subTest(roles=roles, change_type=change_type):
					with patch.object(case_controller.frappe, "get_roles", return_value=roles):
						case_controller._validate_case_team_changes(original, changed_team, "office@example.com")

class TestCaseReferenceNumber(unittest.TestCase):
	def test_detects_el_and_elr_in_any_layout(self):
		cases = {
			"TBeST/EL/003/2026": "EL",
			"TBeST/ELR/003/2026": "ELR",
			"tbest-elr-12-2026": "ELR",
			"EL 7 / 2026": "EL",
			"ELR003/2026": "ELR",
			"TBeST/0001": None,
			"69": None,
			"TBeST/HELP/1": None,
			"": None,
			None: None,
		}
		for reference, expected in cases.items():
			with self.subTest(reference=reference):
				self.assertEqual(case_controller.detect_reference_type(reference), expected)

	def test_uniqueness_ignores_case_and_spaces(self):
		self.assertEqual(
			case_controller.normalize_reference_number(" tbest/el/003 /2026 "),
			case_controller.normalize_reference_number("TBeST/EL/003/2026"),
		)

	def test_label_falls_back_to_title_never_id(self):
		self.assertEqual(case_controller.get_case_label(" TBeST/EL/003/2026 ", "Merger"), "TBeST/EL/003/2026")
		self.assertEqual(case_controller.get_case_label(None, "Merger"), "Merger")

	def _validate(self, reference_number, reference_type=None, is_new=True, changed=True, duplicate=None):
		doc = case_controller.Case.__new__(case_controller.Case)
		doc.__dict__.update(
			name="CASE-2026-00001", reference_number=reference_number, reference_type=reference_type, case_title="Merger"
		)
		doc.is_new = lambda: is_new
		doc.has_value_changed = lambda field: changed
		with (
			patch.object(case_controller, "_find_duplicate_reference", return_value=duplicate),
			patch.object(case_controller.frappe, "db", Mock(get_value=Mock(return_value="Other Case"))),
			patch.object(case_controller.frappe, "throw", side_effect=case_controller.frappe.ValidationError),
		):
			doc.validate_reference_number()
		return doc

	def test_new_case_requires_reference_number(self):
		with self.assertRaises(case_controller.frappe.ValidationError):
			self._validate("  ")

	def test_reference_type_is_detected_and_label_set(self):
		doc = self._validate(" TBeST/ELR/003/2026 ", reference_type="EL")
		self.assertEqual(doc.reference_type, "ELR")
		self.assertEqual(doc.reference_number, "TBeST/ELR/003/2026")
		self.assertEqual(doc.case_label, "TBeST/ELR/003/2026")

	def test_unrecognised_format_needs_reference_type_picked(self):
		with self.assertRaises(case_controller.frappe.ValidationError):
			self._validate("69")
		self.assertEqual(self._validate("69", reference_type="EL").reference_type, "EL")

	def test_duplicate_reference_number_is_rejected(self):
		with self.assertRaises(case_controller.frappe.ValidationError):
			self._validate("TBeST/EL/003/2026", duplicate="CASE-2026-00002")

	def test_old_case_without_reference_still_saves_when_reference_untouched(self):
		doc = self._validate(None, is_new=False, changed=False)
		self.assertEqual(doc.case_label, "Merger")
