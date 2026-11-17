---
status: implemented-local
owner: project
updated: 2026-11-17
tags: [cleanup, backups, retention, loans, policies]
related: [local-environment-and-2gb-capacity-review-20261117.md, ../adr/2026-11-16-lean-four-hour-backups.md, ../plans/active.md]
---

# Local cleanup, backup retention and policy readiness

## Exact local classification

A bounded metadata-only scan does not follow symlinks or read file contents. It
finds:

| Root | Bytes | Files | Disposition |
| --- | ---: | ---: | --- |
| `.tmp` | 15,676,842,345 | 252,202 | Mixed release/recovery packages, test dependencies and private evidence; classify by dated task before expiry. |
| `outputs` | 4,042,256,347 | 5,528 | Dominated by source/import/archive reviews and customer-data-derived evidence; retain pending exact custody review. |

The largest `.tmp` owners are the 13 November release readiness/recovery work,
older release packages, encrypted runtime artifacts and dependency/source trees.
The largest `outputs` owners are September Linode/source review, reviewed import
packages and closed-archive previews. Neither age nor an ignored Git status proves
these disposable. Current release/recovery folders, port-8003 review files, source
custody and customer-derived outputs remain protected.

Docker reports 231 unique images: 93 Rokkad-labelled, 85 other-project, 11 shared
base and 42 untagged/unknown. The BuildKit inventory contains 880 reclaimable
records and 37.94 GB of logical cache descriptions, dominated by repeat Python
dependency layers (19.31 GB) and source contexts (15.11 GB). Docker's physical
summary says only 6.04 GB is reclaimable. Logical family totals share layers and
must not be presented as disk that a prune will free. The engine is shared with
other projects, so no global cache/image prune is selected.

The first cleanup proposal is therefore conservative:

1. Keep current release/recovery and both local environments.
2. Keep all `outputs` source/customer cohorts until their independent custody is
   proven; do not optimize them as generated screenshots.
3. Reconcile the post-audit Rokkad image additions with the existing custody
   manifest before another exact image batch.
4. Select an age-bounded BuildKit cache batch only when other projects can accept
   a rebuild. Its maximum current physical benefit is 6.04 GB, not 37.94 GB.
5. Review older dated release packages against their encrypted R2/source records;
   expire exact payloads, never whole task directories.

No local file, cache, image, container, volume, branch, worktree or stash is
removed by this classification.

## Backup and retention assessment

The installed timer is enabled and runs one full native dump at 00:00, 04:00,
08:00, 12:00, 16:00 and 20:00 UTC. The latest ordinary cycle runs from 08:00:03
to 08:02:13 UTC, succeeds, consumes about 16.47 host-service CPU seconds and peaks
at 538,423,296 bytes of service memory. This CPU figure does not include all
PostgreSQL work performed inside the database container. Gzip level 1 and
`nice -n 10` keep compression and client priority lean; the database still shares
live CPU and I/O for roughly 130 seconds per cycle.

Local operational dumps occupy 1,068,200,412 bytes across three points. The
09:04 and 09:11 UTC release points have verified R2 completion. The 09:01 UTC
quiesced pre-switch point is the single uncovered protected copy created during
the deliberately refused publication sequence. The automatic policy correctly
retains it instead of deleting evidence after a failed publication. Once release
observation/recovery custody closes, it is an exact 356 MB-class manual expiry
candidate; do not weaken the general uncovered-copy guard to remove it.

Before orphan cleanup, the private operational R2 prefix contained 68 objects
using 9,369,482,640 bytes, including 33 completed recovery points. All 33 are
currently retained by the
24-hour recent window plus latest UTC-daily selection. As time advances, recent
manual/release points leave the 24-hour window; the routine converges toward the
latest point per UTC day for 30 days plus the current 24-hour points. R2 storage
does not consume Linode disk and causes no production CPU use after upload.

