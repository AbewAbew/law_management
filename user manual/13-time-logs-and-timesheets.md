# 13. Time Logs, Activity Types, Rates, and Timesheet Exports

[Back to the table of contents](README.md) | [Cases](https://lpms.tbestlaw.com/app/case/)

## Who Can Log Time

Time Logs appear for Hourly and Retainer Cases. The logged-in User must be in Case Team Members. When a non-member adds a row, the browser removes it and shows **Only case team members can log time on this case.** Server validation enforces the same rule on save.

The User field is read-only and fills with the current User. One employee must not enter time through another person's login.

## Add a Time Log

1. Open the assigned Case.
2. In Time Logs, add a row.
3. Confirm User.
4. Enter Date, Hours, Minutes, Activity Type, and a client-appropriate Description.
5. Save the Case.
6. Review calculated Billable Hours, Applied Rate, and Billing Amount for Hourly Cases.

Use Hours and Minutes together; do not enter decimal hours in the Hours field. Describe the work sufficiently for invoice review without exposing privileged detail unnecessarily.

## Activity Types

Activity Type is an autocomplete field. Select an existing value or type a clear new one directly in the table. On Case save, LPMS creates any missing Activity Type, making it available to other users.

Legal Partner, Legal Associate, and Legal Paralegal have Activity Type create permission. Use consistent names and check existing options before adding a near-duplicate.

## Rates and Rounding

The applied rate comes from the matching Case Team Member row. A non-zero custom rate overrides the standard role rate. Standard rates are USD 250/230/200/150 for Partner/Senior Associate/Associate/Junior Associate.

For Hourly Cases, duration rounds upward to the Case Minimum Billing Increment. Billing Amount is Billable Hours multiplied by Applied Rate. Retainer usage uses actual entered hours and minutes rather than hourly minimum-increment rounding.

## Correct Time

An uninvoiced row can be corrected by an authorized Case user. Once invoiced, Date, User, Activity Type, Hours, Minutes, Description, rate, billable values, Invoiced flag, and Legal Bill link cannot be changed, and the row cannot be deleted.

To reverse an incorrect invoiced time log, authorized Finance must first delete the linked Legal Bill. Deletion releases hourly logs by clearing their invoice flags. Preserve evidence and obtain approval before deleting a bill.

## Export Timesheets

Select **Export Timesheets** on a Case and choose **PDF** or **CSV (Excel)**. Hourly Cases export all rows. Retainer Cases allow All Periods or one schedule period. The export includes Date, User, Activity Type, Hours, Minutes, calculated hours, and Description. Dates are written as `01 December 2026`.

To see time across Cases, open **Timesheets** on the Legal Desk. It lists time logs from every Case you are allowed to see (team members see only their own Cases) and can be filtered by date range, Case, and User. Use **Export PDF** for a PDF, or the report menu's Export for Excel/CSV.

Exports contain client information. Store and send them securely.

## Before Invoicing

- confirm every timekeeper is in Team Members;
- confirm role and non-zero rate;
- review dates and descriptions;
- remove accidental duplicate uninvoiced rows;
- confirm the billing period;
- check the Invoiced flag and Legal Bill link.

## Timekeeper Checklist

- [ ] Correct Case and date.
- [ ] My User appears automatically.
- [ ] Activity Type is existing or intentionally new.
- [ ] Hours/minutes and description are accurate.
- [ ] Case saved without a membership error.
- [ ] I did not alter invoiced rows.

[Next: Legal Bills and Invoices](14-legal-bills-and-invoices.md)
