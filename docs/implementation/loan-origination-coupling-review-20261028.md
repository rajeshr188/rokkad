---
status: investigated-proposal-not-selected
owner: loans
updated: 2026-10-28
tags: [loans, origination, preparation, simplification, review]
related:
  - ../adr/2026-10-20-loan-preparation-and-payout-timing.md
  - ../adr/2026-10-20-canonical-loan-preparation-and-review.md
  - ../architecture/loan-origination-simplicity-review-20261020.md
  - ../flows/unified-loan-recording.md
---

# What remains coupled to paper/direct origination

The owner asks why old loans entered afterward and current entry still require
a paper/ordinary distinction. This is a source review of the current root checkout
at `23db5061`, including the existing working tree. No production inspection,
business-code change, migration, grant change, customer correction or test run
is performed. Other uncommitted work is preserved. Earlier dated reviews are
context, not proof that all their original gaps remain open.

## Finding

Loan age and paper versus screen are not the necessary financial distinction.
The retained boundary is **payout pending versus payout already completed**.
That is already the factual wording in the common New loan screen, but its
internal `direct`/`paper` choice still controls more than payout timing.

| Example | Required behavior |
| --- | --- |
| Agreement written on paper today; payout pending | Preserve the proposal, obtain genuine approval and confirm payout under applicable authority and evidence checks |
| Payout completed this morning; entered this evening | Record actual agreement, original number if issued, payout date and actual cash/proceeds; no second payout or invented prior digital approval |
| Older loan with known original agreement and supported transaction evidence | The same completed-payout recording boundary, with dated history and later-activity checks |
| Older loan with only a known balance at cutover | Explicit opening-position admission and missing-history limits; entering an original date cannot manufacture the absent transactions |

Both paid-today and paid-earlier cases may use completed recording. An earlier
loan date alone does not prove payout, and using paper does not establish that
money moved. Staff workflow, input density, agreement capability, numbering and
physical custody answer separate questions.

## Already shared: do not redo these changes

Both routine entry paths use PawnLoan, ordinary collateral/photo rows and
`routine_entry.html`. Both can save an unnumbered draft and return to its stable
URL. Current completed preparations use `loan-rows/1`: common editable facts come
from those rows, while additional unconfirmed source/payout/history facts remain
in `recording_preparation`. Older full-payload preparations retain a compatibility
reader. There is no current need for a second loan/draft/agreement model.

Draft revisions, transactional media persistence and create-only handoff have
already been consolidated in the preparation refinement. Saving or reviewing a
draft does not post money. A loan saved after payout must still await authorized
confirmation of its recording; unconfirmed input is not financial evidence.

Current repayment defaults are independent of New loan's preference. Servicing
uses the saved contract, financial origin, coverage, dates and later dependencies;
it is not globally selected by the original paper/direct form. Completed receipt
and renewal replay still have explicit capability limits; full release has its
own shared date-aware checks.

Evidence: [common preparation reader](../../apps/tenant_apps/loans/services/draft_preparation.py),
[preparation writer](../../apps/tenant_apps/loans/services/recording_preparations.py),
[servicing contract](../../apps/tenant_apps/loans/selectors/servicing_contract.py),
[servicing eligibility](../../apps/tenant_apps/loans/services/servicing_eligibility.py),
and existing tests in `test_recording_preparations.py` and `test_routine_entry.py`.
Those tests were inspected, not rerun in this investigation.

## Remaining coupling

