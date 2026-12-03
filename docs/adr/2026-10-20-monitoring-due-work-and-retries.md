---
status: accepted
owner: loans
updated: 2026-10-20
tags: [monitoring, workers, scheduling, recovery]
related: [2026-09-11-monitoring-worker-turns.md, ../plans/future-work.md]
---

# Monitoring due work and bounded failed-assessment retries

The owner authorizes the next FW-004 slice: indexed due-work selection and delayed
retries, preserving current daily freshness and financial/risk calculations.

## Decision

Keep the existing LoanRiskSnapshot and per-loan claim/commit lifecycle. Add a
nullable refresh_due_at and a capped consecutive failure_count, plus a Workspace
and due-time index. These are derivative scheduling hints, never financial or
assessment authority. No separate queue, lease table, Redis, worker pool or
cross-day calculation reuse is introduced. Snapshot V13/currentness readers do
not change.

Successful refresh resets failures and schedules the earlier of next local
midnight and the saved next applicable evidence instant. Failed refresh remains
ERROR with unavailable financial metrics and retained alert semantics; automatic
retry waits 5, 15, then 60 minutes, capped at local midnight. Failure count caps
at three. A successful UNKNOWN coverage result is not a failed calculation.

Every supported source invalidation atomically makes affected snapshots due now
and resets failures, including ERROR rows, while retaining their diagnostic and
ERROR status. No CURRENT-only invalidation shortcut is permitted. A late failed
calculation compares source fingerprints under the existing loan/snapshot locks.
If the inputs changed, discard the failed result before replacing the saved
assessment, creating an alert or scheduling a retry. The source change makes
the loan due, and a newer successful assessment can already have caught up.
Repeated invalidation still updates/locks every affected row but preserves an
already-past due time, so source bursts cannot continuously push queued work back.

The worker selects unassessed ACTIVE loans and due non-current snapshots in
bounded queries. Per-loan claims recheck ACTIVE state, canonical currentness and
the due hint. Explicit authorized manual refresh retains its existing access
and calculation checks and can retry before the automatic deadline.
Due times are not-before hints subject to the existing poll cadence and backlog,
not exact-time dispatch promises. Busy/idle sleep configuration stays unchanged.

On startup/one-shot and at most every five minutes per assigned Workspace in a
repeating process, reconcile a bounded set of canonically outdated non-error
snapshots whose future hint would otherwise hide them. Legitimate ERROR backoff
is preserved. Null hints are conservatively eligible. Old application writers
with absent hints remain readable; broad source changes and reconciliation must
retain transactional scope and restricted RLS. Reconciliation timing is process
bookkeeping, not durable authority or a heartbeat. Remaining backlog is repaired
over subsequent bounded turns; no new exact recovery SLA is claimed.

## Release and acceptance

Use an additive owner-only migration on the existing forced-RLS table. Deploy
compatible readers/writers together; older worker rollback ignores the hints and
resumes its previous retry behaviour without changing balances. Do not remove
columns while new readers run. No production rollout is authorized by local
implementation alone.

Require daily/intraday boundary and retry-clock tests, source-change reset and
late-failure races, restart/reconciliation, competing claims, error/UNKNOWN/alert
parity, restricted tenant isolation and bounded query-plan/latency evidence.
The large capacity programme stays paused and the one-hour target unproven.
