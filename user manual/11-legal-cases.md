# 11. Creating and Managing Legal Cases

[Back to the table of contents](README.md) | [Legal Cases](https://lpms.tbestlaw.com/app/case/) | [New Case](https://lpms.tbestlaw.com/app/case/new-case)

## Access Rules

Legal Partners, System Managers, Legal Finance, and HR Managers can create Cases, see all Cases, and edit them (for example to correct a mistyped Reference No.), including the Team Members table. Only Partners and System Managers can delete Cases or give the Partner-only billing approvals. Associates and paralegals see and edit only Cases where they are Case Team Members, but they cannot change the Team Members table.

## Create a Case

1. Confirm the Customer and KYC are ready.
2. Open [New Case](https://lpms.tbestlaw.com/app/case/new-case).
3. Enter Case Title and Client.
4. Select Status and Billing Type.
5. Select Currency, normally USD or ETB; USD is the default.
6. Select Case Lead. The list contains enabled Legal Partners and Legal Associates only.
7. Add Reference Number and Description.
8. Configure billing using Chapter 12.
9. Add Team Members.
10. Add court details when needed.
11. Save and review the generated ID such as `CASE-2026-00001`.

Statuses are Draft, Pending Activation, Active, On Hold, and Closed. Use Active only when work is authorized. On Hold and Closed do not automatically cancel tasks, deadlines, or invoices; review them separately.

## Team Members

Only a Legal Partner, System Manager, or the built-in Administrator can add, remove, or edit Case Team Members. This restriction covers the selected User, Case role, and hourly billing rate. Associates and paralegals can view the team but cannot remove themselves or other members.

Add each working lawyer with one Case role: Partner, Senior Associate, Associate, or Junior Associate. Finance is available as a table role, but legal team filtering normally offers users with legal roles.

The **Add Legal Department** table button retrieves active Employees in the Legal Department who have linked enabled Users and maps their Designation/roles to a Case role and standard USD rate. Existing rows are skipped. Review the result and remove anyone who should not have matter access before saving.

Default USD rates are Partner 250, Senior Associate 230, Associate 200, and Junior Associate 150. A Case-specific override may be entered when authorized.

Team membership controls associate visibility, time logging, and the Assign dialog. Case Lead alone is not enough for time logging; add the lead to Team Members too.

## Tasks, Documents, and Assignments

Use attachments for matter documents, comments for auditable discussion, and Assign/ToDo for action ownership. On a Case, assignment choices are filtered to Case Team Members. Do not use assignment to grant an outsider access.

## Court Appearances

Select **Court Appearance Needed?**, then add rows containing Legal Staff, Court, Court Number, Next Appointment Date/Time, and Notes. The assigned Legal Staff should also be a Case Team Member.

Daily reminders are sent seven days before, one day before, and on the date to the row's Legal Staff and all Case Team Members.

## Maintain and Close

- Correct factual fields while preserving comments and history.
- Do not remove invoiced time logs.
- Before On Hold or Closed, review court dates, tasks, unbilled time, retainers, and unpaid Legal Bills.
- Ask a Legal Partner or System Manager to remove team access when it is no longer justified. Do not erase historical billing records.

## Case Checklist

- [ ] Customer/KYC checked.
- [ ] Title, status, currency, and billing type correct.
- [ ] Case Lead is a lawyer and also in the team when working on the Case.
- [ ] Only required team members were added.
- [ ] Team roles and rates were reviewed.
- [ ] Billing configuration is complete.
- [ ] Court appearances, tasks, and documents are recorded.
- [ ] Associate visibility was tested.

[Next: Billing Types and Configuration](12-billing-types-and-configuration.md)