| Area | Current evidence | Judgment |
| --- | --- | --- |
| Form routing and field vocabulary | `pawn_loan_create` dispatches paper to `paper_history_entry`; Edit draft dispatches on pending preparation. PawnDraftForm and PaperHistoryForm use different names such as borrower/borrower_id, series/series_id and loan_date/date. `entry_presentation.py` translates POST fields and retains per-mode values. | Avoidable common-input duplication; consolidate ordinary fields and save/review orchestration while retaining the correct final writers |
| Browser switching and calculations | The shared template still branches for header fields, agreed terms, amounts and submit actions; paper/direct scripts refresh different partials. Mode changes need explicit preservation of fields and photographs. | One authoritative editor can show additional completed-payout evidence contextually; labels alone would not remove these parallel implementations |
| Setup/default selection | New loan resolves a series, licence or Workspace entry preference. Missing explicit preferences still fall back to the older field on financial policy. | Operational preference is already independently editable, but the compatibility fallback remains. Any removal needs a checked transition, not deleting old fields or changing historical agreements |
| Agreement capability and defaults | PaperHistoryForm filters to non-amortising bullet/flexible products. Recorded admission uses supported simple/full-month rules, zero/one upfront month, supported fees and rounding. Pending entry can have other valid agreements. | A real implementation limit currently travels with payout timing. Expose support by the actual agreement; do not substitute monthly rules or claim replay support just by unifying forms |
| Original agreement versus current setup | Completed recording suggests dated terms and permits actual original facts when different. Valuation-reference fallback may use current setup explicitly, without claiming it was an original approval/appraisal. Prospective entry resolves lending economics for approval. | Preserve actual agreement and prospective authorization semantics. Some reference/setup handling can be made more contextual, but removing its stored requirements needs a separate contract review |
| Routine entry versus advanced source handling | The same `paper_history_entry` handles saved preparations, existing native drafts, original-payout correction and archive admission, with history formsets and signed intent variants. | Unnecessary orchestration coupling for everyday entry; keep advanced import/correction boundaries explicit instead of making every routine entry pass through their presentation machinery |

Source anchors: [presentation adapter](../../apps/tenant_apps/loans/web/entry_presentation.py),
[draft routes](../../apps/tenant_apps/loans/web/pawn_draft_actions.py),
[recorded form and handler](../../apps/tenant_apps/loans/web/recorded_history.py),
[entry defaults](../../apps/tenant_apps/loans/services/entry_purpose.py),
[agreement capabilities](../../apps/tenant_apps/loans/domain/origination_capabilities.py),
[recorded validation](../../apps/tenant_apps/loans/services/recorded_history.py),
and [shared screen](../../templates/loans/pawn/routine_entry.html).

## Boundaries to retain

Prospective approval creates genuine current authorization; completed recording
attests to past facts. The latter must not invent a previous digital approval or
another physical cash movement. The same review/confirmation screen can dispatch
to the appropriate existing command without pretending their meanings are equal.

Numbering also follows the facts: pending lending obtains its official number at
approval; completed recording claims the original number on confirmation, or uses
its supported reviewed number suggestion if none was issued. Issued numbers and
retained genuine approvals keep their recovery rules. Retiring a UI distinction
does not authorize renumbering or deleting source evidence.

Operation-specific permissions remain independent. Recorded confirmation currently
requires create/disbursal authority and additional repayment/accrual/release grants
for supplied later activity; a preparer's ability to save/review does not confer
those grants. Combining forms cannot silently add authority or override Workspace
handoff choices. The existing preparation database guards reject premature number
assignment/activation, fabricated approval and clearing unconfirmed facts without
recorded disbursal evidence.

## Recommended next increment, for discussion

Use one New loan/Edit draft preparation with one common field vocabulary, one
save/review journey and the existing payout-status question. Treat paper/source
references and any original number as evidence, not another loan type. Show
completed-payout date, actual original agreement/cash and known later activity
only when relevant. Leave incomplete-history opening imports in their explicit
admission journey.

First consolidate the common form input and browser refresh/field-preservation
handling, reusing canonical loan/item rows and revision/media helpers already
present. Keep prospective and completed confirmation commands, permissions,
number claims and immutable profiles intact. Then review routine versus archive/
correction orchestration and the entry-default compatibility fallback separately.
Any broader recorded-agreement support is its own tested capability increment.
No new workflow engine, loan type or generalized configuration layer is needed.

Prepare before/after examples for pending payout, same-day completed payout,
older completed payout and an opening-balance import before selecting implementation.
This investigation does not authorize implementation or rewrite existing records.
