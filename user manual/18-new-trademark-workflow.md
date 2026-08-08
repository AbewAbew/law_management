# 18. New Trademark Workflow

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/)

## Filing

Create a New Trademark Case. National origin hides priority; International origin exposes transliteration and priority fields. Enter Application Number, Application Date, Proof of Filing, and Filing Receipt.

After saving, **Create Filing Invoice** creates Trademark Filing Fee and Professional Fee - Filing lines and attaches Proof of Filing to the Legal Bill when present. Both generated rates start at zero.

## Priority

For an eligible international priority claim, enter country, application number, Priority Date, certified copy, and translation when required. LPMS:

- warns if Ethiopian Application Date is more than six months after Priority Date;
- calculates Priority Document Deadline as Application Date plus 90 days.

The six-month rule is currently a browser warning rather than server rejection. The responsible IP professional must verify legal validity.

## Office Actions

Add Office Action Date, type, copy, and response evidence. Response Deadline defaults to 90 days after Office Action Date. The row button extends the current deadline by 90 days, up to two extensions in the browser, and stores request, decision, and receipt documents.

Enter Response Filed, Response Date, Response Document, and Outcome. The maximum-extension control is client-side; do not alter counts outside the approved process.

## Advertisement and Opposition

When Advertisement Published is selected, enter Advertisement Date and document. For New Trademark, Opposition Period Start equals Advertisement Date and End is 60 days later. Record opposition details, document, and any extended deadline.

**Create Publication Invoice** creates Trademark Publication Fee and Professional Fee - Publication and attaches the advertisement document.

## Registration Fee and Certificate

Registration Fee Due Date becomes the day after the effective opposition deadline. Registration Fee Deadline is 90 days later. Enter amount, payment date, and receipt.

Complete Registration Number, Certificate Issued Date, received/sent dates, and certificate attachment. LPMS calculates:

- Non-Use Vulnerability Date: certificate issue plus 36 months;
- Renewal Date: application date plus 84 months.

**Create Certificate Invoice** creates Trademark Registration Fee and Professional Fee - Registration and attaches the certificate.

## Status Sequence

The form derives New, Filed, Office Action Received, Response Filed, Advertised, Opposed, Registration Fee Due, and Registered from entered fields. Save after each material stage and verify the result.

## Workflow Checklist

- [ ] Filing dates/numbers and proof are complete.
- [ ] Priority eligibility, copy, translation, and deadline checked.
- [ ] Office Action responses/extensions documented.
- [ ] Advertisement and opposition dates verified.
- [ ] Registration payment and certificate recorded.
- [ ] Non-use and renewal dates checked independently.
- [ ] Each generated bill has approved non-zero rates and correct attachment.

[Next: Trademark Renewals](19-trademark-renewals.md)
