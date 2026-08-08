# 23. IP Deadlines, Tasks, Notifications, and Billing

[Back to the table of contents](README.md) | [IP Tasks](https://lpms.tbestlaw.com/app/ip-task/) | [IP Cases](https://lpms.tbestlaw.com/app/ip-case/) | [Legal Bills](https://lpms.tbestlaw.com/app/legal-bill/)

## Deadline Dashboard

The IP Case dashboard displays future Priority Document, Opposition, Extended Opposition, Registration Fee, Non-Use, Renewal, and unanswered Office Action deadlines. Red means seven days or fewer, orange means 30 days or fewer, and green means later. Past dates disappear from the dashboard; they are not automatically resolved.

## Email Alerts

The daily email check sends to Case Lead Email exactly seven days before, one day before, and on the due date for:

- priority document deadline;
- registration fee deadline;
- non-use vulnerability;
- renewal date display;
- opposition and extended opposition deadlines;
- unanswered Office Action response deadlines.

No email is sent if Case Lead Email is blank. Confirm the selected IP User's email populated correctly.

## IP Tasks

Create an IP Task with Subject, IP Case, Due Date, Assigned To, Status, and Description. Statuses are Open, Completed, and Cancelled.

Tasks can be created by:

- the daily reminder task job for approaching office actions, opposition, registration fees, and renewal dates;
- a user manually.

Complete or cancel obsolete tasks rather than deleting them.

The retired IP Workflow Rule system is not used. Case Status history remains separate from reminders; reminders are driven by the actual dated stage fields.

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
- [ ] Generated/manual tasks have an accountable assignee.
- [ ] Completed actions have matching documents and closed tasks.
- [ ] Payer Customer is linked.
- [ ] Stage bill is not a duplicate and has non-zero approved amounts.

[Next: Tasks and Notifications](24-tasks-and-notifications.md)
