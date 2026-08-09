# 17. Creating and Managing IP Cases

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/) | [New IP Case](https://lpms.tbestlaw.com/app/ip-case/new-ip-case)

## Create the Case

1. Open [New IP Case](https://lpms.tbestlaw.com/app/ip-case/new-ip-case).
2. Select Case Type: New Trademark, Trademark Renewal, Recordals, or Disputes & Surrenders.
3. Select Case Origin where applicable: National, International, or Internal.
4. Select Currency; USD is default and USD/ETB are supported.
5. Add Initiation Documents: Instruction, Power of Attorney, or Other.
6. Select Trademark Owner and Firm Name/Payer Customer.
7. Select Case Lead from enabled IP Manager/IP Staff Users.
8. Enter Contact Person, Firm and Client Reference Numbers, trademark data, and notes.
9. Complete the stage-specific sections.
10. Save and review the `TBeST/{code}/{YY}/{#####}` ID.

## Core Fields

Firm Name/Payer is a Customer and is required for billing even though the form does not mark it mandatory. Case Lead Email is fetched from the selected User. Contact Person is the named client/firm contact for the matter, while Firm Email is fetched from the Customer's primary Contact. Complete both email/contact data because deadline notifications use Case Lead Email and the matter record relies on the payer contact.

Trademark details include name/mark, type, representation, classes, goods/services, transliteration, color claim, and color description. Use accepted class notation consistently and attach a clear mark image where relevant.

## Initiation Documents

Use the Initiation Documents table rather than deprecated single attachment fields. Select Document Type, attach the file, and add a description. Verify a fetched General POA belongs to the correct owner and is not expired.

## Status, History, Reminders, and Dashboard

The server derives Case Status and deadline fields from the saved stage data; the browser provides immediate form feedback using the same rules. A real status change adds one durable Status History row identifying the acting User and date/time. The dashboard shows future priority, opposition, registration, non-use, renewal, and office-action deadlines.

The retired IP Workflow Rule and IP Task systems are not used. The daily scheduler sends Case-linked deadline emails from the actual stored stage dates, so the IP Case remains the single operational record. See [Chapter 23](23-ip-deadlines-tasks-and-billing.md) for every trigger date, interval, recipient rule, completion suppression, and Email Queue step.

## Billing

Stage buttons create one draft Legal Bill per IP Case and billing stage. The payer Customer and currency flow to the bill. Each stage uses configured official-fee and professional-fee Legal Service Items; invoice creation is blocked until both approved Standard Rates are greater than zero. Finance reviews VAT, recipient, bank details, and final amounts before issue.

## IP Case Checklist

- [ ] Correct Case Type, origin, currency, and payer.
- [ ] Owner and Customer link verified.
- [ ] Case Lead and both email fields checked.
- [ ] Trademark details/classes are complete.
- [ ] Initiation documents and POA attached.
- [ ] Status and deadline dashboard reviewed after save.
- [ ] Scheduled emails and status history verified.
- [ ] Any Legal Bill has non-zero approved rates before issue.

[Next: New Trademark Workflow](18-new-trademark-workflow.md)
