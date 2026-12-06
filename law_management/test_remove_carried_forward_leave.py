import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.patches.v1_0 import remove_carried_forward_leave_from_renewals as patch_module


def _allocation(name="HR-LAL-2026-00145", new=16, unused=16):
	return frappe._dict(
		name=name, employee="TBeST-EMP-00006", leave_type="Annual Leave (Earned Leave)",
		from_date="2026-09-15", to_date="2027-09-14", new_leaves_allocated=new,
		unused_leaves=unused, leave_policy_assignment="HR-LPOL-ASSGN-00011",
	)


class TestRemoveCarriedForwardLeave(unittest.TestCase):
	def _run(self, allocation, approved_days):
		db = Mock()

		def get_all(doctype, filters=None, **kwargs):
			if doctype == "Leave Policy Assignment":
				return ["HR-LPOL-ASSGN-00011"]
			if doctype == "Leave Allocation" and "carry_forward" in filters:
				return [allocation]
			if doctype == "Leave Allocation":
				return ["HR-LAL-2026-00089"]
			if doctype == "Leave Application":
				return approved_days
			return []

		with (
			patch.object(patch_module.frappe, "db", db),
			patch.object(patch_module.frappe, "get_all", side_effect=get_all),
			patch.object(patch_module.frappe, "log_error") as log_error,
		):
			patch_module.execute()
		return db, log_error

	def test_carried_days_removed_so_balance_is_fresh_entitlement(self):
		db, log_error = self._run(_allocation(), approved_days=[1])
		db.delete.assert_called_once_with(
			"Leave Ledger Entry",
			{"transaction_type": "Leave Allocation", "transaction_name": "HR-LAL-2026-00145", "is_carry_forward": 1},
		)
		db.set_value.assert_any_call(
			"Leave Allocation", "HR-LAL-2026-00145",
			{"carry_forward": 0, "unused_leaves": 0, "total_leaves_allocated": 16},
			update_modified=False,
		)
		db.set_value.assert_any_call(
			"Leave Allocation", "HR-LAL-2026-00089", "carry_forwarded_leaves_count", 0, update_modified=False
		)
		log_error.assert_not_called()

	def test_left_alone_and_logged_when_more_leave_already_taken(self):
		db, log_error = self._run(_allocation(), approved_days=[10, 8])
		db.delete.assert_not_called()
		db.set_value.assert_not_called()
		log_error.assert_called_once()
