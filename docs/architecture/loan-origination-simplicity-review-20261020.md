---
status: accepted-direction
owner: loans
updated: 2026-10-20
tags: [architecture, loans, origination, review, simplification]
related: [loan-origination-review-20261014.md, loan-origination-monitoring-review-20261016.md, ../adr/2026-10-20-loan-preparation-and-payout-timing.md, ../plans/future-work.md]
---

# Origination simplicity review after shared preparation

The owner accepted implementation in the recommended order. Subsequent delivery
and verification are tracked in the
[implementation record](../implementation/loan-preparation-simplicity-20261020.md).
The findings below retain the review baseline; they are not all still outstanding.

## Scope and delivery meaning

The owner asks whether origination is now as clean and simple as possible and
what remains behind the statement that draft/payout-timing consolidation is
complete. This is a source-based architecture review of the isolated
`work/payout-timing-20261020` checkout, including its uncommitted preparation
changes. It covers setup, entry, preparation, review, approval, payout, numbering,
imports, corrections, staff authority and the downstream monitoring boundary.
No production inspection, application change, data mutation or new test run is
part of this review. Existing tests were inspected as evidence, not rerun.

The earlier completion wording described a delivered local slice too broadly.
Both routine payout choices can now save and edit the same ordinary loan identity,
and servicing defaults are independent of entry preference. The code still has
two preparation implementations and uneven review/action handling. This is useful
progress, not completion of every origination improvement or a production release.

FW-025 and FW-026 are separately shelved proposals: named Workspace staff roles
and permission-based delegation of the existing combined approval/payout command.
Owners already assign existing roles and edit their Workspace grants. Staff can
hold separate approval/disbursal permissions; the combined flow still requires
ownership authority. These proposals are not prerequisites for a simpler owner
entry experience, and this review neither resumes implementation nor changes grants.

## Architectural judgment

Keep one ordinary loan lifecycle. Share common draft facts and preparation
behavior; distinguish the final command by what actually happened:

| Entry situation | Staff journey | Necessary financial boundary |
|---|---|---|
| Money not yet paid | Enter, save/review, approve and confirm payout | Current authority, valuation and genuine approval; number at approval |
| Money already paid | Enter original facts, save/review, confirm the completed payout | Actual original agreement/number/date and known history; no invented prior approval or second payout |
| Existing loans brought into Rokkad with incomplete earlier history | Review/import a known opening position | Explicit cutover, known balances and missing-history limits; no fabricated full history |
| Renewal | Review source settlement and successor agreement | Linked closing, successor lending authority and actual collateral/cash facts |

One editor does not require one financial writer for these different facts.
Source provenance, prospective authorization, original agreement, current position,
physical custody and monitoring policy answer different questions. Removing these
boundaries would make the implementation look smaller while making the business
record less reliable. The avoidable complexity is duplicated preparation and
staff-facing orchestration around those boundaries.

## Current strengths to preserve

- Ordinary loan, collateral, Party and photograph identities are already shared.
  Current and recorded origins feed shared contract/position readers rather than
  separate customer balances.
- Unnumbered drafts reserve no official number. Current approval allocates one;
  completed recording claims the original number on confirmation. Mixed current
  issuance and older backfill can coexist in the same register. Draft references
  must never become printed official loan numbers.
- Combined current approval/payout is an existing atomic operation. It binds the
  review to the actor, loan, Workspace, date, terms, photographs and quotes;
  confirmation rechecks those facts and handles retries without a second payout.
- Approval and disbursal snapshots preserve what was agreed. Changing today's
  setup does not rewrite a paid loan. Separate payout uses the approved agreement
  while checking the applicable approval/quote requirements.
- Draft edits, returning unpaid approvals to preparation, borrower/collateral fact
  corrections and financial agreement corrections already have different, useful
  evidence boundaries. Supported correction commands preserve retained history.
- Current closing now uses shared contract-aware checks. Servicing eligibility
  depends on saved contract/date/history capability, rather than an entry label.
- Origination valuation and active-loan monitoring are separate. A draft creates
  no posted financial exposure. Current risk assessment reads posted positions,
  saved agreement evidence and its own effective valuation/monitoring policies.

Evidence: `services/loan_workflow.py`, `services/pawn_lifecycle.py`,
`services/pawn_disbursal.py`, `services/number_allocation.py`,
`selectors/servicing_contract.py`, `services/servicing_eligibility.py`, and the
[financial read-model contract](../domain/pawn-loan-financial-read-models.md).

## Remaining gaps and smallest useful changes

### 1. Common preparation is still implemented twice

`web/pawn_draft_actions.py` dispatches completed-payout entry and editing to
`web/recorded_history.py`; prospective entry uses `PawnDraftForm` and
`services/pawn_drafts.py`. The new `services/recording_preparations.py` writes
common header/collateral fields through another path. The shared template still
branches on those forms. The second form also orchestrates advanced archive,
history, correction, legacy and confirmation cases in a large view.

