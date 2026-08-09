# TBeST LPMS Known Limitations and Fix Backlog

[Back to the user manual](README.md) | [Firm decisions questionnaire](FIRM-DECISIONS-QUESTIONNAIRE.md)

This document converts the August 2026 Law Management and IP Management code audit into a trackable repair backlog. Work through the Critical and High sections before implementing convenience features.

## Status Key

- [ ] Local work is open, in progress, deferred, or blocked
- [x] Local implementation is complete and locally tested

The status text records any remaining firm decision or cloud-verification work. Production completion is recorded separately in the Completion Record after the code is pushed, deployed, migrated, and verified on `lpms.tbestlaw.com` with the intended role.

## Recommended Repair Order

1. Fix the IP renewal scheduler.
2. Resolve IP billing permissions and finance access.
3. Prevent zero-value and duplicate IP invoices.
4. Add duplicate protection for retainer and milestone invoices.
5. Repair IP renewal mapping, status history, and workflow-rule selection.
6. Make Patent Application production-ready.
7. Implement the remaining billing calculations and invoice controls.
8. Complete leave automation, Outlook integration, and the Knowledge Base.

## Critical

### IP-001: Retired Renewal Task Scheduler Referenced a Missing Field

- [x] **Status:** Original defect was fixed and deployed; the duplicate task scheduler is now retired locally pending deployment
- **Problem:** The former renewal task query used a missing `firm_name` field and duplicated reminders already owned by the IP Case.
- **Impact:** Renewal task creation could fail while maintaining a second operational record outside the IP Case.
- **Resolution:** Remove the IP Task scheduler and DocType. Preserve its unique 90-day renewal interval in the Case-linked email scheduler, which reads the IP Case Lead and actual Renewal Due Date.
- **Acceptance criteria:**
  - [x] A pending renewal sends a Case-linked email exactly 90 days before Renewal Due Date.
  - [x] A filed renewal is excluded.
  - [x] No scheduler hook or source reference to the former task query remains.

### IP-002: IP Billing Roles and Finance Access Do Not Form a Working Workflow

