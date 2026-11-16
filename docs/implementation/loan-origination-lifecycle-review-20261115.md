---
status: recommendation-only
owner: loans
updated: 2026-11-15
tags: [loans, origination, lifecycle, simplification, review]
related: [pawn-lending-simplification-audit-20261114.md, ../adr/2026-10-23-authorized-staff-loan-completion.md, ../adr/2026-10-20-loan-preparation-and-payout-timing.md]
---


**Superseded implementation direction (16 November):** the owner selects
[restoration of production loan behavior](../adr/2026-11-16-restore-production-loan-behavior.md)
and holds the pending application release. The findings/checkpoints below remain
historical evidence; they do not authorize continuing or deploying the redesign.
# Review of the proposed Draft to Active origination lifecycle

## Recommendation and scope

This paragraph records the original review. The owner subsequently accepts the
single Record loan action, clarifies that it is itself the payout declaration,
and authorizes careful local implementation. The
[accepted decision](../adr/2026-11-15-single-record-loan-action.md) governs that
increment; the state/schema retirement below remains a separate compatibility
boundary. Do not interpret the original review-only wording as the current task
authorization or the ordinary internal snapshot as another operator stage.

Proceed with the direction of one ordinary **Record loan** commitment and an
editable draft. The attachment correctly keeps payout as a dated financial fact.
Retirement of APPROVED and separate completion writers needs its own verified
increment beyond the already accepted local batch. The owner requests an
evaluation, not execution of the proposed lifecycle redesign. Pasted chat advice
is a proposal to assess, not a replacement for current accepted contracts.

The present batch remains on `work/pawn-simplification-batch-20261114`; its core
acceptance ends at `846eabc6`. The separately completed Lakshmi operation's Status
record joins it at `a699dcef`. No new runtime behavior, production read/write,
push, PR or hosted CI is selected by this review. Remote integration data is
cached. This is a bounded source/contract assessment, not a production usage
inventory or evidence that every Workspace can retire separate approval.

## What the repository already provides

- Stored PawnLoan states are DRAFT, APPROVED, ACTIVE, CANCELLED and CLOSED.
  **DISBURSED is an audit event, not a stored loan state.** See
  [vocabulary](../../apps/tenant_apps/loans/domain/vocabulary.py).
- SIMPLE already creates, approves and records payout in one transaction through
  [draft submission](../../apps/tenant_apps/loans/services/draft_submissions.py)
  and [combined completion](../../apps/tenant_apps/loans/services/loan_workflow.py).
  It allocates the official number at its internal approval, preserves frozen
  terms and records payout once. There is no money-transfer integration in that
  command. EXTENDED retains a genuine approved-but-unpaid handoff.
- Principal and monthly interest already sum the collateral tranches through
  [collateral economics](../../apps/tenant_apps/loans/domain/collateral_economics.py).
  Deducted interest/fees produce net cash separately. This is not a fixed lifetime
  interest total; later charges follow the frozen period/rounding/recognition rule.
- A completed-payout preparation already uses the same PawnLoan/items/photos and
  reaches ACTIVE through evidenced recording. Current lending, historical facts
  and opening cutovers have different validation, not different servicing entities.
  See the [preparation decision](../adr/2026-10-20-loan-preparation-and-payout-timing.md).

The LTV incident was a Decimal serialization mismatch in two signed fields. It
does not establish that approval evidence itself is unnecessary; the verified
refresh correction fixes it without a lifecycle redesign.

## Changes needed to the pasted recommendation

