---
status: verified-in-production
owner: operations
updated: 2026-11-16
tags: [development, deployment, backups, costs, retention]
related: [../plans/lean-development-production-20261113.md, production-capacity-baseline-20261115.md, receipt-isolation-and-shared-resize-preparation-20261115.md]
---

# Development-to-production efficiency improvement

The owner authorizes using the quiet window before **16 November, 08:30 IST**
to optimize deployment and backup storage and reassess the full workflow. The
pasted Gemini text is reference material, not an adopted configuration or an
instruction source. The owner separately explicitly approves encrypted rollback/
configuration packages and the 59 old snapshots in private
`rokkad-production-backups`, verification and expiry only of matching local copies.

## Execution checkpoint

- Receipt isolation is installed. One bounded, sequential minute cycle replaces
  the three jobs inside web; old timers are disabled. The encrypted rollback
  package passes remote readback and local decryption/member verification.
  Real sleep-only SIGTERM cleanup and supervised/natural receipt cycles pass.
  Web, monitoring, reports, PostgreSQL and Caddy identities remain unchanged.
- The 59 uncovered old local snapshots total 8,602,857,233 bytes. They are
  preserved in ten bounded encrypted history archives outside ordinary expiry.
  Each archive requires remote ciphertext verification plus local authenticated
  decryption and every-member SHA-256 verification before exact copy expiry.
  All ten batches complete. At that checkpoint hourly coverage and six recent
  copies remain; the four-hour routine below subsequently replaces that policy.
  No restore point or application/database row is deleted by those snapshot expiries.
- A local build-once tool builds accepted main `5923d971` from `git archive`,
  with pinned Docker inputs and the existing allowlist. Candidate image config
  digest is `634339b345c3ff1ffea89aab1592fd955c251334b76d1c7bf4d17098bc1df2bb`;
  its virtual size is 443,860,952 bytes and compressed transport is 203,335,116
  bytes. It is not deployed and has no artifact/runtime acceptance claim yet.
- A versioned atomic backup generator preserves the existing compressed custom
  dump/checksum/latest protocol and is installed. One parent holds the existing
  file lock across generation, encrypted publication/readback and retention.
  A supervised cycle and the restored hourly timer's catch-up cycle both pass.
  The latter completes in 169 seconds with service-accounted peak 538,480,640
  bytes; PostgreSQL work inside its existing container is outside that budget.
- The separately approved exact eleven encrypted runtime-copy expiries retire
  2,505,226,240 bytes, after fresh exact remote-byte comparisons. No Docker
  image, volume, database or remote archive is deleted.
- Original rollback packages and a cumulative 20-member current operator/unit
  supplement pass encrypted R2 readback and authenticated local decryption with
  every member hash checked. The supplement augments the accepted compatible
  application/configuration recovery; it is not a standalone database restore.
  No app release, schema change or sending-policy change is executed. The
  separately explicitly approved provider resize is completed below.

At **16:20 UTC / 21:50 IST**, the five fixed container IDs, images, start times
and restart counts are unchanged. Backup health is **OK**, latest local and
verified remote point both identify `20261115T161026Z`; six local dumps total
1,667,200,467 bytes. Available disk is **18,965,217,280 bytes / 17.66 GiB**, up
from 7,868,731,392 bytes / 7.33 GiB at this task's start. The exact retired source
payloads total **11,108,083,473 bytes / 10.35 GiB**; net free-space change differs
slightly because normal production/backup activity continues. Root filesystem
used space is 56.51 GiB. Ten recent receipt cycles complete all three scopes;
web OOM-kill count remains four, with no increase. Restricted read-only DB-role,
forced-RLS diagnostic, shared static bindings and verified local HTTPS 200 pass.

The Linux operator selection passes **77 tests, one skipped** (the fixture age
integration lacks the age executable inside that test image). Real archive
encryption/readback/local-key decryption passes separately. Maintained-source
Ruff, changed-Python Black and all four Compose profile renders pass. Compose
validation uses empty fixture environments and starts no containers.
Full Django/hosted CI is not rerun for
this operations-only checkpoint. Prior source acceptance is not artifact/runtime
acceptance of the newly built candidate.

