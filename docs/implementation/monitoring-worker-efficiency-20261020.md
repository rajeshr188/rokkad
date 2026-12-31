---
status: verified-locally
owner: loans
updated: 2026-10-20
tags: [monitoring, worker, performance]
related: [../architecture/monitoring-worker-lifecycle-and-scaling.md, ../plans/future-work.md, ../adr/2026-09-11-monitoring-worker-turns.md]
---

# Bounded monitoring-worker efficiency

The owner resumes monitoring efficiency work after the Portfolio summary fix.
This selects a narrow read-path improvement from FW-004; it does not resume the
shelved 300,000/1,000,000-loan capacity programme or authorize production changes.
The prior summary fix and reviewed origination work remain in this isolated
checkout; unrelated WhatsApp work remains in its own checkout.

## Baseline and acceptance

Five restricted-role local single-loan passes use 118 queries each, with median
pass duration 190.877 ms and median claim-to-return 176.260 ms. These are small
fictional measurements on the existing task environment, not a throughput SLA.

The per-loan claim recheck uses the same pending query as portfolio selection.
Although its outer query is limited to the chosen loan, its current-snapshot
subquery scans every current assessment in the Workspace. With 1,000 unrelated
current metadata-only snapshots, EXPLAIN ANALYZE shows 1,000 returned snapshot rows
plus the stale target, with 2,014 shared buffer hits for that subquery. Its measured
query execution is 1.283 ms. The complete batch service median is 8.526 ms; access
checks and transaction overhead are additional work.

The selected change must eliminate that unrelated per-claim scan, remove duplicate
loan reads from each source fingerprint, preserve exact fingerprints and risk
outputs, and retain existing concurrency/currentness safeguards. Rollback is the
ordinary application source rollback: there is no new persisted scheduling state,
migration or calculation-contract version.

## Smallest coherent change

When a batch explicitly supplies loan IDs, `_pending_loans` constrains both the
loan query and its current-snapshot subquery to that same materialized tuple.
An iterator is consumed once; empty and foreign/missing IDs cannot widen scope.
The advisory Workspace candidate query and oldest-first ordering are unchanged.
Existing unique loan/snapshot indexes serve the narrow recheck; no index is added.

Each before/after fingerprint reads the loan header and saved-policy pointer once,
then queries collateral corrections directly by Workspace and loan. Previously it
loaded the header, separately read its policy pointer, and loaded the loan again
just to traverse its change-log manager. All source counts, identifiers, dates,
hash inputs and both checks remain. Nothing is cached between loans or passes.

The worker retains explicit assignments, per-loan Workspace contexts/commits,
business-write checks, ACTIVE/currentness rechecks, skip-locked claims, source
invalidation, before/after fingerprints and final date/evidence-deadline fences.
It keeps today's snapshot contract, UNKNOWN/error meanings, alerts and all
financial calculations. No timeout, CPU/memory limit, sleep cadence, retry policy,
worker pool or borrower communication changes.

## Verification

The reusable [claim measurement](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/scripts/check_monitoring_worker_efficiency.py)
uses only Django's isolated test settings. Its 1,000 rows are fictional selection
metadata, never admitted financial balances or an assessed portfolio. The genuine
target is assessed by the existing fixture; the timed claim-only probe mocks the
calculation and must not be mistaken for complete worker throughput.

The first candidate single-loan samples use 114 queries each; the snapshot
subquery examines only the target (four shared hits), with 0.193 ms query execution.
Full batch-service timing varies with the local environment: the claim-only batch
median is 10.686 ms versus 8.526 ms in the separate baseline run despite the
reduced SQL work. This is not an end-to-end latency claim from a query-plan sample.

A final comparison alternates the baseline and candidate on the same genuine
loan, under the restricted role, with one warmup per version and five measured
passes per version. It freezes the evidence instant within each pair and compares
every saved snapshot field. Baseline/candidate medians are 182.911/154.608 ms;
queries are 122/118 on each pair. That fixture's retained transition path differs
from the earlier isolated samples, but the reduction is consistently four queries.
The small local timing result is supporting evidence, not production sizing.

The preserved original source also produces identical input fingerprints and
snapshot fields after original, collateral-change and quote-change calculations;
an unchanged repeat adds no risk events. The baseline source is held only in
ignored local test evidence, never installed into the application worker.

All 75 targeted regression executions pass, covering native/monthly/recorded/opening
financial inputs, restricted Workspace isolation, separate commits, competing and
locked workers, concurrent closure, rate/policy races, invalidation rollback,
midnight and scheduled evidence, error/recovery and retained alerts. The new tests
check subset/full-selection parity for CURRENT/STALE/ERROR, old dates/contracts and
future/reached deadlines, empty/missing IDs and source-fingerprint query bounds.
Eight-file Python quality, app boundaries, repository hygiene, whitespace and
2,813 current documentation links pass. No migration or production change is made.

## Remaining work

Indexed durable dirty/due metadata, delayed failed-loan retries, cross-day
source-bound component reuse and pool sizing remain separate, measured follow-ups.
Daily currentness, broad atomic invalidation and full-portfolio candidate selection
are intentionally unchanged in this slice. Their residual cost needs measurement
before a wider scheduling or freshness contract is changed.
