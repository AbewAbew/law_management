# 12. Billing Types and Case Billing Configuration

[Back to the table of contents](README.md) | [Cases](https://lpms.tbestlaw.com/app/case/) | [Legal Service Items](https://lpms.tbestlaw.com/app/legal-service-item/)

## Choose the Billing Type

| Type | Use |
|---|---|
| Hourly | Bill recorded time at each team member's rate. |
| Fixed Fee | Agreed amount paid upfront, on completion, or by milestone; optional success-fee terms. |
| Retainer | Recurring fee with included hours and excess-time billing. |
| Contingency | Fee based on recovery and agreed expense treatment. |

Select the Case currency before entering amounts. USD is default; ETB is supported for Case, milestones, retainers, and Legal Bills. Automated hourly invoices are currently restricted to USD because team rates are configured in USD.

## Payment and Bank Details

Cases contain the contractual billing configuration but do not store payment method, bank account, payment instructions, or general payment notes. Finance selects the receiving bank on the Legal Bill, where the matching USD or ETB account and available wire-transfer details are populated for the invoice. The Legal Bill currently calculates Due Date as Bill Date plus 15 days regardless of the Case Payment Terms, so Finance must review contractual terms before sending.

## Hourly

1. Add every timekeeper to Team Members.
2. Confirm role and Hourly Billing Rate (USD).
3. Set Minimum Billing Increment in minutes.
4. Select Payment Terms and Billing Frequency.
5. Keep Case Currency USD for automated hourly invoicing.

Each time log is rounded upward to the next increment. For a 15-minute increment, 16 minutes becomes 30 billable minutes. Zero/negative time is not billed.

## Fixed Fee

Enter Total Fee and choose Upfront, Milestones, or Completion.

For Milestones, enter unique Milestone Name, Due Date, Amount, and Status. Amounts use the Case currency. Only a milestone marked Ready to Bill can be invoiced. Successful creation links the Legal Bill to that milestone, marks it Invoiced, and blocks another active bill for the same milestone. Cancelling/deleting that generated bill restores the milestone to Ready to Bill. Finance records Paid after confirmed payment.

For Upfront or Completion, a Legal Partner or System Manager verifies the terms and selects **Ready to Bill**, then saves the Case. An authorized billing user selects **Create Invoice**. LPMS creates one draft Legal Bill with a Fixed Fee line equal to Total Fee and links it back to the Case. A zero/missing fee or second active invoice is rejected. Deleting the generated draft clears the link and allows an authorized reissue while keeping the approval in place.

### Success Fee

Select **Success Fee?**, then enter Success Fee Base and Success Fee Percentage. LPMS calculates **Calculated Success Fee** as `base x percentage / 100` in the Case currency.

Under the provisional control policy, only a Legal Partner or System Manager may select **Success Condition Confirmed**. Saving records the confirming User and date/time. After confirmation, an authorized billing user uses **Billing > Create Success Fee Invoice**. LPMS creates a separate draft Legal Bill with the calculation in the description, links it to the Case, and blocks a second active Success Fee invoice. Deleting the generated draft clears the invoice link but retains the confirmation audit so it can be reissued.

The separate-invoice approach avoids changing an existing Fixed Fee or milestone invoice. The behavior is deployed under a provisional control policy; the firm must still confirm whether Partner-only confirmation and mandatory separate invoicing match its engagement and approval practice.

## Retainer

Enter:

- Full Payment;
- Duration in years;
- Total included Hours;
- Payment Frequency: Monthly, Quarterly, Semi-Annually, or Annually;
- Payment Start Date.

Generate Schedule divides total payment and hours equally across periods and calculates Payment End Date. Changing amount, duration, frequency, hours, or start date can regenerate and replace the schedule. Do not change these fields after time or invoices exist without a controlled review.

Excess time is valued using the timekeeper's Team Member rate. Since those rates are USD, use USD for retainers with excess-time billing unless Finance has approved and implemented a conversion method.

## Contingency

Enter Percentage of Recovery, Settlement Amount when known, Expense Handling, and Approved Case Expenses. An open Case may be saved before a final Settlement Amount exists, but it cannot be confirmed or invoiced until the amount is greater than zero.

- Client Pays Expenses Upfront;
- Deducted from Settlement (Before Fee);
- Deducted from Settlement (After Fee);
- Lawyer Advances Expenses.

LPMS calculates and displays Fee Base, Contingency Fee, Expense Reimbursement on Invoice, Invoice Total, and Client Net Recovery using this provisional model:

| Expense handling | Fee base | Invoice lines | Client net calculation |
|---|---|---|---|
| Client Pays Expenses Upfront | Settlement | Fee only | Settlement minus fee |
| Deducted Before Fee | Settlement minus approved expenses | Fee only | Settlement minus expenses minus fee |
| Deducted After Fee | Settlement | Fee only | Settlement minus fee minus expenses |
| Lawyer Advances Expenses | Settlement | Fee plus expense reimbursement | Settlement minus fee minus expenses |

The fee is `Fee Base x Percentage of Recovery / 100`. Only Legal Partner/System Manager may select **Recovery Outcome Confirmed**; saving records the confirming User and date/time. An authorized billing user then selects **Create Invoice**. LPMS creates one separate draft Contingency Legal Bill, blocks duplicates, and preserves confirmation if the draft is deleted for reissue.

The firm must confirm the expense formulas, treatment of advanced expenses, tax/VAT treatment, and whether the displayed Client Net Recovery matches its settlement-distribution practice before production use.

## Legal Service Items

Legal Service Items provide a service name, standard description, and optional standard rate. Create controlled items for recurring services. Only authorized roles should maintain them; Partners have create/read/write permission and System Managers have full permission.

## Change Control

Changing billing type after time logs, schedules, milestones, or invoices exist can orphan or misstate data. Before changing:

1. export/review current time and bills;
2. confirm no invoiced logs will be altered;
3. obtain Partner/Finance approval;
4. record the effective date;
5. update only future billing.

## Configuration Checklist

- [ ] Billing type matches engagement terms.
- [ ] Currency is correct; hourly automation uses USD.
- [ ] Payment fields and instructions are complete.
- [ ] Team roles/rates or fixed/retainer/contingency terms are verified.
- [ ] Retainer schedule or milestone total reconciles to the agreement.
- [ ] Calculated success/contingency breakdown and supporting evidence are reviewed; the provisional policy has firm approval.

[Next: Time Logs and Timesheets](13-time-logs-and-timesheets.md)
