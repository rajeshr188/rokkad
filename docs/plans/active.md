---
status: active
owner: project
updated: 2026-12-27
tags: [plans, housekeeping, release, simplification]
---

# Active work

[Selective reassessment](../implementation/lean-cloud.md#selective-reassessment-review)
uses `work/selective-reassessment` in the existing `.worktrees/lean-cloud`
checkout. It includes both local documentation commits following PR 87.
Keep the original Lean Cloud branch until those records are integrated.
Keep the unfinished root UX changes and loan-unification checkout separate.
Coordinate shared Loans, Rates, custody, Workspace and release-file changes
with jewellery work before integration. This task introduces no schema changes.

[Phase 1A](completed.md#phase-1a-pawnlending) is closed at current capacity.
See [Status](../STATUS.md) for the distinction between merged source and
the deployed application. Keep [deferred operations](future-work.md#phase-1a-follow-up)
separate from development housekeeping. Jewellery, cashbook and accounting
remain outside this work.

For a clean working set use the repository root for development. Keep the
isolated Lean cloud checkout while unrelated UX edits occupy the root.
Start a task branch from verified
main and follow [the working-set rules](../../AGENTS.md). The former Form E,
loan validation and pilot checkouts have been retired. Their local files
and the original root drafts were reconstructed against their base commits
in private storage. Do not publish those copies or reapply superseded loan
entry instructions.

## Historical checkpoints

The [unified MVP roadmap](../rokkad-mvp-unified-goal.md) records the November
cleanup. The [pawn product roadmap](pawn-product-simplification.md) preserves
the subsequent consolidation sequence.

The preceding MVP sequence is preserved at `1d3275fb` and in the
[17 November context archive](../archive/context/2026-11-17/INDEX.md).

Earlier release and archive refs preserve their documented history,
including the bulk-release checkpoint `8d4116e1` and local lifecycle
documentation commit `8db6713d`. Review refs with unique commits
individually before retirement. The owner-reports ref has an upstream
deletion guard.

## Retained separate work and constraints

Preserve all five stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
