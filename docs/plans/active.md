---
status: active
owner: project
updated: 2026-11-28
tags: [plans, housekeeping, release, simplification]
---

# Active work

The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) owns
Pawn implementation and acceptance. The owner accepted the deployed MVP after
reviewing JCL on 28 November 2026. [Phase 10 cleanup](../rokkad-mvp-unified-goal.md#phase-10--thorough-post-acceptance-cleanup)
is the active engineering work. [Status](../STATUS.md) records release identities
and verification.

The cleanup starts from the accepted production release and separately tracks
the bulk-release follow-up in [PR #63](https://github.com/rajeshr188/rokkad/pull/63).
Use the existing workflow and recovery contracts when retiring replaced code.
The pre-acceptance sequence is preserved in Git at `1d3275fb` and the
[17 November context archive](../archive/context/2026-11-17/INDEX.md).

## Retained separate work and constraints

Preserve the three old stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
