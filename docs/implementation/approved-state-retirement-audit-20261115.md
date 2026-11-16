---
status: audit-complete-proposal
owner: loans
updated: 2026-11-15
tags: [loans, lifecycle, simplification, recovery]
related: [../adr/2026-11-15-single-record-loan-action.md, loan-origination-lifecycle-review-20261115.md]
---


**Superseded implementation direction (16 November):** the owner selects
[restoration of production loan behavior](../adr/2026-11-16-restore-production-loan-behavior.md)
and holds the pending application release. The findings/checkpoints below remain
historical evidence; they do not authorize continuing or deploying the redesign.
# Internal APPROVED-state retirement audit

## Recommendation and priority

**16 November selection:** the owner selects the bounded
[direct-recording and reversal decision](../adr/2026-11-16-direct-loan-recording-and-reversal.md).
It replaces the new recording/renewal intermediate write and native reversal
outcome, while retaining legacy APPROVED storage/readers and unpaid valuation
compatibility. The findings below are the original audit; complete state/schema
retirement is not inferred from this selected increment. See [Status](../STATUS.md)
for implementation acceptance.

The ordinary journey is already Enter facts -> Review -> Record loan -> ACTIVE.
Further simplification is possible inside the financial commands, but deleting
the approval snapshot model would remove evidence used throughout servicing.
Recommend one later bounded batch to remove the intermediate state from new
native recording, while retaining the existing immutable agreement store.
Do not substitute a new pending state, flag or workflow engine.

