import unittest
from unittest.mock import Mock, patch

import frappe

from law_management import leave_approval


def _leave(status="Open", is_new=False, changed=True, docstatus=0):
	doc = Mock()
	doc.employee = "EMP-1"
	doc.status = status
	doc.docstatus = docstatus
	doc.is_new.return_value = is_new
	doc.has_value_changed.return_value = changed
	return doc


class TestLeaveApproval(unittest.TestCase):
	def _ctx(self, user, roles=(), approvers=("partner1@x.com", "partner2@x.com", "partner3@x.com")):
		return (
			patch.object(leave_approval.frappe, "session", Mock(user=user)),
			patch.object(leave_approval.frappe, "get_roles", return_value=list(roles)),
			patch.object(leave_approval.frappe, "db", Mock(get_value=Mock(return_value="staff@x.com"))),
			patch.object(leave_approval, "_get_configured_approvers", return_value=list(approvers)),
			patch.object(leave_approval.frappe, "throw", side_effect=frappe.PermissionError),
			patch.object(leave_approval.frappe, "flags", frappe._dict()),
		)

	def _run(self, fn, user, roles=(), **kw):
		a, b, c, d, e, f = self._ctx(user, roles, **kw)
		with a, b, c, d, e, f:
			return fn()

	def test_any_of_the_department_partners_can_decide(self):
		for partner in ("partner1@x.com", "partner2@x.com", "partner3@x.com"):
			self.assertTrue(self._run(lambda: leave_approval.can_decide_leave(_leave()), partner))

	def test_hr_can_decide_but_staff_and_self_cannot(self):
		self.assertTrue(self._run(lambda: leave_approval.can_decide_leave(_leave()), "hr@x.com", ["HR Manager"]))
		self.assertFalse(self._run(lambda: leave_approval.can_decide_leave(_leave()), "other@x.com", ["Employee"]))
		# Applicant with HR Manager role still cannot approve their own leave.
		self.assertFalse(self._run(lambda: leave_approval.can_decide_leave(_leave()), "staff@x.com", ["HR Manager"]))

	def test_staff_cannot_set_approved_on_server(self):
		for status in ("Approved", "Rejected"):
			with self.subTest(status=status), self.assertRaises(frappe.PermissionError):
				self._run(lambda: leave_approval.validate_leave_status_change(_leave(status)), "staff@x.com")

	def test_staff_may_keep_open_or_cancel_and_partner_may_approve(self):
		self._run(lambda: leave_approval.validate_leave_status_change(_leave("Open", is_new=True)), "staff@x.com")
		self._run(lambda: leave_approval.validate_leave_status_change(_leave("Cancelled")), "staff@x.com")
		self._run(lambda: leave_approval.validate_leave_status_change(_leave("Approved")), "partner2@x.com")

	def test_decide_sets_status_and_submits(self):
		doc = _leave()
		with patch.object(leave_approval.frappe, "get_doc", return_value=doc):
			result = self._run(
				lambda: leave_approval.decide_leave_application.__wrapped__("HR-LAP-1", "approve", "Enjoy"),
				"partner1@x.com",
			)
		self.assertEqual(doc.status, "Approved")
		self.assertTrue(doc.flags.ignore_permissions)
		doc.submit.assert_called_once_with()
		doc.add_comment.assert_called_once()
		self.assertEqual(result["status"], "Approved")

	def test_decide_refused_for_non_approver_and_finished_requests(self):
		with patch.object(leave_approval.frappe, "get_doc", return_value=_leave()):
			with self.assertRaises(frappe.PermissionError):
				self._run(lambda: leave_approval.decide_leave_application.__wrapped__("HR-LAP-1", "approve"), "other@x.com")
		with patch.object(leave_approval.frappe, "get_doc", return_value=_leave("Approved", docstatus=1)):
			with self.assertRaises(frappe.PermissionError):
				self._run(lambda: leave_approval.decide_leave_application.__wrapped__("HR-LAP-1", "reject"), "partner1@x.com")

	def test_email_link_goes_to_login_then_to_the_exact_request(self):
		response = {}
		with (
			patch.object(leave_approval.frappe, "session", Mock(user="Guest")),
			patch.object(leave_approval.frappe, "local", Mock(response=response)),
		):
			leave_approval.open_leave_decision.__wrapped__("HR-LAP-2026-00007", "approve")
		self.assertTrue(response["location"].startswith("/login?redirect-to=%2Fapi%2Fmethod%2F"))
		self.assertIn("HR-LAP-2026-00007", response["location"])

		response = {}
		with (
			patch.object(leave_approval.frappe, "session", Mock(user="partner1@x.com")),
			patch.object(leave_approval.frappe, "local", Mock(response=response)),
		):
			leave_approval.open_leave_decision.__wrapped__("HR-LAP-2026-00007", "approve")
		self.assertEqual(response["location"], "/app/leave-application/HR-LAP-2026-00007?leave_action=approve")
