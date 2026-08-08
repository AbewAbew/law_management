# 9. Expense Claim Setup, Submission, Approval, and Payment

This chapter covers the full Expense Claim process for employees, approvers, Finance, and HR.

[Back to the table of contents](README.md) | [Expense Claim Types](https://lpms.tbestlaw.com/app/expense-claim-type/) | [Expense Claims](https://lpms.tbestlaw.com/app/expense-claim/) | [New Expense Claim](https://lpms.tbestlaw.com/app/expense-claim/new-expense-claim)

## Administration Setup

### Expense Claim Types

Create only approved categories, such as transport, court/official fees, accommodation, meals, communication, or office supplies. For each type, map the correct Company expense account. Finance should approve account mappings.

### Accounting Dimensions

Use Cost Center, Project, and Task only when TBeST uses those dimensions in accounting. A Project/Task link does not replace the legal Case reference unless the firm has explicitly mapped that workflow.

### Approvers

Configure Department Expense Approvers:

- Legal: all approved Partners;
- Administration: Office Manager;
- IP, Accounts, and HR: the route approved by management.

The selected Expense Approver and all Department approvers are emailed and receive a document share. This notification does not enforce approval by every recipient.

## Create a Claim

1. Open [New Expense Claim](https://lpms.tbestlaw.com/app/expense-claim/new-expense-claim).
2. Confirm **From Employee**, Employee Name, Department, Company, and Posting Date.
3. Confirm the Expense Approver.
4. Add one row for each receipt or expense.
5. Enter Expense Date, Expense Claim Type, Description, and Amount.
6. Attach that row's receipt in **Receipt Attachment**.
7. Add Cost Center, Project, or Task only when instructed.
8. Add an Employee Advance in Advances when the expense used an existing paid advance.
9. Add taxes and charges only when Finance confirms they apply.
10. Enter an overall Remark when useful.
11. Save and review Total Claimed Amount and Grand Total.
12. Submit according to the approval process.

The custom Receipt Attachment is line-level and remains available after submission. Attach each receipt to the matching line instead of placing all evidence in an unrelated comment.

## Review and Approval

The approver must compare every line to its receipt and business purpose. The **Sanctioned Amount** is the amount approved for reimbursement and cannot exceed the claimed Amount.

To approve:

1. review Employee, dates, category, descriptions, and receipts;
2. check duplicates and any advance;
3. enter or confirm sanctioned amounts;
4. set Approval Status to **Approved**;
5. submit the document;
6. record any adjustment in a comment.

To reject, document the reason, set Approval Status to **Rejected**, and submit. Do not approve a claim with missing evidence unless the firm's written exception policy permits it.

## Advances, Taxes, and Payment

- Link only submitted, paid Employee Advances belonging to the claimant.
- Total allocated advance cannot exceed the sanctioned amount plus applicable taxes.
- Taxes and charges require Finance review.
- An Approved submitted claim with a payable amount normally becomes **Unpaid** until reimbursement is recorded.
- Finance records payment through the appropriate accounting transaction and verifies Mode of Payment and Clearance Date.
- **Is Paid** and Status should reflect actual accounting/payment state, not merely management approval.

## Statuses

| Field | Typical values | Purpose |
|---|---|---|
| Approval Status | Draft, Approved, Rejected | Management decision. |
| Document status | Draft, Submitted, Cancelled | Frappe accounting lifecycle. |
| Status | Draft, Submitted, Unpaid, Paid, Rejected, Cancelled | Combined operational/payment state. |

Approval and payment are separate steps.

## Correct or Cancel a Claim

- Edit a draft before submission.
- Cancel an incorrect submitted claim if accounting rules allow, then amend it.
- Reverse or correct linked payment/accounting entries before cancellation where required.
- Do not delete a paid claim or remove its evidence.

## Troubleshooting

### Receipt field is missing

The `law_management` migration containing **Receipt Attachment** may not have run. Ask the System Manager to migrate and clear cache.

### Employee does not populate

Repair the User-to-Employee mapping and confirm Employee is Active.

### Approver did not receive email

Check Department approver rows, enabled User/email, Email Queue, and the explicit Expense Approver.

### Permission denied

Confirm the user has Employee Self Service or the appropriate Expense Approver/HR role and access to the Employee Company.

## Claimant Checklist

- [ ] Correct Employee, Company, Posting Date, and approver.
- [ ] One clear line per expense.
- [ ] Correct type, date, description, and amount.
- [ ] Receipt attached to each line.
- [ ] Advance and accounting dimensions linked when applicable.
- [ ] Totals reviewed before submission.

## Approver and Finance Checklist

- [ ] Business purpose and receipts verified.
- [ ] Duplicate claims checked.
- [ ] Sanctioned amounts recorded and not above claimed amounts.
- [ ] Advance and taxes reviewed.
- [ ] Decision and reason recorded.
- [ ] Payment status updated only after reimbursement/accounting entry.

[Next: Creating and Maintaining Clients](10-clients-and-kyc.md)
