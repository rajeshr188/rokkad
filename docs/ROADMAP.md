---
status: active
owner: project
updated: 2026-11-21
tags: [roadmap, planning]
---

# Roadmap

[Status](STATUS.md) owns current source/release identities and the
[unified Pawn MVP roadmap](rokkad-mvp-unified-goal.md) owns the selected order. This is
product direction, not a second release ledger. Earlier milestones and deployment
claims are preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md).

1. Transition ordinary Pawn to the accepted
   [current-state architecture](adr/2026-11-21-current-state-lending-architecture.md):
   accepted records, explicit payments/custody, simple authorized corrections and
   a lightweight audit trail.
2. Preserve strong monitoring over current loan position, collateral valuation,
   rates and maturity/default rules. Monitoring is a replaceable assessment, not
   a second balance or posting system.
3. Deliver documented XLSX exchange for customers, loans, collateral, payments
   and rates with stable IDs, validation, preview and atomic application.
4. Move reads first, then writers. Freeze and retire superseded facilities only
   after reconciliation and recovery checks.
5. Preserve Workspace isolation, authorization, atomic writes, backups and required
   issued documents throughout the transition.

Follow the [transition plan](plans/current-state-lending-transition-20261121.md).
Use ordinary Django and the smallest existing seams needed for migration. No new
lending engine, permanent staging server, framework or infrastructure layer is selected.
Retired accounting/ERP modules stay retired. Separate rebuild specifications are
not implemented substitutes. Billing/provider, printing/regulatory, portability
and capacity gates remain in [future work](plans/future-work.md). Paused or
superseded work and historical approvals do not become active from this roadmap.
