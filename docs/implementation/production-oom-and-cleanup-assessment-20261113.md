---
status: scoped-actions-executed-and-accepted
owner: operations
updated: 2026-11-13
tags: [production, capacity, oom, recovery, cleanup]
related: [production-capacity-review-20261113.md, origination-upgrade-recovery-rehearsal-20261113.md, ../plans/lean-development-production-20261113.md]
---

# Production OOM diagnosis and protected cleanup assessment

## Approved execution and acceptance

After the user explicitly approved the two prepared actions, the inventory
runner was installed and exactly four local duplicate archives were expired.
Final acceptance completed at 11:10:36 UTC (16:40:36 IST) on 13 November.
Production remains on `rokkad:rc-20261102-ce1c552c`; no application promotion,
database migration/drop, image/volume prune or resize occurred.

| Check | Accepted result |
| --- | --- |
| Inventory service | Only `ExecStart` changed to `/usr/bin/python3 /etc/rokkad/run-storage-inventory.py --actor-id 9` |
| Isolation | Disposable container, 512 MiB memory and total memory+swap limit, 0.5 CPU, 128 PIDs, read-only filesystem/configuration mounts, separate web cgroup |
| Reader identity | Same immutable live image, restricted runtime environment, actor 9, network and configuration; existing startup/schema guard retained |
| Schedule | Timer file unchanged and active; next scheduled run 13 November 21:45 UTC with existing timer delay |
| Cancellation | Installed runner received SIGTERM during a sleep-only disposable job; container removed; zero database commands |
| Actual inventory | Service exited 0, 11:07:51–11:08:53 UTC; run 49 `complete`, 11:08:17–11:08:52 UTC |
| Runtime role | `rokkad_prod_runtime`; neither superuser nor BYPASSRLS |
| Live services | Web, monitoring, reports, PostgreSQL and Caddy container IDs, images, start times and restart counts unchanged |
| Web OOM | Cumulative kills 15 before and after; no new event during acceptance |
| Local expiry | Exactly the four archive names below; 2,299,195,392 allocated bytes (2.1413 GiB) expired |
| Actual disk gain | 2,299,179,008 bytes at the immediate before/after check; concurrent host writes explain the small allocation difference |
| Final free space | 9,769,152,512 bytes (9.098 GiB), increased from about 6.96 GiB immediately before expiry |
| Recovery copies | All five retained R2 objects fully re-read/hash-checked before expiry and conditionally HEAD-checked immediately before and after; manifest and every other local sibling unchanged |
| Public site / backup health | Verified HTTPS 200; backup health `OK`, exit 0, no issues; local 11:00 and remote evidence 11:01:33 UTC |

The successful run proves this observed workload fits its enforced limit; it
does not establish a future peak workload budget. One in-flight sample measured
about 129 MiB in the separate cgroup, with no job OOM, but the completed
container was automatically removed before a final peak was collected.
Do not present that sample as the whole-run peak. Seven historical web kills
remain unattributed. The two old interrupted inventory headers remain unchanged.

### Configuration recovery and reversal

The exact helper, new service, unchanged timer, original service and manifest
were packaged with the existing age recipient in private
`rokkad-production-backups`, under `releases/v1/` for the live image. The
encrypted object was downloaded, SHA-256 checked and decrypted locally using
the existing private key; every member hash passed. No private key was placed
on production. This release supplement is outside ordinary hourly expiry;
the hourly backup's normal configuration allowlist does not include these files.

- Helper SHA-256: `a60aa5d6903bfc53977be59545cba70a9b5b2a28ca3408339dd93b206986dce7`.
- New service SHA-256: `efe222b1e4c7cd7174a7d36add2679a79454ddef6f3e458c90d073faa6a16736`.
- Original service SHA-256: `5ed72d89f11b1fd6262787f2bb5e56109ab2959c471a29c0ed9656b472cf9669`.
- Encrypted package SHA-256: `fa26c3dc7ae0b31eeb218aa1cd363ecc06dae14b73bc542db7ae5e892959c4dc`.

Exact object key/member hashes and local decryption acceptance are in ignored
`.tmp/production-capacity-20261113/runner-recovery-accepted.private.json`.
The root-only host audit is
`/var/lib/rokkad/operations/inventory-runner-20261113/`; it retains the original
service/timer, install receipt, cancellation result and real-run acceptance.
Restore this supplement alongside the matching runtime configuration when
recovering the host. Keep this reader on the release inventory: it derives its
image and environment from the live web container, so the next release must
revalidate its command and compatible schema.

