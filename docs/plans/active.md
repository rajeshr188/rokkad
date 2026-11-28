---
status: active
owner: project
updated: 2026-11-21
tags: [plans, housekeeping, release, simplification]
---

# Active work

The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) is the
single active Pawn implementation plan from 27 November 2026. Its progress
table owns the next phase and acceptance evidence. The sequences below are
retained checkpoints and release context. Repository-wide cleanup waits for
Phase 9 owner acceptance.

[Status](../STATUS.md) owns source/delivery identities. This plan contains only
selected remaining work. The [17 November snapshot](../archive/context/2026-11-17/INDEX.md)
preserves the old execution history and superseded directions without keeping
rejected experiments or expired release windows active.

## Previous November sequence

### Deep cleanup after the current-state release

Release the verified LTV, price and dated bulk-release changes separately from
Loan Setup consolidation. Keep historical records, document readers and legacy
tables. Inventory their remaining callers before closing additional write paths.

Funding Loans remains available for future integration. Exclude its runtime,
tables, routes and related controls from retirement. Evaluate Khata and
physical verification separately using workspace usage and their dependencies.
Keep the Business Data workbook and operational messaging that still has
live consumers.

### Current-state lending transition

1. **Checkpoint the decision without runtime change.** Review the new
   [ADR](../adr/2026-11-21-current-state-lending-architecture.md), constitution,
   roadmap and [transition plan](current-state-lending-transition-20261121.md).
2. **Inventory ordinary Pawn dependencies.** Map balance, payment, collateral,
   monitoring, report, document, import and recovery readers/writers. Separate
   Khata, Funding, auctions, Notify and statutory retention.
3. **Introduce one current-position read boundary.** Adapt supported records and
   prove native, paper/opening, corrected and closed parity. Do not store another
   balance or change writers.
4. **Move Loan Health and ordinary reads.** Monitoring consumes current position,
   valuation/rates and maturity/default rules; assessments remain replaceable.
5. **Replace writers one responsibility at a time.** Keep explicit payments and
   custody plus lightweight before/after audit. The complete simple owner journey
   is implemented behind a default-off flag; reconcile it before stopping replaced
   paths.
6. **Deliver XLSX exchange.** Export, validated preview and empty-Workspace atomic
   import are implemented internally without historical replay. Next prove a
   fictional Workspace rehearsal through the default-off owner route before any
   deployment flag activation.
7. **Freeze and retire through exact reviewed scopes.** Preserve legacy reads,
   documents, backups and rollback until reconciled. No blanket deletion.

The first code slice is only the current-position interface, parity tests and Loan
Health adoption. It changes no production writer, migration, import or evidence.

## Superseded 17 November sequence retained for transition context

The sequence below is no longer the selected direction. Its release identities,
completed acceptance and retained-work warnings remain useful; evidence-heavy next
steps are not authority for new work.

1. **Bounded housekeeping now.** Reconcile one release ledger; preserve/archive
   context; classify all refs/stashes/checkouts and local environments. Retire only
   completed local branch names whose complete history is retained. Keep unique
   progress, source originals, recovery and data. Classify exact Docker ownership
   and custody before any image/container/volume expiry. One scoped local commit;
   no production action or hosted CI for inventory.
2. **Review the existing application batch.** Owner review uses port 8003 at
   application source `9c1dc375`: restored production origination/lifecycle plus
   independent fixes and focused setup consolidation. Review the visible setup,
   direct/paper entry, rate changes, repayment and printing without enlarging scope.
3. **Publish and release one accepted revision.** Freshly reconcile remote main;
   review one coherent PR and run its required final-revision checks once ready.
   Merge, fast-forward clean main, build/verify one artifact and prepare fresh
   migration/backup/rollback/reader preflight. Select a new maintenance window.
   The `d1349fc8` artifact and its old 22:00 IST approval remain held.
4. **PawnLoan consolidation after that checkpoint.** Choose the next demonstrable
   duplication in validation, policy resolution, orchestration or presentation.
   Name its current callers, retained invariants and replacement owner; remove the
   replaced implementation after boundary acceptance. Do not restart the rejected
   origination/lifecycle redesign or create a second lending engine.
5. **Architecture refinement from measured findings.** Simplify responsibility
   boundaries using current domain contracts. No fresh rewrite, cache/queue,
   new framework or new configuration layer without a concrete current need.

## Housekeeping finish line

The first checkpoint is locally complete: concise current guidance with four
exact archived originals, seven verified local names retired (42 to 35), two
checkouts/three stashes retained and the dev/review/shared-Docker map recorded.
That original checkpoint made no application or Docker/data deletion. The follow-up
source/recovery review is now bounded and complete: all 96 unreferenced Rokkad
images inspected, eight archive-covered local images expired and the other 88
retained. See the [exact receipt](../implementation/local-image-custody-20261117.json).
Unknown-source/recovery holds stay protected while the existing release proceeds;
do not expand archival work to resolve every hold first. Next finish application
review, including the discovered legacy-route correction, and the single
publication/release sequence above.

- Current Status/Memory/plan/roadmap are concise and consistent; historical source,
  approvals, evidence and linked anchors remain recoverable.
- One active checkout plus the required recovery checkout. Every removed ref has
  a recorded identity and verified retained ancestry; unique history and stashes
  survive. No blanket reset/stash/clean/prune.
- Dev/review environments have explicit owners, sources, ports and data custody.
  A global Docker reclaimable figure is not an expiry plan. Other projects and
  unknown-source images/data remain outside a deletion scope.
- Scoped documentation/tool checks and source-preservation verification pass.
  Report local-only, pushed, merged and deployed states explicitly. Keep Git
  publication batched; do not turn housekeeping into another CI project.

## Already locally completed; awaiting review/publication

- [Production behavior restoration](../implementation/production-loan-restoration-20261116.md):
  familiar entry/workflow/lifecycle plus retained independent fixes; 788 selected
  local tests. Rejected experiment commits remain preserved history.
- [Focused flexible-product setup and cleanup](../implementation/setup-to-monitoring-simplification-assessment-20261116.md#authorized-local-delivery):
  one setup summary, selective portfolio reads, one reviewed rate editor/writer,
  old-form compatibility and quote-age explanation. Final 480 selected tests and
  29 browser checks pass; no financial defaults/data are overwritten.
- [Release tooling rehearsal](../implementation/release-workflow-rehearsal-20261116.md):
  archive compatibility correction and independent recovery acceptance. This is
  not authorization to deploy the rejected application artifact.

These counts overlap. Publication and production acceptance remain separate.
Extra product/scope/calculation retirement requires a read-only usage inventory;
zero current active loans does not prove no historical/recovery dependency.

## Retained separate work and constraints

Preserve the three old stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
