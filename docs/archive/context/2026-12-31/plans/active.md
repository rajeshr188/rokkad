---
status: archived
owner: project
updated: 2026-12-30
tags: [plans, housekeeping, release, simplification]
---

> Snapshot from 31 December 2026. Earlier instructions and approvals apply only to the work recorded here.
> See the [current guide](../../../../plans/active.md) or the [original text](active.md.source.txt).

# Active work

Start with the [parallel milestones](../../../../plans/milestone-0-consolidation.md#parallel-milestones).
0A is verified at [860bdc43](../STATUS.md#phase-1-integrated-on-main---30-december-2026).
Continue 0B when the required resources are available. [Future Work](../../../../plans/future-work.md#milestone-0-deferrals)
records the triggers. Main remains the integration authority.

## Lending and counter release

[Lending and loan unification](../STATUS.md#loan-unification-review---28-december-2026)
merged through `b11604c4`. [PR 95](https://github.com/rajeshr188/rokkad/pull/95)
corrected the 0142 preflight in `f3bff6f4`. The release candidate includes
the [shared toolbar](https://github.com/rajeshr188/rokkad/pull/96) and
[counter and vault changes](../STATUS.md#counter-integration---29-december-2026).
PRs 102 and 103 added [background PDFs](../../../../adr/2026-12-30-background-collateral-pdf.md)
and [monitoring optimizations](../STATUS.md#phase-1-monitoring-and-counter-optimization---30-december-2026).
Include migration 0145 and the private report worker in release checks.
The last verified deployment is still PR 88.

1. Verify a complete backup within the configured timeout. Follow the
   [migration and recovery checks](../../../../adr/2026-12-28-legacy-repayment-terms.md)
   on a protected populated copy with matching media. Migration 0144 is
   forward only. Retain the original database and media together.
2. Check the counter and vault with physical scanners and a screen reader.
   Record operator acceptance before rollout.
3. Verify full checks and the tested image for the exact main revision.
   Run the full workflow again if the artifact expires. Deployment needs
   separate owner approval.

Before reconciling source records, run the
[read-only identity audit](../../../../implementation/loan-identity-audit.md).

## Phase 1A.1

[PR 97](https://github.com/rajeshr188/rokkad/pull/97) merged at 439a96b1.
Keep daily monitoring until the [whole-server checks](../../../../plans/phase-1a1.md#next-milestone)
are accepted. Retain the PR 93 benchmark and PR 88 recovery evidence.

## Git handoff

PR 89 recorded the PR 88 deployment. Keep the PR 87 rollback image and
paired static assets through the recovery window. The lending and
loan-unification checkouts were retired after their merges and verification
of the local evidence copies. Preserve the recovery checkout and release refs.

- [Jewellery](../../../../plans/jewellery-phase-1b.md) merged in PRs 98 and 99. Keep the pilot off
  pending owner workflows, release evidence and separate enablement approval.
- Retain the earlier monitoring experiment and PR 93 benchmark.
- Keep `ux/rokkad-landing` and `docs/counter-studies-20261225` separate
  from [the counter integration](https://github.com/rajeshr188/rokkad/pull/92).

## Working set

[Phase 1A](../../../../plans/completed.md#phase-1a-pawnlending) is closed at current capacity.
See [Status](../STATUS.md) for the distinction between merged source and
the deployed application. Keep [deferred operations](../../../../plans/future-work.md#phase-1a-follow-up)
separate from development housekeeping. The development baseline includes optional Jewellery.
Cashbook and accounting remain future work.

Use a fresh clone of main. Keep older checkouts for recovery only. A
normal pull cannot migrate a checkout across the history replacement.
Do not push from recovery checkouts, including through explicit remote URLs. Preserve
local-only work separately and transfer reviewed changes on clean ancestry.
Start new approved work from verified main and follow [the working-set rules](../../../../../AGENTS.md). The former Form E,
loan validation and pilot checkouts have been retired. Their local files
and the original root drafts were reconstructed against their base commits
in private storage. Do not publish those copies or reapply superseded loan
entry instructions.

## Historical checkpoints

The [unified MVP roadmap](../../../../rokkad-mvp-unified-goal.md) records the November
cleanup. The [pawn product roadmap](../../../../plans/pawn-product-simplification.md) preserves
the subsequent consolidation sequence.

The preceding MVP sequence is preserved at `1d3275fb` and in the
[17 November context archive](../../2026-11-17/INDEX.md).

Earlier release and archive refs preserve their documented history,
including the bulk-release checkpoint `8d4116e1` and local lifecycle
documentation commit `8db6713d`. Review refs with unique commits
individually before retirement. The owner-reports ref has an upstream
deletion guard.

## Retained separate work and constraints

Preserve all five stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../../../../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](../../../../plans/future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](../../../../plans/production-storage-retirement-20261115.md).
