"""One-off import of past (paper) invoices as Legal Bills.

The data is NOT kept in this repository (client details). It is a folder with:
  invoices.json   list of invoices, prepared from the scanned PDFs and checked by Finance
  pdf/<file>.pdf  the scanned page of each invoice (attached to its bill)

Usage (preview first; nothing is saved unless dry_run=0):
  bench --site <site> execute law_management.law_management.past_invoice_import.run \
      --kwargs "{'folder': '/path/to/past_invoices', 'dry_run': 1}"

Each bill:
  - keeps its original invoice number, date, Attn, address, bank account and signer as printed;
  - gets status "To Confirm", so no reminder/escalation email is ever sent until Finance
    clicks Paid / Not paid on the bill;
  - is skipped if a bill with that number already exists (safe to run again).
Each invoice uses the client Finance already entered ("customer" in the data, or the same
name); otherwise a client is created with only its name and type. The Attn person, email
and address printed on the invoice are kept on the bill itself, not added to the client.
"""

import json
import os
import re

import frappe
from frappe.utils import flt

SERVICE_ITEM = "Legal Services"
SERIES_PREFIX = "TBeST/INV"

def run(folder, dry_run=1):
	dry_run = int(dry_run)
	invoices = json.load(open(os.path.join(folder, "invoices.json"), encoding="utf-8"))
	report = {"created": [], "skipped": [], "customers": [], "errors": [], "warnings": [], "matched": set()}

	frappe.flags.mute_emails = True
	try:
		_ensure_prerequisites()
		for inv in invoices:
			try:
				_import_invoice(inv, folder, report)
			except Exception as e:
				report["errors"].append(f"{inv['name']}: {e}")
		_update_series(invoices)
	finally:
		frappe.flags.mute_emails = False

	if report["errors"] or dry_run:
		frappe.db.rollback()
	else:
		frappe.db.commit()

	_print_report(report, dry_run, invoices)
	report["matched"] -= set(report["customers"])
	return {k: len(v) for k, v in report.items()}


def _ensure_prerequisites():
	for code in ("USD", "ETB", "GBP"):
		if frappe.db.exists("Currency", code) and not frappe.db.get_value("Currency", code, "enabled"):
			frappe.db.set_value("Currency", code, "enabled", 1)
	if not frappe.db.exists("Legal Service Item", SERVICE_ITEM):
		frappe.get_doc({"doctype": "Legal Service Item", "service_name": SERVICE_ITEM}).insert(
			ignore_permissions=True
		)


def _import_invoice(inv, folder, report):
	if frappe.db.exists("Legal Bill", inv["name"]):
		report["skipped"].append(inv["name"])
		return

	customer = _get_or_create_customer(inv, report)

	bill = frappe.new_doc("Legal Bill")
	bill.flags.keep_printed_details = True
	bill.update(
		{
			"customer": customer,
			"customer_name": inv["customer_name"],
			"billing_address_display": inv["customer_address_display"],
			"attention_to": inv["attention_name"],
			"attention_email": inv["attention_email"],
			"bill_date": inv["date"],
			"posting_time": "09:00:00",
			"currency": inv["currency"],
			"conversion_rate": 1,
			"apply_vat": 1 if inv["vat"] else 0,
			"vat_rate": 15,
			"status": "To Confirm",
			"receiving_bank": inv["receiving_bank"],
			"bank_account_number": inv["bank_account_number"],
			"bank_name_and_address": inv["bank_name"],
			"bank_branch": inv["bank_branch"],
			"signatory_name": inv["signatory_name"],
			"signatory_title": inv["signatory_title"],
		}
	)
	for line in inv["lines"]:
		bill.append(
			"items",
			{"service": SERVICE_ITEM, "description": line["description"], "qty": 1, "amount": line["amount"]},
		)
	bill.insert(ignore_permissions=True, set_name=inv["name"])

	printed_total = flt(inv["total"], 2)
	difference = round(flt(bill.grand_total, 2) - printed_total, 2)
	if abs(difference) > 0.011:
		raise ValueError(f"total {bill.grand_total} does not match printed {printed_total}")
	if difference:
		report["warnings"].append(
			f"{inv['name']}: system total {bill.grand_total:,.2f} vs printed {printed_total:,.2f} (VAT rounding)"
		)
	if bill.name != inv["name"]:
		raise ValueError(f"saved as {bill.name}")

	if inv.get("pdf"):
		path = os.path.join(folder, "pdf", inv["pdf"])
		file_doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": inv["pdf"],
				"attached_to_doctype": "Legal Bill",
				"attached_to_name": bill.name,
				"attached_to_field": "invoice_file",
				"is_private": 1,
				"content": open(path, "rb").read(),
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("Legal Bill", bill.name, "invoice_file", file_doc.file_url, update_modified=False)

	note = inv.get("note") or ""
	if difference:
		note += (
			f" The system rounds the 15% VAT to the nearest cent, so its total ({bill.grand_total:,.2f})"
			f" differs by one cent from the paper ({printed_total:,.2f})."
		)
	if note.strip():
		bill.add_comment("Comment", note.strip())

	report["created"].append(f"{bill.name}  {inv['currency']} {bill.grand_total:,.2f}  {inv['customer_name']}")


