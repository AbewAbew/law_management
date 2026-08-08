import unittest
from datetime import date
from unittest.mock import Mock, call, patch

import frappe

from law_management.hr import leave_policy_assignment as renewal


def _due_assessment(employee="TBeST-EMP-00001"):
	return {
		"employee": employee,
		"effective_from": "2026-09-11",
		"effective_to": "2027-09-10",
		"work_year": 3,
		"status": "due",
		"template_assignment": "HR-LPOL-ASSGN-00001",
		"leave_policy": "TBeST Leave Policy",
		"carry_forward": 1,
	}


class TestJoiningDateLeaveRenewal(unittest.TestCase):
	def test_work_year_dates_follow_joining_anniversary(self):
		with patch.object(renewal.frappe.db, "get_value", return_value=date(2024, 9, 11)):
			effective_from, effective_to = renewal.get_current_work_year_dates(
				"TBeST-EMP-00001", as_of_date="2026-10-01"
			)

		self.assertEqual(effective_from, date(2026, 9, 11))
		self.assertEqual(effective_to, date(2027, 9, 10))

	def test_february_29_joiner_has_no_gap_between_work_years(self):
		with patch.object(renewal.frappe.db, "get_value", return_value=date(2020, 2, 29)):
			before_leap_anniversary = renewal.get_current_work_year_dates(
				"TBeST-EMP-00001", as_of_date="2024-02-28"
			)
			on_leap_anniversary = renewal.get_current_work_year_dates(
				"TBeST-EMP-00001", as_of_date="2024-02-29"
			)

		self.assertEqual(before_leap_anniversary, (date(2023, 2, 28), date(2024, 2, 28)))
		self.assertEqual(on_leap_anniversary, (date(2024, 2, 29), date(2025, 2, 27)))

	def test_ethiopian_entitlement_increases_every_two_additional_years(self):
		with patch.object(renewal, "get_work_year_number", side_effect=[1, 2, 3, 4, 5]):
			entitlements = [
				renewal.get_ethiopian_annual_leave_entitlement(
					"TBeST-EMP-00001", annual_allocation=16
				)
				for _ in range(5)
			]

		self.assertEqual(entitlements, [16, 16, 17, 17, 18])

	def test_assessment_recognizes_submitted_assignment_covering_period(self):
		assignment = frappe._dict(
			name="HR-LPOL-ASSGN-00002",
			docstatus=1,
			effective_from=date(2026, 9, 11),
			effective_to=date(2027, 9, 10),
			leave_policy="TBeST Leave Policy",
		)
		with (
			patch.object(
				renewal,
				"get_current_work_year_dates",
				return_value=(date(2026, 9, 11), date(2027, 9, 10)),
			),
			patch.object(renewal, "get_work_year_number", return_value=3),
			patch.object(renewal.frappe, "get_all", return_value=[assignment]),
		):
			assessment = renewal._assess_employee_renewal(
				"TBeST-EMP-00001", date(2026, 9, 11)
			)

		self.assertEqual(assessment["status"], "covered")
		self.assertEqual(assessment["assignment"], assignment.name)

	def test_assessment_blocks_draft_overlap(self):
		assignment = frappe._dict(
			name="HR-LPOL-ASSGN-00002",
			docstatus=0,
			effective_from=date(2026, 9, 11),
			effective_to=date(2027, 9, 10),
			leave_policy="TBeST Leave Policy",
		)
		with (
			patch.object(
				renewal,
				"get_current_work_year_dates",
				return_value=(date(2026, 9, 11), date(2027, 9, 10)),
			),
			patch.object(renewal, "get_work_year_number", return_value=3),
			patch.object(renewal.frappe, "get_all", return_value=[assignment]),
		):
			assessment = renewal._assess_employee_renewal(
				"TBeST-EMP-00001", date(2026, 9, 11)
			)

		self.assertEqual(assessment["status"], "blocked")
		self.assertIn("draft", assessment["reason"])

	def test_assessment_reuses_latest_policy_and_carry_forward_setting(self):
		template = frappe._dict(
			name="HR-LPOL-ASSGN-00001",
			leave_policy="TBeST Leave Policy",
			carry_forward=1,
		)
		with (
			patch.object(
				renewal,
				"get_current_work_year_dates",
				return_value=(date(2026, 9, 11), date(2027, 9, 10)),
			),
			patch.object(renewal, "get_work_year_number", return_value=3),
			patch.object(renewal.frappe, "get_all", return_value=[]),
			patch.object(renewal.frappe.db, "get_value", return_value=template),
			patch.object(renewal, "_get_blocking_allocation", return_value=None),
		):
			assessment = renewal._assess_employee_renewal(
				"TBeST-EMP-00001", date(2026, 9, 11)
			)

		self.assertEqual(assessment["status"], "due")
		self.assertEqual(assessment["leave_policy"], template.leave_policy)
		self.assertEqual(assessment["carry_forward"], 1)

	def test_dry_run_reports_due_without_writing(self):
		assessment = _due_assessment()
		with (
			patch.object(renewal, "_get_renewal_eligible_employees", return_value=[assessment["employee"]]),
			patch.object(renewal, "_assess_employee_renewal", return_value=assessment),
			patch.object(renewal, "_create_renewal_assignment") as create_assignment,
			patch.object(renewal.frappe.db, "savepoint") as savepoint,
		):
			report = renewal.process_joining_date_leave_renewals(
				as_of_date="2026-09-11", dry_run=True
			)

		self.assertEqual(report["due"], [assessment])
		create_assignment.assert_not_called()
		savepoint.assert_not_called()

	def test_scheduler_rechecks_after_employee_lock_and_avoids_duplicate(self):
		due = _due_assessment()
		covered = {**due, "status": "covered", "assignment": "HR-LPOL-ASSGN-00002"}
		with (
			patch.object(renewal, "_get_renewal_eligible_employees", return_value=[due["employee"]]),
			patch.object(renewal, "_assess_employee_renewal", side_effect=[due, covered]),
			patch.object(renewal, "_create_renewal_assignment") as create_assignment,
			patch.object(renewal.frappe.db, "savepoint"),
			patch.object(renewal.frappe.db, "get_value") as lock_employee,
		):
			report = renewal.process_joining_date_leave_renewals(
				as_of_date="2026-09-11", notify_hr=False
			)

		self.assertEqual(report["created"], [])
		self.assertEqual(report["covered"], [covered])
		create_assignment.assert_not_called()
		lock_employee.assert_called_once_with(
			"Employee", due["employee"], "name", for_update=True
		)

	def test_scheduler_creates_and_submits_exactly_one_assignment(self):
		due = _due_assessment()
		assignment = frappe._dict(name="HR-LPOL-ASSGN-00002")
		with (
			patch.object(renewal, "_get_renewal_eligible_employees", return_value=[due["employee"]]),
			patch.object(renewal, "_assess_employee_renewal", side_effect=[due, due]),
			patch.object(renewal, "_create_renewal_assignment", return_value=assignment) as create,
			patch.object(renewal.frappe.db, "savepoint"),
			patch.object(renewal.frappe.db, "get_value"),
		):
			report = renewal.process_joining_date_leave_renewals(
				as_of_date="2026-09-11", notify_hr=False
			)

		self.assertEqual(len(report["created"]), 1)
		self.assertEqual(report["created"][0]["assignment"], assignment.name)
		create.assert_called_once_with(due, date(2026, 9, 11))

	def test_submission_failure_rolls_back_employee_and_notifies_hr(self):
		due = _due_assessment()
		with (
			patch.object(renewal, "_get_renewal_eligible_employees", return_value=[due["employee"]]),
			patch.object(renewal, "_assess_employee_renewal", side_effect=[due, due]),
			patch.object(
				renewal,
				"_create_renewal_assignment",
				side_effect=frappe.ValidationError("Allocation overlap"),
			),
			patch.object(renewal.frappe.db, "savepoint"),
			patch.object(renewal.frappe.db, "get_value"),
			patch.object(renewal.frappe.db, "rollback") as rollback,
			patch.object(renewal.frappe, "log_error") as log_error,
			patch.object(renewal, "_notify_hr_about_renewal_failures") as notify_hr,
		):
			report = renewal.process_joining_date_leave_renewals(as_of_date="2026-09-11")

		self.assertEqual(report["created"], [])
		self.assertEqual(report["blocked"][0]["reason"], "Allocation overlap")
		rollback.assert_called_once_with(save_point="leave_renewal_tbest_emp_00001")
		log_error.assert_called_once()
		notify_hr.assert_called_once_with(report)

	def test_create_assignment_preserves_policy_carry_forward_and_target_date(self):
		due = _due_assessment()
		assignment = Mock(name="assignment")
		assignment.flags = frappe._dict()
		assignment.name = "HR-LPOL-ASSGN-00002"
		with patch.object(renewal.frappe, "new_doc", return_value=assignment):
			result = renewal._create_renewal_assignment(due, date(2026, 9, 11))

		self.assertIs(result, assignment)
		self.assertEqual(assignment.employee, due["employee"])
		self.assertEqual(assignment.assignment_based_on, "Joining Date")
		self.assertEqual(assignment.leave_policy, due["leave_policy"])
		self.assertEqual(assignment.carry_forward, 1)
		self.assertEqual(assignment.flags.joining_date_renewal_as_of, date(2026, 9, 11))
		assignment.insert.assert_called_once_with(ignore_permissions=True)
		assignment.submit.assert_called_once_with()

	def test_blocking_allocation_checks_overlap_then_future_carry_forward(self):
		future = frappe._dict(name="HR-LAL-2027-00001", leave_type="Annual Leave")
		with patch.object(
			renewal.frappe,
			"get_all",
			side_effect=[["Annual Leave"], [], [future]],
		) as get_all:
			result = renewal._get_blocking_allocation(
				"TBeST-EMP-00001",
				"TBeST Leave Policy",
				date(2026, 9, 11),
				date(2027, 9, 10),
			)

		self.assertEqual(result, future)
		self.assertEqual(get_all.call_count, 3)
		self.assertEqual(
			get_all.call_args_list[2],
			call(
				"Leave Allocation",
				filters={
					"employee": "TBeST-EMP-00001",
					"leave_type": ("in", ["Annual Leave"]),
					"docstatus": 1,
					"carry_forward": 1,
					"from_date": (">", date(2027, 9, 10)),
				},
				fields=["name", "leave_type"],
				order_by="from_date",
				limit=1,
			),
		)

	def test_failure_notification_is_consolidated_for_hr_managers(self):
		report = {
			"as_of_date": "2026-09-11",
			"blocked": [
				{
					"employee": "TBeST-EMP-00001",
					"effective_from": "2026-09-11",
					"effective_to": "2027-09-10",
					"reason": "Draft assignment requires review.",
				}
			],
		}
		with (
			patch.object(
				renewal.frappe,
				"get_all",
				side_effect=[["hr@tbestlaw.com"], ["hr@tbestlaw.com"]],
			),
			patch.object(renewal.frappe, "sendmail") as sendmail,
		):
			renewal._notify_hr_about_renewal_failures(report)

		sendmail.assert_called_once()
		self.assertEqual(sendmail.call_args.kwargs["recipients"], ["hr@tbestlaw.com"])
		self.assertIn("TBeST-EMP-00001", sendmail.call_args.kwargs["message"])


if __name__ == "__main__":
	unittest.main()