There is also duplicated mutable preparation data. Completed preparations store
borrower, date, product, principal, rate and collateral facts in ordinary rows and
again in `recording_preparation.data`. Resume reads header values from that JSON
and collateral from rows. Confirmation compares the submitted payload to saved
preparation and binds source evidence, so this is not evidence of an existing
incorrect balance. It does create a synchronization burden during future edits.

Use ordinary loan/item rows as the authority for common editable draft facts.
Keep only additional unconfirmed original-record information in preparation
metadata: original source number/reference, actual payout basis, original
deductions/calculation facts not otherwise represented, known activity/coverage
and revision information. Build the admission input from those persisted facts
using a small ordinary helper. Preserve source evidence and signed/profile
compatibility; do not simply delete duplicated fields from stored payloads.

Consolidate common field normalization, item identity, media saving and edit
revision checks incrementally. Keep the existing current and recorded final
commands. Do not introduce a generic origination engine, a second draft model,
a second agreement store or a separate balance cache. Support older preparation
profiles explicitly if their shape changes, including exact recovery.

### 2. Draft saving performs too much readiness validation

For allocated collateral, current create/update calls economic resolution and
collateral validation before saving. Those checks can reject missing valuation
inputs or an excessive proposed LTV. The form explicitly says valuation and LTV
are checked before saving. Completed preparation similarly calls the full
`recorded_history.validate_input`, including original-proceeds equality and known
history consistency. Photograph requirements are already deferred until approval.

Distinguish preserving a valid working preparation from authorizing it:

| Stage | Appropriate checks |
|---|---|
| Save draft | Access, Workspace ownership, parseable/domain-valid supplied values, safe item identities and revision; no financial posting |
| Review | Enough agreement facts to calculate; expose missing evidence, unsupported terms and authority needed |
| Confirm approval/payout or completed recording | Fresh permissions, complete supported facts, applicable valuation/photos, review binding, numbering, dependency and duplicate checks |

Start narrowly: allow an otherwise valid draft to survive missing approval
evidence and show why it is not ready. Do not promise arbitrary half-empty forms
without reviewing existing model/DB constraints. Do not save fabricated zeroes,
silently accept invalid values or remove final LTV/cash/history checks. The same
pure calculation can be reused at review and confirmation; authoritative final
revalidation is necessary, even when it repeats an earlier check.

### 3. Edit concurrency and permissions differ between paths

Completed preparations require an expected revision. Current
`UpdatePawnDraftCommand` has no expected revision; locking the row serializes writes
but does not detect an older browser overwriting newer saved values. Apply one
optimistic draft revision rule across both paths, including collateral/media
changes that must invalidate an existing review. Reuse suitable existing revision
or fingerprint machinery rather than add competing mechanisms.

Current `Review loan` visibility requires SIMPLE mode, approval, disbursal and
`workspace.transfer`. Preparers and EXTENDED users take another route. Completed
review visibility checks create/disbursal permissions, while history replay can
also require repay/accrue/release. A completed create-only save redirects to an
edit URL requiring edit access. These source-level differences can lead to
unexpected missing actions or an access denial after an otherwise permitted save;
they are not evidence of an unauthorized posting bypass.

Use a small shared readiness/action selector for presentation, based on actual
operation, state, actor and existing service checks. Distinguish viewing a review
from permission to commit it; do not expose the current posting-based simulation
as a permission-free preview. Make handoffs explicit without adding states:
draft needing information, ready for approval, approved awaiting payout, or
completed payout awaiting recording. Keep ordinary separate operations available.
Make create-only save land on an accessible read page, and explain who can resume.
Final commands must continue to authorize independently and reject revoked grants.

### 4. Editing original terms can leave an old actual-cash value

`web/recorded_history.py:_data` derives proceeds only when `cash_paid` is blank.
A resumed preparation supplies the saved cash value. Changing principal/rate or
deductions can therefore retain that cash value and trigger the proceeds mismatch
check. An existing correction test changes principal and cash together; it does
not establish that the single-field staff experience is clear.

Always display freshly calculated proceeds beside any independently confirmed
actual original cash. If an edit changes the calculation, highlight the mismatch
and ask staff to confirm/correct the original fact. Do not silently rewrite actual
cash evidence or offer a spurious refund/payment. This is a source-inspected UX
friction, not a reproduced customer incident or a reason to relax cash validation.

### 5. Setup can describe more than every workflow supports

Business lending terms, narrow rate/tenure/upfront changes and independent New
loan preference already exist. Forms already infer a single usable product/series
and series determines its licence. These improvements should be retained.