def _get_or_create_customer(inv, report):
	"""Use the client Finance already entered; otherwise create one with name and type only."""
	mapped = inv.get("customer")
	if mapped:
		if not frappe.db.exists("Customer", mapped):
			raise ValueError(f"client '{mapped}' (matched for this invoice) does not exist")
		report["matched"].add(mapped)
		return mapped

	name = inv["customer_name"]
	existing = frappe.db.get_value("Customer", {"customer_name": name}) or (
		frappe.db.exists("Customer", name) and name
	)
	if existing:
		report["matched"].add(existing)
		return existing
	doc = frappe.get_doc(
		{"doctype": "Customer", "customer_name": name, "customer_type": inv.get("customer_type") or "Company"}
	).insert(ignore_permissions=True, ignore_mandatory=True)
	report["customers"].append(name)
	return doc.name


def _update_series(invoices):
	"""Next new bill continues after the highest imported number in each year."""
	highest = {}
	for inv in invoices:
		m = re.match(rf"{re.escape(SERIES_PREFIX)}/(\d+)[A-Z]?/(\d{{4}})$", inv["name"])
		if m:
			n, year = int(m.group(1)), m.group(2)
			highest[year] = max(highest.get(year, 0), n)
	for year, n in highest.items():
		key = f"{SERIES_PREFIX}/{year}/"
		current = frappe.db.get_value("Series", key, "current", order_by="name")
		if current is None:
			frappe.db.sql("insert into `tabSeries` (name, current) values (%s, %s)", (key, n))
		elif int(current) < n:
			frappe.db.sql("update `tabSeries` set current = %s where name = %s", (n, key))


def _print_report(report, dry_run, invoices):
	print("=" * 70)
	print("PREVIEW ONLY - nothing saved" if dry_run else "IMPORT")
	if report["errors"]:
		print("ERRORS - nothing saved:")
		for e in report["errors"]:
			print("  ", e)
	for w in report["warnings"]:
		print("WARNING:", w)
	print(f"Invoices in file: {len(invoices)}")
	print(f"Bills {'to create' if dry_run else 'created'}: {len(report['created'])}")
	print(f"Skipped (already exist): {len(report['skipped'])} {report['skipped']}")
	existing = report["matched"] - set(report["customers"])
	print(f"Existing clients used: {len(existing)} {sorted(existing)}")
	print(f"New clients (name + type only): {len(report['customers'])} {report['customers']}")
	totals = {}
	for inv in invoices:
		if inv["name"] not in report["skipped"]:
			totals[inv["currency"]] = totals.get(inv["currency"], 0) + flt(inv["total"], 2)
	print("Totals:", {k: f"{v:,.2f}" for k, v in totals.items()})
	for line in report["created"]:
		print("  ", line)
	print("=" * 70)


