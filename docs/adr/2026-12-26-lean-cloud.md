---
status: proposed
owner: operations
updated: 2026-12-26
tags: [operations, monitoring, backups]
---

# Bounded background work and live monitoring reads

The [installed baseline](../implementation/lean-cloud.md) differs from Compose.
Keep one synchronous web worker for the constrained host pending load acceptance.
Do not change the general image default. Keep heavy commands in separate
processes with the installed scheduler lock. A timer firing during lock
contention needs a recorded outcome. Never count a skipped backup as success.

Retain the restricted report process and all three queues. Double the wait
after consecutive empty passes from 5 to 10, 20 and at most 30 seconds.
Reset after any work. Preserve longer explicitly configured waits and one-shot
runs. A new idle request may wait an extra 25 seconds plus processing.
Watch queue age and heartbeat health before rollout. On SIGTERM the
repeating worker should wake from idle or finish its current queue
operation before exit. Preserve existing claim recovery if the grace
period runs out. See the [shutdown rehearsal](../implementation/lean-cloud.md#report-worker-shutdown).

Extend the [Form E report decision](2026-10-19-background-current-form-e-reports.md)
to Excel. A synchronous 2,000-entry workbook blocked a second client for
over two seconds in both trials. Use the existing report job for Excel
above 500 eligible entries across the selection. A filtered 500-entry
workbook took 0.777 s. Reassess this provisional boundary on staging.
Reuse the eligibility query, workbook writer, restricted role, claim,
one pending report per Workspace, private storage, 24-hour lifetime and
actor-bound download. The all-licence scope requires an explicit request.
Recheck each licence before and after storage. Keep GET free of queue
writes and preserve existing PDF jobs, thresholds and permanent books.
Deploy the worker and web together. Earlier versions cannot serve the
new temporary workbook jobs.

Keep the [four-hour recovery target](2026-11-16-lean-four-hour-backups.md).
Verify large encrypted objects sequentially in 8 MiB ranges, checking exact
offsets, total length, ETag continuity and whole-object SHA-256. Pin subsequent
reads with If-Match. Retry transient interrupted bodies at most twice total.
A stale identity, malformed range, truncation or mismatched digest fails closed.
Keep publication and expiry verification independent. An ETag alone proves
neither durability nor immutability. No change to completion or expiry authority.
Bound slow range bodies on the operator main thread to 30 seconds per
attempt. Keep the unit limit, digest and identity checks. The
[slow transfer rehearsal](../implementation/lean-cloud.md#slow-readback-investigation)
showed how an active response could exceed the socket inactivity timeout.

For active current balances reuse the dated position, valuation and classification
rules in a read-only batch. Keep estimated contractual interest distinct from
accepted interest. Saved V14 transition and exception writers remain authoritative
for proactive work. Never extend a saved assessment past midnight by relabelling
it. Only migrate a consumer after proving equivalent scope, ordering, amounts,
unknowns, concurrency and latency. Keep historical and appraisal compatibility.

Dashboard health now uses one live read for accepted calculated-metal
loans. Group saved compatibility evidence separately and keep transaction
proof independent of financial calculations. Do not infer proof from the
presence of an accepted balance. Use the same rows for register exposure,
non-netted shortfalls, DPD bands and their paginated worklists. Saved worker
failures, operational alerts and communication eligibility still belong to
the administration screen. Keep the comparison and staging gates in force.

For the [owner report](2026-10-20-owner-operational-reports.md), change
the saved-only rule for collateral exposure on accepted calculated-metal
loans. Use the dashboard projection, preserving known debt with unknown
coverage and distinguishing monitoring thresholds from the contractual
shortfall. Retain saved assessment times for compatibility rows. Leave
dated statements, permissions and background exports unchanged.

## Concurrent monitoring writes

Extend the [policy lock decision](2026-10-16-measured-monitoring-invalidation.md)
to authorized quote writes. Use PostgreSQL `FOR NO KEY UPDATE` for the
Workspace. This still serializes writers and lifecycle changes while
allowing the worker's foreign-key checks on new transition evidence.
For a source applicable today, invalidate active snapshots in scope
even if the visible assessment is older. Preserve both sides of a quote
correction, the licence and metal filters, error diagnostics and the
earliest due time. Keep date filtering for future inputs.

For a scheduled policy or quote, shorten any later hint in the affected
scope to local midnight on the activation day. The ordinary refresh then
schedules intraday evidence at its exact time. Recheck the earlier-time
condition on the row being updated after lock waits. Never change a
diagnostic, status, retry count or assessment date to do this. Normal
daily and retry deadlines already meet the bound.

For the [explicit pilot](../implementation/lean-cloud.md#quiet-worker-pilot),
retain default daily behavior and reject automatic Workspace discovery.
After successful individual commits, try a short separate transaction.
Take the Workspace writer lock and available snapshot locks without
waiting. Recheck both live projections and the current dated assessment.
Only a positive, unflagged, low-risk accepted metal position without an
open alert can defer. Record the exact deadline in projection metadata,
bounded to seven quiet nights. Do not change any financial or assessment
field, freshness predicate, transition or communication decision.
Reconcile unexpected deadlines as before. Production activation still
requires representative concurrency, reminder and operator acceptance.

A first assessment has no snapshot row to lock. Before the final source
check, try the same Workspace lock for both success and failure. If
busy, leave the loan unassessed and retryable. Never wait in reverse
order while holding the loan. Keep blocking invalidation of existing
snapshots. The [observed races](../implementation/lean-cloud.md#concurrent-prices-and-policies)
justify this extra query on first publication. Release writer and worker
changes together. A rollback reopens the concurrency risks.

Change scheduling only after the last reader and alert path passes. This proposal
does not authorize production changes or supersede existing recovery holds.
