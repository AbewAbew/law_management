# 14. Creating and Managing Legal Bills and Invoices

[Back to the table of contents](README.md) | [Legal Bills](https://lpms.tbestlaw.com/app/legal-bill/) | [New Legal Bill](https://lpms.tbestlaw.com/app/legal-bill/new-legal-bill)

## Access and Creation

System Manager, Legal Partner, Legal Finance, and HR Manager can create and edit Legal Bills. Create from a Case when possible so reference, Customer, currency, and calculated items carry over. IP stage buttons also create Legal Bills. A manual bill requires careful entry of Reference DocType and Case Reference.

## Invoice Number

Names use `TBeST/INV/001/2027` through `TBeST/INV/999/2027`. The sequence resets to 001 for each Ethiopian fiscal invoice year. LPMS converts the Bill Date to the Ethiopian calendar: Sene 30 closes the current sequence and Hamle 1 starts the next sequence at 001. The displayed year is the Gregorian year in which that fiscal period ends.

For example, Sene 30, 2018 E.C. (`2026-07-07`) remains in invoice year `2026`. Hamle 1, 2018 E.C. (`2026-07-08`) starts invoice year `2027`. Existing invoices keep their assigned numbers; the rule applies when a new Legal Bill receives its number on first save.

The number is assigned on first save. Do not manually rename issued invoices or reuse cancelled numbers.

## Recipient Details

Select Customer. LPMS fills Customer Name, primary Billing Address, primary Attention Contact, Attention To, and Attention Email. The selectable addresses and contacts are filtered to the Customer. Correct the Customer/Contact/Address master rather than repeatedly typing invoice-only data.

Finance Contacts is a multi-select list. On a new bill it is filled with every active enabled User linked to an Employee in Accounts Department plus every enabled Legal Finance user (for example the HR/Office Manager); add or remove people per bill. Everyone listed receives the 15-day reminder. Escalation Contacts accepts one or more enabled Legal Partner Users only.

## Dates, Currency, and Items

Bill Date and Posting Time are required. Due Date is automatically forced to Bill Date plus 15 days. Currency is USD or ETB, with USD default. For USD, LPMS fetches a USD-to-ETB conversion rate for internal ETB equivalent; verify it before sending.

For each item select Service, check Description, Quantity, Amount, and currency. On the current manual form, Amount is the primary editable line value and Rate is synchronized/read-only; Quantity is informational for many manually entered lump-sum items. Automated hourly lines correctly carry quantity, rate, and calculated amount.

## VAT and Totals

Select **Apply VAT** when VAT applies. Default VAT Rate is 15%, but Finance must verify the applicable tax treatment. LPMS calculates Subtotal, VAT Amount, Grand Total, ETB equivalents, and Amount in Words.

## Wire Transfer Details

Select Receiving Bank; account details follow invoice currency.

| Bank | USD | ETB |
|---|---|---|
| Awash Bank | 021141025627100 | 013041025627100 |
| Sinqee Bank | 2051130081315 | 1051130080113 |

Awash also fills AWASH BANK S.C, Millennium Akababi, SWIFT `AWINETAA XXX`, holder TBeST Law LLP, and TIN `0081829025`. Sinqee branch and SWIFT are currently blank pending confirmed information. Never invent or manually guess missing bank details.

## Print and Send

1. Select **Professional Legal Bill** or the approved Legal Bill Print Format.
2. Confirm Letter Head, Print Heading, Language, signatory name/title, and Group Same Items.
3. Preview the print.
4. Compare recipient, reference, dates, currency, item amounts, VAT, total, bank account, and signatory to the engagement and supporting records.
5. Generate PDF.
6. Use **Send Invoice Email** or the approved email process.
7. Attach the final issued invoice in Invoice File when required.

## Status and Overdue Automation

Statuses are Unpaid, Reminder Sent, Escalated, and Paid. Daily automation:

- 15 days after Bill Date: changes Unpaid to Reminder Sent and asks every listed Finance Contact to remind the client;
- 30 days after Bill Date: changes Unpaid/Reminder Sent to Escalated and asks all selected Partner escalation contacts to send an escalated reminder to the client.

Mark as Paid only after payment is verified. Paid forms become read-only in the Desk.

## Corrections and Deletion

Correct a draft before sending. For an issued incorrect invoice, follow the firm's cancellation/reissue policy; Legal Bill does not have a submitted accounting lifecycle by default. Deleting an hourly Legal Bill clears the linked Time Logs so they can be invoiced again. Deletion should be rare, authorized, and documented.

## Final Checklist

- [ ] Customer, address, attention name/email, and reference are correct.
- [ ] Invoice number and fiscal invoice year are correct.
- [ ] Bill/Due dates and currency are correct.
- [ ] Services, descriptions, amounts, conversion, VAT, and words agree.
- [ ] Finance and escalation contacts are correct.
- [ ] Bank account matches bank and currency; blank Sinqee details are not invented.
- [ ] Print/PDF and signatory were reviewed.
- [ ] Final file and delivery are recorded.

[Next: Billing Procedures](15-billing-procedures.md)
