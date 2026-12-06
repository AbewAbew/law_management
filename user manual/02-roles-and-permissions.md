# 2. Roles, Modules, Permissions, and Record Visibility

This chapter explains how access is designed for TBeST. System Managers should use it when onboarding users or reviewing access.

[Back to the table of contents](README.md) | [Previous: Getting Started](01-getting-started.md)

## Quick Links

- [Users](https://lpms.tbestlaw.com/app/user/)
- [Role Permission Manager](https://lpms.tbestlaw.com/app/permission-manager)
- [Cases](https://lpms.tbestlaw.com/app/case/)
- [Legal Bills](https://lpms.tbestlaw.com/app/legal-bill/)
- [IP Cases](https://lpms.tbestlaw.com/app/ip-case/)
- [Patent Applications](https://lpms.tbestlaw.com/app/patent-application/)

## 2.1 Four Different Concepts

| Concept | Example | Purpose |
|---|---|---|
| Job title | Senior Associate | The title used by the firm. |
| Employee Designation | Senior Associate | HR classification stored on the Employee record. |
| Role | Legal Associate | Permission to perform actions in LPMS. |
| Module Profile | Legal | Controls which modules are shown in the Desk. |

A designation does not automatically grant permissions. A module profile does not replace roles. Roles are the primary permission mechanism.

## 2.2 TBeST Roles

### Legal Partner

For Partners who need firm-wide legal access. Partners can create Cases, manage legal work, view all Cases, and create Legal Bills. This is also the only ordinary legal role permitted to create a new Case.

### Legal Associate

For Senior Associates, Associates, and Junior Associates. All three seniority levels use the same Frappe role; their seniority belongs in the Employee **Designation** and, where relevant, the Case Team Member **Role**. Associates can work on Cases in which their User is listed as a Case Team Member. They cannot create Cases.

### Legal Paralegal

For paralegal staff if the firm hires them. TBeST currently has no paralegal, so this role should not be assigned merely as a substitute for an associate or administrative role.

### Legal Finance

For Accounts or Finance staff responsible for legal billing. The role can create and edit Customer profiles, create and edit every Case (including the Team Members table, but not deleting Cases), create and edit Legal Bills, and use the Case invoice actions. It cannot delete Customers. Case content access is provided only to support billing.

### IP Manager

For the IP practice lead. It has broad access to IP Cases and Patent Applications, including creation and management.

### IP Staff

For staff working on IP matters under the IP Manager. It can read, create, and update the principal IP records, but does not receive the same deletion authority as the IP Manager.

### HR Manager

For the Office Manager or HR administrator. It manages Employee and HR processes. In this installation, HR Manager can also create and edit every Case (including Team Members, but not delete Cases) and can create Legal Bills because the Office Manager shares Finance responsibilities.

### Employee Self Service

For employees who submit their own leave applications, expense claims, and other supported HR transactions. The User must be linked to an Employee record. Frappe removes this role when no mapped Employee exists.

### System Manager

For platform administration, configuration, security, and user management. It provides very broad access and should be limited to the minimum number of trusted administrators.

## 2.3 Recommended Role Combinations

| Staff function | Recommended roles |
|---|---|
| Managing Partner | Legal Partner + Employee Self Service; add IP Manager only if responsible for IP |
| Other Partner | Legal Partner + Employee Self Service; add IP Manager if applicable |
| Senior Associate | Legal Associate + Employee Self Service |
| Associate | Legal Associate + Employee Self Service |
| Junior Associate | Legal Associate + Employee Self Service |
| IP practice lead | IP Manager + Employee Self Service; add a legal role only if the person also handles legal Cases |
| IP team member | IP Staff + Employee Self Service; add Legal Associate only when required for legal Cases |
| Accounts staff | Legal Finance + Employee Self Service |
| Office Manager | HR Manager + Legal Finance + Employee Self Service |
| System administrator | System Manager, plus job-function roles only when the person also performs those jobs |

Do not assign **System Manager** to solve an ordinary access problem. Correct the job role or record assignment instead.

## 2.4 Recommended Module Visibility

Module Profiles keep the Desk focused. They hide modules from navigation; they are not a security boundary.

| User function | Modules normally shown |
|---|---|
| Partners and Associates | Law Management, Contacts, HR self-service |
| Legal Finance / Accounts | Law Management, Contacts; Accounting only when ERP accounting features are actually used |
| Office Manager / HR Manager | HR, Law Management, Contacts |
| IP Manager and IP Staff | IP Management, Contacts, HR self-service; Law Management only when the user also performs legal or billing work |
| System Manager | All modules needed for administration and support |

Use the reviewed firm-specific Module Profiles, such as `TBeST Legal`, `TBeST IP`, `TBeST Finance`, and `TBeST HR`. A generic **Legal** profile may remain from initial setup; do not assign it without checking its selected modules. Test every profile with a non-administrator account after changing it.

## 2.5 Case Permissions

The application enforces the following model:

| Role | Create Case | View Cases | Edit Case | Create invoice from Case |
|---|---:|---|---|---:|
| System Manager | Yes | All | Yes | Yes |
| Legal Partner | Yes | All | Yes | Yes |
| Legal Associate | No | Team membership only | Assigned Case fields and own Time Logs; not Team Members | No |
| Legal Paralegal | No | Team membership only | Assigned Case fields and own Time Logs; not Team Members | No |
| Legal Finance | Yes | All | Yes, including Team Members; cannot delete | Yes |
| HR Manager | Yes | All | Yes, including Team Members; cannot delete | Yes |

The **Case Lead** field accepts enabled users with Legal Partner or Legal Associate roles. Case Lead is not a substitute for adding the person to the Case Team when team-member access or time logging is required.

Associates and paralegals must be in the Case Team Members table to see and update a Case. Only Case Team Members can log time on that Case. Legal Partners, Legal Finance, HR Managers, System Managers, and the built-in Administrator can add, remove, or edit Case Team Members and their billing rates. Partner-only approvals (Fixed Fee Ready to Bill, Success Fee and Contingency outcome confirmation) stay with Legal Partners and System Managers.

## 2.6 Legal Bill Permissions

System Manager, Legal Partner, Legal Finance, and HR Manager can create and update Legal Bills. Partners, Finance, and the Office Manager should still follow the firm's review and approval process before issuing an invoice.

Finance and HR Managers may correct Case details, but Partner-only billing approvals on the Case remain with Legal Partners.

## 2.7 IP Permissions

| Role | IP Case | Patent Application |
|---|---|---|
| System Manager | Full access | Full access |
| IP Manager | Create, read, update, and delete | Create, read, update, and delete |
| IP Staff | Create, read, and update | Create, read, and update; no deletion |

Assign legal roles separately when an IP employee also needs access to legal Cases. Do not assume IP access grants legal access.

## 2.8 Leave and Expense Approval Access

Approval routing is separate from the employee's job role. TBeST uses Department approver lists:

- all Partners are leave and expense approvers for legal staff;
- the Office Manager handles non-legal support staff in Administration;
- the explicitly selected approver and the configured Department approvers receive access and notifications;
- the employee must not approve their own request.

Approvers need the relevant HR approval role and a valid enabled User linked to an Employee where required. Detailed setup is in Chapters 4, 7, 8, and 9.

## 2.9 Permission, Sharing, and Assignment

- **Role permission** defines what a category of user can do with a DocType.
- **Record-level logic** can further restrict which records are visible, such as Case Team membership.
- **Sharing** grants a named user access to one document. TBeST approval notifications use sharing to give approvers access to a specific request.
- **Assignment** asks a user to perform work; it does not automatically bypass role permissions.

Use sharing for a justified exception, not as a replacement for correct role setup.

## 2.10 Access Review Procedure

After creating or changing a user:

1. Confirm the person's actual job and departments.
2. Assign only the required roles.
3. Apply the appropriate Module Profile.
4. Link the User and Employee records.
5. Ask the person to log out and back in after role changes.
6. Test with the user's account or a dedicated test user, not only as Administrator.
7. Confirm visible workspaces and list access.
8. Test creation, editing, and submission separately.
9. Confirm that an associate cannot see a Case until added to its team.
10. Remove roles or module access that are not justified.

Review System Managers, Partners, Finance, HR Managers, IP Managers, and disabled users periodically. Record the reason for unusual role combinations.

## Permission Checklist

- [ ] Designation reflects the employee's title.
- [ ] Roles reflect the work the employee performs.
- [ ] Module Profile removes irrelevant modules.
- [ ] Employee Self Service has a linked Employee.
- [ ] Associates are added only to their assigned Case teams.
- [ ] System Manager is limited to trusted administrators.
- [ ] Access has been tested using a non-administrator account.

[Next: Creating and Managing User Accounts](03-user-accounts.md)
