---
status: active
owner: project
updated: 2026-12-03
tags: [plans, housekeeping, release, simplification]
---

# Active work

The owner accepted the deployed MVP after reviewing JCL on 28 November 2026.
The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) records
the verified Phase 10 cleanup. The [pawn product simplification roadmap](pawn-product-simplification.md)
tracks the next goal, from statutory completeness and corrections through
architectural consolidation and integrated review. [Status](../STATUS.md)
records source, release and recovery evidence.

Open the primary `rokkad` folder in VS Code for consolidation.
`git branch --show-current` confirms the open branch. The review is based
on `main` at `cddee020`. [Draft PR #71](https://github.com/rajeshr188/rokkad/pull/71)
held the latest application revision at `e1011e11` when the consolidated
local checks began. Production moved to the Nanode
on 3 December with Loans migration `0134`. The Nanode cutover branch
retains the deployment and recovery evidence. An earlier browser or
database review applies to its recorded revision.

| Ref or checkout | Current purpose |
| --- | --- |
| Primary checkout on `work/consolidation-legacy-retirement-20261203` | Post-merge legacy dependency retirement and its verification. Starts from `9410fd67`. |
| `.worktrees/consolidation-verification-20261203` at `2bb347d8` | Pinned revision of the interrupted 3,376-test Loans run. The previous 3,363-test result remains recorded against `363fb06c`. |
| `.worktrees/owner-license-edit-20261203` at `5db8a45b` | Separate, locally committed owner licence edit. |
| `.worktrees/release-recovery-20261113` on `work/release-recovery-compatibility-20261113` | Clean, compatible recovery checkout at `7f0721aa`. Open it for recovery work. |
| `work/nanode-cutover-rehearsal-20261202` | Retained cutover evidence and the separate, undeployed licence continuation migration. |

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