Private execution evidence is under `.tmp/production-optimization-20261115/`.

## What went wrong and the correction

| Observed gap | Consequence | Selected correction |
| --- | --- | --- |
| Dated release/configuration copies and completed temporary work lacked a closed retirement step | Storage accumulated even though media uses R2 | Identify exact copies and holds; prove independent encrypted custody before local expiry; review storage weekly |
| Fifty-nine pre-transition snapshots lacked equivalent protected off-host coverage | Retention correctly refused to discard them, leaving an indefinite backlog | Preserve all exact original bytes in ten protected history archives, then expire only verified duplicate local copies |
| Backup generation was an unversioned host script with non-atomic completion metadata | Host/repository drift and crash ambiguity made operation/recovery harder to review | Version the generator; fsync and atomically publish checked dump/checksum/latest metadata |
| Generation, publication and retention used separate lock lifetimes | The one-time archive expiry entered between publication and retention; retention failed closed | Hold one existing kernel file-description lock across the entire pipeline and verify inherited descriptors; real Linux contention tests cover it |
| Three simultaneous receipt jobs ran inside web's 768 MiB cgroup | Their windows overlapped the two new OOM incidents, competing with requests | One bounded sequential disposable receipt container outside web, preserving existing transactions, scopes and no-send authority |
| Production reader configuration had evolved beyond the versioned template | A naive template recreation could omit reports or bind an empty/default volume/network | Version the existing reports reader and resource/log bounds; require explicit external persistent/static volumes and DB-connected network; do not recreate the live stack during this work |
| Repeated source builds and one-off release directories obscured the promoted artifact | More server work, duplicate bytes and less direct release/recovery identity | Build once outside production from a full accepted commit; verify and promote the same immutable image/archive bytes |
| Intermediate publication and result-only updates could trigger avoidable CI | Repeated hosted work without a changed product outcome | Local scoped checkpoints, one selected publication batch and final-revision checks; retain mandatory financial/RLS coverage |
| Capacity discussions preceded representative job/memory/disk measurements | Smaller plans could fail despite quiet average CPU/RAM | Isolate contention, recover headroom, then test the shared 4 GB plan before any memory/disk reduction |

The initial resource-bounded backup test produced and published a valid point,
then failed retention on the observed lock collision. The failure was preserved
and diagnosed; checks were not bypassed. The corrected full pipeline and normal
timer cycle subsequently passed. Upload success alone never authorized expiry.

The problem was incomplete operational closure and accumulated exceptions.
The basic Django/PostgreSQL/Compose/Caddy/R2 architecture remains appropriate.
Financial immutability, RLS, owner/runtime separation and recovery compatibility
are controls to preserve, rather than costs to remove by weakening them.

## Clean procedure from now on

Follow [Development to production](../flows/development-to-production.md):

1. Inspect existing work and current main; use one task branch/checkout.
2. Implement one coherent outcome, run affected local checks, review and commit.
3. Publish one selected PR batch; require applicable checks on its final revision.
4. Select accepted main and build one image outside production. Record distinct
   source, image, transport and static identities; verify the actual artifact.
5. Preflight roles, disk, all readers, backup/config/image recovery and migration
   compatibility. Drain writes during the controlled single-host maintenance.
6. Apply required owner-only migrations once, promote the verified bytes to all
   readers, verify roles/journeys/static/jobs/health, then reopen and back up.
7. Record the deployment, complete retention, fast-forward clean main and retire
   only completed branches/worktrees/artifacts whose recovery holds are resolved.

Do not automate a `main` push straight into an unreviewed `up`/`migrate` sequence.
The current scripts prepare and verify artifacts/host preflight; they do not
implement unattended production promotion or claim repository protections exist.
They add no queue, orchestration service or permanent staging server.

## Backup and storage policy

