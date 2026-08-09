# 19. Trademark Renewal Workflow

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/)

## Internal Renewal

From a Registered non-renewal IP Case, select **Create Renewal Application**. The mapped record carries owner, payer, lead, mark, classes, goods/services, registration number, and currency.

On the new record:

1. confirm Case Type is Trademark Renewal;
2. confirm Source Origin is Internal;
3. confirm the Linked IP Case;
4. verify original application/expiration and registration information;
5. save only after comparing to the master Case.

LPMS maps both the internal source and master link automatically. Protected trademark details are fetched from the linked master Case; do not replace them without correcting the source record.

## External Renewal

Create a Trademark Renewal manually, set Source Origin to External, and enter owner, payer, mark, classes, original dates, registration number, and Renewal Due Date from verified evidence.

## Dates and Late Status

Original Application Date calculates Current Expiration Date plus seven years. Current Expiration Date calculates Next Renewal Date plus seven years. Renewal Due Date also calculates the displayed next renewal date plus seven years.

When Renewal Application Filed Date is entered:

- through three months after due date: Regular Renewal;
- after three and through nine months: Late Renewal (Penalty Applies);
- after nine months: Cancelled / Time Barred.

The server performs the authoritative calculations when the record is saved, while the form provides immediate feedback. Legal staff must still independently verify statutory dates and penalty rules against the source evidence.

For automated email, Renewal Due Date sends one 90-day reminder only when Case Type is Trademark Renewal, Reminder Needed is selected, and Renewal Application Filed Date is blank. The separate Renewal Date display represents the later seven-year cycle and sends at 7 days, 1 day, and its displayed date. See [Chapter 23](23-ip-deadlines-tasks-and-billing.md) for the complete logic.

## Documents and Completion

Complete filing date, filing proof/receipt, POA Status/Document, advertisement fields, certificate information, and notes. Advertisement Published changes status to Renewed; application date changes it to Renewal Filed.

## Renewal Publication Billing

On a Trademark Renewal, use **Create Renewal Publication Invoice** in the renewal publication section. LPMS creates a draft Legal Bill using Trademark Renewal Publication Fee and Professional Fee - Renewal Publication, links it to the IP Case, and copies the advertisement attachment.

The ordinary trademark publication action is hidden for renewal Cases. Missing or zero Standard Rates block creation, and a second active Renewal Publication bill for the same Case is rejected.

## Renewal Checklist

- [ ] Internal/external source and master link are correct.
- [ ] Trademark details and original registration evidence match.
- [ ] Due, filed, expiration, and next renewal dates verified.
- [ ] Reminder Needed is selected only while the 90-day Renewal Due reminder is required.
- [ ] Late status/penalty independently reviewed.
- [ ] POA, filing, advertisement, and certificate documents attached.
- [ ] Renewal bill uses correct services, rates, currency, and Case link.

[Next: Recordals](20-recordals.md)
