---
status: active
owner: project
updated: 2026-12-28
tags: [plans, housekeeping, release, simplification]
---

# Active work

## Lending consolidation

Review work/lending-consolidation in .worktrees/lending-consolidation,
based on cached main 6e7c4f7c. The [decision and release checks](../adr/2026-12-28-legacy-repayment-terms.md)
cover both schema changes. Keep this separate from the release and landing work.

## Phase 1A release checkpoint

Review `work/new-loan-load-time` from the existing `.worktrees/lean-cloud`
checkout against `main` at f9aa2b90. This is a local review checkpoint.
The [production record](../implementation/lean-cloud.md#production-release-on-27-december)
covers PR 87 only. The [form comparison](../STATUS.md#new-loan-form-investigation---27-december-2026)
measures server preparation in isolation. Actual browser latency after
deployment remains unmeasured.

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

### Production risks outside this release

- At 06:24 UTC on 27 December, all three readers reported f9aa2b90 with
  zero restarts and the disk had 27.8% free. The latest verified remote
  generation was 00:54:18 UTC. The service succeeded at 00:57:34 UTC.
  Health reported OK but the data was already over five hours old.
  Twice-daily operation cannot meet a four-hour recovery point. Verify
  the next automatic publication and retention receipt separately.
- Mail health continued to report the pre-existing recent bounce.
  Review delivery evidence separately without clearing the warning.
- Representative peak-load acceptance and full independent restoration
  with production-scale private media remain open. Retain rollback
  images, encrypted checkpoints and other recovery anchors.

### Git handoff

Review the scoped diff, then open one PR to main and require CI on the
exact revision. Keep deployment separate. Before any rollout, follow
the [release procedure](../flows/development-to-production.md), pair
static files with the verified image and rehearse rollback. Recheck
ticket previews, payout review, duplicate submission protection, HTTPS
and backup health. Do not reissue real transactions as smoke tests.

Preserve the root UX edits, the separate loan-unification checkout and
the local selective monitoring experiment at 807f2bc6. No activation of
the quiet-loan pilot. Three already merged local task refs were retired
during the previous review. The remaining merged refs include historical
anchors and branches ahead of their tracking refs. No further deletion
is needed for this checkpoint.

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
