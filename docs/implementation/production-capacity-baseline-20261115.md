---
status: assessment-complete
owner: operations
updated: 2026-11-15
tags: [production, capacity, cost, memory, deployment]
related: [production-capacity-review-20261113.md, production-oom-and-cleanup-assessment-20261113.md, ../plans/lean-development-production-20261113.md]
---

# Production capacity baseline and downsizing recommendation

## Decision supported by this assessment

Target shared CPU 4 GB at the published $24/month base compute price first,
subject to Chennai/account availability, CPU performance and release/recovery
preflight. This would save $19/month against the owner's $43 invoice while
retaining nominal RAM, CPU count and storage. No resize is executed or approved
by this assessment. See the [price comparison](production-capacity-review-20261113.md#15-november-cost-priority).

Direct 2 GB/50 GB and Nanode 1 GB/25 GB downsizing is not ready. The live disk
does not fit either target, and scheduled work demonstrably competes with web
memory. Fix the known execution placement, preserve/retire eligible local
artifacts, then repeat measurements. The deeper APPROVED-state refactor is not
a prerequisite and has no established capacity saving.

## Scope and source identity

Owner-authorized read-only collection on 15 November, approximately 16:13-16:19
IST (10:43-10:49 UTC). Twelve host/cgroup samples span 56.36 seconds. Existing
systemd/journal evidence covers approximately two days; retained cgroup peaks
cover their current lifetimes. This is a short live sample plus historical
evidence, not a 24-hour continuous capacity/load/latency test.

Live web source remains `22bf77a2a74f19678ac2bfae3cb5eed896bbc922`, started on
13 November at 13:57:36 UTC. Accepted repository main is `5923d971`; its later
application changes are not deployed by this task. All five fixed production
services (web, monitoring, reports, PostgreSQL and Caddy) retain identical
container IDs, image digests, start times and restart counts through final
verification. A short-lived mail-feedback container ended during sampling as
part of its normal timer work; it is not a fixed service identity regression.

Collectors read kernel/cgroup counters, selected Docker metadata, systemd
execution placement and retained journal timestamps. PostgreSQL queries read
settings, database sizes and aggregate activity/statistics under enforced
read-only sessions with statement/lock timeouts. No business rows, messages or
customer media were queried. No Django boot, synthetic financial action, load
test, provider call, restart, configuration edit, migration or cleanup was invoked.
The existing receipt/mail services ran naturally during observation.

## Observations

| Area | Measured evidence | Implication |
| --- | --- | --- |
| Host | Approximately 3.82 GiB usable RAM, 2 CPUs; sampled MemAvailable decreases from 2.62 to 2.03 GiB | The web failures are not proof that the whole 4 GB host ran out of RAM. |
| Swap | Approximately 487 MiB of 496 MiB used; 38 pages swapped in and zero pages out during the sample; memory PSI averages are zero | Nearly full swap is a capacity concern, but this minute does not demonstrate active swap thrashing. |
| CPU | 52.39% busy across two CPUs during the sample, approximately 1.05 CPU-equivalents; web and mail-feedback work contribute | A 1-vCPU plan is not accepted by this sample. Shared CPU performance still needs checking even at 4 GB. |
| Web | Two Gunicorn workers; 768 MiB cgroup RAM limit; observed 287.3-716.7 MiB; lifetime peak about 768.7 MiB | Identify and separate co-resident jobs before lowering capacity or blindly changing worker count/caps. |
| Web OOM | Four kills since the release, in two incidents; counter stays at four through this assessment | These are new post-release events, separate from the previous container's 15 historical kills. Zero restarts does not establish zero worker failures. |
| Monitoring | Observed 75.1 MiB RAM, 184.9 MiB lifetime peak, 76.7 MiB swapped; zero cgroup OOM kills | Preserve the worker; caps are containment, not measured reservations. |
| Reports | Observed 20.9-21.4 MiB RAM, 183.1 MiB lifetime peak, 131.9 MiB swapped; zero cgroup OOM kills | Low current resident memory is not a peak-capacity budget. |
| PostgreSQL | Observed 240.9-245.4 MiB cgroup memory; lifetime peak 2,485.7 MiB; 128 MiB shared buffers, 4 MiB work_mem, max_connections 100; uncapped | Peak includes cgroup-accounted cache and other memory, not necessarily that much unreclaimable resident DB work. Do not sum unrelated lifetime peaks into an asserted simultaneous requirement. |
| Backups | 52 retained completion-accounting records: approximately 670-1,584 MiB service memory peaks, median 1,188 MiB | This includes service-accounted/cache memory; investigate backup buffering/overlap rather than treating the peak as idle RSS or cutting backup retention. |
| Root disk | 78.158 GiB filesystem, 66.848 GiB allocated/used, 11.310 GiB free including root-reserved space, 7.320 GiB available to ordinary processes | Neither 50 GB nor 25 GB target currently fits. Use available bytes for operational headroom. |
| Backup health | Latest local point 15 November 15:30:04 IST; remote completion evidence 15:31:46 IST; status WARNING solely for disk below 8 GiB | Backup completion evidence is fresh. This diagnostic does not re-download/hash remote bytes or prove a new restore. |
| TLS | Local verified public-hostname HTTPS response 200 in 0.089 seconds | One local request is not a public latency percentile or peak-load acceptance. |
| Mail health | Latest watchdog invocation exits 1; retained journal also contains failed watchdog invocations | Do not claim all operational health is green. Diagnose the watchdog result before cutover; no mail/provider settings were changed. |

## Demonstrated web memory contributor

The three active `rokkad-whatsapp-receipts@1/2/3.service` instances invoke
`reconcile_platform_whatsapp_receipts` through `docker exec` in the live web
container. All three start together each minute. This is distinct from mail
dispatch/feedback/recovery, which already use disposable containers, and storage
inventory, whose isolation was accepted on 13 November.

A process observation identifies all three receipt commands in the exact web
cgroup at roughly 137-141 MiB RSS each during startup; the earlier sample sees
three additional Python processes at about 175 MiB each. Process RSS values
overlap shared pages and are not an exact additive container charge. The
container's measured growth toward its cap is the stronger budget evidence.

Kernel records identify the live web cgroup for all four kills. In both incident
windows all three receipt services were concurrently running:

| Incident, IST | Receipt window, UTC | Kills, UTC |
| --- | --- | --- |
| 14 November, 22:05:16 | All start 16:35:03, finish about 16:35:23 | Two Gunicorn kills at 16:35:16 |
| 15 November, 09:23:09 | All start 03:53:00, finish about 03:53:14-15 | Two Gunicorn kills at 03:53:09 |

This establishes repeated overlap plus a demonstrated shared-budget contributor.
It does not prove receipt work was the sole allocator or exclude concurrent
requests. Preserve that distinction when evaluating a fix.

## Storage candidates requiring preservation checks

### Why disk use remains high with R2 image storage

R2 upload storage does not replace the application filesystem or PostgreSQL,
expire old deployments, or automatically remove local backup/recovery copies.
Docker application images are packaged software layers, not customer photos.
The largest measured consumers below are retained release/build artifacts,
local backups, live/duplicate databases and logs. Reducing customer-photo size
alone would not address those consumers. Reconcile protected off-host custody
and then expire exact obsolete copies; keep current/compatible recovery assets.
The backup figure is included in the deployment-root figure, and Docker's size
accounting is not an exact disjoint filesystem breakdown.
The accepted backup policy retains six recent local points plus points without
verified remote coverage; R2 upload alone does not authorize removing these
copies or separately protected release/recovery holds.

Measured deployment root uses 26.06 GiB, including 10.17 GiB local backups.
Docker reports 131 images totaling 23.27 GB, with 16.53 GB marked reclaimable;
that label is not retention approval or exact filesystem reclaim. Local volumes
total about 9.93 GB. Journald uses about 3.99 GiB.

PostgreSQL contains 28 non-template databases: live database about 1.89 GiB,
`postgres`, and 26 other copies totaling about 6.35 GiB logically. No connections
to those other copies were observed; that does not establish they are disposable.
WAL is only 80 MiB. Preserve the live rehearsal-named PostgreSQL and Caddy
services and the whole live database volume.

Before deleting anything, reconcile current readers/configuration, old release
and recovery holds, unique history and verified off-host custody. Stage exact
expiry manifests for eligible database copies, archives/images and incident logs.
Do not generically prune Docker, drop old databases, shorten retention or vacuum
journals to fit a target. Avoid keeping full build/test/rehearsal payloads on
production after their protected recovery purpose is satisfied.

## Concrete next operations sequence

1. Prepare a small receipt-job isolation change using the existing bounded host
   runner/disposable-container pattern. Keep the same immutable live image,
   restricted runtime environment/network, explicit three Workspace scopes,
   receipt limit and no-send behavior. Do not invent a new queue service.
   Prefer a sequential bounded cycle if it meets current receipt freshness
   requirements; moving three simultaneous processes outside web alone protects
   web but does not reduce their combined host peak. Review cadence, timeouts,
   retry/non-overlap, fair scope coverage and cancellation before selecting it.
2. Verify the exact helper/unit/config recovery package and a current backup;
   apply the selected operations change in a separately reviewed scope. Observe
   natural receipt cycles and ordinary web use: all three scopes progress,
   no extra sends, no new web/job OOMs, no missed work and lower overlapping
   memory/CPU demand. Diagnose the mail-watchdog failure separately.
3. Check the actual shared 4 GB Chennai offer and total account costs, prepare
   a maintenance/rollback plan, and validate expected shared-CPU performance.
   A same-instance plan-type resize keeps the IP and still has migration/reboot
   downtime. The matching 80 GB nominal disk avoids a smaller-disk shrink,
   subject to actual provider allocation checks. Do not combine this with an
   unrelated application upgrade. It is the first practical $19/month saving.
4. Preserve and retire exact eligible server artifacts, then measure the lean
   service set over a representative daily cycle including backups, reports,
   monitoring, inventory and receipt/mail overlap. Benchmark required customer
   journeys away from live customer data. Record latency and job freshness
   targets before accepting a smaller candidate.
5. Consider 2 GB/$12 only after disk fits 50 GB with the larger operational
   backup/release reserve, measured memory/CPU/IO headroom and tested recovery.
   Nanode/$5 remains a later experiment with stricter 25 GB/1 GB constraints.
   Do not spend substantial engineering effort chasing the final $7/month unless
   the measurements support it. Keep backup/security/RLS/evidence guarantees.

## Evidence and Git retention

Private collectors and results are retained in ignored
`.tmp/production-capacity-20261115/`: `baseline.private.json`,
`details.private.json`, `job-map.private.json`, `correlation.private.json` and
`final-verification.private.json`. These contain operational identifiers and
database names; publish only this scoped summary. No credentials/configuration
bodies or business records are staged. Initial/final fixed service identities
match, and no new web OOM kill occurred during collection.

Use the existing local task branch and retain its two prior documentation
checkpoints. Commit this scoped assessment locally, without push/PR/hosted CI;
include it in the next selected publication batch. No new branch/worktree,
application revision, deployment or billing change is made by this assessment.

Local validation passes: 3,419 links across 964 current documentation files,
repository hygiene, all 26 preserved document originals/reading copies and
`git diff --check`. Application tests/hosted CI are not invoked for this
documentation-only assessment.
