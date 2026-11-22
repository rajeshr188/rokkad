---
status: active
owner: project
updated: 2026-11-21
tags: [plans, loans, simplification, monitoring, portability]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../constitution.md, ../STATUS.md]
---

# Current-state lending transition

## Outcome

Deliver a simple owner-operated lending product whose current accepted records
drive balances, servicing, monitoring, reports and portable XLSX exchange. Keep
tenant safety, atomic business actions, payment records, backups, required issued
documents and a lightweight change history. Stop expanding ordinary Pawn evidence
and historical-reconstruction architecture.

This is an incremental replacement, not a fresh lending engine or a destructive
data conversion.

## Phase 0: checkpoint and contract

1. Preserve and integrate the current unrelated documentation and application
   working set deliberately; do not mix it into implementation commits.
2. Review the exact production schema/data dependencies of ordinary Pawn readers,
   writers, monitoring, reports, documents, imports and recovery.
3. Define the supported current-position fields, payment/adjustment semantics,
   collateral states, monitoring inputs and lightweight audit fields.
4. Identify jurisdiction/customer document-retention requirements before selecting
   any stored evidence for retirement.

Exit: reviewed field-level contract, dependency inventory and no production change.

## Phase 1: canonical current loan position

Introduce one Loans-owned read boundary containing principal, interest, fees,
status, maturity, collateral custody and position date/completeness. Initially it
adapts existing supported records; it does not create another financial store.

Move in order:

1. loan directory/detail and customer totals;
2. dashboard and ordinary reports;
3. Loan Health and monitoring;
4. closure and renewal preparation reads.

Keep comparisons against existing canonical results. Unknown values remain unknown.

Exit: ordinary product reads and monitoring use one current-position contract with
parity tests over native, paper/opening, corrected and closed examples.

## Phase 2: simple monitoring

Retain one replaceable assessment per relevant calculation date/version: exposure,
collateral value, LTV, maturity/DPD, severity, freshness and error. Loan, payment,
rate or valuation changes invalidate affected assessments. Monitoring never posts
money or becomes a second balance system.

Exit: live and saved monitoring agree with the current-position contract; stale,
missing and failed assessments are explicit.

## Phase 3: direct current-state writers

Replace old responsibilities one workflow at a time:

1. new loan and payout;
2. payment and permitted owner adjustment;
3. closure and collateral release;
4. correction/void and reopening where supported;
5. renewal only if the simple contract is agreed separately.

Each action is authorized and atomic. Material corrections record target, before,
after, reason, actor and time in a generic audit log. Payment and collateral facts
remain explicit records. Stop the replaced old creation path after reconciliation;
do not maintain two permanent writer systems.

Exit: new ordinary Pawn activity uses the simple writers and all downstream reads
use the same current position.

## Phase 4: XLSX business exchange

Publish one versioned workbook with `customers`, `loans`, `collateral`, `payments`
and `rates`. Export first. Then prove export-edit-import round trips in a fictional
Workspace before enabling confirmed imports.

Import provides validation, preview, atomic apply, stable `rokkad_id` matching,
retained original upload and a concise result/error report. It does not reconstruct
historical actors, replay old lifecycle events or infer absent facts.

Exit: a fresh Workspace can receive a supported business workbook and produce an
equivalent current operational register and monitoring result.

## Phase 5: freeze and retire

Stop creation of superseded evidence/import/recovery facilities first. Preserve
read-only compatibility until current positions reconcile, exports/backups pass,
issued documents remain available and rollback is proven. Retire code and storage
only through separately reviewed exact scopes; never bulk-delete historical rows.

Exit: one ordinary Pawn writer/read architecture remains, with retained legacy data
handled by an explicit read-only/archive policy.

## Non-goals

- General-ledger accounting or event sourcing.
- Arbitrary historical as-of reconstruction.
- Maker-checker or payout-proof systems beyond selected owner authorization.
- Financial-history replay through import.
- Simplifying Khata, Funding, auctions, Notify or statutory documents without a
  separate decision.
- A new framework, service, queue or configurable workflow engine.

## First implementation slice

After the documentation checkpoint and dependency inventory, implement only the
canonical current-position interface plus parity tests and wire Loan Health to it.
Do not change production writers, migrations, imports or retained evidence in that
slice.
