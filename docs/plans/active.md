---
status: active
owner: project
updated: 2026-11-17
tags: [plans, housekeeping, release, simplification]
---

# Active work

[Status](../STATUS.md) owns source/delivery identities. This plan contains only
selected remaining work. The [17 November snapshot](../archive/context/2026-11-17/INDEX.md)
preserves the old execution history and superseded directions without keeping
rejected experiments or expired release windows active.

## Current sequence

1. **Promote the prepared release in a current approved window.** Housekeeping,
   source/recovery custody review, PR 49 and exact-revision checks are complete.
   Main `5201b757` has the accepted `f5e98bd9` tree; PR and automatic main checks
   pass. One image/static package is staged and verified on production, with zero
   pending migrations and the exact rollback/configuration diff prepared. The
   owner approves 17 November after 22:00 IST (16:30 UTC); execution is not
   automatically scheduled. Resume in that window, repeat health/config/timer checks,
   drain, verify a fresh recovery point and switch only the three app readers.
   The old `d1349fc8` artifact and its 16 November approval remain held.
2. **Close production acceptance and the working set.** Verify actual source,
   HTTPS/static bytes, permissions/RLS, read-only journeys and worker/backup
   progress. Restore original timer/send states. Keep current/compatible recovery
   and all unknown-source holds. Integrate the retained release record with the
   next appropriate publication, update clean main normally and retire this task
   branch only after its unique documentation and local-file checks. The exact
   port-8003 review at `3676e837` remains until its owner review purpose ends.
3. **PawnLoan consolidation after that checkpoint.** Choose the next demonstrable
   duplication in validation, policy resolution, orchestration or presentation.
   Name its current callers, retained invariants and replacement owner; remove the
   replaced implementation after boundary acceptance. Do not restart the rejected
   origination/lifecycle redesign or create a second lending engine.
4. **Architecture refinement from measured findings.** Simplify responsibility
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
do not expand archival work to resolve every hold first. Application review,
caller corrections, PR integration and exact artifact staging now pass. The
remaining selected release work is controlled promotion and acceptance above.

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

## Integrated application batch; production promotion pending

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

These counts overlap. Publication/integration and both required CI runs are
complete; production promotion/acceptance remain separate.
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
