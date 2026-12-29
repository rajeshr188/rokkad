---
status: proposed
owner: loans
updated: 2026-12-29
tags: [loans, monitoring, scheduling]
---

# Separate open conditions from material risk changes

## Decision for isolated acceptance

Keep the [current-state agreement](2026-11-21-current-state-lending-architecture.md)
and [Lean Cloud safeguards](2026-12-26-lean-cloud.md). Read current exposure,
DPD and collateral on demand. An alert is a persistent owner task with a
specific origin. Only a change in the underlying condition warrants a
transition. Repeating a calculation does not acknowledge a task.

Keep the daily resident worker as production default. Compare its ordinary
mode, the existing quiet pilot and an explicit material mode using the
same PostgreSQL queue, transactions and batch limits. Reuse the bounded
one-shot command to test process lifetime independently of scheduling.
Do not introduce another service or change timers.

## Eligibility and evidence

Only postpone a successful, positive, accepted calculated-metal position
after V14, the live calculation and both optimized projections agree.
Require complete eligible items, a fresh price on each, no retained risk
notice and precisely the expected open alert kinds and severities. Record
the exact deadline, assessment fingerprint and ordered alert identities,
source events, kinds and severities in replaceable projection metadata.
No assessment or financial date changes. Reconciliation verifies that
metadata against the current rows, Workspace, saved calculation contract
and active balance source. Missing proof falls back to ordinary processing.

Schedule the earliest relevant warning, maturity day, first overdue day,
DPD bucket, effective performance threshold, price expiry, scheduled quote,
or policy activation/expiry. Cap the skipped midnights at seven as a
recovery bound. On a day with intraday evidence retain the earlier exact
evidence deadline. Source invalidation and future publication can always
shorten the hint. Keep ERROR retry, missing rows, historical loans, unknown
values and appraisal compatibility on the existing path.

## Repricing within the same condition

Every applicable quote still invalidates the affected rows in the source
transaction. A quote following another change preserves the earlier stale
reason. Only a rate-only invalidation can reuse a previously verified
material deadline. A different or missing reason falls back to full work.

In a bounded transaction take the Workspace writer lock and skip contested
loans and snapshots. Recalculate the live position and compare the bulk and
directory projections. Require unchanged accepted exposure, maturity date,
DPD band, policy, performance, flags, severity, action and collateral
shortfall classification. Require the original open alert identities and
sources and no linked risk notice. Recalculate the earliest safe deadline.
Reuse only the exact original deadline if it still lies within that window.
An expired deadline, unknown coverage, unavailable evidence, earlier
boundary or changed condition goes through the ordinary per-loan writer.

Screening changes only refresh_due_at. The assessment remains STALE with
its original provenance, time and values. It cannot authorize a notice.
Reading a new quote never acknowledges an alert. The operational transition
from STALE to CURRENT occurs only on an actual refresh. A missed intermediate
price movement during an outage cannot be reconstructed from a current
position alone. Retain the release gate for outage behavior.

## Safety and consequences

Each material command turn takes a nonblocking PostgreSQL advisory lock
for its Workspace on a dedicated session. It releases the lock on exit
or disconnection. A competing turn reports overlap and records a failure.
This requires session affinity. Do not use transaction pooling or run
different modes for the same Workspace together.

The post-pass acquires the Workspace writer lock then bounded snapshot
locks with SKIP LOCKED. It never waits for a loan while holding a snapshot.
If interrupted before commit the prior daily deadline survives. The
original per-loan transaction alone publishes transitions and alerts.
A read, a skipped refresh and an old snapshot cannot establish a cure.
Current-state digital notices are already retired. Keep all original
consent, source, same-day, quiet-hour, cooldown and dispatch checks.
Owner contact follow-ups retain their independent due dates.

The cost is an additional comparison and metadata write on successful
refresh. A portfolio with frequent repricing may see little benefit.
A timer adds startup and wait time on every invocation. Retain the
resident worker pending the [acceptance evidence](../plans/phase-1a1-monitoring.md).
