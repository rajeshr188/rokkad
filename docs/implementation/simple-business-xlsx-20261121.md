---
status: implemented
owner: project
updated: 2026-11-21
tags: [data-portability, xlsx, current-state]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Simple business XLSX contract

The transition branch now has an internal read-only exporter for five ordinary
worksheets: `Customers`, `Loans`, `Collateral`, `Payments` and `Rates`. Each sheet
has one stable header row and plain typed values. The workbook has no manifest,
checksum, evidence category, admission profile, hidden review state or formula.

The export is Workspace-scoped. Customer and loan relationships use visible
business identifiers; collateral and payment rows use their public UUIDs. A
current-state balance wins when it exists. Otherwise existing supported readers
supply the recorded loan position. Draft, approved and cancelled loans export
zero debt because they are not disbursed obligations.

Owner-entered text is forced to spreadsheet text when it begins with a formula
character. Dates and amounts remain typed values. Focused tests prove the exact
five-sheet contract, the absence of formulas, current-balance precedence without
mutation and formula-injection handling.

A strict read-only preview parser now accepts this exact contract. It rejects
unexpected or hidden sheets, changed headers, formulas, duplicate identifiers,
missing customer/loan references, oversize packages, macros, external links,
connections and embedded files. Export-to-preview round-trip and adverse workbook
tests pass. The preview returns plain rows and counts only.

This checkpoint exposes no route and performs no database import. Commit remains a
separate later gate; production behavior is unchanged.
