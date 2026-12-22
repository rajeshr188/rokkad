---
status: accepted
owner: operations
updated: 2026-12-22
tags: [backups, recovery, retention, costs]
---

# Backup cadence and verified retention overlap

The four-hour profile targets a recovery gap of about four hours for loan and
payment data. This changes the cadence and retention
values in the [independent recovery decision](2026-10-10-independent-encrypted-database-backups.md);
its encryption, key custody, compatible-image and verified-coverage gates remain.

Use the existing `scripts/run_operational_backup.py` entry point and one systemd
timer. Generate a consistent full native PostgreSQL custom dump every four hours:
00:00, 04:00, 08:00, 12:00, 16:00 and 20:00 UTC. Use gzip level 1 and `nice -n 10`
inside the DB container for the actual `pg_dump` process. The outer service CPU
limit does not cap work inside that container; PostgreSQL query work still shares
the live DB's resources. No extra backup server, queue or continuous WAL system.

## Phase 1A retention decision

Cadence and retention are separate. This update keeps the running schedule
and changes only rotation and verification. An existing host must use its own
schedule-aware health checks and runtime paths. Never replace them with a
different host profile during a retention change.

After encrypted upload and full byte verification, keep:

- Two recent local copies, retaining extra copies without verified retained R2 coverage.
- The three most recent verified remote points, including manual runs.
- The latest verified point for each of the last seven UTC dates, including
  today. Count shared points once.

The third remote point keeps the dump leaving the local pair recoverable
through the local expiry check. Keeping only two on each side can cause both
copies to become eligible on the same run. The local guard then protects the
dump indefinitely. Coverage requires an exact timestamp, length and digest
match, full encrypted readback and unchanged evidence before unlink. Stream
verification without a temporary download. Uncovered dumps stay protected
even after a missed run or failed upload. A separate archival decision is
required for any existing backlog.

Failed publication/verification stops expiry. Source identity, checksums, private
bucket/key separation, image/schema compatibility and the single whole-cycle
file lock remain. The retired standalone local-deletion CLI cannot bypass those
gates. The repository four-hour profile alerts on failed service work and treats
evidence older than five hours as stale.

Keep the current release and one tested compatible rollback bundle, with a matching
database checkpoint/configuration. Name and review exceptional migration/evidence
holds separately. Never expire existing protected history by a blanket age rule.
Exercise one downloaded/decrypted restore monthly and after material recovery
changes. Full restore of every routine point is not part of normal generation.

The publisher supports opt-in multipart upload through
`ROKKAD_BACKUP_STREAM_UPLOAD=1`. It encrypts before transmission, uploads one
8 MiB part at a time and confirms the source dump before completing the
object. Full checksum and size verification precedes the completion record.
The staged single-object path remains available by removing the opt-in.

The historical cleanup closes at 26 old DBs, ten checkpoints and 84 archived
journals independently preserved; sixteen remaining checkpoint originals stay
intact. Stop expanding that one-time archival batch. Its protected index and
remaining originals preserve unfinished progress while ordinary backups stay bounded.

The four-hour profile permits roughly four hours of recent work to be absent after a server loss
when scheduled backups are healthy. It reduces scheduled full dumps from 24 to
six per day. Rollout acceptance and measurements are recorded in [Status](../STATUS.md).
