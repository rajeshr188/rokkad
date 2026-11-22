---
status: active
owner: project
updated: 2026-11-21
tags: [roadmap, planning]
---

# Roadmap

[Status](STATUS.md) owns current source/release identities and the
[active plan](plans/active.md#current-sequence-current-state-lending-transition) owns the selected order. This is
product direction, not a second release ledger. Earlier milestones and deployment
claims are preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md).

1. Transition ordinary Pawn to the accepted
   [current-state lending architecture](adr/2026-11-21-current-state-lending-architecture.md):
   current accepted records, explicit payments/custody, simple authorized
   corrections and a lightweight audit trail.
2. Preserve strong monitoring over the canonical current loan position, current
   collateral valuation, rates and maturity/default rules. Monitoring is a
   replaceable current assessment, not a second balance or posting system.
3. Deliver a documented XLSX business exchange for customers, loans, collateral,
   payments and rates with stable IDs, validation, preview and atomic application.
4. Reduce ongoing maintenance one responsibility at a time. Move reads first,
   then writers, then freeze and explicitly retire superseded facilities only
   after reconciliation and recovery checks.
5. Keep Workspace isolation, authorization, atomic writes, backups and required
   issued documents trustworthy throughout the transition.

Follow the [transition plan](plans/current-state-lending-transition-20261121.md).
Use ordinary Django and the smallest existing seams needed for migration. No new
lending engine, permanent staging server, framework or infrastructure layer is selected.
Retired accounting/ERP modules stay retired. Separate rebuild specifications are
not implemented substitutes. Billing/provider, printing/regulatory, portability
and capacity gates remain in [future work](plans/future-work.md). Paused or
superseded work and historical approvals do not become active from this roadmap.
