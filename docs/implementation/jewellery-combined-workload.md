---
status: active
owner: project
updated: 2026-12-27
tags: [jewellery, performance, backup]
---

# Combined workload and recovery rehearsal

**Retain the 2 GB Linode.** The smaller database approached its 384 MiB cap.
No swap or OOM kill was seen, but these caps exclude operating system and other
service costs. Neither the real Linode nor a complete 1 GB Nanode was tested.
There is no evidence here for resizing production.

## Scope and reproducible inputs

The first two measurements used a development checkout between 6820b87b and
bd2fc65c on Docker Desktop (16 logical CPUs, about 7.57 GiB VM memory).
The Python image used a34bda7e dependencies and read-only development code.
One CPU per container, no additional swap. PostgreSQL 16 was isolated with no
published port. The app and one existing workbook worker shared a second cap.
A 2 GB budget used 768 MiB database and 896 MiB app. A 1 GB budget used 384
and 448 MiB. This leaves nominal allowances of 384 and 192 MiB respectively.
The two processes can run on different CPUs. The test exercises Django with an
authenticated WorkspaceClient and a restricted database login, excluding
proxy, network, a permanent worker pool, delivery services and other tenants.
Print evidence measures rendering. Device time belongs to owner acceptance.

1. Use disposable PostgreSQL and private media, the test settings and a
   dedicated runtime role without superuser or RLS bypass privileges. Start
   with the shared owner-copy fixture and a synthetic Workspace. Create a
   Party, actual pawn origination and 100 additional 64 KiB synthetic files.
   Bring the loan count to 501 via origination commands.
2. Call `seed_volume` in [the volume test](../../scripts/check_jewellery_volume.py)
   with 10,000 stock lots and 1,000 synthetic Parties. This bulk read fixture
   has 30,000 trade lines, 30,000 allocations and 60,000 documents. The rows
   represent query load. Test business correctness with posted cases in the
   [acceptance register](../plans/jewellery.csv).
3. After one cold read cycle, run 20 rounds of overview, stock, dues and a
   pawn detail page, purchase a uniquely tagged coin for ₹1,000, sell for
   ₹1,200, settle ₹1,200 to that sale and load the slip. Preview and commit
   each write with its token. Verify the sold coin, zero residual and exactly
   60 new documents per run. The smaller budget followed the larger, retaining
   the first 60 documents. Use nearest-rank p95. Clear Django's diagnostic SQL
   log per request to avoid truncation.
4. Queue the complete sales workbook, run one workbook pass in another
   process and repeat the read cycle until READY. Check the downloaded bytes.
   Then run a custom-format pg_dump while repeating reads. Bound workload
   by staggering export and backup. No new scheduler is implied. Sample
   cgroup memory and swap, PostgreSQL lock waits, database size, temporary
   bytes, deadlocks and openpyxl temporary file sizes. Record process high
   water RSS and cgroup peaks separately. Short spikes can escape sampling.

## Observations

Times below are ms. SQL counts are maxima per request for normal operations.

| Request | Queries | 2 GB p95 | 1 GB p95 |
| --- | ---: | ---: | ---: |
| Overview | 52 | 151 | 142 |
| Stock | 49 | 114 | 113 |
| Dues | 52 | 280 | 407 |
| Loan | 74 | 129 | 196 |
| Purchase review / save | 81 / 80 | 106 / 97 | 140 / 123 |
| Sale review / save | 83 / 82 | 119 / 101 | 168 / 155 |
| Receipt review / save | 80 / 79 | 121 / 103 | 115 / 118 |
| Slip | 60 | 126 | 103 |
| Dues during export | — | 492 | 401 |
| Dues during backup | — | 484 | 371 |

Cold overview took 5.81 and 5.96 seconds on the mounted development tree.
Treat this as a startup risk. The export had 31 and 30 read cycles, backup
only four and five. Backup p95 is the maximum for these small samples.
The first run exhausted the diagnostic SQL log during export. Exclude those
counts. The second run measured 52, 49, 52 and 74 for the four concurrent
read paths, with 41 for the download.

