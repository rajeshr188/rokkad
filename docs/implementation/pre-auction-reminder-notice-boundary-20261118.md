---
status: proposed-input-needed
owner: project
updated: 2026-11-18
tags: [loans, notices, printing, pre-auction, jcl]
related: [../domain/notifications.md, ../flows/document-printing-workflows.md]
---

# Pre-auction reminder notice boundary

The supplied JCL photograph is a visual reference for a reminder sent before an
actual statutory auction notice. It is not authority to infer missing Tamil text,
deadlines or legal meaning from a skewed photograph. This workflow must remain
separate from the existing statutory auction notice and from digital Notify
delivery.

## Selected shape

- Loans owns the current customer, eligible loans and frozen notice facts.
- One output is grouped by customer and can contain multiple eligible loans.
- Each loan row supplies the recorded loan number, loan date, principal and
  collateral description. Unknown or unsupported values are not printed as zero.
- Single-customer and bounded bulk preparation use the same projection and layout.
- `PREPRINTED` output prints only variable customer/loan/date fields onto reviewed
  physical stock.
- `PLAIN` output prints the approved business heading, table and approved reminder
  wording as a versioned full-content layout.
- Generation records an artifact and source fingerprint. Printing or downloading
  does not prove posting, receipt, auction eligibility or statutory compliance.

## Required owner evidence before implementation

1. A flat, uncropped 300-dpi scan or PDF of blank stock, not a perspective photo.
2. Exact physical page width/height, orientation and printer feed direction.
3. Approved Unicode Tamil/English wording for every fixed paragraph and heading.
4. Confirmation whether the highlighted seven-day wording is fixed or calculated,
   and the business rule supplying any calculated deadline.
5. The intended eligible-loan rule and whether a customer receives one combined
   notice or one notice per loan when content overflows.
6. Whether postal/hand-delivery handling evidence must be recorded after printing.

Until these are supplied, do not reuse the photograph as production artwork or
claim a full-content notice is legally approved. The existing reminder notice
intent may remain digital; this proposed print workflow does not activate sending.
