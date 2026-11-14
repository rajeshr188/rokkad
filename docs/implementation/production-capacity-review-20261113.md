# Production capacity and low-residue deployment review (13 November 2026)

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
