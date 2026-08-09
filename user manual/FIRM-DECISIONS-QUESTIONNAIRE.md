# TBeST LPMS Firm Decisions Questionnaire

[Back to the user manual](README.md) | [Known limitations and fix backlog](KNOWN-LIMITATIONS-AND-FIX-BACKLOG.md)

Use this document for decisions that cannot safely be made from the code alone. Record the final answer, approving person, and approval date. Until a decision is recorded, LPMS keeps the current behavior or the interim control stated below.

## Decision Register

| ID | Backlog | Subject | Requested from | Current position | Status |
|---|---|---|---|---|---|
| FD-01 | IP-002 | IP draft invoice authority | Partners and IP Manager | IP Manager/System Manager only | Pending confirmation |
| FD-02 | IP-003 | IP service rates | Partners and Finance | Missing or zero rates block billing | Information required |
| FD-03 | PAT-002 | Patent status transitions | IP counsel and IP Manager | Provisional explicit transitions | Pending approval |
| FD-04 | BILL-001/002/004/009; IP-008 | Cancellation and invoice reissue | Partners and Finance | Duplicate billing blocked; correction policy not finalized | Pending decision |
| FD-05 | BILL-005 | Fixed-fee success fee | Partners and Finance | Partner confirms; separate draft invoice | Pending approval |
| FD-06 | BILL-006 | Contingency fee calculation | Partners and Finance | Provisional formulas and separate draft invoice | Pending approval |
| FD-07 | HR-002 | Proportional termination leave | HR and employment counsel | Manual calculation and adjustment | Deferred |
| FD-08 | PAT-003 | Patent filing evidence and priority | IP counsel and IP Manager | Manual IP Manager review | Deferred |
| FD-09 | BILL-008 | Invoice payment period | Partners and Finance | Fixed at 15 calendar days | Pending confirmation |
| FD-10 | BILL-009 | Legal Bill issue and correction lifecycle | Partners and Finance | Bills remain editable records | Pending decision |
| FD-11 | INT-001 | Outlook calendar integration | Partners and IT/email provider | Ordinary email notifications only | Pending platform decision |
| FD-12 | BANK-001 | Sinqee Bank wire details | Finance and bank contact | Account numbers only; incomplete details remain blank | Information required |
| FD-13 | KB-001 | Confidential legal-opinion library | Partners and practice leads | Provisional secure register implemented locally | Pending policy confirmation |

## FD-01: Who May Create IP Draft Invoices?

**Questions**

1. May IP Staff create draft Legal Bills from IP Cases, or should this remain limited to IP Manager/System Manager?
2. If IP Staff may create drafts, must an IP Manager approve them before Finance can issue them?
3. Should Legal Finance continue to have read-only access to the linked IP Case for billing review?

**Recommended control:** IP Manager creates the draft; Legal Finance reviews and issues it; IP Staff cannot create bills.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-02: Approved IP Service Rates

Provide the approved rate and currency for every service below. Confirm whether rates are firm-wide or may vary by client or engagement.

| Service | USD rate | ETB rate | VAT treatment | Notes |
|---|---:|---:|---|---|
| Trademark Filing Fee | | | | |
| Professional Fee - Filing | | | | |
| Trademark Publication Fee | | | | |
| Professional Fee - Publication | | | | |
| Trademark Registration Fee | | | | |
| Professional Fee - Registration | | | | |
| Trademark Renewal Publication Fee | | | | |
| Professional Fee - Renewal Publication | | | | |
| Recordal Filing Fee | | | | |
| Professional Fee - Recordal Filing | | | | |
| Recordal Publication Fee | | | | |
| Professional Fee - Recordal Publication | | | | |

**Questions**

1. Are official fees and professional fees both subject to VAT?
2. Can Finance override a standard rate for an engagement, and whose approval is required?
3. When an official fee changes, from which effective date should the new rate apply?

**Interim control:** LPMS rejects creation when a required configured rate is zero or missing.

**Approved by/date:**
**Notes:**

## FD-03: Patent Status Transitions

**Questions**

