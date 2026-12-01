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
- Cannot change Team Members or rates: only Legal Partner/System Manager/Administrator; ask an authorized user to update the team.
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
- Duplicate retainer/milestone message: open the existing linked Legal Bill; delete/reissue a draft only under the documented control, and never edit or delete an issued bill.
- Customer details blank: set Customer primary Contact/Address and valid email.
- Wrong bank account: verify Receiving Bank and USD/ETB; do not fill unknown Sinqee SWIFT/branch.
- Paid bill cannot edit: Paid is intentionally read-only; use controlled correction/reissue.

## Leave and Expenses

- Leave balance missing: submitted policy assignment/allocation, correct anniversary dates and Leave Type.
- Overlap: cancel/replace conflicting allocation/application in chronological order.
- Carry-forward warning: check Leave Type Is Carry Forward; warnings for disabled types are expected.
- Approvers not emailed: Department approver rows, enabled User/email, selected approver, Email Queue.
- Receipt field absent: migrate `law_management` and clear cache.
- Medical certificate or other proof: use the Medical Certificate or Supporting Document field in the Leave Application Attachments section.

## IP

- Deadline absent: required source date/checkbox missing; save and refresh; verify formula independently.
- Trademark Owner has no payer: link/create Customer on Trademark Owner.
- IP invoice creation reports a missing/zero rate: configure the approved Standard Rate on every required Legal Service Item, then retry.
- Renewal invoice button wrong/missing: confirm both apps were migrated/built and the User is IP Manager or System Manager; then clear cache and reload.
- IP Case Lead or client expected an email: only the enabled System User selected as Case Lead receives IP deadline email; Firm Email, payer Customer, Finance, and other IP staff are not copied.
- IP reminder absent: save the source date, verify the derived target date and applicable 90/14/7/1/0-day interval in [Chapter 23](23-ip-deadlines-tasks-and-billing.md), confirm the Case is not Cancelled, validate Case Lead User/email, inspect scheduler health and Email Queue, and confirm the stage has not already been completed.
- Scheduler was down on an IP trigger date: exact-day IP reminders are not backfilled; apply the firm's calendar/escalation procedure and do not change evidence dates merely to force an email.
- Duplicate IP reminder expected: the same Case and subject are queued at most once per day; 7-day, 1-day, and due-date emails are intentionally separate messages.
- Patent reminder absent: Patent dates currently have no custom automated email; monitor them through the firm's approved calendar procedure.
- IP invoice collection email absent: check Bill Date, Status, Finance Contacts at 15-29 days, Partner Escalation Contacts at 30 or more days, outgoing email, and Email Queue. The client is not emailed automatically.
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