| Proposal | Assessment against current contracts |
| --- | --- |
| Draft to Active as the routine journey | A good owner experience. Keep cancellation and supported reversal/correction outcomes; the ordinary journey is not the complete state machine. |
| Active means paid out | For an ordinary originated loan, require immutable dated payout and agreed terms before activation. More generally ACTIVE means an open operational position with a supported financial origin. Opening imports do not establish missing original payout details; renewal can carry principal without a fresh full cash payout. |
| Ticket date and time always supply payout timing | Keep actual business date separate from system recording time. Current loan/event fields are date-based; recorded origination explicitly requires DAY precision. Preserve unknown time rather than invent midnight or use upload time. Exact ticket time needs a separate precision-aware contract if selected. |
| Entry source becomes descriptive metadata | Channel labels can be descriptive. Evidence capability cannot: original payout, opening checkpoint, incomplete history and retained native approval are different factual claims. Do not turn a source balance into invented payout/repayment history. |
| One Record loan permission replaces approval | A valid future permissions design requires an explicit mapping and audit. `data.create` alone must not acquire approval/payout/LTV-exception authority. Current combined completion requires the existing operational grants. |
| Retire approval as a stage | Native payout, documents, exceptions and recovery retain approval-linked frozen evidence. The current snapshot basis constraint requires it for APPROVED/CORRECTED payouts. Retiring the state must preserve those snapshots; replacing their storage meaning would require a versioned evidence change. |
| Closed means fully settled | Financial settlement and collateral handover remain separate. Closure, renewal, auction and their reversals keep their actual custody/evidence requirements. |
| Monitoring needs no changes | The risk formula may stay. Financial inputs, schedules, source coverage, currentness/fingerprints and correction invalidation still need parity proof after any origin/state change. ACTIVE alone supplies none of them. |

Relevant implementation boundaries include
[payout and frozen economics](../../apps/tenant_apps/loans/services/pawn_disbursal.py),
[snapshot models/constraints](../../apps/tenant_apps/loans/models/core.py),
[recorded date/evidence validation](../../apps/tenant_apps/loans/services/recorded_origination_evidence.py),
[financial inputs](../../apps/tenant_apps/loans/selectors/financial_inputs.py),
[continuation](../../apps/tenant_apps/loans/selectors/continuation.py) and
[risk assessment](../../apps/tenant_apps/loans/selectors/risk.py).

## Lean implementation sequence if subsequently selected

1. **Finish the verified batch.** Keep this review alongside its documentation,
   but keep a financial lifecycle migration out of its acceptance claim. One
   combined publication avoids intermediate hosted runs; required final PR and
   automatic main checks remain. This turn does not publish it.
2. **Establish the retirement contract.** Inventory actual Workspace workflow
   choices, approved-but-unpaid rows, issued-before-payout tickets and staff grants
   through an authorized read-only review. Define the single Record loan action,
   its payout acknowledgement, permitted dates, incomplete-history disclosure,
   numbering, cancellation and recovery outcomes in an ADR. The ticket-time rule
   cannot manufacture missing time or prove that cash moved. No pending loan may
   be marked ACTIVE solely to remove APPROVED.
3. **Consolidate the commitment, then remove obsolete writers.** Reuse the current
   atomic command and existing calculators/event persistence. Keep one final
   operator action and appropriate factual validation. Eliminate redundant
   prospective navigation/configuration and separately exposed approve/payout
   writers only after their supported handoffs are retired. Avoid adding another
   workflow mode, facade, generic engine or parallel agreement store. Preserve old
   signed requests and evidence readers through their compatibility boundary;
   do not silently route a failed current-lending review into historical admission.
4. **Retire APPROVED in a separate verified schema increment, if still justified.**
   This must update state transitions, constraints/triggers, permissions, document
   issue, import/export/native recovery and correction/reversal behavior together.
   Current native disbursal reversal returns ACTIVE to APPROVED; define its safe
   replacement before deleting that state. Pending unpaid records require an
   explicit reviewed outcome, not fabricated payout. Keep issued numbers and
   original immutable snapshots, including historical approval actors and dates.

The intended backend benefit is fewer supported writers, settings and transition
paths after retirement, not simply shorter button labels. Package/CPU/RSS savings
are unmeasured; do not promise server savings from the state count. Do not remove
the checks that validate money, evidence or authority to reduce repeated code.

## Acceptance before lifecycle implementation can ship

Prove one financial origin and exact retry/rollback under concurrent submissions;
unchanged principal, interest, fees/net cash, obligations and number allocation;
retained LTV exception authority/reasons; historical date-only and missing-history
semantics; existing opening, complete-history and zero/new-cash renewal behavior;
same before/after balances, exposure, DPD, risk flags and invalidation; immutable
tickets and supported correction/custody reversal; grant-denial and forced-RLS
boundaries; current and prior signed review compatibility; and exact export/
restore against the matching schema. Rehearse a compatible recovery path before
any production migration. No new runtime tests are claimed for this source review;
documentation links, archive preservation and whitespace are checked locally.
