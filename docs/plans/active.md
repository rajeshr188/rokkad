---
status: active
owner: project
updated: 2026-11-29
tags: [plans, housekeeping, release, simplification]
---

# Active work

The owner accepted the deployed MVP after reviewing JCL on 28 November 2026.
The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) records
the verified Phase 10 cleanup. The [pawn product simplification roadmap](pawn-product-simplification.md)
tracks the next goal, from statutory completeness and corrections through
architectural consolidation and integrated review. [Status](../STATUS.md)
records source, release and recovery evidence.

Open the primary `rokkad` folder in VS Code. Continue product work on
`work/pawn-product-simplification-20261129` and use the
[owner preview on port 8017](http://127.0.0.1:8017/) to review the
local ticket-preview checkpoint at `759cb89f`. GitHub draft #65 and the local
preview have separate revisions. Port 8016 serves the earlier recovery comparison.
`git branch --show-current` confirms the branch in the open terminal.

| Ref or checkout | Current purpose |
| --- | --- |
| Primary checkout on `work/pawn-product-simplification-20261129` | Active development and local review. Contains the earlier current-state lending branch at `079bf9eb`. |
| `.worktrees/release-recovery-20261113` on `work/release-recovery-compatibility-20261113` | Clean, compatible recovery checkout at `7f0721aa`. Open it for recovery work. |
| Local `main` at `5dbdf513` | Preserves the local MVP closeout. GitHub `main` was verified at `4e90e0f1` on 29 November. |
| `work/bulk-release-detail-20261128` at `8d4116e1` | Release-fix checkpoint included in the active candidate. |
| `work/loan-lifecycle-followup-20261116` and its archive | Earlier follow-up. Retain its separate commits, including the local docs cleanup `8db6713d`. |

The preceding MVP sequence is preserved at `1d3275fb` and in the
[17 November context archive](../archive/context/2026-11-17/INDEX.md).

The Git audit verified two registered checkouts and 49 local branches.
Nine tips are reachable from GitHub `main` and still serve release,
archive, CI or other documented retention purposes. The owner-reports
ref also has an upstream deletion guard. Two additional tips, the local
closeout and bulk-release checkpoint, are reachable through the active
branch. The active branch and 37 other refs account for the rest. Those
37 have commits outside the current candidate and require individual
review before retirement.

## Retained separate work and constraints

Preserve all five stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
