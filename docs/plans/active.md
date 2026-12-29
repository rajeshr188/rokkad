---
status: active
owner: project
updated: 2026-12-29
tags: [plans, housekeeping, release, simplification]
---

# Active work

## Phase 1A.1 monitoring

[Single roadmap and evidence tracker](phase-1a1-monitoring.md) on
`work/phase-1a1-monitoring` in `.worktrees/phase-1a1`, from PR 88.
[Draft PR 93](https://github.com/rajeshr188/rokkad/pull/93) carries the
28 December candidate. The 29 December local continuation includes main
through PR 94, rate screening and bounded catch-up. Keep the production
worker unchanged. The PR 88 receipt is included below.

## Lending consolidation

[Lending and loan unification](../STATUS.md#loan-unification-review---28-december-2026)
are on main at `b11604c4`. Production remains on PR 88. Before release,
follow the [migration and recovery checks](../adr/2026-12-28-legacy-repayment-terms.md)
on a protected populated copy with matching media. Verify backup completion
under the configured timeout. Migration 0144 is forward only.
Before reconciling source records, run the
[read-only identity audit](../implementation/loan-identity-audit.md).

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

- Keep Phase 1B Jewellery on `work/jewellery-phase-1b` at `dac2c758`.
  It is independent of this integration.
- Review [Phase 1A.1 monitoring](https://github.com/rajeshr188/rokkad/pull/93)
  separately. Retain the earlier
  selective experiment at `807f2bc6`. Keep daily monitoring active.
- Review [counter and vault changes](https://github.com/rajeshr188/rokkad/pull/92)
  separately from `ux/rokkad-landing` and `docs/counter-studies-20261225`.

## Working set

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
