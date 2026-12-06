# 6. Leave Administration and Initial Setup

This chapter is for HR Managers and System Managers. It describes TBeST's joining-date leave year and Ethiopian annual leave calculation.

[Back to the table of contents](README.md) | [Leave Types](https://lpms.tbestlaw.com/app/leave-type/) | [Leave Policies](https://lpms.tbestlaw.com/app/leave-policy/) | [Leave Policy Assignments](https://lpms.tbestlaw.com/app/leave-policy-assignment/) | [Leave Control Panel](https://lpms.tbestlaw.com/app/leave-control-panel/)

## Leave Records and Their Purpose

| Record | Purpose |
|---|---|
| Leave Type | Rules for one category of leave. |
| Leave Policy | Number of days assigned for each Leave Type. |
| Leave Policy Assignment | Connects one Employee to a policy and date range. |
| Leave Allocation | The submitted balance actually available to the Employee. |
| Leave Application | The employee's request to use an allocation. |
| Leave Period | Shared date range used only for Leave Period-based assignments. |

## Configure Leave Types

Create the firm-approved types, such as Annual Leave (Earned Leave), Bereavement Leave, Marriage Leave, Maternity Leave, Sick Leave (100% Pay), Sick Leave (50% Pay), Unpaid Sick Leave, and Exceptional Unpaid Leave.

For each type, review:

- **Is Carry Forward** and Maximum Carry Forwarded Leaves;
- **Expire Carry Forwarded Leaves (Days)**;
- **Is Leave Without Pay** or **Is Partially Paid Leave**;
- salary fraction for partially paid leave;
- **Allow Leave Application After (Working Days)**;
- Maximum Consecutive Leaves Allowed;
- Allow Negative Balance and Allow Over Allocation;
- Include holidays within leaves as leaves;
- encashment settings.

Do not enable carry-forward for bereavement, marriage, maternity, sick, or exceptional leave unless the firm's approved policy requires it. The warnings shown when amending allocations simply explain that non-carry-forward types will not transfer unused balances.

### Annual Leave Type

For the Annual Leave type:

1. Enable **Is Carry Forward** only if approved by firm policy.
2. Set Maximum Leave Allocation Allowed per Leave Period to `0` so increasing service entitlement is not capped at 16.
3. Do not use **Allow Leave Application After** to calculate service entitlement. It is a waiting period and can block applications.
4. Configure carry-forward expiry and encashment only after HR confirms the policy.

The application patch sets the maximum allocation to `0` for Leave Types whose name starts with `Annual Leave`.

## Ethiopian Annual Leave Calculation

For joining-date assignments, LPMS uses the Employee's current service year:

| Work year | Annual entitlement |
|---:|---:|
| 1 | 16 days |
| 2 | 16 days |
| 3 | 17 days |
| 4 | 17 days |
| 5 | 18 days |
| 6 | 18 days |

The pattern continues with one additional day for every two additional service years. This follows Article 77 of Ethiopia's [Labour Proclamation No. 1156/2019](https://natlex.ilo.org/dyn/natlex2/natlex2/files/download/109825/ETH109825.pdf), which also treats 26 service days as one month and provides proportional leave below one year. The calculation uses the Date of Joining and the current anniversary period. For example, an Employee who joined 11 September has a work year from 11 September through 10 September of the next year.

The policy's Annual Allocation must be at least `16`. The code uses the greater of the policy value and 16, then adds the service-year increment. Use `16` in the Leave Policy unless HR has approved a higher contractual base.

For termination before completing a service year, HR must review the legally required proportional entitlement and final settlement. The automated assignment creates the current full work-year allocation; it does not replace a termination calculation.

## Create the Leave Policy

1. Open [Leave Policies](https://lpms.tbestlaw.com/app/leave-policy/).
2. Create one approved TBeST policy.
3. Add each Leave Type once.
4. Set **Annual Allocation** to the firm's entitlement for that type.
5. Set Annual Leave to `16`; LPMS applies service increments automatically.
6. Save and submit the policy where the form requires submission.

The number of days belongs in the Leave Policy detail row, not in Maximum Leave Allocation on the Leave Type.

## Create Joining-Date Assignments

1. Open a new [Leave Policy Assignment](https://lpms.tbestlaw.com/app/leave-policy-assignment/).
2. Select the Employee and Leave Policy.
3. Set **Assignment based on** to **Joining Date**.
4. LPMS calculates Effective From and Effective To for the current anniversary year.
5. Select **Add unused leaves from previous allocations** only when a valid previous allocation exists and carry-forward is intended.
6. Save and submit.
7. Use the assignment action to create allocations if they were not created automatically.

Do not manually force the dates to an old first-year range. If the dates are wrong, correct the Employee Date of Joining and create or amend the assignment again.

## Automatic Anniversary Renewal

After an Employee has at least one submitted **Joining Date** Leave Policy Assignment, LPMS checks the Employee every day. On or after the next joining anniversary, it creates and submits exactly one assignment for the current work year. Submission creates the Leave Allocations using:

- the Leave Policy from the most recent earlier submitted joining-date assignment;
- **no carry-forward**: each work year starts fresh at its entitlement, and unused days from the previous year are not added;
- the Employee's current anniversary dates; and
- the service-year Annual Leave entitlement calculated by LPMS.

The process does not guess an initial policy. HR must create and submit each Employee's first joining-date assignment. It does not renew inactive Employees or assignments based on a shared Leave Period.

Before creating anything, LPMS checks for an assignment already covering the work year, draft or partial overlaps, manual overlapping Leave Allocations, and later carry-forward allocations. An existing submitted assignment is left unchanged. A conflict blocks that Employee only and is included in one consolidated exception email to enabled HR Manager users. If an unexpected save or submission error occurs, LPMS rolls that Employee back and also creates an Error Log.

HR Manager and System Manager can open the [Leave Policy Assignment list](https://lpms.tbestlaw.com/app/leave-policy-assignment/) and select **Preview Anniversary Renewals**. The preview is read-only and shows Employees due for creation, already covered, or blocked for HR review. **Bulk Leave Policy Assignment** remains available for initial setup.

For an Employee who joined on February 29, LPMS derives each boundary from the original joining date. This prevents a gap around leap-year anniversaries.

## Leave Period Assignments

Use **Leave Period** only when all covered employees share a common organizational leave year. TBeST's current annual leave requirement is based on each Employee's joining anniversary, so Joining Date is the normal choice.

## Leave Control Panel

The [Leave Control Panel](https://lpms.tbestlaw.com/app/leave-control-panel/) can create assignments or allocations for multiple Employees. When using Joining Date:

1. select Joining Date;
2. enter the required To Date when the standard panel requests it;
3. select the policy;
4. apply filters;
5. select Employees;
6. preview before creating records.

For anniversary-based allocations, individual Leave Policy Assignments provide the clearest audit trail. Do not create overlapping bulk allocations after individual assignments already exist.

## Carry Forward and Overlap Rules

- Firm policy: annual leave is **not carried forward** between work years. Automatic renewals never carry days over, even if an earlier assignment had Carry Forward ticked.
- Carry-forward requires the Leave Type to permit it.
- A future carry-forward allocation can block backdated allocation changes.
- Submitted allocations for the same Employee, Leave Type, and dates must not overlap.
- Cancel an incorrect submitted allocation before replacing it.
- Amend submitted assignments rather than editing their database values.
- A warning about a non-carry-forward type is informational; verify that the resulting new allocation is still correct.

If starting fresh after test data, cancel and delete test Leave Applications first, then cancel/delete allocations, then assignments. Preserve real employee history.

## Verify Every Employee

For each Employee, confirm:

1. Date of Joining is correct.
2. Current assignment dates match the current work anniversary year.
3. Annual Leave entitlement matches service year.
4. Every required Leave Type has one submitted allocation.
5. Carry-forward appears only where allowed.
6. Available balance displays on a new Leave Application.
7. Department approvers are correct.

## Annual Administration Checklist

- [ ] Use Preview Anniversary Renewals around upcoming work anniversaries.
- [ ] Confirm the daily scheduler is active and processing jobs.
- [ ] Review any anniversary-renewal exception email and resolve the named draft/overlap.
- [ ] Confirm the generated assignment and allocations after each anniversary.
- [ ] Verify Annual Leave service increments.
- [ ] Review carry-forward limits and expiry.
- [ ] Resolve overlapping or future allocations before submission.
- [ ] Test one Leave Application after allocation.
- [ ] Retain cancelled records for audit.

[Next: Applying for Leave](07-leave-applications.md)
