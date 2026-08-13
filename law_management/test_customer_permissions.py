import json
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from law_management.law_management.patches.v1_0 import configure_legal_finance_customer_access


class TestLegalFinanceCustomerPermissions(unittest.TestCase):
	def test_exported_customer_permission_allows_create_and_edit_without_delete(self):
		fixture_path = Path(__file__).parent / "fixtures" / "custom_docperm.json"
		permissions = json.loads(fixture_path.read_text())
		finance_permission = next(
			permission
			for permission in permissions
			if permission.get("parent") == "Customer"
			and permission.get("role") == "Legal Finance"
			and permission.get("permlevel") == 0
		)

		self.assertEqual(finance_permission["read"], 1)
		self.assertEqual(finance_permission["create"], 1)
		self.assertEqual(finance_permission["write"], 1)
		self.assertEqual(finance_permission["delete"], 0)

		for doctype in ("Customer Group", "Territory"):
			master_permission = next(
				permission
				for permission in permissions
				if permission.get("parent") == doctype
				and permission.get("role") == "Legal Finance"
				and permission.get("permlevel") == 0
			)
			self.assertEqual(master_permission["read"], 1)
			self.assertEqual(master_permission["create"], 0)
			self.assertEqual(master_permission["write"], 0)

	def test_patch_updates_existing_customer_permission(self):
		fake_db = Mock()
		fake_db.exists.return_value = True

		with (
			patch.object(configure_legal_finance_customer_access.frappe, "db", fake_db),
			patch.object(
				configure_legal_finance_customer_access,
				"add_permission",
			) as add_permission,
			patch.object(
				configure_legal_finance_customer_access,
				"update_permission_property",
			) as update_permission_property,
			patch.object(
				configure_legal_finance_customer_access.frappe,
				"clear_cache",
			) as clear_cache,
		):
			configure_legal_finance_customer_access.execute()

		add_permission.assert_not_called()
		for permission_type, value in (
			("read", 1),
			("create", 1),
			("write", 1),
			("delete", 0),
		):
			self.assertIn(
				call(
					"Customer",
					"Legal Finance",
					0,
					permission_type,
					value,
					validate=False,
				),
				update_permission_property.call_args_list,
			)
		for doctype in ("Customer Group", "Territory"):
			for permission_type, value in (("read", 1), ("create", 0), ("write", 0)):
				self.assertIn(
					call(
						doctype,
						"Legal Finance",
						0,
						permission_type,
						value,
						validate=False,
					),
					update_permission_property.call_args_list,
				)
		self.assertEqual(
			clear_cache.call_args_list,
			[
				call(doctype="Customer"),
				call(doctype="Customer Group"),
				call(doctype="Territory"),
			],
		)

	def test_patch_adds_missing_customer_permission(self):
		fake_db = Mock()
		fake_db.exists.return_value = False

		with (
			patch.object(configure_legal_finance_customer_access.frappe, "db", fake_db),
			patch.object(
				configure_legal_finance_customer_access,
				"add_permission",
			) as add_permission,
			patch.object(
				configure_legal_finance_customer_access,
				"update_permission_property",
			),
			patch.object(configure_legal_finance_customer_access.frappe, "clear_cache"),
		):
			configure_legal_finance_customer_access.execute()

		self.assertEqual(
			add_permission.call_args_list,
			[
				call("Customer", "Legal Finance", permlevel=0, ptype="read"),
				call("Customer Group", "Legal Finance", permlevel=0, ptype="read"),
				call("Territory", "Legal Finance", permlevel=0, ptype="read"),
			],
		)
