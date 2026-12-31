---
status: verified-locally
owner: loans
updated: 2026-10-20
tags: [monitoring, scheduling, retries, recovery]
related: [../adr/2026-10-20-monitoring-due-work-and-retries.md, monitoring-worker-efficiency-20261020.md, ../plans/future-work.md]
---

# Monitoring due-work scheduling and retry recovery

The owner accepts the next FW-004 improvement after the bounded claim/read fix.
The [decision](../adr/2026-10-20-monitoring-due-work-and-retries.md) preserves
canonical currentness and all financial/risk semantics, adding only derivative
scheduling on the existing forced-RLS snapshot table.

## Scope and behaviour

Loans 0099 adds nullable refresh_due_at, a failure_count with database default
zero, and an ordinary Workspace/due-time/loan index. There is no new queue table,
tenant registry entry, permission, worker pool or external dependency. Existing
rows retain conservative null hints until refreshed; the migration performs no
loan-data update or assessment recalculation.

An ordinary successful assessment resets failures and becomes due by the earlier
of next local midnight and its relevant quote/appraisal applicability deadline.
The worker never treats its hint as evidence that a snapshot is current. Every
candidate still passes canonical currentness, ACTIVE state, access, restricted
Workspace, skip-locked loan claim and before/after source checks. UNKNOWN coverage
can remain a successful CURRENT assessment; missing evidence is not retried as a
calculation exception.

Failed calculations stay ERROR with unsafe current metrics withheld. Repeated
unchanged failures wait at least 5, 15, then 60 minutes, capped at the next local
midnight; the stored count caps at three. These are not-before times, subject to
the existing busy/idle poll cadence and backlog. The failure alert and diagnostic
remain visible. Explicit permitted manual refresh can retry sooner.

All source-signal and explicit correction/reappraisal/review invalidators use one
ordinary helper. They retain atomic row updates/lock fences, reset the retry count
and make ERROR as well as other affected snapshots eligible. ERROR status and its
diagnostic survive invalidation. Repeated writes retain the earliest already-due
time without skipping the update, so source bursts do not push pending work back.
The error writer compares source fingerprints under its existing locks before
setting delay; changed inputs get an immediate retry rather than inherited backoff.

## Selection and recovery

One query finds a bounded set of ACTIVE loans without snapshots. A second reads
due non-current snapshots through the due index, with a correlated positive
currentness lookup that handles missing legacy JSON keys conservatively. All
financial work remains under a separate transaction and claim for each loan.
Normal unassessed discovery still has its own query; this is not proof that every
portfolio selection has constant cost.

Startup/one-shot runs reconcile at most one configured batch of outdated non-error
snapshots with future hints. Repeating commands do this at most every 300 seconds
per assigned Workspace. Repair selection locks only those snapshots with SKIP
LOCKED and does not acquire loan locks; a competing error writer cannot have its
new delay cleared by the repair. More missed work is repaired over later bounded
turns. Null hints are immediately eligible; committed good work survives restart,
and existing transaction rollback leaves unfinished work due. There is no lease
or in-memory authority to recover.

The existing diagnostics retain total pending count and add eligible_now,
deferred_errors and next_retry_at. Pending does not mean every loan should be
attempted immediately. Configured assignment remains distinct from heartbeat or
proof of worker progress.

## Verification and release

Local tests cover midnight and relevant evidence deadlines, persistent capped
backoff, source reset, explicit manual retries, late failures, unchanged ERROR
diagnostics/alerts, repeated invalidation, rollback, bounded reconciliation,
competing error writes and additive migration reversal. Broader correction,
financial parity, isolation, alert and monitoring regressions pass across the
251-case broad suite and final complete affected-class reruns. These cover 253
distinct regression/probe cases, including the added reconciliation race and
selection probe; one renamed retry test accounts for 254 recorded test identities.
All latest results pass, with no unresolved failures.

An initial historical collateral-DDL test hits a confirmed local autovacuum lock
cycle; its complete class passes on retry without changing autovacuum or its
financial assertions. The mocked signal case now supplies its required Workspace,
and the claim-duration observer distinguishes loan claims from reconciliation's
snapshot locks. The full operations class passes with its original one-loan-claim
assertion retained. There are no skipped or weakened financial tests.

The restricted-role selection probe seeds 1,000 snapshot metadata rows, including
ten deferred errors, beside one genuine due loan. It selects exactly that loan in
two queries over five samples, with local median 6.259 ms. EXPLAIN confirms the
due query uses loans_risk_due_idx and reaches one snapshot data row; the null-hint
index branch returns zero. The separate unassessed-discovery query scans 1,001
snapshot identities in this cohort. Thus the whole selection is not constant-cost
or free of portfolio discovery. Test-owner ANALYZE precedes measured restricted
reads; metadata hints are inserted at fixture creation to avoid uncommitted stale
index entries distorting the plan. This is a selection measurement, not full
assessment throughput or production p95/p99 acceptance. See the reusable
[measurement](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/scripts/check_monitoring_worker_efficiency.py).

Twenty-five-file Python quality, app boundaries, repository hygiene, whitespace
and current documentation links pass. Owner-only upgrade/model-drift checks and
authenticated localhost entry/edit/review/Portfolio summary checks pass. Canonical
preview loan/event/collateral row hashes are unchanged by the additive upgrade.
The large capacity programme stays paused.

Release requires the owner-only additive migration and compatible application/
worker readers together. Existing table privileges/RLS cover the new columns.
An older application rollback ignores the hints and uses its previous retry
behaviour; leave the columns in place while new readers could run. No production
deployment, assessment-currentness change, rate/policy amendment or financial
posting is part of local verification.
