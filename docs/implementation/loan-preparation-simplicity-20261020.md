---
status: verified-local
owner: loans
updated: 2026-10-20
tags: [loans, origination, preparation, verification]
related: [../architecture/loan-origination-simplicity-review-20261020.md, ../adr/2026-10-20-canonical-loan-preparation-and-review.md, loan-preparation-payout-timing-20261020.md]
---

# Finishing ordinary loan preparation

The owner approves the review's implementation order. Work continues in the
isolated `work/payout-timing-20261020` checkout on top of the earlier local
draft/payout-timing slice; the separate root checkout's WhatsApp work is preserved.
No production operation, role grant, push or deployment is included. The owner
subsequently requests a local commit together with the reviewed entry presentation.

## Implemented scope

1. Canonical preparation: common header/item facts now live in ordinary rows;
   extra original-record information uses versioned preparation storage. Retained
   full-payload preparations remain readable. Current and completed item updates
   share the ordinary identity-preserving persistence helper and photo transaction.
2. Concurrency/routing: ordinary edit submits a header/item/photo revision; current
   completed forms use the same fingerprint while retaining old revision-token
   compatibility. Missing/stale ordinary editor revisions cannot save. Create-only
   completed preparation lands on the detail page. Historical-action permission
   requirements are shared by the service and financial-confirmation visibility.
3. Practical drafts: current browser saves can defer valuation/LTV readiness while
   preserving valid supplied values and override authority. Final approval stays
   strict. Completed preparations may save an unreconciled actual-cash amount;
   review/confirmation still reject it, and the form explains calculated versus
   recorded proceeds without inventing a cash transaction.
4. Review/handoff: loan viewers may read prospective agreement review; separately
   authorized approvers retain the existing approval action. Combined confirmation
   remains owner-only. Review loan is available in both current workflow modes.
   Preparers review an actual saved agreement through the existing pure summary,
   without executing historical admission or receiving confirmation authority.
   A saved review GET does not falsely mark its form as unsaved work.
5. Setup: effective terms show per-product monthly recording/correction support
   and link the ordinary licence/register, lending terms, workflow and evidence
   setup steps. Existing direct-only contracts remain valid with explicit limits.

The additive 0098 migration belongs to the preceding preparation slice. This
follow-up adds no table, lifecycle state, schema migration or financial profile.
Exact native recovery retains the metadata storage marker and ordinary rows.
The local preview's preexisting drafts are not reset or silently rewritten.

## Verification

All **595 distinct regression identities pass** across the expanded run and final
whole-class reruns. An exact result audit checks discovered run counts against
reported identities and requires every identity's latest result to pass. This is
targeted/regression coverage, not a claim that the full Loans CI suite was run.

An initial 26-case preparation run and subsequent 191-case core acceptance pass.
The expanded 552-case run identifies one old edit fixture missing the now-required
revision and an existing recovery/autovacuum deadlock; its other 550 cases pass.
The edit fixture now submits the shown revision. PostgreSQL's log confirms the
recovery table lock conflicts with autovacuum on `loans_collateralappraisal` after
fixture DML. The existing test-only `lock_recovery_fixture_tables` helper now runs
before this class's fixture writes, preserving all assertions and production
autovacuum behavior. The final 115-case selection passes in full, including both
affected classes, preparation, historical repayment, eligibility and contract
corrections. The earlier failed identities are explicitly covered by these reruns;
no case or assertion is skipped. The final preparation cases also verify the
agreement-only recorder handoff and the absence of a false unsaved-work flag on
saved review GETs.

Thirty Node interaction checks pass, including Save/Review with missing prices
and retained file inputs. The maintained Python quality gate passes; older
already modified files receive its required formatting. Import boundaries and
repository hygiene pass, with seven guard tests. The model/migration dry-run
reports no changes. The refreshed localhost server passes real authentication,
entry, both saved draft editors, completed review and current asset checks; its
existing review loans and database are preserved.

The test runner uses the separate fictional `test_rokkad_payout_timing_20261020`
database. The localhost review Workspace and business databases are not test
targets. No new large monitoring load run or production data inspection is needed.

## Review and remaining scope

The existing localhost preview on port 8020 now serves this implementation.
Review current or already-completed payout in the fictional Payout timing review
Workspace. Existing local drafts, media and trial are preserved; no reseed occurs.

FW-025/FW-026 remain shelved named-role/combined-delegation proposals. Historical
full-preview optimization is still measurement-gated; the new agreement-only
summary does not claim to replace exact financial history replay. Broader
calculation/correction extensions require an actual business need. The large
recorded-history adapter retains legacy/archive compatibility; it is not a new
origination product or a promise that every old contract supports every correction.

The owner requests committing these verified local changes with the reviewed
[entry presentation](unified-loan-entry-ui-20261020.md). Full release CI, reviewed integration,
the existing migration/recovery checks and deployment remain later release steps.
