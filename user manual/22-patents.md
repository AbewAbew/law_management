# 22. Patent Applications and Renewals

[Back to the table of contents](README.md) | [Patent Applications](https://lpms.tbestlaw.com/app/patent-application/)

## Current Workflow Status

Patent naming and controlled status transitions are deployed. A controlled production test and the firm's confirmation of the provisional transition sequence are still required before official Patent records are entered.

Only an IP Manager or System Manager can use **Change Status**. Status cannot be edited directly. Every approved transition records the new status, date/time, and acting User in Status History.

## Application Types and Core Data

Supported types are Patent of Invention, Utility Model, Industrial Design, and Patent of Introduction. Enter Title, Filing Date, Client, Agent/Lawyer, IPC Code, and Abstract.

Naming is `ET/P/YY/#####`, `ET/UM/YY/#####`, or `ET/ID/YY/#####`. Patent of Introduction uses `P`.

## Applicants, Inventors, and Priority

Add Applicants with name, nationality, address, and natural/legal person type. If Applicant is Inventor is cleared, add Inventors with name, address, and any Declaration of Non-Naming.

For each Priority Claim enter Country, Office, Application Date, Application Number, and IPC Symbol. The top-level Priority Deadline is calculated as Filing Date plus 12 months; the system does not validate each child priority against that date.

For Patent of Introduction, record Foreign Application Number, Original Patent Source, and whether foreign documents were submitted.

## Technical Files and Filing Validation

Attach Description, Claims, Drawings where applicable, Abstract, and Power of Attorney. Industrial Design additionally records specimen submitted, graphic representations, and product class.

Before moving from Draft to Filed, server validation requires Description and Claims, plus POA when an Agent is selected. It does not currently enforce an assignment statement when Applicant differs from Inventor.

## Examination, Publication, and Grant

Record formal examination date, correction deadline, substantive examination date, examiner, search report, publication date, Gazette reference, grant date, duration, and expiration.

The provisional normal sequence is:

`Draft -> Filed -> Formal Exam -> Substantive Exam -> Published -> Granted -> Expired`

The following additional exits are available:

- Draft may move to Withdrawn.
- Filed, Formal Exam, Substantive Exam, or Published may move to Refused or Withdrawn.
- Granted may move to Surrendered or Expired.
- Refused, Withdrawn, Surrendered, and Expired are terminal statuses.

The system requires Formal Examination Date before Formal Exam, Substantive Examination Date before Substantive Exam, Publication Date before Published, Grant Date before Granted, and Expiration Date before Expired. A saved form with unsaved changes must be saved before changing status.

## Fees and Renewals

Record filing/examination/grant paid flags and the matching Receipt attachments. Annuity Start Date defaults to Filing Date plus 12 months. Add renewal rows with Year Number, Due Date, Amount, Payment Status, surcharge, and official receipt number.

Use Court Proceedings & Legal Notes for relevant proceedings. Do not use it as a substitute for required filing attachments.

## Patent Email Reminder Status

Patent dates are calculated and displayed, but the current custom scheduler does not send Patent Application reminder emails. This includes Priority Deadline, Correction Deadline, Expiration Date, Annuity Start Date, and Patent Renewal row Due Dates. These dates must remain in the firm's approved calendar and review procedure. Do not assume that entering a Patent date creates an email, assignment, IP Task, or Outlook event. See [Chapter 23](23-ip-deadlines-tasks-and-billing.md) for the IP Case dates that are automated.

## Patent Checklist

- [ ] System Manager completed a controlled cloud test of naming and every approved status action.
- [ ] The firm confirmed or revised the provisional transition sequence.
- [ ] Application type, title, client, agent, and filing date are correct.
- [ ] Applicants/inventors and priority evidence are complete.
- [ ] Description, claims, abstract, drawings, POA, and design files attached.
- [ ] Examination, publication, grant, duration, and expiration reviewed.
- [ ] Status History identifies every transition, date/time, and acting User.
- [ ] Fees, receipts, annuity date, and renewal rows updated.
- [ ] Every Patent deadline is also recorded under the firm's calendar and supervision procedure.
- [ ] Legal notes and decisions preserved.

[Next: IP Deadlines, Notifications, and Billing](23-ip-deadlines-tasks-and-billing.md)
