# 28. System Manager Operations

[Back to the table of contents](README.md) | [Users](https://lpms.tbestlaw.com/app/user/) | [Email Queue](https://lpms.tbestlaw.com/app/email-queue/) | [System Settings](https://lpms.tbestlaw.com/app/system-settings/)

## Routine Operations

Daily: check Email Queue errors, scheduler/worker health, backups, failed jobs, urgent account requests, court/IP reminders, and invoice escalation.

Weekly: review User/Employee mapping, disabled users, roles, Module Profiles, open approvals, data-quality exceptions, and storage/backups.

At work anniversaries: create/verify joining-date Leave Policy Assignments and allocations. At invoice-year boundary: verify July 7/July 8 naming and the new 001 sequence with a controlled test.

Maintain bank details, Legal Service Items, IP statuses, Print Format, and Letter Head only from approved source information.

## Known Items Requiring Technical Correction

- Patent naming/status flow requires cloud validation and firm confirmation of the provisional transition sequence.
- Legal Bill reminders require cloud verification at 15 and 30 days after Bill Date.
- Fixed success fee and contingency calculations are manual.
- Retainer/milestone invoice duplicate protection requires cloud migration and controlled verification.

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
git pull upstream main

cd /data/frappe/law-firm-bench/apps/ip_management
git pull upstream main
```

If the remote is named `origin`, use the name shown by `git remote -v`. If `cd` fails, locate the actual bench with `pwd`, `ls /data/frappe`, and `find /data/frappe -maxdepth 2 -type d -name sites` before running Bench commands.

### 3. Migrate, Build, and Restart

```bash
cd /data/frappe/law-firm-bench
bench --site tbestlawllp migrate
bench build --app law_management
bench build --app ip_management
bench --site tbestlawllp clear-cache
bench restart
```

Use the site name `tbestlawllp`, not the public domain, unless `bench list-sites` shows otherwise.

### 4. Verify

```bash
cd /data/frappe/law-firm-bench
bench --site tbestlawllp doctor
bench --site tbestlawllp scheduler status
bench --site tbestlawllp list-apps
git -C apps/law_management log -1 --oneline
git -C apps/ip_management log -1 --oneline
```

Then test login, roles, Case creation/visibility, time logs, each billing path, invoice PDF/bank details, leave/expense attachments and notifications, IP Case creation/deadlines/tasks, and the controlled Patent naming/status path before official Patent entry.

## Backups and Change Records

Keep database, public files, and private files together. Confirm off-server backup sync and periodically test restoration. Record date, operator, commit IDs, commands, migration result, tests, and rollback decision for every deployment.

[Next: Troubleshooting](29-troubleshooting.md)
