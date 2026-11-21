---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, origination, current-state]
related: [current-state-writer-foundation-20261121.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state origination and reads

The transition branch now supports one atomic internal origination/payout command.
It reuses existing Workspace authorization, licence, series, numbering, product and
collateral validation, then commits the numbered ACTIVE loan, collateral rows and
one `CURRENT_STATE` balance together. The committed business action has one compact
audit row.

It creates no approval snapshot, disbursal snapshot, loan transaction event,
repayment schedule, payout-evidence object or replay contract. The temporary draft
used to reuse validated construction never commits as a lifecycle stage. Any
validation, permission, number-allocation or balance failure rolls back the loan
and sequence allocation.

The canonical position reader now detects an authoritative current balance when no
legacy inputs were prepared. It reads principal, interest and fees directly,
projects no additional debt, derives maturity and DPD from current loan terms, and
feeds the existing collateral valuation and monitoring policy. Reads before the
balance's position date fail because current rows cannot reconstruct the past.
Prepared legacy callers keep their existing zero-query compatibility path.

Focused tests prove current-row creation, absence of lifecycle evidence, canonical
read behavior, monitoring compatibility, immediate payment compatibility, and
rollback before creation for invalid amounts. No route or product UI invokes the
new command yet.