1. Confirm the allowed status sequence for Patent, Utility Model, and Industrial Design matters.
2. Which roles may perform each transition?
3. Which documents, dates, or reference numbers are mandatory before each transition?
4. May a matter move backward, and if so, under what circumstances?
5. Which statuses close the matter, and who may reopen it?

**Interim control:** Use the current explicit transitions only after IP Manager review; do not treat the provisional sequence as legal advice.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-04: Invoice Cancellation and Reissue

This decision applies to retainer periods, fixed-fee milestones, success fees, contingency fees, and IP billing stages.

**Questions**

1. When an issued invoice is wrong, must it be cancelled and replaced instead of edited?
2. Must the replacement receive a new invoice number?
3. Should the replacement identify the cancelled invoice it replaces?
4. Who may cancel or authorize reissue: Legal Finance, a Partner, or both?
5. After a draft is deleted or an invoice is cancelled, should the source period/milestone/stage automatically become billable again?
6. Should deletion be prohibited after an invoice has been issued?

**Recommended control:** Issued invoices are never edited or deleted. Cancelled invoices remain in the audit trail, and replacements receive new numbers with cross-references.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-05: Fixed-Fee Success Fee Policy

**Current provisional behavior:** A Legal Partner/System Manager confirms success. LPMS calculates `Success Fee Base x Percentage / 100` and creates a separate draft invoice.

**Questions**

1. What event legally or contractually confirms success?
2. Who may confirm that event?
3. Must the success fee always be a separate invoice, or may it be added to another fixed-fee invoice?
4. Is the percentage applied before or after VAT, expenses, withholding tax, or other deductions?
5. What evidence must be attached before billing?

**Decision:**
**Approved by/date:**
**Notes:**

## FD-06: Contingency Fee Formula

**Questions**

1. Is the percentage calculated on gross recovery or recovery after approved expenses?
2. How are client-paid expenses, lawyer-advanced expenses, and expenses deducted from recovery treated?
3. Are reimbursed lawyer-advanced expenses a separate invoice line?
4. Is VAT applied to the contingency fee, expense reimbursement, or both?
5. Who confirms the settlement/recovery amount and authorizes invoicing?
6. Must the contingency fee always be invoiced separately?
7. Does the displayed Client Net Recovery need to match a formal settlement-distribution statement?

**Interim control:** Legal Partner/System Manager reviews the stored inputs and provisional calculation before a draft invoice is created.

**Decision/formula:**
**Approved by/date:**
**Notes:**

## FD-07: Proportional Leave at Termination

Obtain written confirmation from HR or Ethiopian employment counsel.

**Questions**

1. How should the 26 service-days-per-month rule apply to an incomplete month?
2. What rounding method and precision should be used?
3. How should used annual leave and carried-forward leave affect the final balance?
4. Which date ends service for the calculation: last working day, termination notice date, or another date?
5. Should LPMS only show a reviewable calculation, or also post the final allocation adjustment?
6. Who approves the final calculation?

**Interim control:** HR calculates and approves the balance manually, attaches the calculation to the Employee/termination record, and makes any adjustment manually without rewriting historical submitted allocations.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-08: Patent Filing Evidence and Priority Validation

Obtain confirmation from IP counsel or the responsible Partner.

**Questions**

1. When the applicant differs from an inventor, when is assignment evidence mandatory?
2. Which document types are acceptable evidence?
3. Does the rule differ for Patent, Utility Model, and Industrial Design applications?
4. What deadline applies between each priority date and the Ethiopian filing date?
5. Should an invalid priority date block filing or produce a warning requiring manager approval?
6. If several priorities are claimed, must every priority be validated independently?

**Interim control:** An IP Manager manually reviews relationships, evidence, each priority claim, and the application-type checklist; supporting files and review notes must be retained on the matter.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-09: Invoice Payment Period

**Question:** Should every invoice remain due 15 calendar days after the Bill Date, or do any clients or engagement agreements require a different payment period?

If exceptions are allowed, confirm:

1. Whether terms are selected per Customer, Case, or invoice.
2. Which role may approve an override.
3. Whether the invoice must show the number of days as well as the Due Date.

