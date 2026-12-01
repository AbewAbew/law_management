import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.patches.v1_0 import migrate_legal_bill_finance_contacts as patch_module


class TestMigrateLegalBillFinanceContacts(unittest.TestCase):
	def _run(self, rows, enabled_users, defaults):
		fake_db = Mock()
		fake_db.table_exists.return_value = True
		fake_db.has_column.return_value = True
		fake_db.sql.return_value = rows
		fake_db.exists.return_value = False
		fake_db.get_value.side_effect = lambda doctype, name, field: 1 if name in enabled_users else 0

		with (
			patch.object(patch_module.frappe, "db", fake_db),
			patch.object(patch_module.frappe, "clear_cache"),
			patch.object(patch_module, "get_default_finance_contact_users", return_value=defaults),
			patch.object(patch_module, "_insert_finance_contact") as insert,
		):
			patch_module.execute()
		return insert

	def test_keeps_enabled_contact(self):
		insert = self._run(
			[frappe._dict(name="INV-1", finance_contact="beza@example.com")],
			{"beza@example.com"},
			["beza@example.com", "menen@example.com"],
		)
		insert.assert_called_once_with("INV-1", "beza@example.com", 1)

	def test_replaces_disabled_contact_with_defaults(self):
		insert = self._run(
			[frappe._dict(name="INV-1", finance_contact="finance@lawfirm.com")],
			set(),
			["beza@example.com", "menen@example.com"],
		)
		self.assertEqual(
			[call.args for call in insert.call_args_list],
			[("INV-1", "beza@example.com", 1), ("INV-1", "menen@example.com", 2)],
		)
