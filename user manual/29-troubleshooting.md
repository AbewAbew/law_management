# 29. Troubleshooting and Frequently Asked Questions

[Back to the table of contents](README.md) | [Email Queue](https://lpms.tbestlaw.com/app/email-queue/) | [Users](https://lpms.tbestlaw.com/app/user/)

## Accounts and Access

| Problem | Check |
|---|---|
| Cannot log in | Enabled User, exact email, password/reset, Email Queue, User Type. |
| Welcome/reset email absent | Recipient, spam, Email Queue, outgoing account, three-per-hour IP rate limit. |
| User missing from Employee User ID | User enabled, System User, filters, already linked to active Employee. |
| Employee Self Service removed | Link User to active Employee first, then reapply/verify role. |
| Unwanted modules | Module Profile and roles; log out/in. |
| Permission denied | Role, DocType permission, User Permission, document share, team membership. |

Capture the full route, error message, user, role, and time. Do not test by granting System Manager.

## Cases and Time

- Cannot see Case: associate/paralegal must be in Team Members; Finance/HR are read-only all-Case roles.
- Cannot create Case: only Legal Partner/System Manager.
- Cannot add Time Log: current User must be in Team Members.
- Activity Type absent: type a new value and save; verify Activity Type create permission and migration/cache.
- Missing billing rate: review Team Member role/custom rate.
- Currency looks wrong: save, hard refresh, verify Case/child currencies, migrate/build/clear cache.
- Invoiced log locked: delete/reissue linked Legal Bill only with authorization.

## Billing

- Invoice button missing: save Case and use HR Manager, Legal Finance, Legal Partner, or System Manager.
- Hourly invoice rejects ETB: automated staff rates are USD; set Case Currency USD.
- No hourly logs found: inspect dates and Invoiced flags.
- Retainer excess missing: check log dates within period, hours over allocation, team membership/rates, save Case.
- Duplicate retainer/milestone risk: search existing Legal Bills; no automatic duplicate block.
- Customer details blank: set Customer primary Contact/Address and valid email.
- Wrong bank account: verify Receiving Bank and USD/ETB; do not fill unknown Sinqee SWIFT/branch.
- Paid bill cannot edit: Paid is intentionally read-only; use controlled correction/reissue.

## Leave and Expenses

- Leave balance missing: submitted policy assignment/allocation, correct anniversary dates and Leave Type.
- Overlap: cancel/replace conflicting allocation/application in chronological order.
- Carry-forward warning: check Leave Type Is Carry Forward; warnings for disabled types are expected.
- Approvers not emailed: Department approver rows, enabled User/email, selected approver, Email Queue.
- Receipt field absent: migrate `law_management` and clear cache.
- Medical certificate: attach through the Leave Application Attachments area.

## IP

- Deadline absent: required source date/checkbox missing; save and refresh; verify formula independently.
- Reminder absent: Case Lead Email blank, scheduler disabled, date not exactly 7/1/0 days away, Email Queue failure.
- Trademark Owner has no payer: link/create Customer on Trademark Owner.
- IP bill has zero rates: expected current default; Finance must enter approved amounts.
- Renewal invoice button wrong/missing: confirm both apps were migrated/built and the User is IP Manager or System Manager; then clear cache and reload.
- IP tasks fail: inspect scheduler log for missing `firm_name` query defect.
- Patent cannot advance: save pending field changes, confirm the required stage date/files, confirm the User has IP Manager or System Manager, and verify the transition is allowed from the current status.

## When Reporting a Problem

Provide:

- date/time and User email;
- page URL and record ID;
- action attempted;
- complete message/traceback screenshot or text;
- expected versus actual result;
- whether it affects one/all users;
- browser and whether refresh/relogin was tried;
- related Case, Employee, Customer, or IP Case;
- recent deployment/configuration changes;
- Email Queue/background job entry when relevant.

Do not include passwords, private keys, or unnecessary client documents.

[Next: Quick Reference and Glossary](30-quick-reference-and-glossary.md)
