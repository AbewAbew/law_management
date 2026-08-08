# 5. Creating and Maintaining Employee Records

This chapter explains how to create and maintain Employee records without breaking login, HR self-service, approval routing, or historical records.

[Back to the table of contents](README.md) | [Previous: HR Organization Setup](04-hr-organization-setup.md)

## Quick Links

- [Employees](https://lpms.tbestlaw.com/app/employee/)
- [New Employee](https://lpms.tbestlaw.com/app/employee/new-employee)
- [Users](https://lpms.tbestlaw.com/app/user/)
- [Departments](https://lpms.tbestlaw.com/app/department/)
- [Designations](https://lpms.tbestlaw.com/app/designation/)

## 5.1 Recommended Setup Order

For a staff member who will log in:

1. Confirm Department, Designation, manager, approvers, and work email.
2. Create the User with job-function roles.
3. Create the Employee and link the User in **User ID**.
4. Verify Employee Self Service on the User.
5. Send or confirm the welcome email.
6. Test login and self-service access.

Frappe can also create a User from an Employee in some workflows, but User-first setup gives the administrator clearer control of the work email, roles, and Module Profile.

For a worker who never logs in, such as a non-system support employee, create the Employee without a User ID. Leave and expenses can then be entered by authorized HR staff according to firm policy.

## 5.2 Create an Employee

1. Open [New Employee](https://lpms.tbestlaw.com/app/employee/new-employee).
2. Confirm the Series is `TBeST-EMP-`.
3. Enter the person's legal name.
4. Complete all required personal fields.
5. Select **TBeST Law LLP** as Company.
6. Enter Date of Joining and keep Status as **Active** for a current employee.
7. Select Department and Designation.
8. Complete Employment Type, Reports To, Branch, and Holiday List as applicable.
9. Link the correct User ID when the employee uses LPMS.
10. Add contact and payment details.
11. Save and review the generated Employee ID.

The configured series generates identifiers such as `TBeST-EMP-00001`. Do not type an Employee ID manually unless the System Manager is performing an approved migration.

## 5.3 Required Information

The standard Employee form requires core information including:

- first name;
- gender;
- date of birth;
- date of joining;
- company;
- status.

TBeST should additionally complete Department, Designation, employment relationship, work contact, reporting line, Holiday List, and approval-related information before the Employee uses HR processes.

Personal, identity, address, emergency, and bank information is confidential HR data. Enter it only from verified records and do not place it in comments.

## 5.4 Company, Department, and Designation

Use:

- Company: **TBeST Law LLP**;
- Department: the employee's actual organizational unit;
- Designation: the employee's official title;
- Branch: physical office only when Branch reporting is used;
- Employment Type: Full-time, Part-time, Contract, Consultant, or another approved type.

For all three associate levels, the Employee Designation differs but the User role remains Legal Associate:

| Employee title | Department | Designation | User role |
|---|---|---|---|
| Senior Associate | Legal - TLL | Senior Associate | Legal Associate |
| Associate | Legal - TLL | Associate | Legal Associate |
| Junior Associate | Legal - TLL | Junior Associate | Legal Associate |

## 5.5 Date of Joining

Date of Joining is a legal and operational date. HRMS uses it for service length and joining-date-based leave assignments. Enter the employee's actual start date, not the date the Employee record was created.

Changing Date of Joining after leave allocations exist can make service-year and proportional calculations inconsistent. Review Leave Policy Assignments and Leave Allocations whenever this date is corrected.

The annual leave rules and work-year setup will be covered in Chapter 6, **Leave Administration and Initial Setup**.

## 5.6 Employee Status

| Status | Use |
|---|---|
| Active | Currently employed and participating in HR processes. |
| Inactive | Temporarily not active where this status matches firm policy. |
| Suspended | Employment is suspended under an authorized HR process. |
| Left | Employment ended; record the relieving date. |

An active Employee linked to a disabled User fails standard validation in relevant updates. Coordinate Employee status and User status.

## 5.7 Link the User ID

Select the employee's enabled work-email User in **User ID**. One User can be linked to only one active Employee.

If the User is missing:

1. Confirm the User exists and is enabled.
2. Confirm the email spelling.
3. Confirm the User is not linked to another active Employee.
4. Use Advanced Search and inspect active filters.
5. Confirm the User Type is suitable for Desk access.

When **Create User Permission** is enabled, ERPNext can create User Permission entries restricting the user to their own Employee and Company records. This is useful for self-service users, but administrators must test combined roles because broader roles may legitimately require access to other employees.

## 5.8 Employee Self Service

After linking the User:

1. Save the Employee.
2. Open the User.
3. Confirm the standard Employee role was added.
4. Confirm Employee Self Service is assigned.
5. Ask the employee to log out and back in.
6. Test a new Leave Application and Expense Claim.

If Employee Self Service is assigned before the mapping exists, Frappe removes it. Correct the Employee link first, then assign or verify the role.

## 5.9 Reports To and Holiday List

Set **Reports To** to the employee's actual direct manager. Do not use Reports To merely to send leave email to all Partners; configure Department approvers for that purpose.

Select the Holiday List applicable to the employee. If a Company default supplies it automatically, still verify it on a sample leave calculation.

## 5.10 Email and Contact Information

Enter:

- Company Email: the employee's `@tbestlaw.com` address;
- Personal Email: only where HR policy permits and the employee provided it;
- Preferred Contact Email: normally Company Email or User ID for an active system user;
- mobile and office phone numbers as applicable;
- emergency contact name, relationship, and telephone number.

The User ID, Company Email, and Preferred Contact Email serve different functions. Keep them consistent, but do not replace the User ID solely to change a notification preference.

## 5.11 Address and Personal Details

Complete only the information the firm is authorized to retain. Verify dates, identity numbers, marital status, and address information from HR records. Restrict HR access and avoid attaching sensitive documents to unrelated records.

## 5.12 Bank and Payment Information

Enter the employee's verified bank and payment details in the designated HR fields when payroll or reimbursement uses them. A second employee or authorized HR reviewer should verify account numbers before payment.

Do not confuse an employee's reimbursement account with the bank account printed on a client Legal Bill.

## 5.13 Leave and Expense Routing

Approval routing primarily follows the Employee's Department configuration in TBeST:

- legal staff: all configured Partners are notified;
- non-legal Administration staff: Office Manager is notified;
- IP, Accounts, and HR: follow the route approved in [Chapter 4](04-hr-organization-setup.md).

After creating the Employee:

1. Start a draft Leave Application as that user.
2. Confirm the Employee and Department populate correctly.
3. Confirm the explicit Leave Approver is valid.
4. Save a controlled test and verify all Department approvers receive access and email.
5. Repeat with an Expense Claim.

## 5.14 Verify Automatic Employee Selection

When a logged-in employee opens a new self-service HR record, HRMS finds the active Employee whose User ID matches the current User. If the wrong Employee appears or none appears, inspect the User ID mapping and Employee status before entering transactions.

Never share one User between employees. Automatic selection and the audit trail depend on a one-to-one mapping.

## 5.15 Promotions

For a promotion from Junior Associate to Associate or Senior Associate:

1. Record the effective date in the firm's HR documentation.
2. Update the Employee Designation.
3. Keep the Legal Associate User role unless job responsibilities require another role.
4. Update Case Team Member role/rate on active Cases where the new rate applies.
5. Review hourly billing rates and the effective date with Finance.
6. Update Reports To only if the reporting relationship changed.
7. Do not rewrite historical invoices or time records.

## 5.16 Department Transfers

When an employee moves between Legal, IP, Accounts, or Administration:

1. Change the Employee Department and Designation as authorized.
2. Update User roles and Module Profile.
3. Remove obsolete Case and IP assignments.
4. Add required new assignments.
5. Confirm the new Department approver route.
6. Review Employee User Permissions.
7. Test login, record visibility, leave, and expenses.

A transfer affects both organization data and security. Updating only the Department is incomplete.

## 5.17 Deactivate Without Deleting History

For a departing employee:

1. Complete open approvals and transfer work.
2. Record relieving date and set Employee status to **Left**.
3. Disable the linked User.
4. Remove the person from current approval tables and active Case teams.
5. Preserve the Employee, User, timesheets, expenses, leave, and assignments.

Do not delete historical Employee records. They support audit, billing, HR, and legal history.

## Employee Record Checklist

- [ ] Series is `TBeST-EMP-`.
- [ ] Legal name and required personal fields are correct.
- [ ] Actual Date of Joining is entered.
- [ ] Company is TBeST Law LLP.
- [ ] Department, Designation, and Employment Type are correct.
- [ ] Reports To and Holiday List are correct.
- [ ] Enabled User ID is linked, or intentionally blank for a non-system employee.
- [ ] Employee Self Service is active when required.
- [ ] Work email and preferred contact email are correct.
- [ ] Emergency and payment details were verified.
- [ ] Leave and expense routing was tested.
- [ ] The employee can see only the records required for their job.

[Next: Leave Administration and Initial Setup](06-leave-administration.md)
