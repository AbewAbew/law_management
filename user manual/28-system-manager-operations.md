# 28. System Manager Operations

[Back to the table of contents](README.md) | [Users](https://lpms.tbestlaw.com/app/user/) | [Email Queue](https://lpms.tbestlaw.com/app/email-queue/) | [System Settings](https://lpms.tbestlaw.com/app/system-settings/)

## Routine Operations

Daily: check Email Queue errors, scheduler/worker health, backups, failed jobs, urgent account requests, court/IP reminders, and invoice escalation.

Weekly: review User/Employee mapping, disabled users, roles, Module Profiles, open approvals, data-quality exceptions, and storage/backups.

At work anniversaries: create/verify joining-date Leave Policy Assignments and allocations. At the invoice-year boundary, verify Sene 30/Hamle 1 naming and the new 001 sequence with a controlled test; do not assume a fixed Gregorian month/day.

Maintain bank details, Legal Service Items, IP statuses, Print Format, and Letter Head only from approved source information.

For the Legal Opinion register, periodically review roles, matter links, confidentiality levels, additional permitted users, private-file status, superseded records, and failed file access. Never loosen global File permissions to solve an opinion-access problem.

After any approved user-manual Markdown change, synchronize the private Wiki and verify its page/privacy counts. Do not edit production Wiki pages as the sole copy because the repository Markdown is authoritative.

## Open Controls and Firm Decisions

- Patent naming/status is deployed, but the provisional transition sequence still requires firm approval and a controlled production test.
- Legal Bill reminders run at 15 and 30 days after Bill Date; monitor the scheduler and Email Queue with controlled test records.
- Fixed success-fee and contingency calculations are automated under provisional policies that still require firm approval.
- Retainer, milestone, success-fee, contingency, and IP stage duplicate protection is deployed; the cancellation/reissue policy remains a firm decision.

Track these in the development issue list and retest after changes.

## Cloud Deployment

Cloud bench path is `/data/frappe/law-firm-bench`, site name is `tbestlawllp`, and the custom-app remote has previously been named `upstream`. Verify rather than assume.

### 1. Pre-deployment

```bash
cd /data/frappe/law-firm-bench
pwd
bench --site tbestlawllp backup --with-files
git -C apps/law_management status --short
git -C apps/ip_management status --short
git -C apps/law_management remote -v
git -C apps/ip_management remote -v
```

Stop if either app has unexplained local changes. Confirm the GitHub commits were tested locally.

### 2. Pull Both Apps

```bash
cd /data/frappe/law-firm-bench/apps/law_management
git pull --ff-only upstream main

cd /data/frappe/law-firm-bench/apps/ip_management
git pull --ff-only upstream main
```

If the remote is named `origin`, use the name shown by `git remote -v`. If `cd` fails, locate the actual bench with `pwd`, `ls /data/frappe`, and `find /data/frappe -maxdepth 2 -type d -name sites` before running Bench commands.

### 3. Install the Pinned Wiki App (First Deployment Only)

The current Frappe Wiki `develop` branch requires Frappe 16 and Python 3.14 and must not be installed on this Frappe 15 bench. TBeST uses the official Wiki repository pinned to the tested Frappe 15-compatible commit `2372f859f6b7ee3b0cc7b1515a92cbd6a654e87e` from its `master` line.

Skip this section when `bench --site tbestlawllp list-apps` already includes `wiki` and `git -C apps/wiki rev-parse HEAD` shows the pinned commit.

```bash
cd /data/frappe/law-firm-bench
bench get-app --branch master https://github.com/frappe/wiki
git -C apps/wiki fetch --depth 1 upstream 2372f859f6b7ee3b0cc7b1515a92cbd6a654e87e
git -C apps/wiki checkout -B tbest-v15 2372f859f6b7ee3b0cc7b1515a92cbd6a654e87e
bench --site tbestlawllp install-app wiki
```

Do not run `git pull` in `apps/wiki` or move it to `develop` without a separate Frappe 15 compatibility test and backup. Wiki is a third-party app and is not part of either TBeST custom-app repository.

### 4. Migrate, Build, Synchronize, and Restart

```bash
cd /data/frappe/law-firm-bench
bench --site tbestlawllp migrate
bench build --app law_management
bench build --app ip_management
bench build --app wiki
bench --site tbestlawllp execute law_management.wiki_manual.sync_user_manual
bench --site tbestlawllp clear-cache
bench restart
```

The first Wiki sync should report 33 created pages. Later unchanged deployments should report 33 unchanged pages. A changed count is valid when Markdown chapters were added or removed; review it before accepting the deployment.

Use the site name `tbestlawllp`, not the public domain, unless `bench list-sites` shows otherwise.

### 5. Verify

```bash
cd /data/frappe/law-firm-bench
bench --site tbestlawllp doctor
bench --site tbestlawllp scheduler status
bench --site tbestlawllp list-apps
bench --site tbestlawllp execute law_management.wiki_manual.get_user_manual_status
git -C apps/law_management log -1 --oneline
git -C apps/ip_management log -1 --oneline
git -C apps/wiki rev-parse HEAD
```

The manual status must report 33 managed, published, private, and sidebar pages; `disable_guest_access`, `legal_desk_shortcut`, and `ip_workspace_shortcut` must be true; and the default space must be `tbest-manual`. Open [the user manual](https://lpms.tbestlaw.com/tbest-manual) while logged in. In a private/incognito browser session, the same URL must redirect to login rather than display content.

Then test the Legal Desk and IP Management `User Manual` shortcuts, internal chapter links, Wiki search, login, roles, Case creation/visibility, time logs, each billing path, invoice PDF/bank details, leave/expense attachments and notifications, IP Case creation and Case-linked deadline emails, and the controlled Patent naming/status path before official Patent entry. Confirm that no IP Task shortcut or scheduler remains and use [Chapter 23](23-ip-deadlines-tasks-and-billing.md) for the full reminder matrix.

Open [Legal Opinions](https://lpms.tbestlaw.com/app/legal-opinion/) and verify private DOCX/PDF upload, review, return, approval, supersession, archive, and approved-record locking. Test with real non-administrator accounts: a Legal Partner, Legal Associate, IP Manager, IP Staff, Legal Finance user, and HR Manager. Finance and HR must receive a permission error and must not find opinion records or their private files through lists, search, reports, or direct file URLs.

### Wiki Editing and Security Rules

- Edit the repository Markdown, review it, deploy it, and run the sync command; do not maintain an independent production-only copy.
- `Wiki Approver` is not required for ordinary readers. Limit it to trusted documentation maintainers.
- The sync enforces `Disable Guest Access`, clears `Allow Guest` on every managed page, and sets the manual as the default Wiki space.
- All authenticated LPMS users can read the manual. Wiki does not provide Case Team or role-specific page visibility.
- Never use Wiki for confidential opinions or upload restricted attachments. See [Chapter 26](26-knowledge-base-and-opinions.md).

## Backups and Change Records

Keep database, public files, and private files together. Confirm off-server backup sync and periodically test restoration. Record date, operator, commit IDs, commands, migration result, tests, and rollback decision for every deployment.

[Next: Troubleshooting](29-troubleshooting.md)
