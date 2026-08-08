# 20. Recordals Workflow

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/)

## Start the Recordal

Select Case Type **Recordals**, then Source Origin Internal or External and Recordal Type:

- Assignment (Transfer);
- License Agreement;
- Change of Name;
- Change of Address;
- Merger.

For Internal, link the master IP Case. LPMS fetches and locks mark, registration, owner, classes, and type. For External, enter and verify those details manually.

## Type-Specific Data

- Assignment: New Owner, address, deed date, full/partial scope, goodwill, deed/POA.
- License: Licensee Customer, exclusive/non-exclusive type, effective/expiry dates, quality control, agreement.
- Change of Name/Address: New Value and proof document.
- Merger: Successor Owner, Merger Effective Date, and Merger Document.

## Filing, Decision, and Publication

Enter Filing Date, Official Receipt No, Official Fee Paid, and Proof of Filing. Record Decision Outcome, Registration Date, and New Certificate.

For Assignment, License, Change of Name, and Merger, Publication section and **Create Recordal Publication Invoice** are shown. Change of Address hides Publication and shows **Create Recordal Filing Invoice**.

Publication billing creates Recordal Publication Fee plus Professional Fee - Recordal Publication. Change-of-Address filing creates Recordal Filing Fee plus Professional Fee - Recordal Filing. Rates start at zero.

## Update the Master

For an approved internal Recordal, an IP Manager or System Manager can use **Update Master IP Case** once. Confirm the linked master and supporting evidence before applying it. The action supports:

- Assignment: changes Trademark Owner;
- License Agreement: adds a registered-license row without changing ownership;
- Change of Name: changes Trademark Name;
- Change of Address: changes the linked Trademark Owner's address, which affects every case using that owner;
- Merger: changes Trademark Owner to the Successor Owner.

Each change records its source Recordal, old/new values, user, and time in the master history. The source Recordal is marked as applied and cannot be applied a second time. Unsupported, incomplete, duplicate, or no-change updates are rejected rather than reporting success.

## Checklist

- [ ] Source, master link, and type are correct.
- [ ] Type-specific agreement/evidence is attached.
- [ ] Filing fee, receipt, and proof are recorded.
- [ ] Decision and certificate are complete.
- [ ] License or Merger details and required agreement/document are complete.
- [ ] Correct filing/publication invoice path was used.
- [ ] Generated bill rates were completed.
- [ ] An IP Manager verified the linked master before applying the update.
- [ ] Master history and source Recordal audit fields were verified after execution.

[Next: Disputes and Surrenders](21-ip-disputes-and-surrenders.md)
