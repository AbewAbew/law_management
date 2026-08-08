# 26. Knowledge Base and Legal Opinions

[Back to the table of contents](README.md)

## Current Status

TBeST does not currently have a dedicated legal-opinion Knowledge Base DocType, review workflow, or role permissions. Frappe's Help Article feature is for website/product help and is not configured as a confidential legal-opinion library. Do not upload client opinions there as a production solution.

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

## Acceptance Checklist Before Launch

- [ ] Approved taxonomy and metadata.
- [ ] Partner review workflow.
- [ ] Client/matter confidentiality model.
- [ ] Legal/IP role permissions tested.
- [ ] Search returns title, full text, tags, and citations.
- [ ] Version/superseded behavior tested.
- [ ] Migration sample reviewed before bulk import.

[Next: Data Quality, Security, and Audit](27-data-quality-and-security.md)
