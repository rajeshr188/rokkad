---
status: reviewed-mail-and-headroom-slices-complete
owner: operations
updated: 2026-10-24
tags: [operations, backups, capacity, platform-mail, recovery]
related:
  - backup-health-20261021.md
  - platform-mail.md
  - ../plans/future-work.md
---

# Backup headroom and recovered mail-watchdog review

The owner directs proceeding with the recommended operational task after the
24 October future-work sync. The review inspects bounded storage/reference and
health evidence, then acknowledges the one verified recovered mail incident using
the existing operator procedure. It does not deploy the pending application,
apply migrations, change access/billing or initiate customer communications.
The earlier uncommitted planning edits remain intact.

## Mail incident and recovery

The sole sticky alert is `feedback.json`, recorded on **15 October at 07:31 IST**
for the platform-mail feedback service. Its journal records a systemd startup
timeout, followed by a successful scheduled feedback run in the next minute.
The current feedback/recovery startup limits are 90 seconds; dispatch has five
minutes. The underlying reason for that historical slow start is not established.
No timeout, resource, provider or sending configuration is changed.

Current dispatch, feedback and recovery executions return success/exit 0. A fresh
queue read through the worker's actual configuration uses the restricted runtime
role and a database-enforced read-only transaction. It finds zero due work, no
flags, no invalid queued sources and no truncated review. Existing delivered,
bounced and complaint history remains under the original reviewed-event baseline;
none is erased or implicitly acknowledged by moving this service alert.

After a second fresh preflight, preserve the original alert and bounded raw unit
journal in root-private incident storage:

```text
/var/lib/rokkad/platform-mail/incidents/20261024-feedback-20261015-timeout/
```

The incident contains the original `feedback.json`, original journal, reviewer/
reason, preflight and result metadata. Original alert SHA-256 is
`d05a137ddbdd716a6cd0d389b3f13751dbee39b9edff16fddb4e0c5708f2e385`.
Exact date/content/identity guards refuse a replacement failure, preserve the
original bytes and leave any new alert intact. Only this recovered alert is moved;
no bulk clear, delivery retry or baseline advance occurs.

At **12:39 IST**, the existing health-only service reports no flags and sends its
configured external heartbeat successfully. Independent read-only verification
at **12:40 IST** checks the original alert/journal hashes, zero active alerts,
health-service success/exit 0 and the sent heartbeat. The three live application
readers retain their accepted image/start times; all six original timers remain
active. Only the health service is invoked; no mail worker is restarted and no
email or WhatsApp message is created by the operator.

This closes the recovered-watchdog-incident slice of FW-014. First real customer
receipt delivery, broader email acceptance and separate SQS/DLQ administration
are not established by a healthy local queue. The existing monitor resumes its
ordinary configured heartbeat; sending scope and configuration remain unchanged.

## Capacity findings

The installed, unchanged backup checker returns **WARNING** only for free space
below the existing 8 GiB warning. Independent verification records **7.54 GiB
free**, above the 5 GiB stop and existing publication staging reserve. The latest
local point is 12:30 IST and recorded remote completion is 12:31 IST. The check
does not freshly hash dumps, download remote bytes or perform a restore.
An earlier inventory during the backup cycle observed 7.34 GiB; temporary staging
must remain part of the capacity budget.

| Recorded category | Size / count | Interpretation |
| --- | --- | --- |
| Deployment directory | 24.62 GiB | Includes the backup and recovery groups below; do not sum them twice |
| Local operational dumps | 44 copies / 4.90 GiB | Six recent points plus 38 protected points lacking retained remote coverage |
| Retired-rehearsal recovery directory | 4.29 GiB | Retained recovery/evidence group; size alone is not deletion eligibility |
| Loan-continuation recovery directory | 2.84 GiB | Retained source/recovery work, requiring its own dependency/custody review |
| Host logs | 4.36 GiB | Includes about 3.7 G reported by journald; not an automatic vacuum target |
| Application images | 123 | Conservative reference inventory protects 119; remaining four are tentative only |
| Build-cache accounting | 770.1 MB total; about 43.2 MB not shared | Not a guarantee of reclaimable bytes; no cache is pruned |

The latest combined retention result, at 12:31 IST, retains 44 of 45 local points
and 38 of 39 remote points, expiring one covered point on each side under the
existing policy. It explicitly protects 38 local uncovered points and records
remote-download/recovery acceptance. The older operational-only retention JSON
is a superseded 9 October checkpoint, not proof that the active retention job
has stopped. No backup or recovery evidence is removed by this review.

The image-reference review covers 66,835 bounded script/configuration/evidence
files, container references, effective mail units and bounded backup metadata.
Forty-four larger source/evidence JSON files are left uninspected; this is a
conservative diagnostic, not an approved deletion manifest. The four tentative
unreferenced image rows report only about **3.1 MB of image-unique bytes** despite
their large nominal sizes. Shared layers/build cache affect actual reclaim, so
those nominal sizes cannot justify a GiB-scale cleanup claim. Current, rollback,
pending-candidate and referenced recovery images remain protected.

## Later approved cleanup: 24 October, 15:08 IST

The owner reviews the folder explanation and explicitly approves deletion of only
the two verified unpacked copies. Fresh checks pass; cleanup reclaims about
2.09 GiB, retaining all five server/R2 recovery objects and parent-level evidence.
Independent acceptance confirms retained hashes, unchanged readers/timers, HTTPS
success, healthy mail heartbeat and backup health **OK** with **9.58 GiB free**.
The selected capacity-remediation slice is complete; broader growth/scheduling/
alert choices remain future work. The dated earlier findings below are preserved.
See the [approved execution record](redundant-recovery-copies-review-20261024.md).

## Earlier bounded artifact proposal

The owner proceeds with the next review. The [verified exact proposal](redundant-recovery-copies-review-20261024.md)
identifies two redundant unpacked rehearsal directories totaling about 2.09 GiB;
all files match retained archives, all five local/R2 recovery objects pass fresh
full-byte verification and no active-use reference is found. Removal still awaits
exact-scope approval; no archive, backup or unpacked copy has been deleted.

## Earlier review outcome and next boundary (superseded by approved cleanup above)

The mail incident is preserved and acknowledged, and monitoring is independently
verified healthy. Capacity investigation is complete; headroom remediation remains
FW-023. Generic image/cache pruning, deleting uncovered backups, shortening
retention or vacuuming journals without evidence preservation are not selected.

The next useful capacity action is a small, individually reviewed retirement
manifest for redundant local release/recovery copies that already have verified
independent recovery, preserving the current application, pending candidate,
rollback, retained off-host archives and incident evidence. Recheck actual custody,
references and recoverability before any removal. Additional capacity remains an
alternative if protected retention cannot sustain headroom. No deletion or
retention-policy change is performed or authorized by this outcome.

The pending lifecycle/density/staff release still needs explicit deployment
approval and fresh cutover capacity/backup checks. The current warning is not a
new stop threshold. No source/financial/custody corrections are performed.

Ignored local evidence: `.tmp/ops-review-20261024/` contains sanitized incident,
queue, storage/reference accounting, acknowledgement and independent verification
records. Raw original unit evidence stays in the root-private incident directory.
