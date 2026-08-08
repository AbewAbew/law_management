import unittest
from unittest.mock import Mock, patch

import frappe

from law_management.law_management.doctype.case import case as case_module
from law_management.law_management.doctype.case.case import (
	Case,
	create_fixed_fee_invoice,
	create_success_fee_invoice,
)


def _fixed_fee_case(**overrides):
	values = {
		"name": "CASE-TEST-FIXED",
		"case_title": "Contract Review",
		"billing_type": "Fixed Fee",
		"payment_structure": "Upfront",
		"fixed_fee_ready_to_bill": 1,
		"fixed_fee_legal_bill": None,
		"total_fee": 5000,
		"client": "TEST-CUSTOMER",
		"currency": "USD",
	}
	values.update(overrides)
	return frappe._dict(values)


def _test_flt(value, precision=None):
	number = float(value or 0)
	return round(number, precision) if precision is not None else number


def _success_fee_case(**overrides):
	values = _fixed_fee_case(
		has_success_fee=1,
		success_fee_base=20000,
		success_fee_percentage=10,
		success_fee_amount=2000,
		success_fee_condition_met=1,
		success_fee_confirmed_by="partner@example.com",
		success_fee_confirmed_on="2026-08-08 10:00:00",
		success_fee_legal_bill=None,
	)
	values.update(overrides)
	return values


class TestFixedFeeBilling(unittest.TestCase):
	def test_only_partner_or_system_manager_can_change_readiness(self):
		case = Mock(
			billing_type="Fixed Fee",
			payment_structure="Upfront",
			fixed_fee_ready_to_bill=1,
			fixed_fee_legal_bill=None,
			total_fee=5000,
		)
		case.is_new.return_value = False
		case.has_value_changed.return_value = True

		with patch.object(case_module.frappe, "get_roles", return_value=["Legal Associate"]):
			with self.assertRaises(frappe.PermissionError):
				Case.validate_fixed_fee_configuration(case)

	def test_ready_fixed_fee_requires_positive_amount(self):
		case = Mock(
			billing_type="Fixed Fee",
			payment_structure="Upfront",
			fixed_fee_ready_to_bill=1,
			fixed_fee_legal_bill=None,
			total_fee=0,
		)
		case.is_new.return_value = False
		case.has_value_changed.return_value = True

		with patch.object(case_module.frappe, "get_roles", return_value=["Legal Partner"]):
			with self.assertRaises(frappe.ValidationError):
				Case.validate_fixed_fee_configuration(case)

	def test_fixed_fee_invoice_requires_partner_readiness(self):
		case = _fixed_fee_case(fixed_fee_ready_to_bill=0)

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_fixed_fee_invoice(case.name)

	def test_fixed_fee_invoice_uses_agreed_amount_and_source_key(self):
		case = _fixed_fee_case()
		invoice = frappe._dict(name="TBeST/INV/001/2027", line_items=[])
		invoice.append = lambda _fieldname, values: invoice.line_items.append(frappe._dict(values))
		invoice.save = Mock()
		fake_db = Mock()

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module.frappe, "new_doc", return_value=invoice),
			patch.object(case_module, "_check_case_invoice_permission"),
			patch.object(case_module, "ensure_billing_source_is_available"),
			patch.object(case_module, "_get_or_create_fixed_fee_service_item", return_value="Fixed Fee"),
			patch.object(case_module, "today", return_value="2026-08-08"),
		):
			invoice_name = create_fixed_fee_invoice(case.name)

		self.assertEqual(invoice_name, invoice.name)
		self.assertEqual(invoice.customer, case.client)
		self.assertEqual(invoice.currency, case.currency)
		self.assertEqual(invoice.billing_source_type, "Fixed Fee")
		self.assertEqual(invoice.billing_source_reference, case.name)
		self.assertEqual(invoice.line_items[0].service, "Fixed Fee")
		self.assertEqual(invoice.line_items[0].rate, 5000)
		self.assertEqual(invoice.line_items[0].amount, 5000)
		invoice.save.assert_called_once_with()
		fake_db.set_value.assert_called_once_with(
			"Case",
			case.name,
			"fixed_fee_legal_bill",
			invoice.name,
			update_modified=False,
		)

	def test_existing_fixed_fee_invoice_is_rejected(self):
		case = _fixed_fee_case(fixed_fee_legal_bill="TBeST/INV/001/2027")

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_fixed_fee_invoice(case.name)

	def test_success_fee_amount_is_calculated_server_side(self):
		case = _success_fee_case(
			success_fee_percentage=12.5,
			success_fee_condition_met=0,
		)
		case.is_new = lambda: False
		case.has_value_changed = lambda _fieldname: False
		case.get_doc_before_save = lambda: None

		with patch.object(case_module, "flt", side_effect=_test_flt):
			Case.validate_success_fee_configuration(case)

		self.assertEqual(case.success_fee_amount, 2500)

	def test_only_partner_or_system_manager_can_confirm_success(self):
		case = Mock(
			billing_type="Fixed Fee",
			has_success_fee=1,
			success_fee_base=20000,
			success_fee_percentage=10,
			success_fee_condition_met=1,
			success_fee_legal_bill=None,
		)
		case.is_new.return_value = False
		case.has_value_changed.return_value = True

		with patch.object(case_module.frappe, "get_roles", return_value=["Legal Associate"]):
			with self.assertRaises(frappe.PermissionError):
				Case.validate_success_fee_configuration(case)

	def test_success_fee_invoice_requires_confirmation(self):
		case = _success_fee_case(success_fee_condition_met=0)

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_success_fee_invoice(case.name)

	def test_success_fee_creates_separate_calculated_invoice(self):
		case = _success_fee_case()
		invoice = frappe._dict(name="TBeST/INV/002/2027", line_items=[])
		invoice.append = lambda _fieldname, values: invoice.line_items.append(frappe._dict(values))
		invoice.save = Mock()
		fake_db = Mock()

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module.frappe, "new_doc", return_value=invoice),
			patch.object(case_module, "_check_case_invoice_permission"),
			patch.object(case_module, "ensure_billing_source_is_available"),
			patch.object(
				case_module, "_get_or_create_success_fee_service_item", return_value="Success Fee"
			),
			patch.object(case_module, "today", return_value="2026-08-08"),
			patch.object(case_module, "flt", side_effect=_test_flt),
		):
			invoice_name = create_success_fee_invoice(case.name)

		self.assertEqual(invoice_name, invoice.name)
		self.assertEqual(invoice.billing_source_type, "Success Fee")
		self.assertEqual(invoice.billing_source_reference, case.name)
		self.assertEqual(invoice.line_items[0].rate, 2000)
		self.assertEqual(invoice.line_items[0].amount, 2000)
		self.assertIn("10% of USD 20,000.00", invoice.line_items[0].description)
		fake_db.set_value.assert_called_once_with(
			"Case",
			case.name,
			"success_fee_legal_bill",
			invoice.name,
			update_modified=False,
		)

	def test_existing_success_fee_invoice_is_rejected(self):
		case = _success_fee_case(success_fee_legal_bill="TBeST/INV/002/2027")

		with (
			patch.object(case_module, "_lock_case"),
			patch.object(case_module.frappe, "get_doc", return_value=case),
			patch.object(case_module, "_check_case_invoice_permission"),
		):
			with self.assertRaises(frappe.ValidationError):
				create_success_fee_invoice(case.name)


if __name__ == "__main__":
	unittest.main()
