---
status: verified-partial
owner: operations
updated: 2026-11-16
tags: [storage, databases, journals, custody, recovery]
related: [production-storage-retirement-20261115.md, ../adr/2026-10-10-independent-encrypted-database-backups.md]
---

# Older database, checkpoint and journal custody

The owner selects the next review after the verified runtime cleanup. The
read-only audit freezes a concrete preservation / conditional-retirement scope.
The owner's subsequent **"approved,proceed"** explicitly approves the exact
encrypted archival, isolated recovery and conditional retirement below. Execution
stops at the owner's selected verified checkpoint below; the [current status](../STATUS.md)
supersedes the earlier audit-only checkpoint.
The application remains source `22bf77a2`/image `e4b32e6f2ee0` on the shared 4 GB
host. Use the existing task checkout; no hosted CI or app deployment is selected.

## Findings

### Owner-selected stop after verified partial execution

The owner asks for simpler, cost-effective backups and selects a four-hour
recovery gap. Stop expanding this historical archival batch. All 26 old databases,
ten of 26 selected checkpoints and all 84 journals have independent encrypted
custody and their required recovery/consistency checks. The other **16 checkpoint
originals remain unchanged**, verified by fingerprint and SHA-256. No weaker gate
is substituted for their proposed expiry.

The protected recovery index records 50 completed custody points, the full original
scope, remaining originals, password-free restoration metadata, acceptance receipts,
operator code and native journal configuration. Its 738,574-byte ciphertext passes
full remote readback and local owner-key/member verification. Completion:
`releases/v1/protected-data-log-custody-20261116/recovery-index/complete.json`.
The root archive operator refuses new captures through `policy-review.hold`.

At 05:03 IST, final custody checks retain the live/control/template DBs, 119 other
image IDs, 40 other original large files and the unchanged final migration anchor.
Measured net free-space gain is **11.01 GiB**, with **34.07 GiB available**. All
five production service identities remain unchanged. Native journal retention is
bounded at 1 GiB with existing forwarding. One 1,979,841-byte schema-only failed
pilot capture remains as an explicit small forensic hold. No protected R2 history
is expired. The temporary local verification container/volume and diagnostics
are removed. Further archive expiry requires a separately selected review.

Use the [simple normal backup policy](../adr/2026-11-16-lean-four-hour-backups.md)
for future operation; this one-time custody process is not a new routine service.

### Frozen audit findings before execution

Read-only database/file inventory completes **16 November 02:00 IST**. Journal
integrity and existing migration-anchor custody checks complete later in the same
audit. All 26 old database identities/owners/connection flags match the earlier
inventory. Each has zero sampled connections before/after, with no detected
current container/configuration/systemd reader, including connection URLs and
environment files. There are no prepared transactions, replication slots,
subscriptions, foreign tables, large objects or non-default tablespace relations.
The only installed database extension is `plpgsql 1.0`.

| Cohort | Databases | Allocated size | Evidence and disposition |
| --- | ---: | ---: | --- |
| Customer-data copies | 10 | 6,376,192,230 bytes | Loan/Party/Workspace rows remain, including distinct continuation and import-rehearsal progress. Preserve each state; counts alone cannot establish equivalence to another copy. |
| Empty core business tables | 15 | 407,725,401 bytes | No Workspace/Party/Loan rows. These include seed/metadata-bearing copies; one schema database has no rows in any inspected table. Still preserve schema, sequence state and metadata before retirement. |
| Small schema-test cohort | 1 | 30,129,175 bytes | One Workspace/Party and related user/setup rows. Its name does not establish that its contents are disposable. |

