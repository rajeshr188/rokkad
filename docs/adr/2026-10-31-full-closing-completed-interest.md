---
status: accepted
owner: loans
updated: 2026-10-31
tags: [loans, closing, interest, compatibility]
related: [2026-10-06-loan-continuation-read-boundary.md]
---

# Finalize completed simple native periods within full closing

The owner requests fixing full closing after read-only inspection identifies
native policy-1 loans blocked by unfinalized first periods fully covered by
advance interest. Requiring a separate accrual action exposes a persistence
prerequisite even when the calculator already establishes zero additional cash.

Current full release and completed-settlement recording will include every
pending completed period from the existing simple native policy-1/policy-2
calculator in their read-only quotes. The authorized atomic full-release command
recalculates under its loan lock and persists those periods through the existing
accrual writer, including zero-net evidence of advance consumption. It then
recomputes settlement and retains the existing paired incomplete-period catch-up.
No externally supplied calculation plan is executed.

Original period boundaries, item bases, rates, partial-month fractions, rounding,
advance coverage, approvals and policy versions remain frozen. The change
introduces no schema, alternate calculator, conversion or historical payment.
Permissions, represented-position/chronology checks, physical verification,
custody, exact cash/concession reconciliation and retry guards remain mandatory.
A failed closing rolls back all newly created completed-period evidence.

Completed charges remain owed after a release reversal; only the action's paired
catch-up reverses with release, matching existing monthly closing behavior.
Opening and recorded-cumulative contracts retain their specialized recognition
paths. Compound interest, renewal and auction retain their existing prerequisites.
This supersedes the LC-03 manual completed-period prerequisite only for full
closing of simple native contracts. A separate accrual permission is not added:
recognition is a derived part of the already authorized full-release command.
