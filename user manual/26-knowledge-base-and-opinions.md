# 26. Knowledge Base and Legal Opinions

[Back to the table of contents](README.md) | [Legal Opinions](https://lpms.tbestlaw.com/app/legal-opinion/) | [User Manual Wiki](https://lpms.tbestlaw.com/tbest-manual)

## Two Separate Libraries

LPMS has two different knowledge tools:

- The **User Manual Wiki** contains common instructions for all authenticated staff.
- The **Legal Opinion register** stores searchable metadata and controlled private copies of opinions written outside LPMS.

Do not upload legal opinions to Wiki. Wiki does not enforce legal-role, practice-area, or matter-team confidentiality, and its attachments are not approved for restricted client material.

## What the Legal Opinion Register Stores

Lawyers continue drafting opinions in Microsoft Word or another approved document editor. LPMS does not replace that writing process. For each opinion, LPMS stores:

- title, opinion date, practice area, category, and opinion type;
- a client-safe summary;
- jurisdiction, court or authority, legislation, citations, and keywords;
- optional Client and Case or IP Case links;
- confidentiality level and additional permitted readers;
- author, reviewer, approval details, status, and audit history;
- private DOCX/PDF drafts, reviewed copies, final opinions, and supporting authorities;
- links between a newer opinion and the approved opinion it supersedes.

The register searches metadata and the client-safe summary. It does **not** currently extract or search text inside DOCX/PDF attachments. Use accurate titles, categories, citations, legislation, and keywords.

## Roles and Access

| Role | Access |
|---|---|
| Legal Partner | May create and read all opinions, review/approve legal or IP opinions, archive approved opinions, and manage access. |
| Legal Associate | May create opinions, edit own Draft/Returned opinions, and read opinions allowed by matter access, explicit access, or approved confidentiality scope. |
| IP Manager | May create and manage IP opinions, read all IP opinions, and approve an IP opinion when assigned as Reviewer. |
| IP Staff | May create opinions, edit own Draft/Returned opinions, and read permitted IP opinions. |
| System Manager | Technical administration access. This role should remain very limited. |
| Legal Finance, HR Manager, Employee Self Service | No Legal Opinion access. Linking a Client does not give Finance or HR access. |

Case-linked access follows Case Team membership. IP Case-linked access follows the IP Manager role or the IP Case `Local Agent`. The Author, Reviewer, and users listed under `Additional Permitted Users` can also read the record. Additional permitted users must still have a legal or IP professional role; this table cannot be used to grant Finance or HR access.

## Confidentiality Levels

### Matter Restricted

Use for client-specific or sensitive work. Access is limited to Legal Partners/System Managers, the Author, Reviewer, explicitly permitted legal/IP users, the linked Case Team, and the responsible IP users. IP Managers retain broad access to IP opinions.

### Practice Group

Before approval, Draft access remains restricted. After approval, the opinion becomes readable within its Legal or Intellectual Property practice group. A `General` opinion is available to both professional groups.

### Legal Professionals

Before approval, Draft access remains restricted. After approval, all users with an approved legal or IP professional role may read it. Finance, HR, and employee-only users remain excluded.

When uncertain, select `Matter Restricted`. Broaden access only after the reviewer confirms that reuse is appropriate.

## Create an Opinion Record

1. Draft the opinion outside LPMS and save the working document as DOCX or PDF.
2. Open [Legal Opinions](https://lpms.tbestlaw.com/app/legal-opinion/) or the `Legal Knowledge` workspace.
3. Select `Add Legal Opinion`.
4. Enter a clear, reusable title and the Opinion Date.
5. Select `Legal`, `Intellectual Property`, or `General` as the Practice Area.
6. Enter the Category and, when useful, Opinion Type.
7. Write a short `Client-Safe Summary`. Do not place confidential facts in a summary intended for broad reuse.
8. Complete jurisdiction, court/authority, legislation, citations, and comma-separated keywords.
9. Optionally select `Case` or `IP Case` and then the Matter Reference. You may link only a matter you can read.
10. Optionally select the Client. The Client link is descriptive and does not change permissions.
11. Select the Confidentiality Level and add only necessary Additional Permitted Users.
12. Confirm the Author and select the Reviewer. Legal opinions require a Legal Partner reviewer. IP opinions may use a Legal Partner or IP Manager.
13. Save the Draft before beginning formal review.

## Upload Document Versions

In `Opinion Documents`, add one row for each retained version:

1. Select `Draft`, `Reviewed Draft`, `Final Opinion`, `Supporting Authority`, or `Other`.
2. Enter a version such as `0.1`, `Reviewed 1`, or `1.0`.
3. Upload the DOCX or PDF using the private attachment field.
4. Enter concise Version Notes explaining material changes.
5. Mark `Approved Final Version` only on the final opinion selected for approval.

LPMS rejects public files, file types other than DOCX/PDF, duplicate files in the same record, and files already attached to an unrelated record. Uploaded By and Uploaded On are recorded automatically. Do not replace an older row: add the newer version as another row so the history remains visible.

## Review and Approval Workflow

1. The Author completes the metadata and uploads at least one opinion document.
2. Select `Submit for Review`. Status changes from `Draft` or `Returned for Revision` to `Under Review`.
3. The assigned Reviewer checks legal accuracy, confidentiality, metadata, matter link, and documents.
4. The Reviewer selects `Return for Revision` and enters a reason, or selects `Approve`.
5. Approval requires a Client-Safe Summary, a Reviewer, and exactly one document marked as the approved final version.
6. LPMS records Approved By and Approved On.

An approved, superseded, or archived record is immutable. Its metadata, access rows, and attached opinion files cannot be edited or deleted through ordinary partner or staff access. Correct substantive content by creating a new opinion version, not by changing the approved record.

## Supersede or Archive

To replace an approved opinion:

1. Create a new Legal Opinion record and upload the revised documents.
2. In `Supersedes Opinion`, select the old approved opinion.
3. Complete review and approve the new record.
4. LPMS marks the old record `Superseded` and links both records.

Use `Archive` only when an approved opinion should remain auditable but should no longer be treated as current. Do not delete opinion history.

## Search and Reuse

Use the Legal Opinion list search and filters for Status, Practice Area, Category, Confidentiality Level, date, Author, title, legislation, citations, or keywords. Search results and reports apply the same record-level permission conditions as the form.

Before relying on an opinion as a precedent:

- confirm that status is `Approved` and not `Superseded` or `Archived`;
- review the final attached document, not only the summary;
- verify that the law, authority, facts, and date remain current;
- remove client-identifying information from any reusable derivative;
- obtain the required partner review for new advice.

Downloading a permitted file does not authorize external disclosure. External sharing remains subject to partner approval and the firm's confidentiality policy.

## Import Existing Opinions

Do not bulk upload unreviewed folders. First inventory files, remove duplicates, identify the authoritative version, assign Author/Reviewer, classify confidentiality, and decide whether the item is current, superseded, or archival. Import a small reviewed sample and test access as a Legal Partner, Legal Associate, IP Manager, IP Staff, Finance user, and HR user before importing the remainder.

## Staff User Manual Wiki

The manual at [TBeST LPMS User Manual](https://lpms.tbestlaw.com/tbest-manual) requires login and is readable by all authenticated LPMS users. Its source is the Markdown in `law_management/user manual`; production pages are synchronized from that source and direct Wiki-only edits may be overwritten.

Do not attach client documents, employee records, invoices, bank evidence, legal opinions, or other confidential records to manual Wiki pages.

## Launch Checklist

- [ ] Firm confirms taxonomy, retention, external-sharing, and anonymization rules.
- [ ] Legal Partner and IP Manager review the provisional access matrix.
- [ ] Private DOCX and PDF upload tested.
- [ ] Draft, return, approval, supersession, archive, and immutability tested.
- [ ] Legal/IP access and Finance/HR denial tested with real non-administrator accounts.
- [ ] Search metadata reviewed for a representative sample.
- [ ] Backup includes private files and has a tested restore procedure.

[Next: Data Quality, Security, and Audit](27-data-quality-and-security.md)
