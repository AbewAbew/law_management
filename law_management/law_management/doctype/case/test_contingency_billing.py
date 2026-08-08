import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.doctype.case import case as case_module
from law_management.law_management.doctype.case.case import (
	Case,
	_calculate_contingency_breakdown,
	create_contingency_invoice,
)


def _test_flt(value, precision=None):
	number = float(value or 0)
	return round(number, precision) if precision is not None else number


def _calculate(expense_handling):
	with patch.object(case_module, "flt", side_effect=_test_flt):
		return _calculate_contingency_breakdown(100000, 20, 5000, expense_handling, True)


def _contingency_case(**overrides):
	values = {
		"name": "CASE-TEST-CONTINGENCY",
		"case_title": "Recovery Claim",
		"billing_type": "Contingency",
		"client": "TEST-CUSTOMER",
		"currency": "USD",
		"settlement_amount": 100000,
		"percentage_of_recovery": 20,
		"approved_contingency_expenses": 5000,
		"expense_handling": "Lawyer Advances Expenses",
		"contingency_outcome_confirmed": 1,
		"contingency_confirmed_by": "partner@example.com",
		"contingency_confirmed_on": "2026-08-08 10:00:00",
		"contingency_legal_bill": None,
	}
	values.update(overrides)
	return frappe._dict(values)


class TestContingencyBilling(unittest.TestCase):
	def test_open_case_can_exist_before_final_settlement(self):
		with patch.object(case_module, "flt", side_effect=_test_flt):
			breakdown = _calculate_contingency_breakdown(
				0,
				20,
				0,
				"Client Pays Expenses Upfront",
				require_settlement=False,
			)

		self.assertEqual(breakdown.invoice_total, 0)
		self.assertEqual(breakdown.client_net_recovery, 0)

	def test_confirmation_requires_positive_settlement(self):
		with patch.object(case_module, "flt", side_effect=_test_flt):
			with self.assertRaises(frappe.ValidationError):
				_calculate_contingency_breakdown(
					0,
					20,
					0,
					"Client Pays Expenses Upfront",
					require_settlement=True,
				)

	def test_client_pays_upfront_does_not_reduce_fee_or_add_reimbursement(self):
		breakdown = _calculate("Client Pays Expenses Upfront")

		self.assertEqual(breakdown.fee_base, 100000)
		self.assertEqual(breakdown.fee_amount, 20000)
		self.assertEqual(breakdown.expense_reimbursement, 0)
		self.assertEqual(breakdown.invoice_total, 20000)
		self.assertEqual(breakdown.client_net_recovery, 80000)

	def test_expenses_deducted_before_fee_reduce_fee_base(self):
		breakdown = _calculate("Deducted from Settlement (Before Fee)")

		self.assertEqual(breakdown.fee_base, 95000)
		self.assertEqual(breakdown.fee_amount, 19000)
		self.assertEqual(breakdown.invoice_total, 19000)
		self.assertEqual(breakdown.client_net_recovery, 76000)

	def test_expenses_deducted_after_fee_do_not_reduce_fee_base(self):
		breakdown = _calculate("Deducted from Settlement (After Fee)")

		self.assertEqual(breakdown.fee_base, 100000)
		self.assertEqual(breakdown.fee_amount, 20000)
		self.assertEqual(breakdown.invoice_total, 20000)
		self.assertEqual(breakdown.client_net_recovery, 75000)

	def test_lawyer_advanced_expenses_are_added_to_invoice(self):
		breakdown = _calculate("Lawyer Advances Expenses")

		self.assertEqual(breakdown.fee_base, 100000)
		self.assertEqual(breakdown.fee_amount, 20000)
		self.assertEqual(breakdown.expense_reimbursement, 5000)
		self.assertEqual(breakdown.invoice_total, 25000)
		self.assertEqual(breakdown.client_net_recovery, 75000)

	def test_only_partner_or_system_manager_can_confirm_outcome(self):
		case = Mock(
			billing_type="Contingency",
			settlement_amount=100000,
			percentage_of_recovery=20,
			approved_contingency_expenses=5000,
			expense_handling="Lawyer Advances Expenses",
			contingency_outcome_confirmed=1,
			contingency_legal_bill=None,
		)
		case.is_new.return_value = False
		case.has_value_changed.return_value = True

		with (
			patch.object(case_module, "flt", side_effect=_test_flt),
			patch.object(case_module.frappe, "get_roles", return_value=["Legal Associate"]),
		):
			with self.assertRaises(frappe.PermissionError):
				Case.validate_contingency_fee_configuration(case)

	def test_contingency_invoice_requires_confirmation(self):
		case = _contingency_case(contingency_outcome_confirmed=0)

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_contingency_invoice(case.name)

	def test_lawyer_advanced_expense_invoice_has_two_lines(self):
		case = _contingency_case()
		invoice = frappe._dict(name="TBeST/INV/003/2027", line_items=[])
		invoice.append = lambda _fieldname, values: invoice.line_items.append(frappe._dict(values))
		invoice.save = Mock()
		fake_db = Mock()

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(case_module, "flt", side_effect=_test_flt),
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module.frappe, "new_doc", return_value=invoice),
			patch.object(case_module, "_check_case_invoice_permission"),
			patch.object(case_module, "ensure_billing_source_is_available"),
			patch.object(
				case_module,
				"_get_or_create_contingency_service_item",
				side_effect=lambda name, _description: name,
			),
			patch.object(case_module, "today", return_value="2026-08-08"),
		):
			invoice_name = create_contingency_invoice(case.name)

		self.assertEqual(invoice_name, invoice.name)
		self.assertEqual(invoice.billing_source_type, "Contingency Fee")
		self.assertEqual([item.service for item in invoice.line_items], ["Contingency Fee", "Expense Reimbursement"])
		self.assertEqual([item.amount for item in invoice.line_items], [20000, 5000])
		fake_db.set_value.assert_called_once_with(
			"Case",
			case.name,
			"contingency_legal_bill",
			invoice.name,
			update_modified=False,
		)

	def test_existing_contingency_invoice_is_rejected(self):
		case = _contingency_case(contingency_legal_bill="TBeST/INV/003/2027")

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_contingency_invoice(case.name)


if __name__ == "__main__":
	unittest.main()
