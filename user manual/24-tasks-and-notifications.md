# 24. Court Appearances, Tasks, Assignments, and Notifications

[Back to the table of contents](README.md) | [Tasks](https://lpms.tbestlaw.com/app/task/) | [To Dos](https://lpms.tbestlaw.com/app/todo/) | [Email Queue](https://lpms.tbestlaw.com/app/email-queue/)

## Automatic Notifications

| Event | Timing | Recipients |
|---|---|---|
| Court appearance | 7 days, 1 day, and date | Assigned Legal Staff and all Case Team Members |
| Retainer usage | First crossing of 75% and 90% | Case Lead and Users carrying Legal Finance role |
| Retainer period expiry | 7 days, 1 day, and end date | Case Lead and Users carrying Legal Finance role |
| Legal Bill reminder | 15 days after Bill Date | Finance Contacts listed on the bill |
| Legal Bill escalation | 30 days after Bill Date | Selected Partner escalation contacts |
| IP Case deadline | 90 or 14 days for selected stages; otherwise 7 days, 1 day, and due date | Enabled IP Case Lead only |
| Leave/expense request | On creation | Selected approver and all Department approvers |

Notifications depend on the daily scheduler, enabled Users, correct email fields, and a working outgoing Email Account. Retainer alerts resolve the Case Lead and Legal Finance recipients through enabled System User records, exclude Administrator/Guest, reject blank or invalid email addresses, and remove duplicate addresses.

The complete IP reminder matrix and processing flow are in [Chapter 23](23-ip-deadlines-tasks-and-billing.md). IP deadline emails use exact trigger dates and are not backfilled after a missed scheduler day. Shared Legal Bill reminders also apply to IP-generated bills, but go internally to the bill's Finance Contacts at 15 days and selected Partner Escalation Contacts at 30 days; they do not email the client automatically.

## Court Appearances

On the Case, enable Court Appearance Needed and record Court, Court Number, Legal Staff, date/time, and Notes. The Case must be saved. Updating the date replaces the future reminder target; it does not create an Outlook event.

## Tasks, ToDos, and Assignments

IP deadline reminders come directly from the IP Case and do not create IP Tasks. Use Task for broader project work and Assign/ToDo only when a named user needs a separately tracked action. On legal Cases, the Assign dialog is filtered to Case Team Members.

Set realistic due dates, a clear subject, responsible User, and completion status. Use **Follow** on records whose updates you need to monitor even when no task is assigned. Do not leave completed tasks Open or delete overdue history.

## Notification Bell, Follow, and Email

The Desk bell shows system notifications. Following a record subscribes the user to supported updates. Email notifications are queued separately; a bell entry does not prove email delivery.

Email Queue states include pending/not sent, sent, and error. Open an Error entry for the SMTP response and reference document.

## Outlook Calendar Status

Current court and IP reminders are ordinary emails. The code does not create `.ics` calendar invitations and has no Microsoft Graph/Outlook calendar integration. Therefore an email appearing in Outlook does not mean an event is on the recipient's calendar.

Future supported approaches are:

1. generate standards-based ICS invitations from LPMS;
2. use Microsoft 365 and Graph after the firm obtains licensed accounts and approves tenant access;
3. provide a shared calendar integration with controlled credentials.

Do not promise calendar synchronization until one approach is implemented and tested. Users must add critical dates to their current calendar manually and keep LPMS as the source record.

## Notification Checklist

- [ ] Date/time and responsible User are correct.
- [ ] Recipient User/email is enabled and populated.
- [ ] Scheduler is enabled and workers are online.
- [ ] Email Queue shows Sent.
- [ ] The source Case date/status and supporting evidence are updated after action.
- [ ] Critical deadline is also managed under the firm's calendar policy.

[Next: Documents, Search, Reports, and Exports](25-documents-search-and-reports.md)
