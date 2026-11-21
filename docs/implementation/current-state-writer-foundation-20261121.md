---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, current-state, payments, corrections]
related: [current-state-position-slice-20261121.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state writer foundation

Migration `loans.0103` adds one explicit `PawnLoanPayment` record for the simple
architecture. A payment stores business date, principal/interest/fee components,
note, actor and status. Voiding keeps the payment row, records reason/actor/time and
restores the balance. This is ordinary accountability, not a compensating financial
event graph.

The payment service locks the loan and its `CURRENT_STATE` balance, requires the
expected balance revision, rejects negative/zero/over-settling amounts and applies
payment plus balance update atomically. It refuses `LEGACY_SHADOW` rows, so merely
deploying the additive tables cannot redirect or mutate an existing loan. Recording
and voiding each add one compact `LoanChangeLog` before/after record and invalidate
saved monitoring.

The payment table has direct non-null Workspace ownership, forced RLS, a composite
Workspace/loan foreign key, non-negative/positive-value checks and valid void-state
checks. Restricted-role tests cover both the shadow balance and payment table.

There is no URL, form, template, API, automatic synchronization or production
cutover path. Tests manually mark a fictional shadow row current only to exercise
the otherwise unreachable writer. Focused payment/current-position/registry tests
pass 12 of 12; migration consistency and Django checks pass.

Next add an explicit reviewed activation service that proves a fresh shadow equals
the legacy recorded balance immediately before changing its source to
`CURRENT_STATE`. It must remain operator-only until full fictional workflow parity
and rollback tests pass.
