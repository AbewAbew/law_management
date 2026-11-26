import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from law_management.law_management.patches.v1_0 import allow_legal_finance_case_creation


class TestLegalFinanceCasePermissions(unittest.TestCase):
	def test_exported_case_permission_allows_create_without_delete(self):
		fixture_path = Path(__file__).parent / "fixtures" / "custom_docperm.json"
		permissions = json.loads(fixture_path.read_text())
		finance_permission = next(
			permission
			for permission in permissions
			if permission.get("parent") == "Case"
			and permission.get("role") == "Legal Finance"
			and permission.get("permlevel") == 0
		)

		self.assertEqual(finance_permission["read"], 1)
		self.assertEqual(finance_permission["create"], 1)
		# Write is needed for the new-Case form; Case.has_permission blocks edits after save.
		self.assertEqual(finance_permission["write"], 1)
		self.assertEqual(finance_permission["delete"], 0)

	def test_patch_updates_existing_case_permission(self):
		fake_db = Mock()
		fake_db.exists.return_value = True

		with (
			patch.object(allow_legal_finance_case_creation.frappe, "db", fake_db),
			patch.object(allow_legal_finance_case_creation, "add_permission") as add_permission,
			patch.object(
				allow_legal_finance_case_creation, "update_permission_property"
			) as update_permission_property,
			patch.object(allow_legal_finance_case_creation.frappe, "clear_cache") as clear_cache,
		):
			allow_legal_finance_case_creation.execute()

		add_permission.assert_not_called()
		applied = {
			call.args[3]: call.args[4] for call in update_permission_property.call_args_list
		}
		self.assertEqual(applied["create"], 1)
		self.assertEqual(applied["write"], 1)
		self.assertEqual(applied["delete"], 0)
		clear_cache.assert_called_once_with(doctype="Case")

	def test_patch_adds_missing_case_permission(self):
		fake_db = Mock()
		fake_db.exists.return_value = False

		with (
			patch.object(allow_legal_finance_case_creation.frappe, "db", fake_db),
			patch.object(allow_legal_finance_case_creation, "add_permission") as add_permission,
			patch.object(allow_legal_finance_case_creation, "update_permission_property"),
			patch.object(allow_legal_finance_case_creation.frappe, "clear_cache"),
		):
			allow_legal_finance_case_creation.execute()

		add_permission.assert_called_once_with("Case", "Legal Finance", permlevel=0, ptype="read")
