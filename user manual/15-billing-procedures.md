# 15. Hourly, Fixed Fee, Retainer, and Contingency Invoice Procedures

[Back to the table of contents](README.md) | [Cases](https://lpms.tbestlaw.com/app/case/) | [Legal Bills](https://lpms.tbestlaw.com/app/legal-bill/)

## Hourly Invoice

1. Confirm Case Currency is USD.
2. Review team rates and uninvoiced time.
3. Select **Create Invoice** and choose Billing Period From/To.
4. LPMS selects uninvoiced logs in the inclusive period, applies increment rounding, and groups one line per User and rate.
5. It creates the Legal Bill and marks each included log Invoiced with the bill link.
6. Review recipient, descriptions, hours, rates, VAT, and bank details.

A database lock reduces concurrent duplicate hourly invoicing. If no eligible rows exist, LPMS refuses creation. Never remove the invoice link manually.

## Fixed Fee

### Upfront or Completion

1. Confirm Total Fee, currency, Customer, and Payment Structure.
2. A Legal Partner or System Manager selects **Ready to Bill** and saves the Case.
3. Legal Finance, HR Manager, Legal Partner, or System Manager selects **Create Invoice**.
4. LPMS creates one draft Legal Bill with a Fixed Fee line equal to Total Fee and links it to the Case.
5. Review recipient, VAT, bank details, and PDF before issue.

LPMS rejects zero/missing fees and a second active Fixed Fee invoice. Deleting the generated draft clears the link so the approved fee can be reissued.

### Milestone

1. Set the milestone to Ready to Bill after approval.
2. Save the Case.
3. Select Create Invoice and the milestone.
4. Review the generated Milestone Fee line.
5. Confirm LPMS marked the milestone Invoiced and linked the Legal Bill; later record Paid after verified payment.

LPMS blocks another active invoice for the same milestone. Deleting the generated draft restores the milestone to Ready to Bill.

### Success Fee

1. Confirm the contractual success event and supporting evidence outside LPMS.
2. A Legal Partner or System Manager reviews the Base and Percentage, selects **Success Condition Confirmed**, and saves the Case.
3. Confirm LPMS recorded Confirmed By, Confirmed On, and `Base x Percentage / 100` as the Calculated Success Fee.
4. An authorized billing user selects **Billing > Create Success Fee Invoice**.
5. Review the separate draft invoice, calculation description, recipient, VAT, bank details, and PDF.

LPMS blocks confirmation by other roles, invalid percentages, missing/zero bases, and a second active Success Fee invoice. Deleting the generated draft clears its link for reissue without erasing the Partner confirmation audit.

**Provisional policy for firm confirmation:** only Partner/System Manager confirms the trigger, and the Success Fee is always invoiced separately rather than added to an existing Fixed Fee or milestone invoice.

## Retainer

1. Verify schedule dates, amount, allocated hours, and currency.
2. Record all period Time Logs.
3. Save to update Used Hours, Excess Hours, and Excess Amount.
4. Review 75%/90% alerts and expiry notices.
5. Select Create Invoice and the period.
6. LPMS adds Retainer Fee and, when positive, Retainer Excess Fee.
7. Review excess hours against exported timesheets and timekeeper rates.

Excess time is allocated chronologically: hours within allocation have no excess charge; the portion crossing/after the limit is multiplied by that log user's rate. Missing rates block creation.

Retainer invoice creation marks included Time Logs as invoiced, links the schedule to the bill, and blocks another active invoice for that schedule. Deleting the generated draft releases the schedule and Time Logs for an authorized reissue.

## Contingency

1. Verify final Settlement Amount, Percentage of Recovery, Approved Case Expenses, supporting evidence, and Expense Handling.
2. Review LPMS's calculated Fee Base, Contingency Fee, Expense Reimbursement, Invoice Total, and Client Net Recovery against the engagement terms.
3. A Legal Partner or System Manager selects **Recovery Outcome Confirmed** and saves the Case.
4. Confirm LPMS recorded Confirmed By and Confirmed On.
5. An authorized billing user selects **Create Invoice**.
6. Review the generated Contingency Fee line. When Lawyer Advances Expenses is selected, also review the separate Expense Reimbursement line.
7. Finance verifies VAT/tax, settlement distribution, recipient, bank details, and PDF before issue.

LPMS blocks invalid percentages, negative expenses, non-positive confirmed settlements, negative client recovery, and a second active Contingency invoice. Deleting the generated draft clears its link for reissue without deleting the Partner confirmation audit.

**Provisional policy for firm confirmation:** the four formulas in Chapter 12, Partner-only outcome confirmation, advanced-expense reimbursement, separate invoicing, and tax treatment must be reviewed by the firm before production reliance.

## Final Review for Every Billing Type

- [ ] Engagement terms and trigger were verified.
- [ ] Existing bills were searched to prevent duplicates.
- [ ] Currency and any USD/ETB conversion are appropriate.
- [ ] Timekeeper rates, schedules, milestones, or settlement calculation agree.
- [ ] Customer and recipient details are complete.
- [ ] VAT, bank account, signatory, and PDF are correct.
- [ ] Operational status was updated after issue/payment.

[Next: IP Administration and Master Data](16-ip-administration.md)
