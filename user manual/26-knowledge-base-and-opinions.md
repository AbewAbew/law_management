# 26. Knowledge Base and Legal Opinions

[Back to the table of contents](README.md)

## Staff User Manual Wiki

The LPMS user manual is published to a private Frappe Wiki space at [TBeST LPMS User Manual](https://lpms.tbestlaw.com/tbest-manual). The Legal Desk and IP Management workspaces also contain a `User Manual` shortcut.

The Wiki requires an LPMS login. Guest access is disabled globally and each imported manual page has `Allow Guest` cleared. All authenticated LPMS users can read the manual, regardless of their legal, IP, HR, or finance role.

The Markdown files in the `law_management/user manual` folder remain the authoritative source. A System Manager updates those files through the controlled development and deployment process, then runs the documented sync command. The sync updates changed pages, preserves Wiki revision history, rebuilds the grouped sidebar, and leaves unchanged pages alone. Direct edits made only in the Wiki interface may be overwritten by the next sync.

Do not attach client documents, employee documents, bank evidence, legal opinions, or other confidential records to manual Wiki pages. Wiki Page attachments are public-file attachments at the DocType level even when page access requires login.

## Legal Opinion Library Status

Frappe Wiki is **not** the approved legal-opinion library. Its page access model distinguishes guests from authenticated users, but it does not enforce Case Team membership or separate legal, IP, HR, and finance readers. Every authenticated LPMS user could read a Wiki opinion page.

TBeST does not currently have a dedicated legal-opinion Knowledge Base DocType, review workflow, or record-level permissions. Do not upload client opinions to Wiki, Help Article, or another general website-content feature as a production solution.

Until the feature is implemented, use the firm's approved secure document repository and naming/indexing policy.

## Required Future Design

The future library should contain:

- Title, summary, full text, author, opinion date, and practice area;
- category, tags, keywords, jurisdiction, legislation, and citations;
- client-neutral reference plus restricted Case/IP Case link;
- signed opinion and source attachments;
- Draft, Under Review, Approved, Superseded, and Archived states;
- reviewer/approver, approval date, and version relationship;
- role and record-level confidentiality;
- full-text search and filters;
- immutable version/audit history.

## Proposed Workflow

1. Author creates Draft and removes unnecessary client-identifying information.
2. Author adds taxonomy, citations, and source documents.
3. Partner reviews legal accuracy and confidentiality.
4. Approved opinion becomes searchable to authorized legal roles.
5. A later opinion links to and supersedes the old version rather than overwriting it.
6. Archived material remains auditable but is excluded from ordinary results.

## Migration Preparation

Inventory existing opinions, assign an owner, remove duplicates, identify confidentiality, define practice categories, and select the authoritative version. Do not bulk import before permissions and search are tested.

The user-manual Wiki and a future opinion library must remain separate. The opinion library requires its own DocType, permissions, workflow, and attachment controls even if Wiki is retained for general internal guidance.

## Acceptance Checklist Before Launch

- [ ] Approved taxonomy and metadata.
- [ ] Partner review workflow.
- [ ] Client/matter confidentiality model.
- [ ] Legal/IP role permissions tested.
- [ ] Search returns title, full text, tags, and citations.
- [ ] Version/superseded behavior tested.
- [ ] Migration sample reviewed before bulk import.

[Next: Data Quality, Security, and Audit](27-data-quality-and-security.md)