If the runner needs reversal, first stop its service and verify its labeled
disposable container is gone; restore the audited original service and reload
systemd. Leave the timer unchanged. This returns inventory to the web cgroup
and reintroduces the known contention risk, so diagnose before doing so.
Deleted local archive copies can be retrieved from their retained R2 objects;
verify size/SHA-256 against the local manifest before using them.

The separate root-only expiry audit is
`/var/lib/rokkad/operations/archive-copy-expiry-20261113/`. It records fresh
full-byte verification, conditional remote identity checks, exact inode/use
checks, a fsynced per-file unlink journal and measured disk gain. Deletion used
four exact names relative to the verified parent directory descriptor; no
recursive or wildcard removal occurred. No remote recovery object or retention
policy changed, and the 59 uncovered operational backup points remain protected.

The sections below retain the assessment that led to this approval.

## Production roles corrected

Endpoint tracing corrects the earlier 13 November assumption that two
rehearsal-named containers formed a separate disposable environment:

- `rokkad-rehearsal-db-db-1` serves the live production database. Its volume
  must remain protected. The live application connects to its `db` alias.
- `rokkad-hosted-rehearsal-proxy-1` is the host-network Caddy process listening
  on ports 80/443 and serving `rokkad.com`. Its historical name does not make it
  an obsolete proxy. Local HTTPS with certificate verification returns 200.
- The [September retirement record](rehearsal-retirement-20260930.md) already
  distinguishes the removed rehearsal web/importer from the shared live
  PostgreSQL/proxy. These two running containers were retained deliberately.

PostgreSQL 16.15 currently contains 28 databases: the live database is about
1.840 GiB, `postgres` is the control database, and 26 other database copies
occupy about 6.346 GiB logically. The latter had no connections at the snapshot;
that observation is insufficient to authorize deletion. WAL is about 80 MiB,
so the large data volume is principally databases rather than retained WAL.

The next database cleanup must identify and preserve individual obsolete
copies. Do not stop this PostgreSQL container, remove its whole volume, or
retire the live Caddy process as a rehearsal cleanup.

## OOM evidence and its limits

Kernel records identify all 15 observed kills inside the web container's
768 MiB cgroup. Gunicorn workers were killed while the container remained
running and its Docker restart count stayed zero.

Before this change, `rokkad-storage-inventory.service` executed
`docker exec rokkad-production-web-1 ... reconcile_storage --actor-id 9`.
This puts the daily reconciliation process inside the same memory budget as
the web workers. Eight of the 15 kills fall within five recorded inventory
service windows. Two of the eight daily service runs examined exited with
status 137; other inventory runs completed after web workers were killed.
Two inventory headers remain `running` from the interrupted runs; this
assessment does not rewrite them.

Seven kills occurred outside those scheduled service windows. Their specific
request/operator command remains unattributed. One involved a Python process
with about 592 MiB anonymous RSS. Do not claim that isolating the daily job
resolves every incident.

The service has completed inventory successfully as recently as 13 November
at 03:18 IST. A 40-second sample found no new OOM kill, web cgroup usage between
337.7 and 481.0 MiB, and 53.6% average CPU use across two CPUs. It observed 53
pages swapped in and none swapped out. Host available memory remained much
larger than the web's cap. These are current observations, not a peak-load
acceptance or a memory-leak diagnosis. The 15 cumulative kills alone do not
establish that the entire 4 GiB host is undersized.

Worker-log coverage was checked separately: 7,071 timestamped lines span the
current container's lifetime. The available evidence establishes worker
replacement and the inventory overlap, without proving the routes responsible
for the other seven kills. No synthetic load or large capacity suite was run.

## Inventory isolation proposal before approval

A proposed host runner and a one-line service change are retained under
`.tmp/production-capacity-20261113/proposed/`. They were initially uninstalled;
the approved installation and acceptance are recorded above.

The proposal retains actor 9, the existing timer, timeout, installed application
image, effective restricted runtime environment, network and configuration.
It runs reconciliation in its own disposable container with an initial
512 MiB cap, no additional swap, half a CPU, bounded PIDs and read-only
filesystem/mounts. It uses the existing runtime startup/schema guard to enforce
the restricted database role before running the command.
Credentials are supplied through standard input instead of command arguments
or a temporary environment file. A stopped/replaced reader, migration
credentials/settings, privileged container or unexpected mount fails
the metadata preflight.

Local boundary checks and a check-only run against the actual production
configuration passed. The existing service definition and its SHA-256 are
preserved for drift detection and reversal. The helper's cancellation path and
an actual reconciler run were required for acceptance. Those checks and
configuration recovery are now accepted as recorded above. The cap remains
containment rather than a proven future workload budget; complete peak
measurement and broader OOM diagnosis before sizing down.

