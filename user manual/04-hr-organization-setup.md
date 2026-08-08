# 4. HR Organization Setup

This chapter explains the organization masters that must exist before Employee records, leave routing, and expense routing are configured. It is intended for System Managers and the Office Manager/HR Manager.

[Back to the table of contents](README.md) | [Previous: User Accounts](03-user-accounts.md)

## Quick Links

- [Company](https://lpms.tbestlaw.com/app/company/)
- [Departments](https://lpms.tbestlaw.com/app/department/)
- [Designations](https://lpms.tbestlaw.com/app/designation/)
- [Employment Types](https://lpms.tbestlaw.com/app/employment-type/)
- [Branches](https://lpms.tbestlaw.com/app/branch/)
- [Holiday Lists](https://lpms.tbestlaw.com/app/holiday-list/)
- [Employees](https://lpms.tbestlaw.com/app/employee/)

## 4.1 Company and the `- TLL` Suffix

The firm Company is **TBeST Law LLP** and its company abbreviation is **TLL**. ERPNext uses the company abbreviation to distinguish company-specific master records. A Department entered as `Legal` can therefore appear as:

`Legal - TLL`

`TLL` means **TBeST Law LLP**. It is not an employee type or permission. Do not manually add another `- TLL` when creating a Department if ERPNext appends it automatically.

Changing the Company abbreviation after transactions exist can rename linked records and should not be done casually.

## 4.2 Departments

A Department identifies the organizational unit where an employee works. It supports reporting, Employee filtering, and approval routing.

Recommended active Departments are:

| Department | Typical employees | Approval route |
|---|---|---|
| Legal - TLL | Partners, Senior Associates, Associates, Junior Associates | All configured Partners |
| IP - TLL | IP Manager and IP Staff | Partners or the approved IP/management route |
| Accounts - TLL | Finance/Accounts staff | Partners or the designated management route |
| Administration - TLL | Office support, driver, cleaner, and other non-legal staff | Office Manager |
| Human Resources - TLL | Use only if HR is treated as a separate unit | Approved management route |

Use the firm's actual organization. Do not create a Department only because ERPNext includes it by default.

### Create a Department

1. Open [Departments](https://lpms.tbestlaw.com/app/department/).
2. Select **Add Department**.
3. Enter the Department name without duplicating the company suffix.
4. Select **TBeST Law LLP** as Company.
5. Select a parent Department only when building a genuine hierarchy.
6. Save.

### Remove Unused Default Departments

ERPNext may include manufacturing, sales, dispatch, marketing, production, purchase, quality, or other sample/default Departments that the firm does not use.

Before deleting one:

1. Filter Employees and transactions by that Department.
2. Move any incorrectly linked records to the correct Department.
3. Check child Departments.
4. Delete it only if it has no required links.
5. If deletion is blocked or history must remain, disable it instead.

Never delete an active Department simply to make the list shorter.

## 4.3 Designations

A Designation is the employee's position or seniority. Recommended legal Designations are:

- Managing Partner;
- Partner or Senior Partner, matching the firm's official titles;
- Senior Associate;
- Associate;
- Junior Associate.

Recommended supporting Designations should follow the titles actually used by the firm, for example:

- IP Manager;
- IP Officer or IP Staff;
- Finance Officer, Accounts Officer, or Accountant;
- Office Manager;
- Administrative Assistant;
- Driver;
- Cleaner.

Avoid duplicate names that mean the same thing, such as both `Associate` and `Associate Lawyer`, unless the firm intentionally distinguishes them.

### Create a Designation

1. Open [Designations](https://lpms.tbestlaw.com/app/designation/).
2. Select **Add Designation**.
3. Enter the official job title.
4. Leave **Appraisal Template** blank unless a formal appraisal process has already been configured.
5. Save.

An Appraisal Template defines performance criteria for employees in that Designation. It does not affect roles, salary, leave, billing rates, or reporting lines.

### Remove Unused Default Designations

Delete unused defaults only when no Employee or other record links to them. If a Designation has historical use, keep it and stop assigning it to new Employees. Removing it is not required for correct permissions.

## 4.4 Department Versus Designation Versus Role

Example for a Senior Associate:

- Department: `Legal - TLL`
- Designation: `Senior Associate`
- User role: `Legal Associate`

The Department determines where the employee sits in the organization. The Designation states seniority. The User role controls LPMS permissions. Changing one does not automatically update the others.

## 4.5 Employment Types

Employment Type describes the contractual relationship, such as:

- Full-time;
- Part-time;
- Contract;
- Consultant;
- Intern, if used by the firm.

Use consistent labels. Do not use Employment Type to represent a Department or seniority.

## 4.6 Branches

Use a Branch only if TBeST needs to distinguish physical offices or operational locations. If the firm operates from one office and does not report by Branch, the field can remain blank unless another configuration requires it.

## 4.7 Reporting Lines

The Employee **Reports To** field creates the managerial hierarchy.

- Associates normally report to the Partner responsible for them under firm policy.
- Administrative support staff may report to the Office Manager.
- A top-level Partner can have no Reports To value.
- An Employee cannot report to themselves.

Keep reporting lines free from loops. `A reports to B` and `B reports to A` is invalid organizational data even if the form does not immediately show every consequence.

**Reports To is not the same as Leave Approver or Expense Approver.** Approval routing must be configured separately.

## 4.8 Holiday Lists

A Holiday List defines non-working days used by leave and attendance calculations.

1. Create or open the Holiday List for the relevant year or period.
2. Confirm weekends and Ethiopian public holidays.
3. Set the Company where required.
4. Assign the list to Employees or configure the Company default.
5. Verify a sample Leave Application across a holiday.

Do not change a historical Holiday List without reviewing its effect on submitted leave and attendance records.

## 4.9 Configure Department Approvers

TBeST's application sends each new Leave Application and Expense Claim to all approvers configured for the employee's Department, in addition to the explicit approver on the document. Each enabled approver receives an email and a document share. Duplicate recipients are removed, and the employee is excluded from their own approver list.

### Legal Staff: All Partners

For `Legal - TLL`:

1. Open the Department.
2. In **Leave Approvers**, add each Partner's enabled User ID.
3. In **Expense Approvers**, add each Partner's enabled User ID.
4. Save.
5. Create one test Leave Application and one test Expense Claim.
6. Confirm every Partner receives an email and can open the request.

The application notifies all configured Partners. The firm must still decide whether one Partner's approval is sufficient or whether a workflow requiring multiple approvals is needed. Emailing all Partners does not itself enforce unanimous approval.

### Non-Legal Support Staff: Office Manager

For `Administration - TLL`, configure the Office Manager in Leave Approvers and Expense Approvers. This supports the firm's decision that leave for non-system or non-legal staff such as the driver and cleaner is handled by the Office Manager.

### Other Departments

The firm should explicitly decide the approval route for IP, Accounts, and Human Resources. Do not assume that the reporting manager is automatically the approver.

## 4.10 Prevent Approval Problems

- Do not add the employee as their own Department approver.
- Use enabled Users with correct email addresses.
- Ensure approvers have the required HR approval roles.
- Remove departing approvers promptly.
- Test both email delivery and document access.
- Avoid circular Reports To relationships.
- Document temporary substitute approvers.

## HR Organization Setup Checklist

- [ ] Company is TBeST Law LLP and abbreviation is TLL.
- [ ] Only genuine Departments are active.
- [ ] Legal seniority is represented by Designation.
- [ ] Employment Types use consistent names.
- [ ] Branches are used only when needed.
- [ ] Reports To relationships are accurate and have no loops.
- [ ] Holiday Lists are current and assigned.
- [ ] Legal Department contains all approved Partners in both approver tables.
- [ ] Administration routes leave and expenses to the Office Manager.
- [ ] IP, Accounts, and HR approval routes are documented and tested.

[Next: Creating and Maintaining Employee Records](05-employee-records.md)
