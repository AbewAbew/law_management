# 30. Quick Reference, Checklists, and Glossary

[Back to the table of contents](README.md)

## Core Checklists

### New User and Employee

- Unique enabled System User with approved roles/Profile.
- Active Employee with `TBeST-EMP-` ID, actual joining date, Department, Designation, Reports To, Holiday List.
- One-to-one User ID link and Employee Self Service.
- Approver route, welcome email, login, and least-privilege test.

### Offboarding

- Reassign Cases/tasks/approvals; remove active team/approver entries.
- Employee Left with relieving date; User disabled/sessions revoked.
- Preserve User, Employee, transactions, and audit history.

### Leave

- Leave Type rules, policy days, Joining Date assignment, current work-year dates.
- Annual Leave 16 days years 1-2, +1 every two years.
- Submitted allocations, balance, approvers, evidence, status.

### Expense

- Correct employee/approver and one line per expense.
- Type/account, date, description, amount, line receipt.
- Sanctioned amount, advance/tax, approval, then separate payment status.

### Client and Case

- Duplicate/KYC check, primary Contact/Address, payer/tax/currency.
- Partner creates Case and controls its team and rates; staff maintain permitted Case details, time logs, court dates, and documents.
- Associates gain access/time logging through Team Members.

### Billing

- Search existing bills first.
- Hourly: USD, dates, uninvoiced logs, rates/increments.
- Fixed: Partner/System Manager approval; generated fee or milestone line; Success Fee confirmation and separate calculated invoice.
- Retainer: period, usage/excess/rates; generated bill links and duplicate protection.
- Contingency: calculated recovery/expense breakdown, Partner confirmation, separate generated invoice, and provisional formulas requiring firm approval.
- Final: recipient, number/year, dates, currency, VAT, bank, signatory, PDF.

### IP

- Owner/Customer/POA, Case type/source/currency, lead/email, mark/classes.
- Filing/priority/office action/advertisement/registration evidence and dates.
- Verify saved source/derived dates, Case Lead email, scheduler intervals, completion suppression, Email Queue, and configured non-zero IP service rates.
- Keep Patent and other non-automated dates in the firm's approved calendar procedure.
- Renewal, Recordal, dispute, and the provisional Patent workflow reviewed in Chapters 19-23.

## Naming Conventions

| Record | Format |
|---|---|
| Employee | `TBeST-EMP-00001` |
| Legal Case | `CASE-2026-00001` |
| Legal Bill | `TBeST/INV/001/2027` |
| IP Case | `TBeST/NR/26/00001`, `RW`, `RC`, or `DS` |
| Patent | `ET/P/26/00001`, `ET/UM/26/00001`, or `ET/ID/26/00001` |

## Common Statuses

- Draft: incomplete/editable.
- Submitted: formally posted/approved.
- Cancelled: reversed with history.
- Active/On Hold/Closed: Case lifecycle.
- Open/Approved/Rejected: leave decision.
- Unpaid/Reminder Sent/Escalated/Paid: Legal Bill collection.

## Glossary

| Term | Meaning |
|---|---|
| DocType | Type of Frappe record. |
| Child table | Rows embedded in a parent form. |
| Role | Permission bundle. |
| Module Profile | Controls visible Desk modules, not underlying security. |
| Designation | Employee job title/seniority. |
| Case Team Member | User granted associate/paralegal Case access and time logging. |
| Legal Service Item | Reusable invoice service/description/rate master. |
| Billing increment | Minimum block used to round hourly time upward. |
| Retainer excess | Time beyond allocated hours, valued by timekeeper rate. |
| Carry forward | Unused leave transferred to a later allocation when allowed. |
| KYC/AML/PEP | Client verification, financial-crime risk, and politically exposed person controls. |
| Recordal | Registered IP ownership/name/address/license/merger change. |
| POA | Power of Attorney. |
| IP scheduled reminder | Internal Case Lead email generated from a saved IP Case stage date on an exact configured trigger day. It is not a client email or calendar event. |
| User Manual Wiki | Login-protected common staff guidance synchronized from repository Markdown. It is not approved for confidential legal opinions or attachments. |
| Legal Opinion register | Permission-controlled index of opinion metadata and private DOCX/PDF versions written outside LPMS. |
| Matter Restricted | Opinion confidentiality limited to responsible users, matter access, and explicitly permitted legal/IP staff. |
| Superseded opinion | An approved opinion replaced by a newer approved record while remaining in the audit history. |

## Navigation

- `Ctrl+G`: focus the Frappe search/command bar where supported.
- Browser new tab: compare records, but do not edit the same record in two tabs.
- List Filter: narrow records before export.
- Timeline: comments, assignments, versions, and audit events.
- Attachments: supporting files linked to the current record.
- User Manual: open `/tbest-manual` or use the Legal Desk/IP Management shortcut; login is required.
- Legal Opinions: open `/app/legal-opinion/` or use the Legal Knowledge/IP Management shortcut; a legal or IP professional role is required.

For detailed steps, return to the [complete table of contents](README.md).
