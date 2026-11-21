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
| Borrower origination warning | collectible amount across active Pawn plus Khata | retain until bounded multi-loan position reads avoid query regression |
| Party loan history | collectible amount plus monthly-interest attribution | retain until position supplies attribution or UI explicitly drops it |
| Workspace dashboard | recorded principal/interest totals, tolerant of missing schedules | retain; current position is intentionally stricter today |
| Business overview/portfolio summaries | bounded recorded principal aggregates | retain pending a batch current-position selector |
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

## Next safe read work

Design a bounded multi-loan current-position reader before moving borrower, Party,
directory or dashboard aggregates. It must reuse prefetched inputs, preserve RLS,
keep per-loan errors, avoid N+1 regression and retain each consumer's recorded
versus collectible meaning. Historical reports and servicing preparation remain on
their purpose-specific readers.