| Metric | 2 GB budget | 1 GB budget |
| --- | ---: | ---: |
| App cgroup peak, bytes | 305,270,784 | 297,967,616 |
| PostgreSQL sampled high, bytes | 536,887,296 | 396,046,336 |
| Web process peak RSS, KiB | 193,984 | 187,160 |
| Worker peak RSS, KiB | 186,944 | 179,992 |
| Sales lines | 20,020 | 20,040 |
| Worker / queue through download readiness, s | 14.14 / 23.43 | 12.37 / 21.61 |
| Download, ms | 41 | 39 |
| Excel / sampled temporary bytes | 1,232,875 / 16,855,681 | 1,234,163 / 16,855,163 |
| Database after run, bytes | 82,402,327 | 83,344,407 |
| PostgreSQL cumulative temp, bytes | 14,132,661 | 28,288,097 |
| Compressed dump, bytes | 6,737,155 | 7,293,212 |
| Dump duration, s | 1.60 | 1.59 |

The initial database was 81,239,063 bytes. Both runs together added
2,105,344 bytes including queued files. Media occupied 6,553,623 bytes.
Database size excludes server-wide WAL, container layers and log retention.
The development drive had about 13 GB free and Docker reported about 126 GB
logical space. These are different storage views. Provision separate capacity
for WAL, media, temporary output, backups and isolated restoration. Do not
extrapolate a retention period from two runs. RSS shares pages, and peaks
need not coincide. No sampled waiting lock, failed counter response, deadlock,
swap use, OOM kill or lost transaction was observed.

## Committed image follow-up

Image c7bcb696 ran the same 384/448 MiB profile against the retained
synthetic data, starting with 10,040 stock records and 60,120 documents.
Other isolated integration checks were active. The app code came from
the image, with local measurement and test support mounted. The cold
overview took 2.17 s. Across 20 warm cycles, p95 in ms was 169 overview,
155 stock, 577 dues, 164 loan detail, 140 purchase, 178 sale, 156 receipt
and 119 slip. Stock now used 50 queries. Other normal counts were unchanged.
The checks reconciled all 60 new documents. The register worker took
18.12 s with 26.05 s from enqueue through readiness for 20,060 sales.
The 1,217,899-byte workbook downloaded in 74 ms. Temporary sheet data
reached 17,483,356 bytes. Dues p95 was 581 ms across 23 export read cycles
and 565 ms across four backup read cycles.

Web and worker peak RSS were 188,004 and 180,964 KiB. App cgroup peak
was 313,720,832 bytes. PostgreSQL reached 399,572,992 bytes sampled,
about 381 MiB of 384 MiB. The database cgroup reported cumulative memory
limit pressure events. There was no swap, OOM kill, sampled waiting lock
or deadlock. Database size grew from 83,344,407 to 84,179,991 bytes with
14,177,240 additional PostgreSQL temp bytes. The 7,834,534-byte dump took
2.91 s. Two new template0 restores including independent media copies
took 13.34 and 13.53 s. Both matched all 165,483 rows in 247 tables and
101 private files. Neither had unvalidated constraints. Sixty samples
of locks for the destination databases found no waiting locks. Treat
these numbers as development measurements, with little database margin.

## Recovery and rollback

Restore the second dump twice into independent template0 databases using
pg_restore with a single transaction, with copied private media for each.
Measured restore times were 10.30 and 29.75 seconds. Compare source and both
restores using per-table row counts and SHA-256 over ordered JSONB rows, then
compare relative paths and SHA-256 for each media file. All 247 public
tables, 165,241 rows and 101 files matched in both restores. There were zero
unvalidated constraints. The source was quiescent for verification. The
synthetic media set was static during backup. This test covers database and
file recovery, separately from the compatible encrypted Workspace copy.
A live backup would require a coordinated media consistency boundary.

If recovery is needed, stop entry, retain the admitted data, queue state,
media and known compatible application version. Restore in isolation. Verify
relationships, identities, agreement terms, allocations, stock, dates,
documents and file hashes before an authorized cutover. Never reverse schema
over admitted evidence. A future machine trial must include the web server,
all resident workers, OS, cache, monitoring, storage growth and concurrent
traffic on the intended CPU and disk. Keep bulk work serial and check cold
start and sustained pressure there before any capacity decision.
