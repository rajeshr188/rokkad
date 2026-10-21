---
status: accepted
owner: loans
updated: 2026-10-20
tags: [loans, origination, preparation, authorization]
related: [2026-10-20-loan-preparation-and-payout-timing.md, ../architecture/loan-origination-simplicity-review-20261020.md]
---

# Canonical draft facts and review before financial authority

The owner accepts the simplicity review and implementation in its recommended
order. Extend ordinary loan preparation rather than introduce another origination
model, agreement store, workflow engine or authorization framework.

Common editable facts belong to PawnLoan and its ordinary collateral/photo rows.
Completed-payout preparation retains additional unconfirmed original-record facts
only. Its existing profile gains explicit `loan-rows/1` storage, with metadata
describing whether the original admission input was itemized. A reader constructs
the existing admission shape from canonical rows. Retained full-payload
preparations remain readable and convert only on an authorized save; no bulk
rewrite or published financial profile change is implied. Request hashes and
immutable audit snapshots are evidence, not parallel editable facts.

Both preparation paths reuse ordinary item persistence and transactional photo
handling. A common revision fingerprints header, collateral and photo evidence.
The ordinary browser editor must supply that revision, preserving an old revision
after an error rather than silently refreshing stale input. Existing internal
command callers may retain their explicit no-browser-revision contract. Existing
completed-preparation revision tokens remain compatible; current screens use the
full fingerprint, which also detects item/photo changes outside the editor.

Saving a current working draft may defer missing valuation or excessive proposed
LTV checks. Supplied values, rates, fees, scope, item identity and exception
authority remain validated. The existing calculator computes proposed deductions
without manufacturing a selected collateral value or approved limit. Its default
remains strict; final approval always uses authoritative valuation/price/photo and
permission checks. This does not promise arbitrary half-empty drafts: existing
required agreement fields and model constraints remain.

A completed-payout draft may retain a discrepancy between calculated proceeds and
recorded actual cash while staff check the source. The form displays both and
opens the original-payout details. Preview/confirmation still require exact
reconciliation. Editing a proposal must not silently rewrite actual cash or invent
a payment/refund. Other historical validation and replay limits remain.

Viewing a prospective agreement review uses existing loan-view authority.
Approving, paying and combined completion retain their existing command grants.
The combined command remains owner-only; a read-only review token grants no
posting authority. EXTENDED/preparer journeys can review and hand off without a
new lifecycle state. Completed-history simulation retains its posting-related
permission checks; those operation requirements are shared with action visibility.
Preparers can inspect the actual saved agreement through its existing pure summary
without running that simulation or receiving a financial confirmation token.
Create-only preparation saves must land on an accessible detail page.

Effective lending setup describes concrete monthly recording/correction support
for the selected scope/date and available products, with explicit history checks.
Valid direct-only rules remain available. Guidance does not authorize an action,
replace a saved agreement or guarantee correction for a connected loan graph.

Keep current-payout authorization, actual-fact admission, opening cutover and
renewal settlement commands distinct. Retain number-at-approval/original-number
claim boundaries, exact recovery and immutable financial/custody evidence.
Servicing and independent risk monitoring continue consuming canonical posted
contracts and positions; preparation does not become financial exposure.

FW-025/FW-026 remain separate decisions. This change neither creates named roles
nor grants staff combined completion. Historical-preview optimization and broader
calculation/replay extensions remain dependent on measurement and business need.
