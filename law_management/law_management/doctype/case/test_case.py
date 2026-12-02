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

	def test_hr_manager_cannot_create_case(self):
		doc = Mock()
		doc.is_new.return_value = True

		with patch.object(case_controller.frappe, "get_roles", return_value=["HR Manager"]):
			self.assertFalse(
				case_controller.has_permission(doc, ptype="create", user="hr@example.com")
			)

	def test_legal_finance_cannot_delete_existing_case(self):
		doc = Mock()
		doc.is_new.return_value = False

		with patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance"]):
			self.assertFalse(
				case_controller.has_permission(doc, ptype="delete", user="finance@example.com")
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


class TestCaseTeamAdditionsByFinanceAndHR(unittest.TestCase):
	original = [frappe._dict(user="associate@example.com", role="Associate", billing_rate=200)]

	def test_finance_and_hr_can_add_case_team_members(self):
		current = [
			*self.original,
			frappe._dict(user="junior@example.com", role="Junior Associate", billing_rate=150),
		]
		for roles in (["Legal Finance"], ["HR Manager"], ["HR Manager", "Legal Finance"]):
			with self.subTest(roles=roles):
				with patch.object(case_controller.frappe, "get_roles", return_value=roles):
					case_controller._validate_case_team_changes(self.original, current, "finance@example.com")

	def test_finance_and_hr_cannot_remove_or_edit_case_team_members(self):
		changes = {
			"remove": [],
			"role": [frappe._dict(user="associate@example.com", role="Senior Associate", billing_rate=200)],
			"rate": [frappe._dict(user="associate@example.com", role="Associate", billing_rate=230)],
			"swap": [frappe._dict(user="junior@example.com", role="Junior Associate", billing_rate=150)],
		}
		for change_type, changed_team in changes.items():
			with self.subTest(change_type=change_type):
				with (
					patch.object(case_controller.frappe, "get_roles", return_value=["Legal Finance", "HR Manager"]),
					patch.object(case_controller.frappe, "throw", side_effect=case_controller.frappe.PermissionError),
				):
					with self.assertRaises(case_controller.frappe.PermissionError):
						case_controller._validate_case_team_changes(
							self.original, changed_team, "finance@example.com"
						)

	def _run_add(self, session_roles, member_roles=("Legal Associate",), enabled=1, existing=None):
		doc = Mock()
		doc.team_members = existing or []
		session = Mock(user="finance@example.com")

		def get_roles(user=None):
			return list(member_roles) if user == "junior@example.com" else list(session_roles)

		with (
			patch.object(case_controller.frappe, "session", session),
			patch.object(case_controller.frappe, "get_roles", side_effect=get_roles),
			patch.object(case_controller.frappe, "db", Mock(get_value=Mock(return_value=enabled))),
			patch.object(case_controller.frappe, "get_doc", return_value=doc),
			patch.object(case_controller.frappe, "throw", side_effect=case_controller.frappe.ValidationError),
			patch.object(case_controller, "_lock_case"),
		):
			# Bypass the whitelist type-check wrapper, which needs a live request/site.
			case_controller.add_case_team_member.__wrapped__("CASE-1", "junior@example.com", "Junior Associate")
		return doc

	def test_finance_add_saves_with_standard_rate(self):
		doc = self._run_add(["Legal Finance"])
		doc.check_permission.assert_called_once_with("read")
		doc.append.assert_called_once_with(
			"team_members",
			{"user": "junior@example.com", "role": "Junior Associate", "currency": "USD", "billing_rate": 150},
		)
		doc.save.assert_called_once_with(ignore_permissions=True)

	def test_add_rejected_for_other_roles_non_legal_users_and_duplicates(self):
		cases = {
			"associate caller": dict(session_roles=["Legal Associate"]),
			"non-legal member": dict(session_roles=["HR Manager"], member_roles=("Employee",)),
			"disabled member": dict(session_roles=["HR Manager"], enabled=0),
			"duplicate": dict(
				session_roles=["Legal Finance"], existing=[frappe._dict(user="junior@example.com")]
			),
		}
		for label, kwargs in cases.items():
			with self.subTest(label):
				with self.assertRaises((case_controller.frappe.ValidationError, case_controller.frappe.PermissionError)):
					self._run_add(**kwargs)