All eleven schema-test source suffixes resolve to Git commits retained by local
heads/tags. The twelve schema-named DBs are not twelve proven-empty databases.
Current operational backups dump only the live database and do not cover these
26 states. Preserve password-free role/restore metadata separately: PostgreSQL
[pg_dump backs up one database, not cluster-wide roles](https://www.postgresql.org/docs/16/app-pgdump.html).

The 27 existing checkpoints total 4,087,097,991 bytes. All have distinct SHA-256
hashes and readable PostgreSQL custom-format TOCs. None matches the sampled
59 protected historical dump members or prior sampled operational/readiness
dump records. TOC readability is not full restore acceptance.

The **13 November final quiesced migration checkpoint** is a separate known
protected object. Fresh full remote ciphertext readback matches its recorded
hash/size and the local dump hash. It still has an operator reference, and this
audit does not perform independent owner-key recovery of that exact point.
**Keep its 271,371,780-byte local file and protected R2 object.** Select the other
26 checkpoints, totaling **3,815,726,211 bytes / 3.55 GiB**, for new custody review.

Journals comprise 84 archived and two active files. All 84 archived files have
stable source fingerprints/SHA-256, `ARCHIVED` headers and passing native
`journalctl --verify` consistency checks. Their logical size is 4,638,900,224 bytes;
allocated size is **4,238,749,696 bytes / 3.95 GiB**. Native reader is systemd 259.
The first combined check times out after five minutes without a corruption
finding. Individually bounded checks then all pass, with saved per-file proofs.
This verifies internal consistency, not historical FSS authenticity.

Only `ForwardToSyslog=yes` is explicitly configured; no local journal size/age
override is found. Other large text/syslog/auth logs occupy about 369 MiB and
remain outside this batch. Preserve forwarding and its consumers.

## Frozen scope and owner approval

The exact source list is
`.tmp/production-data-log-custody-20261116/data-log-preservation-scope.private.json`:

```text
5e784204546bc3ab99e31a9f493f3349475dc5080bfa066a180970b4b7b69c27
```

It binds 26 database names/OIDs/owners and schema/migration identities, 26 dump
paths/fingerprints/hashes, 84 archived journal identities/hashes, eleven retained
source refs, the explicit migration-anchor hold and the proposed retention policy.
It allows a new hold only to narrow retirement, never substitute/add resources.

This is a **new customer-data and security/application-log archival scope** beyond
the earlier 59 snapshots and runtime exports. The owner explicitly approves:

- Encrypted consistent copies of the 26 old databases, the 26 selected checkpoint
  files, all 84 archived journals and password-free role/restore/proof metadata
  in existing private `rokkad-production-backups`, under
  `releases/v1/protected-data-log-custody-20261116/`, outside ordinary expiry.
- Downloading the encrypted packets for owner-key recovery and sequential isolated
  PostgreSQL 16 restore checks on the owner's workstation. No plaintext customer
  dump enters OneDrive. Use one temporary container/volume with no published ports,
  external network or application/provider processes, then remove only its data.
- Conditional exact retirement after acceptance, plus the journal policy below.
  Archival-only approval would retain originals and leave policy unchanged.

The private key stays local. Do not include role passwords, new app/environment
credential packets or additional datasets. Protected source/import/admission
files, all application images/volumes, current hourly retention and every existing
R2 restore point remain outside expiry. The original audit stopped before export;
subsequent execution uses this separately approved exact scope.

## Bounded execution after approval

1. Recheck fixed services, source identities, readers, connections and blockers.
   Capture one consistent compressed native dump at a time with the existing
   root-only backup path; keep schema, ownership, grants, RLS, triggers/functions,
   migration and sequence meaning. Do not change the scheduled live DB binding.
2. Reuse age and the dedicated bucket operator. Use bounded sequential packets,
   full byte hashes, conditional publication and complete markers. Coordinate
   generation with the existing backup lock, retain an 8 GiB staging reserve,
   yield to the live hourly cycle and never hold that lock across user waits or
   workstation transfers. No new scheduler/framework or permanent staging server.
3. Verify full remote ciphertext bytes, local owner-key authentication and every
   member hash. Pilot one schema-only copy before wider processing. Restore DB
   packets in isolated PostgreSQL; verify schema/owners/grants, RLS, table content
   and sequences against captured/fresh source fingerprints. Existing checkpoint
   dumps need their own complete restore acceptance. Keep incomplete cases.
4. Before any DB drop, safely guard the exact approved old DB against new readers,
   require no other connections and compare its current state to the accepted
   archive. Any new work/connection or identity mismatch means retain it and
   restore its original connection flags. Never terminate connections or force a
   drop. Exclude live production, `postgres` and templates by exact identity.
5. Expire selected checkpoint copies only with stable inode/size/mtime/hash,
   independent custody and fresh reference/open-handle checks. Do not delete a
   containing folder or the held final migration checkpoint.
6. Preserve all selected journals before adopting retention. Recheck fingerprints,
   protect active files and keep existing syslog forwarding. Save original
   configuration and validate continued logging/job progress after activation.
7. Persist per-item receipts, measure real disk gain, verify all exclusions and
   production/backup/receipt/role/OOM health, then checkpoint the result locally.
   A merge/pull is not deployment; no push or hosted CI is implied.

Native dump/reparse can move a `varchar[]`-to-`text[]` cast onto the individual
array literals. The verifier accepts only that exact lossless transformation,
after fresh raw source schema hashes match the captured hashes. Row contents,
sequence states and every other schema/grant comparison remain exact; final
guarded source checks still use the original captured fingerprints.

## Approved journal policy

Use one local `[Journal]` drop-in with **`SystemMaxUse=1G`**, **`SystemKeepFree=8G`**
and **`MaxRetentionSec=0`**. This selects size-based retention with no fixed-day
cutoff, not a promise of a particular number of retained days. Active journals
and file granularity can leave usage temporarily above the target. The
[journald limits](https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html)
and [vacuum semantics](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)
apply only to archived-file removal; do not erase active files to meet a number.

The versioned native drop-in is
[`70-rokkad-retention.conf`](../../deploy/systemd/journald.conf.d/70-rokkad-retention.conf),
installed at `/etc/systemd/journald.conf.d/70-rokkad-retention.conf`. Preserve
existing forwarding/other settings. On a host with historical logs, complete
their selected custody gates before installing or lowering limits. Rollback
removes only this added drop-in and reloads the native service; it does not
recover already expired logs, whose encrypted custody remains required.

Observed systemd 259 supports native HUP configuration reload (introduced in 258),
as documented for [journald](https://www.freedesktop.org/software/systemd/man/latest/systemd-journald.service.html).
Activate only after protected-custody acceptance; lowering a cap can itself expire
history. Do not restart application/database containers or change mail/send state.
The combined candidate benefit is roughly **12–13 GiB**, subject to recovery holds,
new temporary packets and ordinary activity. Measure actual gain after execution.

## Evidence and Git handoff

Private evidence is under `.tmp/production-data-log-custody-20261116/`; resumable
journal proofs also remain root-only under
`/var/lib/rokkad/operations/data-log-custody-audit-20261116/`. The inventory/scope
are frozen. Do not rerun them into different resources or label audit as expiry.

At **02:22 IST**, verified HTTPS 200, restricted read-only role, backup health OK,
matching local/remote `20261115T200003Z`, eleven recent receipt cycles, unchanged
five fixed services and zero new web OOM kills pass. Available disk remains about
23.06 GiB. No user data, logging configuration or application/schema is changed.
Retain nine prior local commits, the recovery checkout and three stashes. Keep
this audit as one scoped local documentation checkpoint, with no push/PR/CI;
bundle selected operator/docs work in one reviewed publication later. The separate
artifact-tool portability gate still precedes any future application promotion.