The underlying setup still combines product shape/version, dated economic rules,
per-metal rates, fees and scope overrides. `LendingTermsAmendForm` permits up to
12 upfront months; recorded full-month admission supports zero or one. Other
prospective contracts can be originated even though financial agreement correction
does not yet support their replay. Existing `origination_capabilities.py` notes
disclose some limits; disclosure is not universal capability support.

Improve the existing effective-terms review to show the selected register/date's
combined product and calculation support: new payout, completed recording,
current closing and financial correction. Explain unsupported combinations before
staff enter a loan. Keep valid direct-only agreements available with their actual
limits; do not globally impose paper's narrower profile or rewrite old contracts.

For ordinary monthly pawn lending, show a compact owner setup path: licence and
register; agreed rates/tenure/upfront/fees; lending valuation/LTV; workflow/photos.
Keep dated scope overrides and uncommon calculation settings under advanced
controls. Preserve independent risk-monitoring setup and effective-date provenance.
Use existing worked examples and review services, not a new configuration engine
or a proliferation of presets.

### 6. Routine screens still expose too much exception machinery

Keep borrower, register, collateral, allocated principal and compact agreement/net
payout summary prominent. Show original date/number and actual terms when payout
is already completed. Do not force staff to select an entry-channel taxonomy.
Keep one visible primary next action appropriate to the actor, with Save draft as
the alternative. Reveal original history, unusual deductions, scope exceptions
and recovery explanations when relevant. Do not duplicate the recently delivered
automatic amounts and appraisal-only price-status improvements.

Offer one contextual correction entry point that explains the available action:
edit draft; return an unpaid approval to draft; or correct a posted fact/agreement
with reason and impact review. Reuse existing selectors and correction commands,
including `selectors/correction_guidance.py`. Do not merge independent borrower,
collateral, financial and connected-history correction writers into an unrestricted
active-loan editor. Issued document history must remain retrievable; new official
prints must use the applicable current agreement/document revision.

### 7. Historical review simulates posting inside a rollback

`preview_recorded_history` takes a Workspace lock and invokes `_admit` in a rolled
back transaction; saved review GET uses this calculation route. The transaction
retains no posted financial records, but is heavier than the prospective read-only
economic preview. No latency or contention measurement was performed in this review.

Treat this as a measured follow-up, not evidence of current poor performance and
not a prerequisite for fixing ordinary drafts. Measure common earlier-payout
review and bounded historical chains. If worthwhile, extract pure calculation
from the existing writer and prove exact preview/commit parity. Retain final
locking/rechecks and supported historical replay. Do not duplicate financial
formulas or replace exact simulation with an approximate attractive summary.

## Recommended implementation order

1. Tighten the pending local consolidation: canonical common preparation facts,
   shared stale-edit protection and coherent create/edit/review permission routing.
   Keep the two final financial commands and compatibility adapters. Deliver in
   bounded patches with regression checks rather than one large rewrite.
2. Refine draft validation and edited-proceeds feedback. Establish precisely which
   missing approval evidence may be saved under existing model constraints.
3. Finish one actor-appropriate review/handoff presentation and simplify exception
   disclosure. Reuse the current editor, agreement summary and correction guidance.
4. Strengthen effective setup compatibility and the compact owner setup journey.
   Avoid offering an unsupported completion/correction promise.
5. Separately decide whether to resume FW-025/FW-026. Named responsibilities and
   combined delegation help multi-person counters; existing owners do not need
   them to benefit from steps 1-4. Existing grants can support a narrowly scoped
   delegation implementation if expressly selected; custom-role work is not an
   artificial hard dependency.
6. Measure historical preview before any optimization. Broader contract/replay
   extensions should follow an actual business need; all current paper agreements
   are confirmed full-month contracts.

## Acceptance and practical result

Review fictional owner, preparer, approver and cashier journeys for both payout
choices. Demonstrate stop/resume, wrong borrower/date/principal/collateral,
missing appraisal/photo/price, changed setup, stale browsers, duplicate confirmation,
revoked grants, retained approvals and unsupported agreements. Include one mixed
register example: current issuance starting AA05001 and original older backfill
AA00001-AA05000, without stealing or renumbering issued references.

Verify supported current/recorded/opening representations with the same agreement
produce equivalent current financial positions and contract-based servicing where
evidence coverage is equivalent. Retain cutover/unknown-history disclosures where
it is not. Check print revision, native recovery, restricted-role isolation and
rollback preservation. Use relevant posting/lifecycle/boundary tests; do not claim
a full Loans suite passed from the earlier targeted preparation verification.

Success means staff ordinarily follow **Enter -> Review -> Confirm**, can pause
in one stable draft and correct mistakes at the appropriate lifecycle boundary.
The final confirmation clearly says either approve/record a current payout or
record the payout already completed. Risk monitoring continues reading the same
canonical posted agreement/events/positions under its independent policy.
No new origination framework, balance system, monitoring redesign or automatic
permission elevation is needed.
