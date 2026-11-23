---
status: implemented
owner: project
updated: 2026-11-21
tags: [data-portability, xlsx, current-state]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Simple business XLSX contract

The transition branch now has an internal exporter and atomic importer for five ordinary
worksheets: `Customers`, `Loans`, `Collateral`, `Payments` and `Rates`. Each sheet
has one stable header row and plain typed values. The workbook has no manifest,
checksum, evidence category, admission profile, hidden review state or formula.

The export is Workspace-scoped. Customer and loan relationships use visible
business identifiers; collateral and payment rows use their public UUIDs. A
current-state balance wins when it exists. Otherwise existing supported readers
supply the recorded loan position. Draft, approved and cancelled loans export
zero debt because they are not disbursed obligations.

Owner-entered text is serialized as an explicit string cell, including when it
begins with a formula character. Dates and amounts remain typed values. Focused tests prove the exact
five-sheet contract, the absence of formulas, current-balance precedence without
mutation and formula-injection handling.

A strict read-only preview parser now accepts this exact contract. It rejects
unexpected or hidden sheets, changed headers, formulas, duplicate identifiers,
missing customer/loan references, oversize packages, macros, external links,
connections and embedded files. Export-to-preview round-trip and adverse workbook
tests pass. The preview returns plain rows and counts only.

The apply boundary is deliberately not a restore engine. It accepts only a
prepared Workspace with no customers, loans or rates, requires an existing
Workspace-owned licence, series and product, advances compatible loan/release
number sequences, and creates current customer, loan, balance, collateral,
payment, terminal rate and release rows in one transaction. It does not merge,
stage, replay events, reconstruct actors or create source identities. Any invalid
row rolls back all rows and sequence movement. Export includes only each rate's
terminal current row and includes release number/date for closed-loan round trips.

A small owner page now exposes export and atomic import only when
`SIMPLE_BUSINESS_EXCHANGE_ENABLED=true`. The deployment flag defaults off, so both
URLs return 404 in every unchanged environment. The page reuses Workspace export/
import authorization and business-write policy, accepts only active local setup,
and repeats the empty-Workspace/no-merge warning. Route tests prove default-off
invisibility plus an enabled fictional owner export/import. Production behavior
and data remain unchanged; explicit rehearsal and deployment approval are later gates.