- [x] **Status:** Implemented, tested, and deployed; production role and Module Profile verification pending
- **Problem:** IP Manager and IP Staff can see IP invoice controls, but Legal Bill does not grant those roles create/read permission. Legal Finance can manage Legal Bills but cannot read the linked IP Case under the current IP permissions.
- **Impact:** An IP user can click an invoice button and receive a permission error, while Finance cannot inspect the source matter without another role.
- **Source:** [Legal Bill permissions](../law_management/law_management/doctype/legal_bill/legal_bill.json#L387) and [IP Case permissions](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.json#L1087)
- **Decision required:** Confirm whether IP Staff may create draft bills or whether only IP Manager may create them for Finance review.
- **Proposed fix:** Implement a least-privilege matrix, hide invoice buttons from unauthorized users, and grant Finance only the IP Case access needed for billing review.
- **Acceptance criteria:**
  - IP Manager can perform the approved draft-billing workflow.
  - IP Staff behavior matches the firm's decision.
  - Legal Finance can inspect the linked IP matter and complete the invoice.
  - Unrelated legal/IP data remains inaccessible to unauthorized roles.
  - Permission tests cover IP Manager, IP Staff, Legal Finance, and System Manager.

### IP-003: Generated IP Invoice Items Are Zero Value

- [x] **Status:** Implemented, tested, and deployed; approved IP rates and a production invoice test pending
- **Problem:** IP stage billing explicitly assigns `rate = 0` and saves the Legal Bill.
- **Impact:** A zero-value invoice can be created or accidentally issued.
- **Source:** [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py#L211)
- **Proposed fix:** Fetch approved rates from Legal Service Item or a dedicated IP fee schedule and reject invoice creation when a required rate is missing or zero.
- **Acceptance criteria:**
  - Filing, publication, registration, renewal, and recordal bills use configured rates.
  - Missing rates produce a clear validation message before a bill is saved.
  - Currency follows the IP Case.
  - Tests cover USD, ETB, and missing-rate scenarios.

### BILL-001: Retainer Schedules Can Be Invoiced More Than Once

- [x] **Status:** Implemented, tested, and deployed; production concurrency verification pending
- **Problem:** Retainer invoice creation does not check for an existing bill for the schedule and does not mark the schedule or covered Time Logs as invoiced.
- **Impact:** Finance can accidentally bill the same retainer fee and excess hours repeatedly.
- **Source:** [case.py](../law_management/law_management/doctype/case/case.py#L700)
- **Proposed fix:** Add a source schedule link to Legal Bill, lock invoice creation, reject duplicates, and record which Time Logs contributed to the excess calculation. Define behavior when a draft bill is deleted or cancelled.
- **Acceptance criteria:**
  - One active invoice is allowed per Case and retainer schedule.
  - A second attempt returns the existing bill or a clear error.
  - Covered Time Logs cannot be billed again unintentionally.
  - Authorized cancellation restores eligibility correctly.
  - Concurrent requests cannot create two invoices.

### BILL-002: Milestones Can Be Invoiced Repeatedly

- [x] **Status:** Implemented, tested, and deployed; production concurrency verification pending
- **Problem:** Milestone invoice creation neither checks for an existing invoice nor changes milestone status.
- **Impact:** Duplicate milestone bills can be generated.
- **Source:** [case.py](../law_management/law_management/doctype/case/case.py#L918)
- **Proposed fix:** Link the Legal Bill to the milestone row, require an invoiceable status, lock creation, and move the milestone to Invoiced only after successful bill creation.
- **Acceptance criteria:**
  - Only Ready to Bill milestones can be invoiced.
  - One active bill is allowed per milestone.
  - The milestone changes to Invoiced automatically.
  - Cancellation restores the agreed prior status.
  - Concurrency and deletion tests pass.

## High Priority

### PAT-001: Patent Naming Series Is Assigned Too Late

- [x] **Status:** Implemented, tested, and deployed; controlled creation and year-rollover verification pending
- **Problem:** Patent naming series is assigned in `before_save`, after Frappe normally assigns a new document name.
- **Impact:** Patent creation can fail or use an unintended name.
- **Source:** [patent_application.py](../../ip_management/ip_management/ip_management/doctype/patent_application/patent_application.py#L9)
- **Proposed fix:** Implement `autoname` or set the naming series during an earlier supported lifecycle event. Preserve separate codes for Patent, Utility Model, and Industrial Design.
- **Acceptance criteria:**
  - Every supported application type saves with the intended unique ID.
  - Numbering is concurrency-safe.
  - Naming tests cover every type and year rollover.

### PAT-002: Patent Status Cannot Progress

- [x] **Status:** Implemented, tested, and deployed; firm transition approval and controlled production verification pending
- **Problem:** Status is read-only and no server-side workflow advances it from Draft.
- **Impact:** Patent matters cannot be managed through their intended lifecycle.
- **Source:** [patent_application.json](../../ip_management/ip_management/ip_management/doctype/patent_application/patent_application.json#L115)
- **Proposed fix:** Add an approved Workflow or explicit transition actions with server-side validation and role controls.
- **Acceptance criteria:**
  - Authorized users can move through the approved statuses.
  - Required documents are enforced at each transition.
  - Unauthorized or invalid transitions are rejected server-side.
  - Transition history records actor and date.

### IP-004: IP Status History Is Appended After Child Tables Are Saved

- [x] **Status:** Implemented, tested, and deployed; controlled audit-history verification pending
- **Problem:** A status-history row is appended during `on_update`, which occurs after normal child-table persistence.
- **Impact:** The visible status may change without a durable audit-history row.
- **Source:** [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py#L84)
- **Proposed fix:** Create history in a persistence-safe event or insert the child row explicitly after validating a real status transition.
- **Acceptance criteria:**
  - Every status transition creates exactly one durable history row.
  - Ordinary saves without a status change create no row.
  - History remains after reload and identifies the acting user.

### IP-005: Workflow Rule Request Type Filter Is Ignored

- [x] **Status:** Retired, tested, and deployed after the firm confirmed workflow rules are not used
- **Problem:** Rule lookup uses only Triggering Status. Request Type Filter is never applied, and IP Case has no matching Request Type field.
- **Impact:** The wrong rule may create a deadline/task when multiple matter types share a status.
- **Source:** Historical IP Case workflow-rule lookup, removed from [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py)
- **Resolution:** Remove the obsolete rule/request masters and status-triggered task path. Keep status history, fixed stage-date calculations, and Case-linked deadline emails.
- **Acceptance criteria:**
  - IP Case status changes no longer query IP Workflow Rule.
  - IP Task and configurable workflow rules are retired.
  - Fixed-date Case-linked reminder emails remain operational.
  - Obsolete DocTypes are removed during migration.

### IP-006: Internal Renewal Mapping Uses Mismatched Fields

- [x] **Status:** Implemented, tested, and deployed; controlled renewal-form verification pending
- **Problem:** Renewal mapping fills `case_origin` and `original_case`, while lock/display logic checks `source_origin` and `linked_ip_case`.
- **Impact:** An internally generated renewal may not be recognized or locked as an internal renewal.
- **Source:** [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py#L23) and [ip_case.js](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.js#L125)
- **Proposed fix:** Standardize the origin and master-link fields and migrate any records created with the old mapping.
- **Acceptance criteria:**
  - Create Renewal Application sets Internal source and the correct master link.
  - Protected trademark data is fetched and locked.
  - External renewals remain editable.
  - Mapping and UI tests pass.

### IP-007: Renewal Publication Billing Handler Has No Button

- [x] **Status:** Implemented, tested, and deployed; controlled UI verification pending
- **Problem:** JavaScript defines `create_renewal_publication_invoice`, but IP Case has no corresponding Button field.
- **Impact:** Users cannot invoke renewal-specific billing through the intended UI and may use the ordinary publication bill incorrectly.
- **Source:** [ip_case.js](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.js#L405) and [ip_case.json](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.json)
- **Proposed fix:** Add a renewal-only button or generate the action as a custom button during refresh. Hide the ordinary publication action when inappropriate.
- **Acceptance criteria:**
  - Renewal Cases display exactly the approved renewal billing action.
  - The action generates renewal-specific service items and attachment.
  - Other Case Types do not display it.

### IP-008: IP Stage Bills Have No Duplicate Protection

- [x] **Status:** Implemented, tested, and deployed; firm reissue policy and controlled verification pending
- **Problem:** Filing, publication, registration, renewal, and recordal billing actions can be repeated for the same stage.
- **Impact:** Duplicate invoices can be created even after rates are fixed.
- **Source:** [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py#L143)
- **Proposed fix:** Store Case and billing-stage identifiers on Legal Bill and prevent more than one active bill per stage.
- **Acceptance criteria:**
  - Repeated clicks cannot create duplicate active bills.
  - Users can open the existing bill from the IP Case.
  - Cancelled bills follow an explicit reissue policy.

### IP-009: Core IP Status and Deadline Logic Is Browser-Only

- [x] **Status:** Implemented, tested, and deployed; controlled import/API and form verification pending
- **Problem:** Many status changes and deadline calculations run only in `ip_case.js`.
- **Impact:** Imports, API updates, background jobs, and disabled JavaScript can save inconsistent records.
- **Source:** [ip_case.js](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.js)
- **Proposed fix:** Move authoritative calculations and status validation to Python. Keep JavaScript only for immediate form feedback.
- **Acceptance criteria:**
  - UI, API, import, and background saves produce the same result.
  - Users cannot bypass required transition validation.
  - Server and client calculations have matching tests.

### BILL-003: Escalation Happens at 15 Days but Says 30 Days

- [x] **Status:** Implemented, tested, and deployed; controlled scheduler/email verification pending
- **Problem:** Code escalates at 15 overdue days, while the subject, message, and field description say more than 30 days.
- **Impact:** Recipients receive factually incorrect collection notices.
- **Source:** [legal_bill.py](../law_management/law_management/doctype/legal_bill/legal_bill.py#L318) and [legal_bill.json](../law_management/law_management/doctype/legal_bill/legal_bill.json#L326)
- **Decision:** Finance is reminded 15 days after Bill Date; selected Partners are escalated 30 days after Bill Date.
- **Resolution:** Use named thresholds consistently in save-time checks, scheduled checks, email subjects, and email messages.
- **Acceptance criteria:**
  - All displayed and emailed wording matches the configured threshold.
  - Boundary-day tests confirm reminder and escalation timing.

### BILL-004: Fixed Fee Does Not Automatically Populate the Bill

- [x] **Status:** Implemented, tested, and deployed; controlled role/UI and reissue verification pending
- **Problem:** Case Total Fee records the agreement but does not generate the fixed-fee Legal Bill line.
- **Impact:** Finance must manually reproduce the amount, increasing entry risk.
- **Source:** [case.json](../law_management/law_management/doctype/case/case.json#L182)
- **Proposed fix:** Add an approved fixed-fee invoice action that carries Case, Customer, currency, total fee, and service description.
- **Resolution:** Legal Partner/System Manager marks Upfront or Completion Fixed Fee Ready to Bill; the generated Legal Bill carries the approved amount and source link, blocks duplicates, and can be reissued after deleting the draft.
- **Acceptance criteria:**
  - Generated amount equals the configured fixed fee.
  - Duplicate protection applies.
  - Zero or missing fees are rejected.

### BILL-005: Success Fee Is Not Calculated or Invoiced

- [x] **Status:** Implemented, tested, and deployed under a provisional policy; firm approval pending
- **Problem:** Success Fee Base and Percentage are storage fields only.
- **Impact:** The result is calculated manually and may be omitted or calculated inconsistently.
- **Source:** [case.json](../law_management/law_management/doctype/case/case.json#L188)
- **Proposed fix:** Add an explicit success-condition confirmation, server-side calculation, approval step, and separate Legal Bill item.
- **Provisional decision:** Only Legal Partner/System Manager may confirm the trigger, and the Success Fee always creates a separate draft invoice. The firm must confirm or revise this policy.
- **Resolution:** Store calculated amount, confirming User/date, and linked Legal Bill; calculate server-side, reject invalid inputs/duplicates, and preserve confirmation when a draft is deleted for reissue.
- **Acceptance criteria:**
  - Calculation is `base x percentage / 100` using Case currency and configured precision.
  - The fee cannot be generated before authorized confirmation.
  - Calculation details remain auditable on the bill.

### BILL-006: Contingency Fee Is Not Calculated

- [x] **Status:** Implemented, tested, and deployed under a provisional formula policy; firm approval pending
- **Problem:** Settlement, percentage, and expense-handling fields do not produce a calculated fee.
- **Impact:** Finance must determine the calculation order manually.
- **Source:** [case.json](../law_management/law_management/doctype/case/case.json#L423)
- **Proposed fix:** Implement a server-side calculation model for settlement, approved expenses, deduction order, and recovery percentage, with a review step before billing.
- **Provisional decision:** Use the four formulas documented in Chapters 12 and 15; restrict outcome confirmation to Legal Partner/System Manager; create a separate draft invoice; add an expense-reimbursement line only when the lawyer advances expenses.
- **Resolution:** Store approved expenses, calculated breakdown, confirming User/date, and Legal Bill link; reject invalid results and duplicate invoices; preserve confirmation when a draft is deleted for reissue.
- **Acceptance criteria:**
  - Each expense-handling option produces the approved result.
  - Inputs and calculation breakdown are preserved.
  - Negative or inconsistent values are rejected.

### BILL-007: Invoice-Year Boundary Is a Hard-Coded Gregorian Date

- [x] **Status:** Implemented, tested, and deployed; controlled invoice-boundary verification pending
- **Problem:** The invoice sequence treats every Gregorian July 8 as Hamle 1 instead of converting the bill date through an Ethiopian calendar rule.
- **Impact:** The year boundary may be wrong when calendar alignment changes, while invoice numbers are legally significant.
- **Source:** [legal_bill.py](../law_management/law_management/doctype/legal_bill/legal_bill.py#L40)
- **Decision:** Retain the established displayed-year convention: the invoice suffix is the Gregorian year in which the Ethiopian fiscal period ends.
- **Resolution:** Added dependency-free Gregorian/Ethiopian conversion using Julian Day Numbers. Legal Bill naming now identifies Sene 30 and Hamle 1 from the Ethiopian date and derives the closing Gregorian year instead of comparing a fixed Gregorian month/day.
- **Acceptance criteria:**
  - [x] Sene 30 uses the closing invoice year.
  - [x] Hamle 1 starts at 001 in the next approved invoice year.
  - [x] Tests cover current boundaries and the Gregorian century-alignment change in 2100.

### HR-001: Joining-Date Leave Allocations Do Not Roll Over Automatically

- [x] **Status:** Implemented, tested, and deployed; controlled anniversary scheduler verification pending
- **Problem:** Entitlement is calculated when a Leave Policy Assignment is created, but the next anniversary assignment/allocation is not generated automatically.
- **Impact:** Employees can reach an anniversary without a current allocation unless HR acts manually.
- **Source:** [leave_policy_assignment.py](../law_management/hr/leave_policy_assignment.py#L13)
- **Resolution:** Added a daily renewal process for active Employees with an earlier submitted Joining Date assignment. It reuses the latest approved policy and carry-forward setting, locks and rechecks each Employee, submits one current-year assignment, provides a read-only HR preview, and sends consolidated exception email to HR Managers.
- **Acceptance criteria:**
  - [x] Each eligible employee receives exactly one next-year assignment/allocation.
  - [x] Service-year increases and carry-forward settings are preserved.
  - [x] Existing, overlapping, and future carry-forward allocations are not duplicated.
  - [x] HR receives a preview and a consolidated exception report.

### HR-002: Proportional First-Year or Termination Leave Is Not Automated

- [ ] **Status:** Deferred pending firm/HR or Ethiopian employment-counsel approval
- **Problem:** The customization grants the current work-year entitlement but does not calculate a proportional final entitlement when service ends before a full year.
- **Impact:** HR must calculate termination balances manually.
- **Source:** [leave_policy_assignment.py](../law_management/hr/leave_policy_assignment.py#L21)
- **Decision required:** Confirm how 26 service days per month applies to partial months, the rounding precision/direction, treatment of used and carried-forward leave, the effective termination date, and whether LPMS should only preview or also post the final adjustment.
- **Interim control:** HR must calculate and approve the proportional termination balance outside the automation, attach the approved calculation to the Employee/termination record, and make any final allocation adjustment manually. Do not amend historical submitted allocations merely to test a formula.
- **Proposed fix:** Implement a reviewed proportional calculator without automatically changing submitted historical allocations.
- **Acceptance criteria:**
  - Calculation uses approved service-day/month and rounding rules.
  - Used leave, carry-forward, and termination date are included.
  - HR can review the calculation before final posting.

## Medium Priority

### IP-010: License and Merger Recordals Do Not Update the Master

- [x] **Status:** Implemented, tested, and deployed; controlled master-update verification pending
- **Problem:** Update Master handles Assignment, Change of Name, and Change of Address only.
- **Impact:** Approved License and Merger outcomes require manual master-data changes.
- **Source:** [ip_case.py](../../ip_management/ip_management/ip_management/doctype/ip_case/ip_case.py#L258)
- **Resolution:** Added dedicated Merger evidence fields, a registered-license table on master IP Cases, immutable source/update audit fields, and a master change-history table. Only IP Manager/System Manager can apply an approved internal Recordal, each Recordal can be applied once, License preserves ownership, and Merger changes only the registered owner.
- **Acceptance criteria:**
  - [x] Each supported recordal updates only approved master fields.
  - [x] Old and new values are recorded in history.
  - [x] Unsupported outcomes cannot silently report success.

### IP-011: IP Task Automation Duplicates the IP Case

- [x] **Status:** Retired locally by firm decision and covered by focused email-scheduler tests; deployment pending
- **Problem:** Automated IP Tasks duplicate dates and responsibility already maintained on the IP Case and previously defaulted to Administrator.
- **Impact:** Users must maintain two operational records and may update a task without updating the authoritative IP stage date or evidence.
- **Decision:** Keep the IP Case as the single source of truth and use Case-linked email reminders without generating IP Tasks.
- **Resolution:** Move the unique 14-day Registration Fee Due and 90-day Trademark Renewal Due intervals into the IP Case email scheduler, retain every existing 7/1/0-day and Office Action email, remove the task scheduler hook and workspace shortcut, and retire the IP Task DocType during migration.
- **Acceptance criteria:**
  - [x] Standard IP and unanswered Office Action deadlines retain 7/1/0-day emails.
  - [x] Unpaid Registration Fee Due receives a 14-day email.
  - [x] Pending Trademark Renewal Due receives a 90-day email.
  - [x] Only an enabled System User selected as Case Lead receives the email.
  - [x] IP Task has no scheduler, workspace, source, or manual link remaining.
  - [ ] Deploy both app updates and verify each interval with controlled production dates.

### PAT-003: Patent Filing Validation Is Incomplete

- [ ] **Status:** Deferred pending firm/IP counsel confirmation
- **Problem:** Applicant/inventor differences do not require an assignment statement, and individual priority claims are not validated against the priority deadline.
- **Impact:** A Patent record can move forward with missing filing evidence or inconsistent priority data.
- **Source:** [patent_application.py](../../ip_management/ip_management/ip_management/doctype/patent_application/patent_application.py#L30)
- **Decision required:** Confirm when applicant/inventor differences require assignment evidence, the accepted document type, the priority-date deadline and enforcement behavior, and any different requirements for Patent, Utility Model, and Industrial Design applications.
- **Interim control:** An IP Manager must review applicant/inventor relationships, assignment evidence, every priority claim, and the application-type checklist before filing. Record the review in Notes and attach the supporting documents.
- **Proposed fix:** Add the required attachment/fields and server validations after IP counsel confirms requirements for each application type.
- **Acceptance criteria:**
  - Required assignment evidence is enforced when applicable.
  - Invalid priority dates are rejected with clear messages.
  - Different Patent types apply the correct checklist.

### BILL-008: Payment Term Is Hard-Coded to 15 Days

- [ ] **Status:** Deferred; current 15-day firm policy retained pending confirmation
- **Problem:** Saving a Legal Bill always resets Due Date to Bill Date plus 15 days.
- **Impact:** Client-specific or engagement-specific payment terms cannot be represented, but the firm currently requires a standard 15-day term.
- **Source:** [legal_bill.py](../law_management/law_management/doctype/legal_bill/legal_bill.py#L289)
- **Question for the firm:** Should every invoice always remain due 15 calendar days after the Bill Date, or are there clients or engagement agreements that require a different payment period?
- **Interim control:** Keep the automatic 15-day Due Date unchanged. If an engagement requires different terms, billing staff must obtain partner approval and flag the exception before issuing the invoice.
- **Proposed fix:** Add Payment Terms Days with a firm default of 15 and allow authorized overrides or Customer/engagement defaults.
- **Acceptance criteria:**
  - Default bills remain 15 days.
  - Authorized terms calculate the correct Due Date.
  - Unauthorized users cannot silently alter approved terms.

### BILL-009: Legal Bill Has No Issued/Submitted Lifecycle

- [ ] **Status:** Deferred pending firm invoice-control decision
- **Problem:** Legal Bill is not a submittable accounting document and can remain editable after being sent.
- **Impact:** Issued invoice content can change without cancellation and reissue controls.
- **Source:** [legal_bill.json](../law_management/law_management/doctype/legal_bill/legal_bill.json)
- **Decision required:** Decide whether Legal Bill remains an operational draft or becomes the firm's controlled invoice record; confirm issuance, approval, payment, cancellation, correction, and numbering responsibilities in FD-04 and FD-10 of the [Firm Decisions Questionnaire](FIRM-DECISIONS-QUESTIONNAIRE.md).
- **Interim control:** Finance must treat a bill sent to a client as locked, avoid editing or deleting it, and obtain Partner approval for any documented cancellation and replacement until LPMS enforces the lifecycle.
- **Proposed fix:** Add Draft, Issued, Cancelled, and Paid controls or make it submittable, including permission and amendment behavior.
- **Acceptance criteria:**
  - Issued content is immutable except through an audited correction process.
  - Cancellation/reissue preserves references and numbering history.
  - Paid status is restricted and auditable.

### NOTIF-001: Retainer Notifications Do Not Filter Disabled Finance Users

- [x] **Status:** Implemented, tested, and deployed; controlled scheduler/email verification pending
- **Problem:** Recipient lookup reads Legal Finance role rows without joining User or checking `enabled = 1`.
- **Impact:** Notifications may be sent to disabled or obsolete accounts.
- **Source:** [tasks.py](../law_management/tasks.py#L61)
- **Resolution:** Resolve the Case Lead and Legal Finance role holders through enabled System User records, require a valid email address, exclude Administrator/Guest, and deduplicate addresses case-insensitively before sending expiry or usage alerts.
- **Acceptance criteria:**
  - [x] Only enabled intended recipients receive alerts.
  - [x] Duplicate addresses are removed.
  - [x] Tests cover disabled, missing-email, and duplicate-role cases.

### PERM-001: Finance Case Fixture Advertises Write Access

- [x] **Status:** Corrected locally and covered by existing Case permission tests; deployment pending
- **Problem:** Two Case rows in the Custom DocPerm fixture grant Legal Finance write permission even though the server policy and user manual define Finance Case access as read-only.
- **Impact:** Server validation blocks the edit, but Role Permission Manager can display misleading access and future permission changes may rely on inconsistent metadata.
- **Resolution:** Retain Legal Finance read access at both permission levels and remove both write flags. The Case permission controller continues to enforce read-only access for Legal Finance and HR Manager.
- **Acceptance criteria:**
  - [x] Legal Finance can read all Cases.
  - [x] Legal Finance and HR Manager cannot create, edit, or delete Cases.
  - [x] Legal Partner remains able to create and manage Cases.
  - [ ] Deploy Law Management and verify the effective Case permissions with a Finance account.

### INT-001: Outlook Calendar Synchronization Is Not Implemented

- [ ] **Status:** Open
- **Problem:** Court and IP deadline jobs send ordinary email only. They do not create calendar events or ICS invitations.
- **Impact:** Deadlines do not automatically appear in Outlook calendars.
- **Decision required:** Choose ICS email invitations, Microsoft Graph after Microsoft 365 adoption, or another approved calendar provider.
- **Proposed fix:** Implement one integration with event IDs, updates, cancellation, timezone handling, and recipient controls.
- **Acceptance criteria:**
  - Creating or changing a supported deadline creates/updates one calendar event.
  - Cancellation removes or cancels the event.
  - Dates use Africa/Addis_Ababa correctly.
  - Access tokens/credentials are stored securely.

### BANK-001: Sinqee Bank Details Are Incomplete

- [ ] **Status:** Blocked by bank information
- **Problem:** Sinqee account numbers exist, but bank address, branch, and SWIFT fields are blank.
- **Impact:** Sinqee wire instructions are incomplete on invoices.
- **Source:** [legal_bill.py](../law_management/law_management/doctype/legal_bill/legal_bill.py#L30)
- **Required information:** Official bank name/address, branch, SWIFT/BIC, account-holder wording, and confirmation for both USD and ETB accounts.
- **Acceptance criteria:**
  - Details are confirmed from an authoritative bank/firm document.
  - Both currencies render correctly in the invoice PDF.
  - No unconfirmed value is guessed.

### KB-001: Confidential Legal Opinion Register

- [ ] **Status:** Implemented and locally tested; cloud deployment and firm validation pending
- **Implemented:** Dedicated Legal Opinion, document-version, and permitted-user records; private DOCX/PDF enforcement; Case/IP Case links; three confidentiality levels; role and record-level permissions; Draft/Review/Returned/Approved/Superseded/Archived lifecycle; reviewer approval; approved-record/file locking; metadata search; legal/IP navigation; and audit/version history.
- **Security model:** Legal Partners have broad access; Legal Associates use author/reviewer/matter/approved-scope access; IP Managers have broad IP access; IP Staff use responsible/approved-scope access; Finance and HR have no access. Opinion File list and direct-record permissions follow the parent opinion.
- **Remaining limitation:** Search covers stored metadata and the client-safe summary, not text inside DOCX/PDF attachments. Taxonomy, retention, anonymization, legal hold, download/external-sharing policy, and whether attachment full-text search is required still need firm confirmation under FD-13.
- **Acceptance criteria:**
  - Access follows approved legal roles and confidentiality restrictions.
  - Draft, Review, Approved, Superseded, and Archived states are auditable.
  - Users can search title, category, legislation, court, date, author, citations, keywords, and client-safe summary.
  - If the firm requires attachment-content search, implement permission-aware DOCX/PDF extraction and indexing before marking this item complete.
  - Client-confidential content cannot leak through lists, search, reports, or email.

### TEST-001: Full IP Test Suite Cannot Create the Standard Test Employee

- [ ] **Status:** Open; changed IP modules pass independently
- **Problem:** The local site makes `Employee.employee_number` mandatory, while Frappe's standard `_Test Employee` fixture does not provide it.
- **Impact:** `bench --site lawfirm.localhost run-tests --app ip_management` stops during fixture creation before the full suite runs.
- **Proposed fix:** Add a test-only fixture/setup hook that supplies a valid employee number, or revise the customization to provide a default in test context without weakening production validation.
- **Acceptance criteria:**
  - The full IP app suite completes test discovery and fixture setup.
  - Production Employee records still require the approved employee number.
  - Patent, IP Case, billing, and scheduler tests remain green.

### TEST-002: Standard HRMS Tests Have No Active Fiscal Year for the Current Date

- [ ] **Status:** Open; custom joining-date renewal tests pass independently
- **Problem:** HRMS test setup requests the default company's fiscal year for 8 August 2026, but the local test site has no active Fiscal Year covering that date.
- **Impact:** The standard HRMS Leave Policy Assignment module test stops in `before_tests` before exercising the DocType or the Law Management override.
- **Proposed fix:** Add an appropriate test Fiscal Year for the local test company or update the shared test setup to create one for the runtime date without altering production accounting periods.
- **Acceptance criteria:**
  - Standard HRMS Leave Policy Assignment tests complete setup.
  - No production Fiscal Year is created or changed merely for tests.
  - The custom joining-date renewal suite remains green.

## Completion Record

Deployment status reviewed on 8 August 2026: the user confirmed that the previously pushed Law Management and IP Management changes were deployed. Feature-specific controlled production checks remain open where identified above. On 9 August 2026, the firm chose to retire IP Task and consolidate every reminder interval into the IP Case email scheduler; this latest local change awaits deployment.

For every completed item, add:

- pull request or commit;
- local test result;
- migration/patch used;
- cloud deployment date;
- roles used for cloud verification;
- any follow-up issue created.

## Global Verification Checklist

- [ ] Automated tests pass for Law Management and IP Management.
- [ ] `bench --site tbestlawllp migrate` completes successfully.
- [ ] Assets build successfully for both custom apps.
- [ ] Scheduler and workers are healthy.
- [ ] System Manager smoke test passes.
- [ ] Legal Partner smoke test passes.
- [ ] Legal Associate smoke test passes.
- [ ] Legal Finance and HR Manager smoke tests pass.
- [ ] IP Manager and IP Staff smoke tests pass.
- [ ] Invoice PDF, currency, VAT, bank, and numbering are verified.
- [ ] Email Queue confirms expected recipients and no duplicate notifications.
- [x] User manual chapters are updated to remove resolved warnings.
