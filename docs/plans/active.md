---
status: active
owner: project
updated: 2026-12-22
tags: [plans, housekeeping, release, simplification]
---

# Active work

The owner accepted the deployed MVP after reviewing JCL on 28 November 2026.
The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) records
the verified Phase 10 cleanup. The [pawn product simplification roadmap](pawn-product-simplification.md)
tracks Phase 1 product completion and pilot readiness. [Status](../STATUS.md)
records source, release and recovery evidence.

Phase 1A is frozen at `1a386950` following PR #82. Use the
[operations acceptance gates](nanode-production-deployment.md#phase-1a-acceptance)
for closure. Keep the main branch on the deployed revision and batch
documentation separately. The operating checkout is `.worktrees/m1` on
`work/independent-settlements`. Preserve the dirty primary checkout,
the Form E operations note, the loan validation drafts and recovery refs.
The retired November checkout can be recreated from the retained branch
`work/release-recovery-compatibility-20261113` at `7f0721aa`.
Jewellery, cashbook and accounting remain outside this work.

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