The owner's subsequent priority is reducing the $43/month production compute
bill. That does not depend on this state refactor. Follow the
[capacity review](production-capacity-review-20261113.md#15-november-cost-priority)
first; no measurable RAM or CPU saving is established by deleting a state value.
This report preserves the lifecycle findings for a later decision.

## Evidence boundary

Static audit of application source accepted on main `5923d971` and its identical
tested PR head `9f56db66`. The existing task branch was reused from local
documentation checkpoint `5ccf7b3a`; a fresh fetch found main unchanged.
No production query, database migration, application edit, hosted CI or deployment
was performed for this audit. Existing tests were inspected, not rerun as proof
of an unimplemented design. SQL conclusions concern tracked migrations/models,
not a freshly inspected production catalogue.

The earlier ADR's aggregate observation of zero APPROVED production loans is
dated evidence. Reversals, renewal preparation and recovery still depend on that
state; zero rows at one instant does not establish that it is obsolete.

## Dependency and disposition inventory

Paths below are relative to `apps/tenant_apps/loans/`.

| Current responsibility | Source | Proposed disposition |
| --- | --- | --- |
| State transitions and historical event names | [domain/vocabulary.py](../../apps/tenant_apps/loans/domain/vocabulary.py) | New native recording should transition DRAFT directly to ACTIVE. Retain historical APPROVED event/log values and legacy readability until migration/recovery is proven. |
| Validation, number allocation, approved appraisal capture, rates/photos/LTV authority and frozen agreement | [services/pawn_lifecycle.py](../../apps/tenant_apps/loans/services/pawn_lifecycle.py), `approve_pawn_loan` | Extract the substantive capture inside finalization. Remove its standalone state-changing use only after all callers are replaced. |
| Signed review, actor/date binding, concurrent completion and retry | [services/loan_workflow.py](../../apps/tenant_apps/loans/services/loan_workflow.py), `review_and_disburse`, `record_earlier_payout` | Retain public recording semantics and proofs; consolidate their internal approve/disburse sequence without weakening drift or authority checks. |
| Actual payout, policy, event, schedule, tranche evidence and current pointers | [services/pawn_disbursal.py](../../apps/tenant_apps/loans/services/pawn_disbursal.py) | Preserve the financial writer and DISBURSAL event. Stop requiring a separately persisted APPROVED state for a new combined command. |
| Payout reversal currently returns ACTIVE to APPROVED | [services/pawn_reversal.py](../../apps/tenant_apps/loans/services/pawn_reversal.py) | Requires an explicit replacement outcome; see proposed reverse-to-draft contract below. |
| Numbered draft editing and explicit reopen | [services/pawn_drafts.py](../../apps/tenant_apps/loans/services/pawn_drafts.py), [services/pawn_lifecycle.py](../../apps/tenant_apps/loans/services/pawn_lifecycle.py) | Reuse existing numbered draft/correction behavior; retain old evidence and independent edit authority. |
| Renewal successor agreement capture before RENEWAL_OPENING | [services/pawn_renewals.py](../../apps/tenant_apps/loans/services/pawn_renewals.py), approval call near line 684 | Reuse agreement capture without an intermediate state. Keep paired settlement/opening/custody and actual net cash; renewal is not ordinary new payout. |
| Stale unpaid legacy approval refresh | [services/valuation_review.py](../../apps/tenant_apps/loans/services/valuation_review.py) | Current reopen/edit/reapprove writer must be replaced or kept as explicitly bounded compatibility before state retirement. It must not silently change a paid loan's date. |
| Earlier payout and retained reversed-native correction routing | [services/completed_payouts.py](../../apps/tenant_apps/loans/services/completed_payouts.py) | Preserve evidence-based admission. Existing DRAFT support is useful; do not classify a reversed native loan as an evidence-free recorded import. |
| Approval snapshot/FKs, payout basis and historical change logs | [models/core.py](../../apps/tenant_apps/loans/models/core.py) | Retain these immutable records and existing names. Basis APPROVED means native agreement evidence, independently of current loan state. |
| Permanent number, scope and snapshot insertion guards | [migrations/0094_number_at_approval.py](../../apps/tenant_apps/loans/migrations/0094_number_at_approval.py) | Preserve. Numbered DRAFT is already legal; snapshot insertion requires a numbered same-Workspace parent, not state APPROVED. Do not rewrite old migrations. |
| Queues, counts, filters and recommended actions | [selectors/counter_work.py](../../apps/tenant_apps/loans/selectors/counter_work.py), [selectors/directory.py](../../apps/tenant_apps/loans/selectors/directory.py), [web/pawn_reads.py](../../apps/tenant_apps/loans/web/pawn_reads.py) | Remove obsolete ordinary approval queues/actions after writers are retired; retain correct legacy display during compatibility. Also check summaries, reports, party history, directory exports, labels and templates. |
| Ticket eligibility, latest agreement fingerprints and issued bytes | [documents/payloads.py](../../apps/tenant_apps/loans/documents/payloads.py), [web/loan_documents.py](../../apps/tenant_apps/loans/web/loan_documents.py) | Preserve immutable issue retrieval. Both currently reject DRAFT; reverse-to-draft must distinguish old issue access from creating a new official ticket. Label eligibility also needs an explicit rule. |
| Corrections, pledge book and portable servicing evidence | [services/agreement_corrections.py](../../apps/tenant_apps/loans/services/agreement_corrections.py), [services/history_export.py](../../apps/tenant_apps/loans/services/history_export.py), [services/servicing_bundle.py](../../apps/tenant_apps/loans/services/servicing_bundle.py) | Retain approval IDs, fingerprints and frozen facts. Native history import creates evidence directly, with ACTIVE/CLOSED results; it is not a standalone approval-state writer. |
| Exact owner-only archive restore | [services/pawn_recovery.py](../../apps/tenant_apps/loans/services/pawn_recovery.py) | Establish a semantic compatibility boundary before rejecting the state; see recovery gate below. |
| Public exports, commands, fixtures and layout/benchmark helpers | [services/__init__.py](../../apps/tenant_apps/loans/services/__init__.py), [urls.py](../../apps/tenant_apps/loans/urls.py) and `scripts/` | Migrate real callers first. Keep intentional legacy test fixtures until compatibility ends. Retired URLs must never reinterpret approval-only authority as payout authority. |

The direct application callers of `approve_pawn_loan` found outside tests and
migrations are combined current recording, earlier payout, renewal successor
creation and unpaid valuation refresh. Payout reversal is the other explicit
current-state writer. Exact recovery can restore old states without calling
these writers. The ordinary approval-only HTTP writer is already retired.

Collateral appraisal APPROVED, KhataAccount APPROVED, immutable approval events,
snapshot basis values and template/quote approval terminology are separate
contracts. They are excluded from a blanket deletion of PawnLoan's current state.

## Smallest proposed command contract

Keep the existing recording facade. Within one atomic command, lock Workspace
then loan then numbering resources in the existing order, authorize all current
actions, validate the saved review and source facts, allocate/retain the number,
capture the existing versioned agreement snapshot, post the dated payout and
schedule, and move directly from DRAFT to ACTIVE. Failure rolls back the whole
attempt; completed retries return the same event. Keep source/quote/policy checks
where they protect a trust or concurrency boundary; repeated code alone is not
proof a check is redundant.

Renewal may reuse agreement capture but finishes with its own RENEWAL_OPENING and
paired source settlement. Recorded earlier agreements/openings retain their
actual source contracts, dates and evidence. No retrospective approval, invented
cash transfer or duplicate agreement store is introduced.

Preserve `data.view`, `loan.approve`, `loan.disburse`, independent create/edit and
LTV-exception grants through WorkspaceAccess and writable-subscription checks.
Internal stage removal must not allow data-entry-only staff to activate a loan.
Permission-name consolidation is separate work.

## Proposed payout reversal outcome requiring owner review

For an already eligible native payout reversal, atomically append its compensating
event and return the loan to numbered DRAFT with the mandatory reason and actor.
This combines today's reverse -> APPROVED -> explicit reopen -> DRAFT sequence.
It changes the editability boundary and is a proposal, not an accepted ADR or an
implemented behavior. Preserve the current administrator requirement and
independent draft-edit/recording grants; do not infer edit authority from reversal.

Retain all original snapshots, events, historical dates and permanent number.
Keep newest-first dependency checks, funding/custody restrictions, agreement and
collateral correction blockers, paired renewal/auction handling and recorded/
opening exclusions. Never equate a financial reversal with money physically
returned. Preserve unknown cash-resolution disclosures. The draft contributes
no live debt; a subsequently recorded correction uses a fresh reviewed agreement
and new attempt while historical calculations retain the original evidence.

Provide access to already-issued historical document bytes without issuing a
new official ticket for an unconfirmed draft. Reconcile document/label predicates
explicitly rather than broadly permitting every DRAFT. If the owner needs a
separate frozen unpaid correction stage, keeping APPROVED may be simpler than
recreating it through a hidden flag or a new state.

## Legacy and recovery gate

Never mass-activate legacy APPROVED rows or silently declare payout. Inventory
and classify them before a release: genuinely unpaid, reversed native payout,
historical earlier-payout preparation and connected renewal/correction evidence.
Use a reviewed, auditable migration/command with strict refusal for unclassified
dependencies; preserve the original number, snapshot, date and history. Unpaid
terms may need current review; already-paid facts must keep their actual dates.

Recovery `/1` compares concrete field shapes and SQL guards. `_schema()` does
not include Django choices; raw restoration does not run model `full_clean()`.
Therefore deleting only a Python enum/choice can leave an old archive structurally
admissible even though its current APPROVED rows are unsupported by new code.
Retaining old tables does not by itself prove semantic recovery compatibility.

Before complete storage retirement, either keep legacy state readers/handlers or
introduce an explicit archive semantic-version/admission boundary. Rehearse old
archive -> matching old image/schema restore -> supported forward migration.
Do not rewrite old archive bytes, weaken guard hashes or claim a changed restore
is exact recovery. Rollback must restore the compatible application/database/media
boundary; running an old image after new transitions is not automatically safe.

## Implementation and acceptance order for a later batch

1. Review the reverse-to-draft and issued-document contract, then record the
   selected decision in an ADR. Keep the accepted release frozen meanwhile.
2. Refactor native finalization and renewal capture together. Replace valuation
   refresh and reversal writers; prove no ordinary command leaves new APPROVED
   rows. Avoid a second long-lived implementation behind a mode switch.
3. Handle retained records and recovery admission explicitly. Only then remove
   standalone approve/reopen/disburse orchestration that has no compatibility
   callers, obsolete queue branches and public exports. Keep financial event
   writers, snapshot store, immutable historical vocabulary and old migrations.
4. Use disposable PostgreSQL with restricted runtime/RLS tests. Extend existing
   redisbursement, combined completion, renewal and recovery suites. Cover
   same-day/equal-amount distinct attempts; concurrent retries; partial-failure
   rollback; grant denial; stale quote/photo/policy review; number uniqueness;
   native/recorded/opening/renewal parity; historical/current balances, tranches,
   cash disclosures, risk and custody; old issued PDFs; and populated upgrade
   plus exact old recovery. Legacy signed requests must not gain new authority.
5. Review one coherent diff and scoped local commits. Publish one PR only when
   selected, with required exact-revision checks. Deployment and fresh production
   inventory are later explicit operations. Keep compatible recovery and all
   unique local history until integration and acceptance.

Expected benefit is fewer state-specific writers, operator recovery steps and
reader branches. Snapshot removal, historical data deletion and guaranteed
server savings are not benefits established by this audit. No runtime test of
the proposed replacement has occurred; implementation remains unselected.

Local documentation validation passes: 3,414 links across 963 current documents,
repository hygiene, preserved document archive checks and `git diff --check`.
