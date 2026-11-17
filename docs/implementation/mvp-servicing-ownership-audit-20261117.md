---
status: active
owner: loans
updated: 2026-11-17
tags: [mvp, loans, servicing, repayment, release, renewal, reversal]
related: [../plans/mvp-consolidation-20261117.md, ../domain/pawn-loan-financial-read-models.md, ../adr/2026-10-31-full-closing-completed-interest.md]
---

# Ordinary Pawn servicing ownership audit

## Result

The ordinary servicing paths already converge on one financial writer per action.
Their remaining adapters preserve different evidence or aggregate contracts; they
are not parallel lending engines. No writer, selector or compatibility adapter is
safe to delete from source evidence alone.

| Action | Authoritative read/review | Authoritative writer | Required adapters |
|---|---|---|---|
| Current repayment | `get_servicing_position` and `preview_pawn_loan_repayment` | `record_pawn_loan_repayment` / its atomic dated implementation | `paper_repayments` signs actual earlier receipt evidence; recorded-history correction replays the same atomic writer with correction evidence |
| Full release and collateral return | `prepare_loan_settlement`, `get_pawn_loan_release_readiness` and `preview_pawn_loan_full_release` | `release_pawn_loan_in_full` / its atomic dated implementation | current single-loan UI, grouped release, reviewed completed-paper closure and recorded correction retain distinct confirmation, date and custody evidence |
| Renewal | `preview_pawn_loan_renewal_source` and `preview_pawn_loan_renewal_plan` over settlement preparation | `renew_pawn_loan` | current and known-completed renewal modes share the command but preserve different cash/custody evidence; `recorded_renewals` is an admission adapter |
| Interest recognition | `preview_pawn_loan_accruals` | `finalize_pawn_loan_accrual` | settlement and renewal use the same recognition facts through settlement preparation; capitalization remains a separate `capitalize_pawn_loan_interest` event |
| Event correction | `assess_pawn_loan_event_reversal` | `reverse_pawn_loan_event` | renewal aggregate reversal coordinates successor opening and source settlement reversals; mistaken whole-closure recovery has stronger non-receipt and continuous-custody evidence |

## Boundaries retained

- A collection position is not a full-release quote. Release also owns complete
  settlement, interest concession, terminal collateral custody and release number.
- A current receipt is not an earlier paper receipt. Paper recording requires the
  actual date/reference, a signed review and explicit receipt confirmation before
  entering the atomic repayment writer.
- Renewal is not a release followed by unrelated origination calls. Its atomic
  command binds source settlement, successor agreement, cash movement and custody.
- Generic event reversal cannot replace renewal aggregate reversal or mistaken
  closure recovery because their dependency and physical-evidence checks differ.
- Read-only previews never authorize posting. Every writer locks and rechecks its
  own state, permission, request key, chronology and financial sources.

## Rejected superficial consolidation

`web/pawn_read_helpers.py` loads the complete detail/document graph. Repayment and
release action views intentionally use smaller Workspace-scoped queries. Replacing
their local loaders with the detail helper would remove a few lines while adding
unneeded photographs, storage movements, history, releases and reviews to ordinary
actions. Do not introduce a configurable loader framework merely to share those
queries.

The repayment preview page can read its display position after calculating a
preview. Passing retained ORM containers through new optional service arguments
would add API surface and weaken the writer/read separation for a small request-
local optimization. Measure a real query problem before changing that contract.

## Phase 4 decision

Treat ordinary repayment, release, renewal, recognition and reversal ownership as
consolidated. Continue preserving the named evidence adapters. A future change must
identify an actual duplicate writer or measured repeated read and prove parity for
current, opening, recorded-paper, correction, retry and reversal cases before
removing a path.
