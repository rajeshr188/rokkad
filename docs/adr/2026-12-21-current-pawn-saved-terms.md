---
status: accepted
owner: project
updated: 2026-12-21
tags: [adr, loans]
---

# Current pawn saved terms

Use the [current balance contract](2026-11-21-current-state-lending-architecture.md).
Ordinary issue and renewal have one flexible repayment behavior. No product
or schedule is selected. The loan saves date, tenure, principal, weighted
rate, calculation rules and known deductions. Collateral carries allocated
principal and agreed rates. Preserve payment, payout, correction and custody
facts separately. Unknown amounts remain unknown.

For older schedules retain version repayment structure, frequency,
amortisation, extra payment rule, calculation contract and operational grace.
Product availability and tenor ranges are legacy selection checks. New
agreements require positive tenure with representable maturity. Verify any
shop-specific limits before rollout. Current position already uses zero
operational grace. Preserve earlier schedule and opening grace exactly.
No change to accrual basis, rounding or partial-payment allocation.

Migration 0135 atomically broadens the existing completeness constraint.
No row rewrite, FK removal or new table. Product-free agreements require
saved rule keys and no legacy approval/disbursal policy snapshots. Retained
closed positions remain distinct. Test the lock and validation cost against
a representative copy. Upgrade all readers before accepting new writes.
After a product-free issue the previous constraint cannot be restored safely.
Stop issuance, preserve intervening writes and use compatible forward recovery.
Do not fabricate product links for rollback. Reconcile balances, original
terms, payments, claims, custody, media and document hashes before reopening.
