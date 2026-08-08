import unittest
from unittest.mock import call, patch

import frappe

from law_management import tasks


class TestRetainerNotificationRecipients(unittest.TestCase):
	maxDiff = None

	def test_recipients_are_enabled_system_users_with_valid_unique_emails(self):
		role_rows = [
			frappe._dict(parent="finance@tbestlaw.com"),
			frappe._dict(parent="finance@tbestlaw.com"),
			frappe._dict(parent="duplicate@tbestlaw.com"),
			frappe._dict(parent="disabled@tbestlaw.com"),
			frappe._dict(parent="invalid@tbestlaw.com"),
			frappe._dict(parent="missing@tbestlaw.com"),
			frappe._dict(parent="Administrator"),
			frappe._dict(parent="Guest"),
		]
		user_rows = [
			frappe._dict(name="lead@tbestlaw.com", email="lead@tbestlaw.com"),
			frappe._dict(name="finance@tbestlaw.com", email="finance@tbestlaw.com"),
			frappe._dict(name="duplicate@tbestlaw.com", email="FINANCE@tbestlaw.com"),
			frappe._dict(name="invalid@tbestlaw.com", email="not-an-email"),
			frappe._dict(name="missing@tbestlaw.com", email=None),
		]

		with patch.object(tasks.frappe, "get_all", side_effect=[role_rows, user_rows]) as get_all:
			recipients = tasks.get_recipients("lead@tbestlaw.com", "owner@tbestlaw.com")

		self.assertEqual(recipients, ["finance@tbestlaw.com", "lead@tbestlaw.com"])
		self.assertEqual(get_all.call_count, 2)
		self.assertEqual(
			get_all.call_args_list[0],
			call(
				"Has Role",
				filters={"role": "Legal Finance", "parenttype": "User"},
				fields=["parent"],
			),
		)
		user_call = get_all.call_args_list[1]
		self.assertEqual(user_call.args, ("User",))
		self.assertEqual(user_call.kwargs["fields"], ["name", "email"])
		self.assertEqual(user_call.kwargs["filters"]["enabled"], 1)
		self.assertEqual(user_call.kwargs["filters"]["user_type"], "System User")
		self.assertEqual(
			user_call.kwargs["filters"]["name"],
			[
				"in",
				[
					"disabled@tbestlaw.com",
					"duplicate@tbestlaw.com",
					"finance@tbestlaw.com",
					"invalid@tbestlaw.com",
					"lead@tbestlaw.com",
					"missing@tbestlaw.com",
				],
			],
		)

	def test_no_intended_users_skips_user_lookup(self):
		with patch.object(tasks.frappe, "get_all", return_value=[]) as get_all:
			recipients = tasks.get_recipients(None, None)

		self.assertEqual(recipients, [])
		get_all.assert_called_once_with(
			"Has Role",
			filters={"role": "Legal Finance", "parenttype": "User"},
			fields=["parent"],
		)

	def test_administrator_and_guest_are_never_queried_as_recipients(self):
		role_rows = [frappe._dict(parent="Administrator"), frappe._dict(parent="Guest")]

		with patch.object(tasks.frappe, "get_all", return_value=role_rows) as get_all:
			recipients = tasks.get_recipients("Guest", "Administrator")

		self.assertEqual(recipients, [])
		get_all.assert_called_once()


if __name__ == "__main__":
	unittest.main()
