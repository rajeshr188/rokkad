---
status: verified-locally
owner: loans
updated: 2026-10-20
tags: [loans, origination, ux, preparation]
related: [loan-preparation-simplicity-20261020.md, ../flows/unified-loan-recording.md]
---

# Unified loan entry presentation

The owner requested that New loan visibly reflect the shared preparation
architecture. This is a presentation refinement of the existing routine editor;
it creates no loan type, financial writer, policy, grant or additional schema.

## Staff journey

Both payout choices use Customer and loan, Collateral and principal, Agreed terms
and Loan amounts, followed by Review loan and Save draft. Payout status is a
compact collapsed Pending / Already completed control on new preparations.
Register defaults still initialize it; staff no longer choose an implementation
label such as Use series setup. Date changes do not confirm payment or switch
financial meaning. Saved preparations retain their existing payout boundary.

Completed recording puts original date/number with borrower/register. Earlier
registers are an inline choice beside the existing searchable register selector,
not another section. The source reference defaults to the original number and
can be changed beside it. A sole usable product is compact; missing/ambiguous
product choice and errors remain exposed.

Agreement exceptions, licence evidence and actual payout evidence are contextual
controls. Missing agreement/reference evidence, invalid fields and proceeds
discrepancies remain actionable. Cash versus calculated proceeds remains explicit.
Saved original terms, payout evidence, source mapping, collateral and photographs
are not replaced by current defaults.

## Details kept out of routine entry

Current monitoring and compatibility/setup-reference disclosures are removed
from the routine entry and completed review. Their existing persisted evidence
and loan-detail/setup readers remain. A missing required original reference
still displays a specific recovery path.

Existing receipts/closure stay available through Add existing payments or closure.
Saved dated activity, closure and row errors open the section. It cannot be
silently dropped to manufacture an outstanding balance. Optional book assurance
is handled by the existing Check paper transactions action on recorded loan
details. Entry preserves any retained assurance/cutoff as hidden values; invalid
retained values remain correctable. Moving the control does not certify history
or erase a previous claim.

## Calculation and confirmation

The completed-payout editor now shows the server-calculated principal, upfront
interest, deducted document charge and original proceeds/confirmed cash. Field
edits invalidate displayed amounts, late replies are ignored and failures offer
Recalculate. The same control has an ordinary non-JavaScript terms-submit fallback.
Browser calculations never post financial events.

Both review journeys explain What confirmation records. Their distinct existing
current approval/payout and recorded-admission commands, permission checks,
numbering, signed evidence, retry handling and historical-contract limits remain.
There is no change to monitoring, closing, frozen agreements or balances.

## Verification and delivery

All 219 distinct Django regressions pass across the final 219-case integration
run and whole-class reruns (31 saved-preparation and 50 presentation cases).
The integration run initially rejected the new incomplete browser fixture;
its paired charge/payout fields and saved agreement note are now supplied, with
all production validation retained. The latest result for every case is passing.
Thirty-two Node interactions, seven import/hygiene guard tests, Ruff/Black for
38 changed Python files and 2,801 current documentation links pass. Authenticated
localhost entry/edit/review checks return 200. Real browser review verifies the
compact payout switch, preserved original facts, recording review and a 390px
phone viewport without page overflow; the viewport is reset afterward. The localhost
preview uses the same isolated checkout, preserving its existing fictional
drafts. After reviewing the preview, the owner requests committing this UI and
its shared preparation foundation on work/payout-timing-20261020. The work is
committed locally; push, integration and deployment remain outside this action.
Production is unchanged.
