---
status: active
owner: project
updated: 2026-11-21
tags: [loans, current-state, inventory, monitoring]
related: [current-state-position-slice-20261121.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state read inventory

This source inventory separates ordinary current business reads from historical,
servicing and compatibility reads. It is a caller map, not authority to replace a
reader merely because it mentions a balance.

| Consumer | Meaning today | Transition |
| --- | --- | --- |
| Loan Health risk/snapshot | current exposure, DPD, valuation and policy | moved to `CurrentLoanPosition` |
| Active loan detail | recorded balance, collectible amount, exposure and DPD | moved through shared prepared position; old context retained |
| Borrower origination warning | collectible amount across active Pawn plus Khata | current-state loans use accepted rows; legacy loans retain servicing reads |
| Party loan history | collectible amount plus monthly-interest attribution | current-state loans use accepted recorded totals; legacy attribution remains |
| Workspace dashboard | recorded principal/interest totals, tolerant of missing schedules | current-state loans use accepted rows; legacy balance errors remain explicit |
| Business overview/portfolio summaries | bounded recorded principal aggregates | current-state loans use the bounded overlay; legacy folds remain unchanged |
| Loan directory optional amounts | servicing/collection amount | retain pending a batch position selector |
| Owner reports | selected-date recorded movements and integrity semantics | historical/as-of capability; do not silently convert |
| Release/renewal/payment preparation | operation-specific collectible debt and custody checks | writer boundary; do not convert during read migration |
| Funding and Khata | separate product contracts | outside this decision |

## Position vocabulary

The boundary distinguishes amounts that the earlier architecture often conflated:

- `recorded_total_due`: posted principal, interest and fees.
- `collection_total_due`: recorded amount plus only interest currently eligible
  for collection.
- `total_economic_exposure`: recorded amount plus projected interest used for risk,
  including a projection that may not yet be collectible.
- `collection_basis`: recorded debt or collection with eligible unposted interest.
- `complete` and `warnings`: calculation integrity and overdue interpretation;
  unknown or inconsistent facts never become zero.

## Bounded current-state overlay

`get_current_state_position_overrides()` now reads accepted balances and custody
for an arbitrary bounded loan set in at most two constant queries. It returns
canonical `CurrentLoanPosition` objects plus per-loan errors. Borrower warning,
Party history, Workspace dashboard, business overview and portfolio summary use
the overlay first, then retain their existing legacy readers for every other loan.
The change does not turn historical reports or operation-specific servicing reads
into current-only views. Query-count and aggregate regression tests cover both paths.

Loan-directory optional amounts remain a later presentation adoption. Historical
reports and release/renewal preparation stay on their dated or action-specific
readers.
