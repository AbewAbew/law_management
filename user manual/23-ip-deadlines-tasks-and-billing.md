# 23. IP Deadlines, Notifications, and Billing

[Back to the table of contents](README.md) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/) | [Legal Bills](https://lpms.tbestlaw.com/app/legal-bill/)

## Deadline Dashboard

The IP Case dashboard displays future Priority Document, Opposition, Extended Opposition, Registration Fee, Non-Use, Renewal, and unanswered Office Action deadlines. Red means seven days or fewer, orange means 30 days or fewer, and green means later. Past dates disappear from the dashboard; they are not automatically resolved.

## Scope of Automated IP Email

The custom IP application has one automated email process: the daily IP Case deadline scheduler. It reads saved dates from non-Cancelled IP Cases and queues internal deadline reminders to the Case Lead. It does not email the client, create calendar events, or create IP Tasks.

An IP-generated Legal Bill is also covered by the separate Legal Bill collection process described below. Frappe assignment, comment, follow, and password emails are general platform features and are not IP deadline reminders.

## Daily IP Reminder Flow

1. Legal staff enter the source event and save the IP Case. Examples include Application Date, Advertisement Date, Certificate Issued Date, Renewal Due Date, or an Office Action Date.
2. The server calculates the derived deadline fields when the Case is saved. The saved server value, not an unsaved browser value or the colored dashboard, controls email timing.
3. Once each day, the scheduler reads every IP Case whose Case Status is not Cancelled.
4. The scheduler resolves the User selected in Case Lead. The ordinary Case Lead selector is limited to IP Manager and IP Staff Users.
5. The selected User must still be an enabled System User with a valid email address. Administrator and Guest are never recipients. If this validation fails, all automated deadline emails for that Case are skipped.
6. For each stored deadline, the scheduler calculates `deadline date - today's date`. It queues an email only when that result exactly matches an interval in the reminder matrix below.
7. Stage-specific completion rules are checked before the message is queued. A completed payment, opposition, filing, or response suppresses only the reminders identified below.
8. The email identifies the trademark/Case, application number or Case ID, deadline type, due date, and remaining days. It contains a link to the IP Case and is recorded in Email Queue against that IP Case.
9. Before queuing, the system checks whether the same IP Case and exact subject were already queued that day. This prevents the daily job from creating the same reminder twice on the same date.
10. Frappe's email worker sends the queued message through the default outgoing Email Account. A queued message is not proof of delivery; check Email Queue for Sent or Error status.

The scheduler uses exact trigger dates and does not backfill a missed IP reminder. For example, if the scheduler is unavailable on the 14-day Registration Fee trigger date, it will not send that 14-day email on the following day. Critical dates must therefore also follow the firm's approved calendar and supervision procedure.

These intervals are defined in the application code. They are not configured by the dashboard colors, a Frappe Notification record, an IP Workflow Rule, or a User setting. Changing an interval requires a tested code change and deployment.

## IP Reminder Matrix

| Email reminder | How the target date is obtained | Email timing | Additional trigger conditions | What stops the email |
|---|---|---|---|---|
| Priority Document Deadline | Application Date plus 90 days when Priority Claimed is selected | 7 days before, 1 day before, due date | Deadline must be saved | Clear Priority Claimed or correct/remove the source date before the trigger date |
| Opposition Period End | Advertisement Date plus 60 days for a New Trademark | 7 days before, 1 day before, due date | Advertisement Published selected; Opposition Filed not selected | Select Opposition Filed, or correct the advertisement data |
| Extended Opposition Deadline | Entered in Extended Opposition Deadline | 7 days before, 1 day before, due date | Extended date must be saved | Correct/remove the extended date; this field is checked independently from the original Opposition Period End |
| Registration Fee Due | One day after Extended Opposition Deadline, otherwise one day after Opposition Period End | 14 days before only | Target date must be saved; Payment Date blank | Enter Payment Date |
| Registration Fee Deadline | Registration Fee Due Date plus 90 days | 7 days before, 1 day before, due date | Target date must be saved; Payment Date blank | Enter Payment Date |
| Non-Use Vulnerability Date | Certificate Issued Date plus 36 months | 7 days before, 1 day before, due date | Target date must be saved | Correct/remove the source date; there is no separate completion checkbox suppression |
| Renewal Date | For a non-renewal Case, Application Date plus 84 months; for a Trademark Renewal Case, Renewal Due Date plus 84 months | 7 days before, 1 day before, due date | Display date must be saved | Correct/remove the source date; Reminder Needed does not control this future-cycle reminder |
| Trademark Renewal Due | Renewal Due Date entered on a Trademark Renewal Case | 90 days before only | Case Type is Trademark Renewal; Reminder Needed selected; Renewal Application Filed Date blank | Enter Renewal Application Filed Date or clear Reminder Needed |
| Office Action Response | Response Deadline on each Office Action row; defaults to Office Action Date plus 90 days when blank | 7 days before, 1 day before, due date | Response Filed not selected; Response Date blank | Select Response Filed or enter Response Date |

Office Action deadline extensions update the stored Response Deadline. The scheduler follows the final saved Response Deadline. An extension or other date change made after an earlier reminder does not recall the email that was already sent.

## Worked Examples

- If a Priority Document Deadline is 30 September, the Case Lead is eligible for emails on 23 September, 29 September, and 30 September.
- If Registration Fee Due is 30 September, the special Registration Fee Due email is eligible on 16 September only. The later Registration Fee Deadline is a different stored date and has its own 7-day, 1-day, and due-date emails.
- If a Trademark Renewal Due Date is 7 November, the renewal email is eligible on 9 August only, provided Reminder Needed remains selected and Renewal Application Filed Date is blank when the scheduler runs.
- If Payment Date or Renewal Application Filed Date is saved before the scheduler checks that day, the corresponding reminder is suppressed. Saving completion after an email is already queued does not recall that email.
- If a target date is changed before a trigger day, future checks use the new saved date. Previously sent messages remain part of Email Queue and the Case communication history.

## Subjects and Recipients

Subject timing labels are:

- `Upcoming Deadline (Approximately 3 Months)` at 90 days;
- `Upcoming Deadline (2 Weeks)` at 14 days;
- `Upcoming Deadline (1 Week)` at 7 days;
- `Urgent Deadline (Tomorrow)` at 1 day;
- `Deadline Today` on the target date.

The complete subject also includes the deadline label, trademark name, and application number or IP Case ID. The only recipient is the valid enabled User selected as Case Lead. Firm Email and the payer Customer are not recipients. For the 90-day renewal reminder, payer/customer and Firm Email are included as context so the Case Lead knows whom to contact.

## Dates That Do Not Currently Send IP Email

The dashboard may display or the form may store other dates, but that does not automatically make them email triggers. There is currently no custom IP reminder email for Defense Deadline, Current Expiration Date, Next Renewal Date, or Patent Application dates and renewal rows. Patent Priority Deadline, Correction Deadline, Expiration Date, and annuity/renewal due dates must be monitored under the firm's calendar procedure until separate Patent email automation is approved and implemented.

## IP Invoice Collection Emails

After an IP billing-stage button creates a Legal Bill, that bill uses the shared Legal Bill collection scheduler. These are internal action prompts, not emails sent directly to the client.

| Trigger | Recipient | System action | Repeat control |
|---|---|---|---|
| 15 through 29 days after Bill Date while Status is Unpaid | Finance Contacts on the Legal Bill | Email asks Finance to send a client payment reminder; Status becomes Reminder Sent | Reminder Sent status prevents another finance email |
| 30 or more days after Bill Date while Status is Unpaid or Reminder Sent | Selected Partner Escalation Contacts on the Legal Bill | Email asks the Partners to send an escalated client reminder; Status becomes Escalated | Escalated status removes the bill from later daily checks |

This calculation uses Bill Date, not Due Date. Unlike IP deadline reminders, an overdue invoice action can run after its exact threshold date while the bill remains in the applicable status/window. The 30-day escalation is evaluated first: if the bill is first processed at 30 days or later, the system escalates to Partners without first sending the Finance reminder. The same collection decision may also run when an aged bill is saved. Confirm Finance Contacts and Partner Escalation Contacts before issuing the invoice; a missing recipient can leave the status updated without a useful email being delivered.

## One Source of Truth

IP Task is retired. Update the dated stage, completion checkbox, payment date, response date, filing date, and supporting evidence directly on the IP Case. The scheduler suppresses the moved registration reminder after payment and the moved renewal reminder after filing. Use an ordinary assignment or ToDo only when the firm intentionally needs separate action tracking.

## Billing Stage Matrix

| Stage | Generated services | Supporting attachment |
|---|---|---|
| Filing | Trademark Filing Fee; Professional Fee - Filing | Proof of Filing |
| Publication | Trademark Publication Fee; Professional Fee - Publication | Advertisement |
| Registration | Trademark Registration Fee; Professional Fee - Registration | Certificate |
| Renewal Publication | Renewal Publication Fee; Professional Fee - Renewal Publication | Advertisement |
| Recordal Filing | Recordal Filing Fee; Professional Fee - Recordal Filing | Recordal proof of filing |
| Recordal Publication | Recordal Publication Fee; Professional Fee - Recordal Publication | Advertisement copy |

The payer Customer is mandatory for billing. Required Legal Service Items are created during migration for an administrator to configure. Invoice creation is rejected if either required Standard Rate is missing or zero. The IP Case currency is used, and the supporting document is copied to the Legal Bill's Attachments rather than Invoice File.

Only IP Manager or System Manager can create the draft invoice. Legal Finance or HR Manager completes recipient, VAT, conversion, bank, signatory, and PDF review. The system permits one Legal Bill per IP Case and billing stage and rejects a repeated attempt.

## Deadline and Billing Checklist

- [ ] Dashboard dates independently verified.
- [ ] Case Lead Email is present and enabled.
- [ ] Scheduler and Email Queue are healthy.
- [ ] The 90-, 14-, 7-, 1-, and 0-day intervals applicable to this Case were tested.
- [ ] Completion fields suppress the correct reminder without erasing source evidence.
- [ ] Staff understand that missed exact-day IP reminders are not backfilled.
- [ ] Patent and other non-automated dates are covered by the firm's calendar procedure.
- [ ] Completed actions have matching dates and documents on the IP Case.
- [ ] Payer Customer is linked.
- [ ] Stage bill is not a duplicate and has non-zero approved amounts.
- [ ] Finance Contacts and Partner Escalation Contacts are correct on the Legal Bill.

[Next: Court Appearances, Tasks, Assignments, and Notifications](24-tasks-and-notifications.md)
