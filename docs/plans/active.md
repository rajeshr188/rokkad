---
status: active
owner: project
updated: 2026-12-30
tags: [plans, housekeeping, release, simplification]
---

# Active work

Start with the [parallel milestones](milestone-0-consolidation.md#parallel-milestones).
Use 0A for development integration, verification and financial
requirements. Work on 0B production checks in parallel when the required
resources are available. [Future Work](future-work.md#milestone-0-deferrals)
records the triggers. Main remains the integration authority.

## Lending and counter release

[Lending and loan unification](../STATUS.md#loan-unification-review---28-december-2026)
merged through `b11604c4`. [PR 95](https://github.com/rajeshr188/rokkad/pull/95)
corrected the 0142 preflight in `f3bff6f4`. The release candidate includes
the [shared toolbar](https://github.com/rajeshr188/rokkad/pull/96) and
[counter and vault changes](../STATUS.md#counter-integration---29-december-2026).
The last verified deployment is still PR 88.

1. Verify a complete backup within the configured timeout. Follow the
   [migration and recovery checks](../adr/2026-12-28-legacy-repayment-terms.md)
   on a protected populated copy with matching media. Migration 0144 is
   forward only. Retain the original database and media together.
2. Check the counter and vault with physical scanners and a screen reader.
   Record operator acceptance before rollout.
3. Verify full checks and the tested image for the exact main revision.
   Run the full workflow again if the artifact expires. Deployment needs
   separate owner approval.

Before reconciling source records, run the
[read-only identity audit](../implementation/loan-identity-audit.md).

## Phase 1A.1

Review [PR 97](https://github.com/rajeshr188/rokkad/pull/97) under 0A.
Publication, hosted CI and integration into main are approved. Refresh main and verify the exact candidate before merging. Use the [whole-server acceptance checklist](phase-1a1.md#next-milestone)
for 0B before release. Preserve the draft PR 93 benchmark, independent
Jewellery work and PR 88 recovery checkout.

## Phase 1A release checkpoint

PR 88 merged and deployed at 6e7c4f7c on 27 December 2026. The
[production receipt](../STATUS.md#phase-1a-production-release---27-december-2026)
records the checks, backup exception and read-only measurements.
Actual end-to-end browser latency remains unmeasured.

### Included

- Keep the tested GET-only ticket lookup from 539b46b5. Saving reads fresh
  references under the existing allocation rules.
- Compact the direct New Loan header and item layout. Provide explicit
  mobile keypad hints, jump links and an estimated payout copied from
  the server's review. Clear it on changed amounts. The final button
  identifies that saving also records the payout.
- Consolidate the 214cfd83 and 4950c8cd incident and deployment records.
  Keep their original refs. No migration or worker, schedule, backup
  policy or capacity changes.

### Checks for owner review

All 127 focused PostgreSQL and Chromium tests passed, including
ticket allocation under contention, ordinary and chronological issue and
release, payout review and form validation. The combined run passed 126.
The mocked photo cleanup test passed separately after restoring logging
for its log assertion. The offline browser case
(`scripts.check_new_loan_counter.NewLoanCounter.test_counter`) uses
fictional Django fixtures and replayed responses. At 1365, 1024 and 390 px
the Save button moved up 282, 166 and 115 px respectively in the same
fixture. Error links focused the relevant field, editing principal
removed the stale payout review, and unsaved-change protection remained
active. These checks do not measure live page speed or replace CI.

Deferred production risks, findings and recommendations are tracked in
[Phase 1A future work](future-work.md#phase-1a-follow-up).

### Git handoff

PR 89 recorded the PR 88 deployment. Keep the PR 87 rollback image and
paired static assets through the recovery window. The lending and
loan-unification checkouts were retired after their merges and verification
of the local evidence copies. Preserve the recovery checkout and release refs.

- Review [Jewellery](jewellery-phase-1b.md) separately. The combined
  candidate includes the settlement, metal position and evidence changes
  through 934726b2, following the previous feature tip 351324ce.
- Review [Phase 1A.1 monitoring](https://github.com/rajeshr188/rokkad/pull/97)
  separately. PR 93 retains the alternate benchmark. Keep daily monitoring and current host capacity until
  representative alert, outage, workload and owner checks are complete.
  Retain the earlier selective experiment at `807f2bc6`.
- Keep `ux/rokkad-landing` and `docs/counter-studies-20261225` separate
  from [the counter integration](https://github.com/rajeshr188/rokkad/pull/92).

## Working set

[Phase 1A](completed.md#phase-1a-pawnlending) is closed at current capacity.
See [Status](../STATUS.md) for the distinction between merged source and
the deployed application. Keep [deferred operations](future-work.md#phase-1a-follow-up)
separate from development housekeeping. The rehearsal includes Jewellery.
Cashbook and accounting remain future work.

Use a fresh clone of main. Keep older checkouts for recovery only. A
normal pull cannot migrate a checkout across the history replacement.
Do not push from it, including through explicit remote URLs. Preserve
local-only work separately and transfer reviewed changes on clean ancestry.
Start new approved work from verified main and follow [the working-set rules](../../AGENTS.md). The former Form E,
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
