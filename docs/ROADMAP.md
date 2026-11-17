---
status: active
owner: project
updated: 2026-11-17
tags: [roadmap, planning]
---

# Roadmap

[Status](STATUS.md) owns current source/release identities and the
[active plan](plans/active.md#current-sequence) owns the selected order. This is
product direction, not a second release ledger. Earlier milestones and deployment
claims are preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md).

1. Keep the existing Rokkad trustworthy: preserve financial agreements, evidence,
   recovery, authorization and Workspace isolation.
2. Make Workspace setup, lending configuration and monitoring easy to understand.
   Focus ordinary setup on flexible bullet with principal part-payments; retain
   actual historical contracts and clearly separate prices, interest and warnings.
3. Reduce ongoing maintenance: one clear owner per responsibility, remove proven
   duplicate code/callers, shorten active documentation and keep an intentional
   development/recovery working set.
4. Release bounded, reviewed batches using one accepted source and one verified
   artifact, with proportional local checks and required final-revision CI.
5. Refine PawnLoan architecture incrementally from demonstrated operator and
   engineering problems, after closing the current release checkpoint. Use the
   [MVP consolidation plan](plans/mvp-consolidation-20261117.md): inventory first,
   consolidate one authority at a time, stop creation before deleting historical
   readers or storage.

Use current services/commands/selectors and ordinary Django. No new lending
engine, permanent staging server, framework or infrastructure layer is selected.
Retired accounting/ERP modules stay retired. Separate rebuild specifications are
not implemented substitutes. Billing/provider, printing/regulatory, portability
and capacity gates remain in [future work](plans/future-work.md). Paused or
superseded work and historical approvals do not become active from this roadmap.