## Storage and protection inventory

The later snapshot has approximately 6.971 GiB available, below the existing
8 GiB warning and above the 5 GiB stop threshold. Backup health reports WARNING
only for disk space; latest local/remote completion evidence is current. This
does not constitute a new full-byte verification of the operational backup.

The read-only reference inventory covers all running/stopped containers, 164
configuration/helper files and 1,850 historical JSON metadata files. It
conservatively protects 122 of 129 images through runtime/configuration or
historical recovery references. Four application images have no reference in
that reviewed set, but their reported unique data totals only about 3 MB.
They are not selected for the first cleanup batch. Historical references can
be preserved off-host before reviewing local executable copies for expiry;
they are not permission to discard the only recoverable image.

There are 39 skipped large/symlink/unreadable metadata entries, including
private customer-derived manifests. Their bodies were not copied or scanned
indiscriminately. Image/large-directory deletion remains subject to those
coverage limits and an exact final preflight. No broad image/cache/volume prune
is selected. A bounded `/var/lib/containerd` allocation walk timed out;
Docker's image accounting is not presented as exact filesystem reclaim.

Current operational retention protects 59 local dumps without coverage in the
retained remote set. Keep those points and the latest covered copies. The
backup directory uses about 10.12 GiB. Journald uses about 4.00 GiB and remains
subject to its evidence-retention decision. Neither is included below.

## First exact local-copy expiry scope (now executed)

These files are old recovery packages for the two retired September rehearsal
environments, including their historical databases, media, configuration and
runtime images. They are earlier work; expiring their server copies preserves
that work in its existing private R2 recovery objects.

Parent directory:
`/home/rokkad/deploy/cutover-20260924/rehearsal-recovery-20260930/`.

| Exact local file | Content bytes | Allocated bytes |
| --- | ---: | ---: |
| `baseline-recovery.tar.gz` | 872,913,844 | 872,919,040 |
| `hosted-recovery.tar.gz` | 874,503,471 | 874,508,288 |
| `recovery-runtime-images.tar.gz` | 533,922,263 | 533,929,984 |
| `recovery-support.tar.gz` | 17,834,074 | 17,838,080 |
| Total | 2,299,173,652 | 2,299,195,392 |

All four local files and `recovery-manifest.json` were freshly rehashed. All
five existing private R2 objects were fully streamed and checked against their
recorded SHA-256/size with conditional reads. No object was uploaded, replaced
or deleted, and no archive body was copied into the local synced repository.
Verification ran in a separate 256 MiB container; that container was removed.
All five long-running production services retained their identities/start times.

The four proposed files are regular, singly linked, stable, not mounted and
have no open file handles. Exact identities and hashes are retained in the
private proposal. Keep the small local recovery manifest and every other
sibling, together with all five R2 objects under the existing no-expiry hold.
Future restoration would retrieve the preserved objects from private R2.

This proposal expires only the four local duplicate archive files. It does not
drop a database, remove a volume/image, delete current media/operational dumps,
or remove the parent directory. Expected allocated recovery is about 2.1413 GiB,
which would bring the snapshot's free space to roughly 9.1 GiB before normal
concurrent usage. Measure actual free space after any authorized expiry.

The previous October approval covered the already-removed unpacked directories.
It was not reused for these four files. The user separately approved this exact
local-copy scope, and its execution is recorded above.

## Result and next action

The isolated inventory runner and exact local archive-copy expiry are accepted.
These steps remove the scheduled inventory workload from the web's memory
budget and restore deployment headroom. Keep the existing server size through the application
release. Continue diagnosis of the other seven incidents before capacity
reduction, and separately review the 26 database copies and historical images
for off-host preservation and local expiry.

Next complete hosted recovery-source checks, off-host custody for the tested
candidate and compatible recovery images, and release configuration/current
backup acceptance. Recheck schema, affected Workspace defaults and every
reader at the eventual coordinated switch. The application remains unchanged
on production; this approval is not permission to deploy or to delete another
batch of artifacts. Private operation scripts/receipts remain under ignored
`.tmp/production-capacity-20261113/`. Main remains `22bf77a2`; existing local
changes and worktrees are preserved. No full application suite or hosted CI
was needed for this operator-only change; local boundary checks, installed
cancellation, actual production inventory and independent acceptance passed.
Documentation validation passes for 3,249 local links in 946 files, with no
scoped tracked-document whitespace errors. Existing unrelated documentation
changes remain unstaged and preserved.
