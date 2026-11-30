---
status: active
owner: project
updated: 2026-11-30
tags: [plans, housekeeping, release, simplification]
---

# Active work

The owner accepted the deployed MVP after reviewing JCL on 28 November 2026.
The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) records
the verified Phase 10 cleanup. The [pawn product simplification roadmap](pawn-product-simplification.md)
tracks the next goal, from statutory completeness and corrections through
architectural consolidation and integrated review. [Status](../STATUS.md)
records source, release and recovery evidence.

Open the primary `rokkad` folder in VS Code. The primary checkout uses
`main`. PR #65 merged at `5a5c2030`; production serves the tested source
`d7292de3` with Loans migration `0133`. The [owner preview on port 8017](http://127.0.0.1:8017/)
continues to serve the earlier local ticket-preview checkpoint at `759cb89f`.
On 30 November, port 8017's missing review database was rebuilt from the
saved local review dump. The fictional loan list, loan detail and release
list passed authenticated checks. Port 8016 retains the recovery comparison
configuration. `git branch --show-current` confirms the open branch.

| Ref or checkout | Current purpose |
| --- | --- |
| Primary checkout on `main` | Product development and release evidence. Includes the earlier current-state lending branch at `079bf9eb`. |
| `.worktrees/release-recovery-20261113` on `work/release-recovery-compatibility-20261113` | Clean, compatible recovery checkout at `7f0721aa`. Open it for recovery work. |
| `work/bulk-release-detail-20261128` at `8d4116e1` | Earlier bulk-release checkpoint contained in the deployed release. |
| `work/loan-lifecycle-followup-20261116` and its archive | Earlier follow-up. Retain its separate commits, including the local docs cleanup `8db6713d`. |

The preceding MVP sequence is preserved at `1d3275fb` and in the
[17 November context archive](../archive/context/2026-11-17/INDEX.md).

The primary checkout and the compatible recovery checkout are the two
registered worktrees. Earlier release and archive refs preserve their
documented history. Review refs with unique commits individually before
retirement. The owner-reports ref also has an upstream deletion guard.

## Retained separate work and constraints

Preserve all five stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