# Past bills whose printed engagement reference matches a Case (and the same client),
# confirmed with Finance on 2026-12-25. Bills whose Case sits under a duplicate client
# record (017, 020, 035, 048, 051, 066) are left unlinked until the clients are cleaned up.
CASE_LINKS = {
	"TBeST/INV/002/2027": ("CASE-2026-00039", "TBeST/EL/014/2026"),
	"TBeST/INV/010/2027": ("CASE-2026-00020", "TBeST/ELR/009/2026"),
	"TBeST/INV/013/2027": ("CASE-2026-00012", "TBeST/ELR/002/2026"),
	"TBeST/INV/016/2027": ("CASE-2026-00008", "TBeST/EL/002/2026"),
	"TBeST/INV/018/2027": ("CASE-2026-00049", "TBeST/EL/020/2026"),
	"TBeST/INV/021/2027": ("CASE-2026-00027", "TBeST/EL/004/2026"),
	"TBeST/INV/023/2027": ("CASE-2026-00012", "TBeST/ELR/002/2026"),
	"TBeST/INV/026/2027": ("CASE-2026-00011", "TBeST/ELR/001/2026"),
	"TBeST/INV/027/2027": ("CASE-2026-00053", "TBeST/EL/025/2026"),
	"TBeST/INV/032/2027": ("CASE-2026-00012", "TBeST/ELR/002/2026"),
	"TBeST/INV/037/2027": ("CASE-2026-00045", "TBeST/EL/029/2026"),
	"TBeST/INV/038/2027": ("CASE-2026-00022", "TBeST/ELR/011/2026"),
	"TBeST/INV/039/2027": ("CASE-2026-00023", "TBeST/ELR/012/2026"),
	"TBeST/INV/040/2027": ("CASE-2026-00017", "TBeST/ELR/006/2026"),
	"TBeST/INV/042/2027": ("CASE-2026-00021", "TBeST/ELR/010/2026"),
	"TBeST/INV/045/2027": ("CASE-2026-00013", "TBeST/ELR/003/2026"),
	"TBeST/INV/047/2027": ("CASE-2026-00046", "TBeST/EL/028/2026"),
	"TBeST/INV/054/2027": ("CASE-2026-00034", "TBeST/EL/012/2026"),
	"TBeST/INV/060/2027": ("CASE-2026-00024", "TBeST/ELR/013/2026"),
	"TBeST/INV/061/2027": ("CASE-2026-00012", "TBeST/ELR/002/2026"),
	"TBeST/INV/062/2027": ("CASE-2026-00038", "TBeST/EL/013/2026"),
	"TBeST/INV/065/2027": ("CASE-2026-00031", "TBeST/EL/008/2026"),
	"TBeST/INV/071/2027": ("CASE-2026-00012", "TBeST/ELR/002/2026"),
	"TBeST/INV/080/2027": ("CASE-2026-00048", "TBeST/EL/021/2026"),
	"TBeST/INV/082/2027": ("CASE-2026-00026", "TBeST/ELR/016/2026"),
	"TBeST/INV/087/2027": ("CASE-2026-00035", "TBeST/EL/035/2026"),
}


def link_cases(dry_run=1):
	"""Fill Case Reference on the confirmed past bills. Only empty Case References are
	filled, and only when the Case still has the expected reference number and the same
	client as the bill. Preview by default.

	bench --site <site> execute law_management.law_management.past_invoice_import.link_cases --kwargs "{'dry_run': 1}"
	"""
	dry_run = int(dry_run)
	linked, skipped = [], []
	for bill_name, (case_name, reference) in CASE_LINKS.items():
		bill = frappe.db.get_value(
			"Legal Bill", bill_name, ["customer", "case_reference"], as_dict=True
		)
		case = frappe.db.get_value("Case", case_name, ["reference_number", "client"], as_dict=True)
		if not bill or not case:
			skipped.append(f"{bill_name}: {'bill' if not bill else 'case ' + case_name} not found")
		elif bill.case_reference:
			skipped.append(f"{bill_name}: already linked to {bill.case_reference}")
		elif case.reference_number != reference:
			skipped.append(f"{bill_name}: {case_name} reference is now {case.reference_number}")
		elif case.client != bill.customer and case.client.replace(" - 1", "") != bill.customer:
			skipped.append(f"{bill_name}: {case_name} client {case.client} vs bill {bill.customer}")
		else:
			frappe.db.set_value(
				"Legal Bill",
				bill_name,
				{"reference_doctype": "Case", "case_reference": case_name},
				update_modified=False,
			)
			linked.append(f"{bill_name} -> {reference} ({case.client})")

	if dry_run:
		frappe.db.rollback()
	else:
		frappe.db.commit()
	print("PREVIEW ONLY - nothing saved" if dry_run else "LINKED")
	print(f"{'To link' if dry_run else 'Linked'}: {len(linked)}")
	for line in linked:
		print("  ", line)
	print(f"Skipped: {len(skipped)}")
	for line in skipped:
		print("  ", line)
	return {"linked": len(linked), "skipped": len(skipped)}
