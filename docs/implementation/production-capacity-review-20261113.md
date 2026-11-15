# Production capacity and low-residue deployment review (13 November 2026)

## 15 November cost priority

**Completed operation:** the owner-approved
[overnight optimization](development-deployment-efficiency-20261115.md) installs
receipt isolation and the atomic single-lock backup pipeline, closes the 59-point
historical backup custody backlog and expires eleven exact runtime duplicates.
Available disk reaches 17.67 GiB. The same-instance cold resize to shared 4 GB/
two CPUs/80 GB is complete at $24/month base, down from $43, with no disk resize,
app/schema release or data loss. Fresh quiesced/post-boot backups, unchanged
database/migration/mount identity, roles, static/HTTPS and restored timers pass.
Observe representative daytime activity before any further downsize. The dated
baseline and preparation-only analysis below are historical checkpoints.

**Fresh assessment completed:** the
[15 November production baseline](production-capacity-baseline-20261115.md)
supersedes the historical capacity figures for sizing: 66.85 GiB used, 7.32 GiB
available, and four post-release web-worker OOM kills. Three minute-based receipt
jobs execute together inside the web budget and overlap both kill incidents.
Prepare their isolation and exact preservation-led storage cleanup; shared 4 GB
remains the first cost target. No plan/configuration/data change was made.

The owner supplies an October invoice for `rokkad-rls-prod` G7 Dedicated 4x2:
US$43/month. This identifies the billed plan; it is not a fresh host-capacity
measurement. The owner wants a lower recurring bill, including consideration of
a Nanode. Architectural cleanup is not a prerequisite for this operations work.

