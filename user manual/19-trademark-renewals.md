# 19. Trademark Renewal Workflow

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/)

## Internal Renewal

From a Registered non-renewal IP Case, select **Create Renewal Application**. The mapped record carries owner, payer, lead, mark, classes, goods/services, registration number, and currency.

On the new record:

1. confirm Case Type is Trademark Renewal;
2. set Source Origin to Internal;
3. confirm Original Case/Linked IP Case as shown;
4. verify original application/expiration and registration information;
5. save only after comparing to the master Case.

The current mapper sets `case_origin` to Internal while some lock logic uses `source_origin`; set Source Origin explicitly to ensure correct behavior.

## External Renewal

Create a Trademark Renewal manually, set Source Origin to External, and enter owner, payer, mark, classes, original dates, registration number, and Renewal Due Date from verified evidence.

## Dates and Late Status

Original Application Date calculates Current Expiration Date plus seven years. Current Expiration Date calculates Next Renewal Date plus seven years. Renewal Due Date also calculates the displayed next renewal date plus seven years.

When Renewal Application Filed Date is entered:

- through three months after due date: Regular Renewal;
- after three and through nine months: Late Renewal (Penalty Applies);
- after nine months: Cancelled / Time Barred.

These are browser calculations and legal staff must independently verify statutory dates and penalty rules.

## Documents and Completion

Complete filing date, filing proof/receipt, POA Status/Document, advertisement fields, certificate information, and notes. Advertisement Published changes status to Renewed; application date changes it to Renewal Filed.

## Renewal Billing Limitation

The server supports a **Renewal Publication** Legal Bill with renewal-specific service items, but the DocType currently has no `Create Renewal Publication Invoice` field/button. The visible general publication button can create ordinary trademark publication items instead.

Until corrected, create the Legal Bill manually using Trademark Renewal Publication Fee and Professional Fee - Renewal Publication, link the IP Case, and attach the advertisement. Do not issue a zero-rate or incorrectly labeled bill.

## Renewal Checklist

- [ ] Internal/external source and master link are correct.
- [ ] Trademark details and original registration evidence match.
- [ ] Due, filed, expiration, and next renewal dates verified.
- [ ] Late status/penalty independently reviewed.
- [ ] POA, filing, advertisement, and certificate documents attached.
- [ ] Renewal bill uses correct services, rates, currency, and Case link.

[Next: Recordals](20-recordals.md)
