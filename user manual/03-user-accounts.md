# 3. Creating and Managing User Accounts

This chapter is for System Managers and other authorized account administrators.

[Back to the table of contents](README.md) | [Previous: Roles and Permissions](02-roles-and-permissions.md)

## Quick Links

- [Users](https://lpms.tbestlaw.com/app/user/)
- [New User](https://lpms.tbestlaw.com/app/user/new-user)
- [Employees](https://lpms.tbestlaw.com/app/employee/)
- [Email Queue](https://lpms.tbestlaw.com/app/email-queue/)
- [System Settings](https://lpms.tbestlaw.com/app/system-settings/System%20Settings)

## 3.1 Information to Collect

Before creating an account, obtain:

- full name as the firm uses it;
- unique work email address;
- job title and Employee Designation;
- Department;
- required Frappe roles;
- required Module Profile;
- reporting manager;
- leave and expense approval route;
- whether the person is an employee, consultant, or read-only external user;
- date the account should become active.

Use the approved staff list. Resolve uncertain roles before creating the account.

## 3.2 Check for an Existing User

1. Open [Users](https://lpms.tbestlaw.com/app/user/).
2. Filter by **Email** and search for the work address.
3. Search by the person's name as a second check.
4. If an account exists, update it instead of creating a duplicate.

The User name is normally the email address. A person should not have multiple active Users without a documented reason.

## 3.3 Create a User

1. Open [New User](https://lpms.tbestlaw.com/app/user/new-user).
2. Enter the work email address.
3. Enter first, middle, and last names accurately.
4. Leave **Enabled** selected when the person should be able to log in now.
5. Select **System User** for employees who use the Desk.
6. Select the approved Module Profile and default workspace.
7. Add the approved roles.
8. Decide whether to send the welcome email now.
9. Save.

Do not use **Website User** for ordinary staff. Website Users are intended for portal access and do not receive normal Desk access.

## 3.4 Assign Roles

Use the role matrix in [Chapter 2](02-roles-and-permissions.md). Common examples are:

- Partner: Legal Partner + Employee Self Service;
- Senior/ordinary/Junior Associate: Legal Associate + Employee Self Service;
- Accounts: Legal Finance + Employee Self Service;
- Office Manager: HR Manager + Legal Finance + Employee Self Service;
- IP lead: IP Manager + Employee Self Service;
- IP team: IP Staff + Employee Self Service.

Add IP or legal roles only when the person actually works in both practices. Avoid System Manager except for trusted platform administrators.

## 3.5 Employee Self Service Requires an Employee

Frappe validates Employee Self Service against the Employee master. If the User is not linked to an Employee, saving the User can display:

> Removed Employee Self Service role as there is no mapped employee.

Use this order:

1. Create the User with the person's job roles.
2. Create the Employee and select that User in **User ID**.
3. Save the Employee.
4. Return to the User and verify Employee Self Service.

Saving an Employee linked to a User also adds the standard **Employee** role when missing. Employee Self Service is the narrower HR self-service user type/role used by HRMS.

## 3.6 Module Profile and Default Workspace

Select a Module Profile that matches the employee's work. Then choose the most useful default workspace, for example Legal Desk, IP Management, or HR.

The profile cleans up navigation, but roles remain authoritative. After saving, test that the User cannot reach restricted records by direct URL.

## 3.7 Send the Welcome Email

When **Send Welcome Email** is selected, Frappe queues an account setup message containing a password link.

Before sending:

- confirm the email spelling;
- confirm outgoing email is enabled;
- create the Employee link promptly if Employee Self Service is required;
- avoid sending repeated setup messages in a short period.

To resend access, use the User's password reset action rather than creating another User.

## 3.8 Password Reset Rate Limit

Password reset generation is rate-limited to protect the site. The standard default is three requests per hour per public IP address, although System Settings can change the limit. Because multiple TBeST employees may share one office public IP, onboarding many users at once can reach the limit.

For bulk onboarding:

1. Confirm the configured **Password Reset Link Generation Limit** in System Settings.
2. Space out reset requests.
3. Do not click resend repeatedly.
4. Check Email Queue before trying again.
5. Increase the limit temporarily only when authorized, then restore an appropriate value.

The previously recommended onboarding value for the 12-user office setup was `20`; administrators should review it after onboarding rather than leaving an unnecessarily high limit without review.

## 3.9 Verify Email Delivery

Open [Email Queue](https://lpms.tbestlaw.com/app/email-queue/) and filter by the recipient or creation time.

| Queue result | Action |
|---|---|
| Sent | Ask the user to check inbox, spam, and quarantine. |
| Not Sent / Pending | Wait for the mail worker; do not create duplicate messages. |
| Error | Open the queue record, read the error, and correct the email account or recipient. |
| No queue entry | The action may have been blocked before email creation; check the User and rate-limit message. |

## 3.10 Link the User to an Employee

1. Open or create the Employee record.
2. In **User ID**, select the User's work email.
3. Keep the Employee **Active** if the User is enabled.
4. Enable **Create User Permission** when the employee should be restricted to their own Employee record through standard User Permissions.
5. Save.

One enabled User cannot be linked to more than one active Employee. If a User is missing from the User ID list, check:

- the User is enabled;
- the User is a System User when Desk access is required;
- it is not already linked to another active Employee;
- the search filters are not excluding the User;
- the email was entered exactly.

Use **Advanced Search** in the link field to inspect filters. Do not bypass a valid duplicate mapping by creating another User.

## 3.11 Change Roles After Onboarding

1. Confirm the change with the responsible manager.
2. Update the Employee Designation when the job title changed.
3. Update User roles when permissions changed.
4. Update the Module Profile if the person's workspaces changed.
5. Review Case Team membership, assignments, and approval routing.
6. Ask the user to log out and back in.
7. Test access.

A promotion from Junior Associate to Associate or Senior Associate normally changes the Designation, not the Legal Associate role.

## 3.12 Temporarily Disable a User

Open the User, clear **Enabled**, and save. Use this for extended suspension or urgent access removal.

Disabling the User prevents login but preserves documents, comments, ownership, and the audit trail. Reassign urgent work and approval duties before or immediately after disabling.

## 3.13 Offboard a Departing User

1. Confirm the departure date and authorization.
2. Reassign open Cases, tasks, approvals, and ToDos.
3. Remove the person from active Case teams where appropriate.
4. Change the Employee status to **Left** and record the relieving date.
5. Disable the User.
6. Remove unnecessary elevated roles and API access.
7. Revoke active sessions using the available User/session action.
8. Preserve the User and Employee records for history.
9. Confirm that email forwarding and mailbox retention follow firm policy.

Do not delete a User or Employee that owns business records.

## 3.14 Audit User Access

Periodically review:

- enabled and disabled accounts;
- last login;
- System Manager assignments;
- users with Legal Partner, Legal Finance, HR Manager, or IP Manager;
- unusual role combinations;
- Users without Employee records;
- Employees without User IDs;
- users who have left the firm;
- Module Profiles and default workspaces.

## 3.15 Troubleshooting

### The user cannot log in

Confirm the User is enabled, the email is correct, and a password was set. Send one reset request and check Email Queue.

### The user sees too many modules

Review Module Profile and roles. Remember that hiding a module alone does not remove permission.

### The user cannot see a Case

Partners, Finance, HR Manager, and System Manager have broader visibility. An associate or paralegal must be listed in Case Team Members.

### Employee Self Service disappears

Link the User to an active Employee, save the Employee, then verify the role again.

### User ID does not list the user

Check whether the User is disabled, filtered by User Type, or already mapped to another active Employee.

### Welcome email does not arrive

Inspect Email Queue, spam, recipient spelling, outgoing email configuration, and the password-reset rate limit.

## User Onboarding Checklist

- [ ] Existing Users were checked first.
- [ ] Work email and legal name are correct.
- [ ] User Type is System User.
- [ ] Only approved roles are assigned.
- [ ] Module Profile and default workspace are correct.
- [ ] Employee is linked to the User.
- [ ] Employee Self Service remains assigned.
- [ ] Welcome email is Sent in Email Queue.
- [ ] The user completed first login.
- [ ] Access was tested without Administrator privileges.

[Next: HR Organization Setup](04-hr-organization-setup.md)