[Akamai's CPU price list](https://www.akamai.com/cloud/pricing/cpu), checked on
15 November, lists these base compute prices. Verify actual Chennai plan
availability and the account's total price before selecting a resize.

| Candidate | RAM / vCPU / disk | Compute per month | Saving against supplied $43 bill |
| --- | --- | --- | --- |
| Shared CPU 4 GB | 4 GB / 2 shared / 80 GB | $24 | $19 (44%) |
| Shared CPU 2 GB | 2 GB / 1 shared / 50 GB | $12 | $31 (72%) |
| Nanode | 1 GB / 1 shared / 25 GB | $5 | $38 (88%) |

These are compute-only comparisons, not a quote including tax, backup/storage,
transfer overage or short migration overlap. The invoice alone does not establish
that dedicated CPU is needed or unnecessary.

Recommend assessing shared 4 GB first: it cuts the dedicated premium while
retaining nominal RAM, CPU count and disk size. Shared CPU contention/performance
still requires validation. The 2 GB plan is the next economical target after
measuring ordinary and overlapping scheduled workloads and reducing disk use.
Nanode is an experimental capacity target until all services demonstrate headroom.

The 13 November observations below are historical: about 65-67 GiB used, multiple
web-worker cgroup OOMs, PostgreSQL plus web/monitoring/reports and timed work.
The inventory job was subsequently isolated; seven historical kills were still
unattributed. A container cap is not actual usage, and old kills do not prove
present host exhaustion. No fresh production metrics were collected on 15 November.

Next prepare a read-only baseline covering effective readers/configuration,
host/container memory peaks and OOM increments, CPU/IO pressure, connections,
actual disk allocation, latency and timer overlap through a representative daily
cycle. Then choose the cheapest passing plan; retain backup freshness and source
evidence. Keep builds, tests and full restore rehearsals off production. Assess
worker concurrency and job staggering from measurements, not CPU-count formulas.

For an in-place downgrade, [Akamai's resize procedure](https://techdocs.akamai.com/cloud-computing/docs/resize-a-compute-instance)
requires allocated disks to fit the new plan, including swap; deleting files
alone does not shrink them. Same-instance resize retains IP addresses, but has
reboot/migration downtime. A clean temporary smaller candidate avoids shrinking
the live disk and can rehearse recovery, at a bounded additional hourly cost.
Neither route is selected or executed here. Keep a verified backup and concrete
rollback route, validate customer journeys/backup/jobs after the change, and
retire the old billable host only after cutover acceptance and the recovery hold.

The [APPROVED-state audit](approved-state-retirement-audit-20261115.md) is retained
for later engineering review; no measured server saving follows from that refactor.
No plan purchase, resize, disk shrink, production cleanup or hosted CI was performed.

**Later 13 November correction:** the rehearsal-named PostgreSQL/proxy are live
production services. The [endpoint/OOM and cleanup assessment](production-oom-and-cleanup-assessment-20261113.md)
identifies their roles, old database copies, a demonstrated memory contributor
and the first exact local-copy expiry proposal. Its subsequent approved execution
installed the isolated inventory runner and expired four local duplicate archives;
final free space is 9.098 GiB and backup health is OK. The figures below remain
the earlier snapshot. Preserve both services and the whole live database volume.

## Scope and source state

This is a read-only production snapshot, not an authorization to remove server
files or resize an instance. Production is still on the 2 November release image
tag `rokkad:rc-20261102-ce1c552c`. Repository `main` and `origin/main` are at
`22bf77a2`; the 8 November loan origination and form-submit changes are not
recorded as deployed. Existing uncommitted root documentation work remains
preserved.

The public site returned HTTP 200. The scheduled production backup service
completed at 05:01 UTC with exit status 0 on 13 November. This check did not
re-fetch or re-hash the remote backup object, so it does not replace the
recorded off-host verification procedure.

## Observed production footprint

- Host resources: 4 GiB RAM, 2 vCPUs, 79 GiB root filesystem; 67 GiB used,
  7.6 GiB free (90%). Swap is 495 MiB, with about 444 MiB in use at the check.
- `/home/rokkad/deploy/cutover-20260924` uses 28 GiB, including 9.7 GiB in its
  local backups directory, 2.2 GiB in rehearsal recovery, and 2.9 GiB in loan
  continuation artifacts. These include recovery and release evidence and must
  not be removed before exact off-host retention and recovery checks.
- Docker reports 129 images using 21.56 GB, with 14.87 GB marked reclaimable;
  12 containers total, 7 active; and 9.846 GB across 68 local volumes. The
  running production web, monitoring and reports containers share a 19 MiB
  static-assets volume. Later tracing confirms the seven-week rehearsal-named
  PostgreSQL container and host-network proxy serve the live application. The
  8.3 GB database volume contains production and old database copies; review
  those copies individually rather than retiring the container or volume.
- `/var/log/journal` uses about 4 GiB. Do not cap or vacuum it without an
  evidence-retention decision.
- Production runs separate web, monitoring and reports processes. The web
  container has a 768 MiB memory limit. Its cgroup counters show 15 OOM kills
  over its current lifetime; host memory pressure was elevated during the
  snapshot. Docker reported zero restart counts for the three long-running
  production containers. This combination still indicates workload risk and
  requires explanation before reducing memory.
- Short-lived mail and WhatsApp receipt services run on timers. Do not disable
  these based only on their short container lifetimes; confirm ownership,
  accepted workload, and replacement execution first.

## Nanode feasibility

Akamai's current Shared CPU family starts at US$5/month and its smallest plan
provides 1 GB RAM, 1 shared vCPU and 25 GB storage. The exact existing account
plan and monthly charge were not confirmed from Cloud Manager. The observed
production host currently uses 67 GiB, so its present disk cannot be resized to
25 GB without first reducing and shrinking the disk. The current web OOM
counters also make a direct 1 GB RAM downgrade unsafe. See [Akamai plan types]
and [Akamai resize guidance].

The $5 target remains a cost goal, not an approved production capacity. It is
not ready for production until a candidate with the production-equivalent
services demonstrates memory headroom through peak scheduled work, the root
filesystem fits below 25 GB with a meaningful free-space reserve, and backup
restore and public health checks pass. If it cannot, keep production on a
larger plan and use the Nanode only for a reduced staging environment.

## Recommended sequence

1. The local desktop/mobile and owner live review is complete, as recorded in
   [Status](../STATUS.md). Preserve the reviewed release scope.
2. The [isolated upgrade/recovery rehearsal](origination-upgrade-recovery-rehearsal-20261113.md)
   passes for `22bf77a2` and compatible recovery source `653c93a4`. Complete
   hosted release checks and off-host artifact/configuration custody before
   promotion; the direct original-image rollback recipe is incompatible.
3. Verify the latest backup off-host and confirm a tested restore point.
4. Inventory exact deployment directories, images, volumes, and rehearsal
   resources. Archive eligible release/recovery material off-host, verify its
   bytes and restore access, and only then remove named copies under the
   existing retention policy. Never run generic Docker pruning.
5. Preserve the live PostgreSQL/proxy. Review the 26 old database copies,
   reference/recovery holds and individual archive coverage before any scoped
   retirement. Build/test/restore-rehearsal work should run away from production.
6. Re-measure disk use and memory pressure after cleanup. Test the lean
   production-equivalent service set at the Nanode size before any DNS or
   production cutover. Prefer a short parallel candidate/rollback window over
   shrinking the live production disk in place.
7. Deploy the reviewed release, verify application health, migrations, backup,
   and core owner/staff journeys, then retain the old host and rollback image
   through the agreed acceptance period.

No production cleanup, disk shrink, plan change, DNS change, deployment, or
customer-data write was performed in this review.

[Akamai plan types]: https://techdocs.akamai.com/cloud-computing/docs/compute-instance-plan-types
[Akamai resize guidance]: https://techdocs.akamai.com/cloud-computing/docs/resize-a-compute-instance