A bucket-wide metadata and completion-record audit found 347 objects using
34,920,390,966 bytes: 9,369,482,640 operational bytes and 25,550,908,326
release/history bytes. Exactly two operational ciphertext uploads, dated 29
October and 13 November, had no completion marker and were therefore not valid
restore points or eligible for automatic expiry. The owner approved their exact
immutable manifest (`89d461c69a721211350c7240e6159d27965c0d54a380cb43c9d4e7bcdd7b531b`).
Live key, size, ETag, list timestamp, missing-marker and all-marker-reference
checks passed before deletion; both objects were then verified absent.

The operation removed 500,387,472 bytes. The post-operation bucket contains 345
objects using 34,420,003,494 bytes. Operational storage is 8,869,095,168 bytes
across 66 objects; all 33 completed operational recovery points and all 133
bucket completion markers remain. The 279-object, 25,550,908,326-byte
release/history cohort is unchanged. Backup health remains OK and the four-hour
timer remains enabled. The ten protected historical bundles use about 8.01 GiB
and preserve 59 retired server snapshots; they are a review cohort, not an
orphan cohort, and were not deleted.

Keep the current policy:

- four-hour RPO and six dumps per day;
- two covered local copies plus uncovered holds;
- all completed points for 24 hours and the latest UTC-daily point for 30 days;
- full remote byte verification, current recovery acceptance and monthly sampled
  restore.

Reducing the cadence would save little steady disk because local copies are
count-bounded, but would increase accepted data loss. More aggressive remote
retention would save R2 storage, not server disk or CPU. The useful next storage
gain is the exact failed 09:01 point after its release hold ends, followed by
older deployment packages/databases already identified in the production storage
plan. Backup health is currently OK with no issues.

For future efficiency, teach the retention finisher to report old unmarked
operational uploads as a health issue and produce an exact candidate manifest;
do not grant it automatic deletion authority. Review protected historical and
release custody by named recovery purpose and review date. Never apply a
bucket-wide age rule to `releases/v1/`, because those objects include the only
off-server custody for server-retired databases, runtime images, configuration
and selected journal evidence.

That reporting change is now implemented locally. The retention worker records
the count, bytes and private audit keys for schema-valid operational ciphertext
without a sibling completion marker. The credential-free health reader consumes
only the count and bytes from local retention evidence and raises a warning when
review is needed. It neither contacts R2 nor deletes an orphan. Thirty Linux
host-operator tests pass. Production rollout must install the retention worker
first, let one ordinary scheduled cycle write the extended evidence, and only
then install the stricter health reader; this avoids an extra dump and avoids a
false alert from old evidence.

Metadata-only review of the ten protected historical manifests confirms 59
unique snapshots with no duplicate dump hashes, spanning 25 September through 1
November. The storage is not evenly distributed: 22 points are from 9 October
and 16 from 25 October. The encrypted payloads were not downloaded. Because each
of the ten ciphertext bundles contains multiple snapshots, individual old points
cannot be removed in place. A smaller policy requires selecting daily and named
release/migration anchors, creating newly encrypted replacement bundles, proving
an isolated restore, and only then retiring exact superseded bundles. Until that
replacement custody exists, the current 8.01 GiB historical cohort remains.

## Prospective policy-readiness consolidation

`pawn_valuation_readiness` previously caught every `ValueError` and replaced the
canonical resolver's useful scope/date/metal message with a generic “Economic
Setup” instruction. It now catches only `PawnEconomicPolicyError`, presents the
resolver's exact guidance, and labels the existing destination **Lending rules**.

This is presentation consolidation, not another resolver. Optional direct-entry
layout hints continue to suppress missing-policy errors because they do not own
validation. Completed-paper admission retains its structured historical issues and
actual-term exceptions. Monitoring retains its independent current-risk policy.
No financial policy, precedence, default, writer, signature, loan or database row
changes.

Focused readiness tests pass, followed by 45 combined readiness, paper-entry and
monitoring boundary tests. The disposable test database is removed. Ruff and
Black checks cover the changed Python files; documentation and repository checks
remain required at the commit checkpoint.
