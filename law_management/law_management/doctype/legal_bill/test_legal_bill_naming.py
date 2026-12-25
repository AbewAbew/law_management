import unittest
from datetime import date
from unittest.mock import Mock, patch

import frappe

from law_management.ethiopian_calendar import (
	ethiopian_to_gregorian,
	gregorian_to_ethiopian,
)
from law_management.law_management.doctype.legal_bill import legal_bill
from law_management.law_management.doctype.legal_bill.legal_bill import (
	DEFAULT_CURRENCY,
	DEFAULT_RECEIVING_BANK,
	DEFAULT_VAT_RATE,
	LegalBill,
	_format_invoice_name,
	_generate_invoice_name,
	_get_customer_invoice_details,
	_get_invoice_series_key,
	_get_invoice_year,
	_get_wire_account_details,
	build_billing_source_key,
	ensure_billing_source_is_available,
	set_billing_source,
)
from law_management.law_management.patches.v1_0.backfill_generated_invoice_sources import (
	_get_case_billing_source,
)


def _test_flt(value, precision=None):
	number = float(value or 0)
	return round(number, precision) if precision is not None else number


class TestLegalBillNaming(unittest.TestCase):
	def test_finance_reminder_starts_on_day_15(self):
		bill = Mock(status="Unpaid", bill_date="2026-01-01", payment_confirmed_on=None)

		with patch.object(legal_bill, "nowdate", return_value="2026-01-15"):
			LegalBill.check_overdue_on_save(bill)

		self.assertEqual(bill.status, "Unpaid")
		bill.send_reminder_email.assert_not_called()

		with patch.object(legal_bill, "nowdate", return_value="2026-01-16"):
			LegalBill.check_overdue_on_save(bill)

		self.assertEqual(bill.status, "Reminder Sent")
		bill.send_reminder_email.assert_called_once_with()
		bill.notify_partners.assert_not_called()

	def test_finance_reminder_goes_only_to_listed_finance_contacts(self):
		finance_contacts = [
			frappe._dict(user="beza@example.com"),
			frappe._dict(user="menen@example.com"),
			frappe._dict(user="Administrator"),
		]

		def fake_get_all(doctype, filters=None, fields=None, pluck=None):
			self.assertEqual(doctype, "User")
			self.assertEqual(filters["enabled"], 1)
			self.assertEqual(filters["name"][1], ["beza@example.com", "menen@example.com"])
			return ["menen@example.com", "beza@example.com"]

		with patch.object(legal_bill.frappe, "get_all", side_effect=fake_get_all):
			recipients = legal_bill._get_finance_reminder_recipients(finance_contacts)

		self.assertEqual(recipients, ["beza@example.com", "menen@example.com"])

	def test_finance_reminder_has_no_recipients_without_contacts(self):
		self.assertEqual(legal_bill._get_finance_reminder_recipients([]), [])

	def test_default_finance_contacts_include_accounts_and_legal_finance_users(self):
		with (
			patch.object(
				legal_bill,
				"_get_accounts_department_user_rows",
				return_value=[("beza@example.com", "Beza")],
			),
			patch.object(
				legal_bill,
				"_get_legal_finance_role_users",
				return_value=["beza@example.com", "menen@example.com"],
			),
		):
			self.assertEqual(
				legal_bill.get_default_finance_contact_users(),
				["beza@example.com", "menen@example.com"],
			)

	def test_new_bill_is_filled_with_default_finance_contacts(self):
		bill = Mock(finance_contact=[])

		with patch.object(
			legal_bill,
			"get_default_finance_contact_users",
			return_value=["beza@example.com", "menen@example.com"],
		):
			LegalBill.before_insert(bill)

		bill.append.assert_any_call("finance_contact", {"user": "beza@example.com"})
		bill.append.assert_any_call("finance_contact", {"user": "menen@example.com"})

	def test_disabled_finance_contact_is_rejected(self):
		bill = frappe._dict(finance_contact=[frappe._dict(user="old@example.com")])

		with (
			patch.object(legal_bill, "_is_enabled_user", return_value=False),
			patch.object(legal_bill.frappe, "throw", side_effect=Exception("blocked")) as throw,
		):
			with self.assertRaises(Exception):
				LegalBill.validate_finance_contacts(bill)

		self.assertIn("old@example.com", throw.call_args.args[0])

	def test_finance_reminder_sends_one_email_to_all_recipients(self):
		bill = frappe._dict(
			name="INV-001",
			customer="Client A",
			doctype="Legal Bill",
			finance_contact=[frappe._dict(user="beza@example.com"), frappe._dict(user="menen@example.com")],
		)
		recipients = ["beza@example.com", "menen@example.com"]

		with (
			patch.object(legal_bill, "_get_finance_reminder_recipients", return_value=recipients),
			patch.object(legal_bill.frappe, "db", Mock(get_value=Mock(return_value="notify@example.com"))),
			patch.object(legal_bill.frappe, "sendmail") as sendmail,
		):
			LegalBill.send_reminder_email(bill)

		sendmail.assert_called_once()
		self.assertEqual(sendmail.call_args.kwargs["recipients"], recipients)

	def test_finance_reminder_skips_when_no_recipients(self):
		bill = frappe._dict(name="INV-001", finance_contact=[])

		with (
			patch.object(legal_bill, "_get_finance_reminder_recipients", return_value=[]),
			patch.object(legal_bill.frappe, "sendmail") as sendmail,
		):
			LegalBill.send_reminder_email(bill)

		sendmail.assert_not_called()

	def test_partner_escalation_starts_on_day_30(self):
		bill = Mock(status="Reminder Sent", bill_date="2026-01-01", payment_confirmed_on=None)

		with patch.object(legal_bill, "nowdate", return_value="2026-01-30"):
			LegalBill.check_overdue_on_save(bill)

		self.assertEqual(bill.status, "Reminder Sent")
		bill.notify_partners.assert_not_called()

		with patch.object(legal_bill, "nowdate", return_value="2026-01-31"):
			LegalBill.check_overdue_on_save(bill)

		self.assertEqual(bill.status, "Escalated")
		bill.notify_partners.assert_called_once_with()

	def test_scheduler_continues_after_one_bill_fails(self):
		bill_rows = [frappe._dict(name="INV-BAD"), frappe._dict(name="INV-OK")]
		fake_db = Mock()

		with (
			patch.object(legal_bill.frappe, "get_all", return_value=bill_rows),
			patch.object(legal_bill.frappe, "db", fake_db),
			patch.object(legal_bill.frappe, "log_error") as log_error,
			patch.object(
				legal_bill,
				"_apply_collection_action",
				side_effect=[Exception("disabled contact"), None],
			) as apply_action,
		):
			legal_bill.check_automation_rules()

		self.assertEqual(apply_action.call_count, 2)
		fake_db.rollback.assert_called_once_with()
		log_error.assert_called_once()

	def test_scheduler_sends_finance_reminder_on_day_15(self):
		bill = Mock(status="Unpaid", bill_date="2026-01-01", payment_confirmed_on=None)
		bill_data = frappe._dict(name="INV-001")

		with (
			patch.object(legal_bill, "nowdate", return_value="2026-01-16"),
			patch.object(legal_bill.frappe, "get_all", return_value=[bill_data]),
			patch.object(legal_bill.frappe, "get_doc", return_value=bill),
			patch.object(legal_bill.frappe, "db", Mock()),
		):
			legal_bill.check_automation_rules()

		self.assertEqual(bill.status, "Reminder Sent")
		bill.save.assert_called_once_with(ignore_permissions=True)
		bill.send_reminder_email.assert_called_once_with()
		bill.notify_partners.assert_not_called()

	def test_scheduler_escalates_partners_on_day_30(self):
		bill = Mock(status="Reminder Sent", bill_date="2026-01-01", payment_confirmed_on=None)
		bill_data = frappe._dict(name="INV-001")

		with (
			patch.object(legal_bill, "nowdate", return_value="2026-01-31"),
			patch.object(legal_bill.frappe, "get_all", return_value=[bill_data]),
			patch.object(legal_bill.frappe, "get_doc", return_value=bill),
			patch.object(legal_bill.frappe, "db", Mock()),
		):
			legal_bill.check_automation_rules()

		self.assertEqual(bill.status, "Escalated")
		bill.save.assert_called_once_with(ignore_permissions=True)
		bill.notify_partners.assert_called_once_with()
		bill.send_reminder_email.assert_not_called()

	def test_manual_case_invoice_does_not_require_generated_source(self):
		bill = frappe._dict(
			reference_doctype="Case",
			case_reference="CASE-001",
			billing_source_type=None,
			billing_source_reference=None,
			billing_source_key=None,
		)

		LegalBill.validate_billing_source(bill)

		self.assertIsNone(bill.billing_source_key)

	def test_case_invoice_backfill_recognizes_generated_descriptions(self):
		self.assertEqual(
			_get_case_billing_source(
				[frappe._dict(description="Retainer Fee for Period 1 (2026-01-01 - 2026-03-31)")]
			),
			("Retainer Schedule", "Period 1"),
		)
		self.assertEqual(
			_get_case_billing_source([frappe._dict(description="Milestone Payment: Judgment")]),
			("Case Milestone", "Judgment"),
		)
		self.assertEqual(
			_get_case_billing_source([frappe._dict(description="General legal services")]),
			(None, None),
		)

	def test_billing_source_key_is_stable(self):
		self.assertEqual(
			build_billing_source_key("Retainer Schedule", "Case", "CASE-001", "ROW-001"),
			"Retainer Schedule|Case|CASE-001|ROW-001",
		)

	def test_set_billing_source_populates_audit_fields(self):
		bill = frappe._dict()

		set_billing_source(bill, "Case Milestone", "Case", "CASE-001", "ROW-002")

		self.assertEqual(bill.billing_source_type, "Case Milestone")
		self.assertEqual(bill.billing_source_reference, "ROW-002")
		self.assertEqual(bill.billing_source_key, "Case Milestone|Case|CASE-001|ROW-002")

	def test_existing_billing_source_is_rejected(self):
		fake_db = Mock()
		fake_db.get_value.return_value = "TBeST/INV/001/2027"

		with (
			patch.object(frappe.local, "db", fake_db, create=True),
			patch.object(
				legal_bill.frappe,
				"throw",
				side_effect=frappe.ValidationError("already exists"),
			),
		):
			with self.assertRaises(frappe.ValidationError):
				ensure_billing_source_is_available("Case Milestone|Case|CASE-001|ROW-002")

	def test_invoice_name_uses_requested_format(self):
		self.assertEqual(_format_invoice_name("2026", "001"), "TBeST/INV/001/2026")

	def test_invoice_year_uses_ethiopian_fiscal_year_boundary(self):
		self.assertEqual(_get_invoice_year("2026-07-07"), "2026")
		self.assertEqual(_get_invoice_year("2026-07-08"), "2027")
		self.assertEqual(_get_invoice_year("2027-01-01"), "2027")
		self.assertEqual(_get_invoice_year("2027-07-07"), "2027")
		self.assertEqual(_get_invoice_year("2027-07-08"), "2028")

	def test_ethiopian_calendar_conversion_identifies_sene_30_and_hamle_1(self):
		self.assertEqual(gregorian_to_ethiopian(date(2026, 7, 7)), (2018, 10, 30))
		self.assertEqual(gregorian_to_ethiopian(date(2026, 7, 8)), (2018, 11, 1))
		self.assertEqual(ethiopian_to_gregorian(2018, 11, 1).isoformat(), "2026-07-08")

	def test_invoice_year_handles_gregorian_century_alignment_change(self):
		self.assertEqual(gregorian_to_ethiopian(date(2100, 7, 8)), (2092, 10, 30))
		self.assertEqual(gregorian_to_ethiopian(date(2100, 7, 9)), (2092, 11, 1))
		self.assertEqual(_get_invoice_year("2100-07-08"), "2100")
		self.assertEqual(_get_invoice_year("2100-07-09"), "2101")

	def test_invoice_series_key_includes_year_for_annual_reset(self):
		self.assertEqual(_get_invoice_series_key("2026"), "TBeST/INV/2026/")

	def test_invoice_series_lookup_uses_name_ordering(self):
		db = Mock()
		db.get_value.return_value = 0

		with (
			patch.dict(legal_bill.frappe.__dict__, {"db": db}),
			patch(
				"law_management.law_management.doctype.legal_bill.legal_bill.make_autoname",
				return_value="TBeST/INV/2026/001",
			),
		):
			self.assertEqual(_generate_invoice_name("2026"), "TBeST/INV/001/2026")

		db.get_value.assert_called_once_with(
			"Series", "TBeST/INV/2026/", "current", order_by="name", for_update=True
		)

	def test_autoname_sets_invoice_number_from_bill_date_fiscal_year(self):
		bill = frappe._dict(bill_date="2026-07-08")

		with patch(
			"law_management.law_management.doctype.legal_bill.legal_bill._generate_invoice_name",
			return_value="TBeST/INV/001/2027",
		) as generate_invoice_name:
			LegalBill.autoname(bill)

		generate_invoice_name.assert_called_once_with("2027")
		self.assertEqual(bill.name, "TBeST/INV/001/2027")

	def test_legal_bill_defaults_to_usd(self):
		bill = frappe._dict(currency=None, conversion_rate=None, vat_rate=None)

		LegalBill.set_default_currency(bill)

		self.assertEqual(bill.currency, DEFAULT_CURRENCY)
		self.assertEqual(bill.conversion_rate, 1.0)
		self.assertEqual(bill.vat_rate, DEFAULT_VAT_RATE)

	def test_customer_invoice_details_use_primary_address_and_contact(self):
		customer = frappe._dict(
			customer_name="Acme PLC",
			customer_primary_address="Acme-Billing",
			primary_address="Fallback address",
			customer_primary_contact="CONTACT-001",
			email_id="accounts@acme.test",
		)
		contact = frappe._dict(full_name="Almaz Tesfaye", email_id="almaz@acme.test")
		db = Mock()
		db.get_value.return_value = customer

		with (
			patch.dict(legal_bill.frappe.__dict__, {"db": db}),
			patch.object(legal_bill, "get_address_display", return_value="Addis Ababa<br>Ethiopia"),
			patch.object(legal_bill.frappe, "get_cached_doc", return_value=contact),
		):
			details = _get_customer_invoice_details("CUST-001")

		self.assertEqual(details["customer_name"], "Acme PLC")
		self.assertEqual(details["billing_address"], "Acme-Billing")
		self.assertEqual(details["billing_address_display"], "Addis Ababa<br>Ethiopia")
		self.assertEqual(details["attention_to"], "Almaz Tesfaye")
		self.assertEqual(details["attention_email"], "almaz@acme.test")

	def test_wire_account_follows_bank_and_currency(self):
		awash_usd = _get_wire_account_details("Awash Bank", "USD")
		self.assertEqual(awash_usd["bank_account_name"], "TBeST Law USD Account")
		self.assertEqual(awash_usd["bank_account_number"], "021141025627100")

		awash_etb = _get_wire_account_details("Awash Bank", "ETB")
		self.assertEqual(awash_etb["bank_account_name"], "TBeST Law Birr Account")
		self.assertEqual(awash_etb["bank_account_number"], "013041025627100")

		sinqee_usd = _get_wire_account_details("Sinqee Bank", "USD")
		self.assertEqual(sinqee_usd["bank_account_number"], "2051130081315")

		sinqee_etb = _get_wire_account_details("Sinqee Bank", "ETB")
		self.assertEqual(sinqee_etb["bank_account_number"], "1051130080113")

	def test_awash_wire_account_includes_invoice_details(self):
		details = _get_wire_account_details("Awash Bank", "ETB")

		self.assertEqual(details["bank_swift_code"], "AWINETAA XXX")
		self.assertEqual(details["bank_name_and_address"], "AWASH BANK S.C")
		self.assertEqual(details["bank_branch"], "Millennium Akababi")
		self.assertEqual(details["bank_account_holder"], "TBeST Law LLP")
		self.assertEqual(details["bank_account_holder_tin"], "0081829025")

	def test_legal_bill_sets_wire_account_details(self):
		bill = frappe._dict(
			is_new=lambda: True,
			receiving_bank=None,
			currency="USD",
			bank_account_name=None,
			bank_account_number=None,
			bank_name_and_address=None,
			bank_branch=None,
			bank_swift_code=None,
			bank_account_holder=None,
			bank_account_holder_tin=None,
		)

		LegalBill.set_wire_transfer_details(bill)

		self.assertEqual(bill.receiving_bank, DEFAULT_RECEIVING_BANK)
		self.assertEqual(bill.bank_account_name, "TBeST Law USD Account")
		self.assertEqual(bill.bank_account_number, "021141025627100")
		self.assertEqual(bill.bank_swift_code, "AWINETAA XXX")
		self.assertEqual(bill.bank_name_and_address, "AWASH BANK S.C")
		self.assertEqual(bill.bank_branch, "Millennium Akababi")
		self.assertEqual(bill.bank_account_holder, "TBeST Law LLP")
		self.assertEqual(bill.bank_account_holder_tin, "0081829025")

	def test_legal_bill_items_follow_invoice_currency(self):
		bill = frappe._dict(
			currency="USD",
			conversion_rate=1.0,
			items=[
				frappe._dict(currency="ETB", qty=1, rate=250, amount=250, etb_amount=None),
				frappe._dict(currency=None, qty=1, rate=100, amount=100, etb_amount=None),
			],
			apply_vat=1,
			vat_rate=15,
			subtotal=0,
			vat_amount=0,
			grand_total=0,
			in_words=None,
		)

		with (
			patch.object(legal_bill, "flt", side_effect=_test_flt),
			patch.object(legal_bill, "money_in_words", return_value="USD Four Hundred Two and Fifty Cents"),
		):
			LegalBill.set_item_currency_and_totals(bill)

		self.assertEqual([item.currency for item in bill.get("items")], ["USD", "USD"])
		self.assertEqual(bill.subtotal, 350)
		self.assertEqual(bill.vat_amount, 52.5)
		self.assertEqual(bill.grand_total, 402.5)

	def test_legal_bill_can_disable_vat(self):
		bill = frappe._dict(
			currency="USD",
			conversion_rate=1.0,
			items=[frappe._dict(currency="USD", qty=1, rate=100, amount=100, etb_amount=None)],
			apply_vat=0,
			vat_rate=15,
			subtotal=0,
			vat_amount=0,
			grand_total=0,
			in_words=None,
		)

		with (
			patch.object(legal_bill, "flt", side_effect=_test_flt),
			patch.object(legal_bill, "money_in_words", return_value="USD One Hundred only"),
		):
			LegalBill.set_item_currency_and_totals(bill)

		self.assertEqual(bill.subtotal, 100)
		self.assertEqual(bill.vat_amount, 0)
		self.assertEqual(bill.grand_total, 100)

	def test_deleting_hourly_invoice_releases_linked_time_logs(self):
		bill = frappe._dict(name="TBeST/INV/001/2019")
		fake_db = Mock()

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.sql.assert_called_once()
		self.assertIn("SET is_billed = 0, legal_bill = NULL", fake_db.sql.call_args.args[0])
		self.assertEqual(fake_db.sql.call_args.args[1], (bill.name,))

	def test_deleting_milestone_invoice_releases_milestone(self):
		bill = frappe._dict(
			name="TBeST/INV/001/2027",
			billing_source_type="Case Milestone",
			billing_source_reference="MILESTONE-ROW-001",
		)
		fake_db = Mock()
		fake_db.get_value.return_value = bill.name

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.set_value.assert_called_once_with(
			"Case Milestone",
			"MILESTONE-ROW-001",
			{"status": "Ready to Bill", "legal_bill": None},
			update_modified=False,
		)

	def test_deleting_old_duplicate_does_not_release_another_invoice_link(self):
		bill = frappe._dict(
			name="TBeST/INV/001/2027",
			billing_source_type="Case Milestone",
			billing_source_reference="MILESTONE-ROW-001",
		)
		fake_db = Mock()
		fake_db.get_value.return_value = "TBeST/INV/002/2027"

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.set_value.assert_not_called()

	def test_deleting_fixed_fee_invoice_allows_reissue(self):
		bill = frappe._dict(
			name="TBeST/INV/001/2027",
			billing_source_type="Fixed Fee",
			billing_source_reference="CASE-TEST-FIXED",
			case_reference="CASE-TEST-FIXED",
		)
		fake_db = Mock()
		fake_db.get_value.return_value = bill.name

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.set_value.assert_called_once_with(
			"Case",
			bill.case_reference,
			"fixed_fee_legal_bill",
			None,
			update_modified=False,
		)

	def test_deleting_success_fee_invoice_allows_reissue(self):
		bill = frappe._dict(
			name="TBeST/INV/002/2027",
			billing_source_type="Success Fee",
			billing_source_reference="CASE-TEST-FIXED",
			case_reference="CASE-TEST-FIXED",
		)
		fake_db = Mock()
		fake_db.get_value.return_value = bill.name

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.set_value.assert_called_once_with(
			"Case",
			bill.case_reference,
			"success_fee_legal_bill",
			None,
			update_modified=False,
		)

	def test_deleting_contingency_invoice_allows_reissue(self):
		bill = frappe._dict(
			name="TBeST/INV/003/2027",
			billing_source_type="Contingency Fee",
			billing_source_reference="CASE-TEST-CONTINGENCY",
			case_reference="CASE-TEST-CONTINGENCY",
		)
		fake_db = Mock()
		fake_db.get_value.return_value = bill.name

		with patch.object(frappe.local, "db", fake_db, create=True):
			LegalBill.on_trash(bill)

		fake_db.set_value.assert_called_once_with(
			"Case",
			bill.case_reference,
			"contingency_legal_bill",
			None,
			update_modified=False,
		)

	def test_to_confirm_bills_never_get_reminders(self):
		# Past bill imported months ago: no reminder or escalation until Finance decides.
		self.assertIsNone(legal_bill._get_collection_action("To Confirm", "2026-07-13", "2026-12-25"))

	def test_reminders_count_from_finance_confirmation_date(self):
		bill = Mock(status="Unpaid", bill_date="2026-07-13", payment_confirmed_on="2026-12-25")

		with patch.object(legal_bill, "nowdate", return_value="2027-01-08"):
			LegalBill.check_overdue_on_save(bill)
		self.assertEqual(bill.status, "Unpaid")
		bill.notify_partners.assert_not_called()

		with patch.object(legal_bill, "nowdate", return_value="2027-01-09"):
			LegalBill.check_overdue_on_save(bill)
		self.assertEqual(bill.status, "Reminder Sent")
		bill.notify_partners.assert_not_called()

	def test_edited_bank_details_are_kept_on_new_bill(self):
		bill = frappe._dict(
			is_new=lambda: True,
			receiving_bank="Awash Bank",
			currency="USD",
			bank_account_name=None,
			bank_account_number="013201025627101",
			bank_name_and_address=None,
			bank_branch="Millennium Akababi Branch",
			bank_swift_code=None,
			bank_account_holder=None,
			bank_account_holder_tin=None,
		)
		LegalBill.set_wire_transfer_details(bill)
		self.assertEqual(bill.bank_account_number, "013201025627101")
		self.assertEqual(bill.bank_branch, "Millennium Akababi Branch")
		self.assertEqual(bill.bank_swift_code, "AWINETAA XXX")

	def test_signatory_title_follows_partner(self):
		bill = frappe._dict(signatory_name="Sisay Habte", signatory_title=None)
		LegalBill.set_signatory_title(bill)
		self.assertEqual(bill.signatory_title, "Partner")