**Interim control:** LPMS continues to force the Due Date to Bill Date plus 15 calendar days. Any exception requires partner approval before issuance.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-10: Legal Bill Lifecycle

**Questions**

1. Is the LPMS Legal Bill the firm's official invoice record, or only a draft feeding another accounting system?
2. Should an invoice become immutable when marked Issued?
3. Who may issue, cancel, or mark an invoice Paid?
4. Is Partner approval required before issuance or cancellation?
5. Are payments tracked in LPMS or another accounting system?
6. If payments are tracked in LPMS, are partial payments required?
7. Which statuses are required: Draft, Approved, Issued, Partly Paid, Paid, Overdue, Cancelled, or others?
8. What correction process and numbering rule should apply? See FD-04.

**Recommended control:** Draft invoices are editable; issued invoices are locked; cancellation and replacement are audited; payment status is restricted to Finance.

**Decision:**
**Approved by/date:**
**Notes:**

## FD-11: Outlook Calendar Integration

**Questions for the firm and email/IT provider**

1. Are `@tbestlaw.com` mailboxes currently hosted in Microsoft 365, another Exchange service, or ordinary IMAP/webmail?
2. Can users already add these mailboxes to Outlook, and does the provider support calendar invitations?
3. Should LPMS send standard ICS invitations now or wait for Microsoft 365 and use Microsoft Graph?
4. Which events should become calendar entries: court appointments, IP deadlines, renewal dates, office-action deadlines, or all of them?
5. Who receives each event: assigned team members, Case Lead, IP Manager, selected Partners, or shared calendars?
6. What reminder intervals are required?
7. Should LPMS updates and cancellations automatically update the calendar event?

**Recommended interim option:** Use standards-based ICS invitations if the current provider and Outlook clients accept them; consider Microsoft Graph only after Microsoft 365 ownership and administration are confirmed.

**Decision/provider details:**
**Approved by/date:**
**Notes:**

## FD-12: Sinqee Bank Details

Provide an authoritative bank letter, statement, or confirmation containing:

- official bank name and address;
- branch name and address;
- SWIFT/BIC;
- exact account-holder wording;
- USD account confirmation for `2051130081315`;
- ETB account confirmation for `1051130080113`;
- confirmation whether the same branch/SWIFT applies to both accounts;
- any intermediary/correspondent bank instructions required for USD transfers.

**Interim control:** Missing Sinqee fields remain blank and must never be guessed.

**Received from/date:**
**Verified by:**
**Notes:**

## FD-13: Confidential Legal-Opinion Library

**Implemented provisional baseline:** Opinions remain authored outside LPMS as DOCX/PDF. LPMS provides a dedicated permission-controlled register, private document versions, matter links, client-safe metadata, three confidentiality levels, reviewer approval, immutable approved records, supersession, archive, and metadata search. Wiki remains separate and must not store opinions.

**Provisional access:** Legal Partners have broad access; Legal Associates have author/reviewer/matter/approved-scope access; IP Managers have broad IP access and may approve assigned IP opinions; IP Staff have responsible/approved-scope access; Finance and HR have no access.

**Questions**

1. Who may create, review, approve, search, and read opinions?
2. Are access restrictions firm-wide, practice-area based, matter-team based, or document-specific?
3. Which confidentiality levels are required?
4. What approval states are required: Draft, Review, Approved, Superseded, Archived, or others?
5. Which metadata must be searchable: title, topic, law, court, date, author, client, Case, citation, or summary?
6. May client-confidential opinions be reused as precedents, and must they be anonymized first?
7. Who may download attachments or share an opinion outside the firm?
8. Are retention, deletion, legal-hold, and version-history rules required?
9. Is metadata and summary search sufficient, or must LPMS extract and search text inside DOCX/PDF attachments?

**Recommended confirmation:** Retain the implemented least-privilege baseline. Keep `Matter Restricted` as the default, require one final private document for approval, preserve approved versions, and prohibit external disclosure without partner approval.

**Decision:** Provisional technical baseline approved for implementation; policy details above remain for firm confirmation.
**Approved by/date:**
**Notes:**

## Meeting Sign-Off

| Name | Role | Decisions approved | Date | Signature/confirmation reference |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |
