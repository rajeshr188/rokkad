---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, corrections, current-state]
related: [current-state-origination-20261121.md, current-state-closure-20261121.md]
---

# Current-state owner corrections

Owners can now correct the accepted current loan, balance and collateral rows
through internal atomic services. A position correction supplies the complete
current terms and balance, requires the expected revision and a reason, validates
dates and amounts, updates the loan and balance, advances the revision and records
one before/after audit. It cannot place the position before an existing payment.

A collateral correction similarly locks the item, loan and balance; accepts the
complete corrected description, quantity, metal, weights, purity and appraisal;
advances the same balance revision; and records one before/after audit. Legacy
per-item interest-policy links are cleared because the current-state loan rate is
the accepted rate. Custody is not correctable through this financial/details path.

Both services operate only on ACTIVE loans with `CURRENT_STATE` authority, require
ordinary edit permission, invalidate saved monitoring, and reject stale revisions
without partial writes. No route invokes them yet.
