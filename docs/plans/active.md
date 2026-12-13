---
status: active
owner: project
updated: 2026-12-12
tags: [plans, housekeeping, release, simplification]
---

# Active work

The owner accepted the deployed MVP after reviewing JCL on 28 November 2026.
The [unified Rokkad Cloud MVP roadmap](../rokkad-mvp-unified-goal.md) records
the verified Phase 10 cleanup. The [pawn product simplification roadmap](pawn-product-simplification.md)
tracks the next goal, from statutory completeness and corrections through
architectural consolidation and integrated review. [Status](../STATUS.md)
records source, release and recovery evidence.

Open `.worktrees/consolidation-balance-transition` within the primary
`rokkad` folder for consolidation. `git branch --show-current` should report
`work/rokkad-consolidation-review`. Its base is `d9916f39`, the merge of PR #76.
On 12 December, GitHub `main` matched that base and local `main` was
fast-forwarded to it without switching checkouts. The original local commit
history is retained on `work/retire-collateral-intake`. Browser and database
evidence applies to the recorded revision. See the
[current implementation map](../architecture/current-implementation.md)
for the last verified production and local candidate comparison.

| Ref or checkout | Current purpose |
| --- | --- |
| `.worktrees/consolidation-balance-transition` on `work/rokkad-consolidation-review` | Public review branch for post-merge consolidation and legacy dependency review. |
| Primary checkout on `work/nanode-disk-efficient-operations` at `2bce2fe2` | Separate checkout with an uncommitted `templates/loans/setup/license_form.html` edit. Preserve that edit. |
| `.worktrees/production-backup-retention` at `d74932c0` | Separate local backup and release archive retention changes. |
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