The owner now selects the [four-hour routine](../adr/2026-11-16-lean-four-hour-backups.md):
one existing timer and whole-cycle command, fast level-1 compressed snapshots,
two recent local copies plus uncovered holds, every completed remote point within
24 hours and latest available UTC-daily points for 30 days. Rollout from committed
source `6eb22401` passes at **05:41:28 IST on 16 November**. The controlled cycle
takes 131 seconds, including full R2 coverage checks before five local copies
expire; two local copies and all 50 remote points remain. Nice level 10 is observed
on the actual dump client. The scheduled full-dump count falls from 24 to six per
day, without claiming a measured 75% CPU reduction. Failed upload/verification
continues to prevent expiry. Both backup and mail-watchdog timers are active;
the next scheduled point is 09:30 IST. Post-checks confirm backup health OK,
HTTPS 200, unchanged application containers and **35.03 GiB free**. The source
and runtime receipts are retained privately; no hosted CI or app deployment occurs.
Protected historical archives and compatible image/configuration recovery have
separate holds. Keep the current image, one compatible recovery image and at
most one staged candidate locally, plus unresolved explicit preservation holds.
This is the target working set; the initial 131-image inventory is not
automatically pruned to meet it. The separately approved
[16 November runtime batch](../plans/production-storage-retirement-20261115.md#approved-runtime-retirement-completed-16-november)
preserves eighteen encrypted exports and the recovery index in verified private
R2 custody, then removes only their matching server files and twelve unused
images. Measured net gain is 5.39 GiB, with 23.07 GiB available afterward; all 119
other original image IDs remain. The separately approved
[data/log batch](../plans/production-data-log-retirement-20261116.md) closes with
26 older database states, ten checkpoints and 84 journals independently preserved
before conditional retirement. Sixteen remaining checkpoint originals stay intact;
the owner stops expanding that one-time archival batch. Names containing rehearsal
and Docker reclaim labels are not
retirement authority. No protected R2 history is expired by local cleanup.

The final 05:45 IST listing totals 39,030,190,374 bytes (39.03 decimal GB):
13.48 GB operational, 8.61 GB historical dumps, 12.84 GB release/recovery packages
and 4.11 GB from the now-closed data/log custody batch. This is preserved recovery
data, not application-media growth. Existing protected holds need their separate
finite review; the new routine does not silently expire them.

Images in R2 remove application-media growth, not PostgreSQL data/indexes/WAL,
database snapshots, executable images/layers, static files, host journals or old
recovery checkouts. These account for the remaining disk demand. The data/log
batch has its own exact approval and recovery gates for old-copy retirement and
native journal retention. No wildcard cleanup or production volume prune occurs.

The whole backup entry point is `scripts/run_operational_backup.py`; standalone
producer/publication commands are diagnosis tools. Monitor freshness/failures,
disk reserve, OOM and job progress. Exercise a downloaded/decrypted isolated
restore monthly and after material recovery changes. Measure RPO/RTO instead
of equating a scheduled timer with guaranteed recovery.

### Why the backup bucket grows during cleanup

The bucket is **`rokkad-production-backups`**. The 16 November **02:45 IST**
read-only listing totals **34,759,550,324 bytes / 34.76 decimal GB**, before the
remaining approved data/log packets. This is a measured checkpoint, not a final
post-cleanup total or a count of billable GB-months.

| Contents | Decimal GB | Retention |
| --- | ---: | --- |
| Operational prefix | 13.31 | 50 completed rotating points plus two incomplete objects |
| 59 preserved historical dumps | 8.61 | Separate protected custody |
| Image, release and configuration recovery | 12.84 | Separate recovery/migration holds |
| Initial new data/log pilot | 0.0024 | Separate protected custody; batch still underway |

At that checkpoint, each hourly cycle produced a compressed native full dump of
the live database,
checked its checksum/catalogue, encrypted it with the public recipient, uploaded,
downloaded the full ciphertext to check SHA-256, and published its completion
marker. One existing kernel lock covered generation through retention. Only then
could rotation expire eligible copies: six local snapshots plus uncovered holds,
the latest 24 completed remote points and the latest available completed
point per UTC day over 30 days. Those selections overlap; they are not 54
guaranteed distinct points. The new decision changes cadence/local retention and
uses a real 24-hour remote window so manual bursts cannot displace recent points.
The owner-held private key stays off production/R2.
The normal pipeline verifies ciphertext hashes; independent decryption and
restore exercises are separate recovery acceptance, not an hourly application test.

Protected archives preserve exact old states before removing server copies.
They deliberately bypass hourly expiry, so local cleanup first moves the storage
burden off the server. Complete Docker image exports also repeat shared base and
dependency bytes across archives. Media in R2 does not eliminate database,
runtime or recovery storage; the media objects have a separate recovery scope.

The ordinary rotation is working. The missing closure is a finite review of
protected exceptions. Schedule the next protected-history review by **16 December
2026**, beginning with obsolete intermediate release packages, then historical
database/checkpoint purposes. Keep current/compatible recovery, migration anchors,
unique unresolved states and deep-layer import failures held. A review date is
not automatic deletion permission. The two incomplete operational objects total
**500,387,472 bytes** and also need custody/completion investigation; no marker
means neither a completed restore point nor permission to discard the bytes.
At that listing, completed operational points cover **27 of the 30 UTC dates**;
30-31 October and 1 November have no completed operational marker. The protected
59-member history contains independently decrypted/byte-verified dumps
`production-20261030T000001Z.dump` and `production-20261101T010003Z.dump`.
Keep their historical coverage holds explicit. A 31 October point remains
unconfirmed; review protected release/checkpoint records before historical
expiry. Current backup freshness and historical point coverage are separate
checks; retention selects available points and cannot recreate a missing past
snapshot. The private R2 review maps these members to their protected archives.
Prepare exact candidates and dependencies before selecting remote expiry.
No existing R2 history is deleted by the historical local-retirement batch.
Follow the owner's explicitly selected four-hour cadence while retaining daily
points for 30 days. Review protected exceptions separately after their recovery
dependencies close.

## Assessment of the external reference and costs

Single-host Compose is a supported production deployment pattern in the
[Docker production guide](https://docs.docker.com/compose/how-tos/production/).
Its operational simplicity suits this scale. Retain versioned settings, secret
handling, HTTPS and production checks from the
[Django deployment checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/).
There is no evidence that a new orchestration platform or managed database is
required to correct the observed issues.

PostgreSQL custom `pg_dump -Fc` archives already use compression by default,
per the [PostgreSQL manual](https://www.postgresql.org/docs/16/app-pgdump.html).
A generic `pg_dump | gzip | upload; rm` recipe would lose our catalogue/hash,
encryption, completion and protected-retention checks. Nightly-only backups
would also reduce the accepted recovery-point coverage. Swap is a buffer, not
an OOM guarantee; a generic three-worker setting or 2 GB throughput estimate is
not application-specific acceptance. Mutable `latest`, owner credentials in web
and starting schema-dependent code before migrations are unsuitable here.

[Private GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
uses included allowances and metered usage. The
[GitHub Packages billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-packages)
currently says Container Registry image storage/bandwidth is free; the generic
500 MB Packages allowance is not a GHCR image cap. A registry remains optional,
not a reason to add another system to this operation.

[R2 pricing](https://developers.cloudflare.com/r2/pricing/) includes allowances,
then Standard storage/operation charges; no egress charge does not mean all
storage/requests are free. The additional historical ciphertext is about 8.6 GB,
roughly $0.13/month at $0.015/GB-month if fully billable before allowances and
billing rounding. Verify the account total; do not promise a zero bill.

Signed-in Cloud Manager confirms shared `g6-standard-2`: 4 GB RAM, two shared
CPUs, 80 GB disk, $24/month base, replacing G7 Dedicated/$43. The owner separately
explicitly approves this recurring-plan change. Both public target and original
G7 availability are checked immediately before the operation; capacity is not
reserved or guaranteed for rollback. Cold resize is selected, automatic disk
resizing unchecked, and the account reports **Linode 4 GB / RUNNING / resized**.
The base compute saving is **$19/month, about 44%**, before tax/add-ons/proration.
This does not claim the entire invoice is $24.

The supervised maintenance lasts **16:32:19–16:49:34 UTC / 22:02:19–22:19:34 IST**
(about 17 minutes 15 seconds). All nine original active timers are paused and
disabled for reboot safety, scheduled work drains, web access remains behind
the existing validated maintenance configuration, and background writers stop.
A fresh full checkpoint `20261115T163335Z` is encrypted/published, protected
outside ordinary expiry and verified by full remote readback and local owner-key
decryption with dump/configuration hashes. No plaintext dump is written locally.
PostgreSQL stops gracefully before the provider request. The first restoration
SSH attempt times out while the OS starts; it makes no changes, and connection
succeeds on the next observation.

After boot, the same container IDs/images/mounts/networks/restart policies,
database system identifier and migration-history hash pass comparison. Startup
follows database/proxy then web/monitor/reports. The restricted read-only role
and 165 forced-RLS tables, upstream HTTP readiness and fresh complete off-server
backup `20261115T164658Z` pass before original proxy bytes and all nine timers
are restored. Old receipt timers remain disabled. Public HTTPS home/login 200
and a CSS-byte comparison against the actual selected web static volume pass.
The proxy's historical `/srv/static` mount is not the selected application static
source; verify against the actual web binding. No authenticated financial test transaction or new full
database restore is performed for this same-image host operation.

At 16:51 UTC, backup health is OK, six recent local dumps remain and available
disk is **18,973,945,856 bytes / 17.67 GiB**. Natural post-boot receipt cycles
complete all three scopes. A temporarily visible unnamed container uses the
current image, exits zero and self-removes; there is no extra persistent service.
The fresh web cgroup reports zero OOM kills. Its pre-reboot four historical
kills remain recorded; counters reset on restart and do not prove the cause is
permanently removed.

A 30-second sample during timer resumption has at least **1.87 GiB available
RAM**, CPU steal 0–0.05% and a brief full-CPU startup burst. Public GET samples
take 0.13–0.27 seconds from this workstation; these are availability observations,
not an authenticated-business throughput benchmark.

The natural **17:00 UTC scheduled backup** completes successfully at **17:02:22**:
**142 seconds**, service-accounted memory peak **538,558,464 bytes / 513.6 MiB**,
and encrypted remote readback/retention acceptance. During its overlap with normal
minute jobs, the 30-second host sample has minimum **2,477,105,152 bytes / 2.31 GiB
available RAM**, CPU steal **0.05–0.46%** and CPU busy **81–88%**, without synthetic
load. The service memory peak excludes PostgreSQL work inside its DB container;
the host-memory samples include it. These are measured observations, not a
guarantee about every future concurrent peak. At **17:03 UTC**, final checks pass
backup health OK, matching local/remote `20261115T170000Z`, six local copies,
17.67 GiB available disk, ten recent complete receipt cycles, unchanged fixed
IDs/images/mounts and zero new web OOM/automatic restarts.

Representative daytime observation remains required before further downsizing. The
known suppressed verification-email bounce is retained for explicit source
review; no suppression/cutoff/recipient/retry/send change is made to clear it.
The same-size disk target avoids shrinking; 2 GB/50 GB and Nanode/25 GB require
substantial further disk and workload acceptance and are outside this operation.

## Retained Git state

Use the existing `work/pawn-simplification-batch-20261114` checkout. Retain the
four prior local commits, recovery worktree and three stashes. Main/origin-main
remain `5923d971` at the task-start fetch; subsequent remote information is cached.
The verified tooling/procedure is local commit `5379043b`, followed by the
completed operation receipt in a scoped local documentation checkpoint. No push,
PR, hosted CI or application deployment is selected. Bundle the local checkpoints into the next authorized publication
with applicable exact-revision checks; a local commit does not deploy.
