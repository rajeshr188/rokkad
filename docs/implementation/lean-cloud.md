---
status: active
owner: operations
updated: 2026-12-26
tags: [capacity, recovery, monitoring]
---

# Lean cloud baseline and acceptance

## Installed evidence

Read-only SSH with existing host pins, 25 Dec 2026 23:29-23:35 UTC
(26 Dec IST). Remote main and installed image label match dc1813f9.
Local receipt 22a461a4 records the preceding manual range verification.
Neither that success nor earlier Nanode tests establish current capacity.
These are short samples plus existing counters and journals. No persistent
collector installed. No customer rows or secret values exported.

Host 1,967 MiB, 957 MiB available initially and 825 MiB on resample.
At resample 803 MiB cached, 119 MiB reclaimable slab, 244 MiB swap used.
Swap counters rose by 423 pages in and 11,333 out in about six minutes.
Kernel logged two Gunicorn and one PostgreSQL kills on 21-22 Dec, before
this application release. Current DB cgroup still has one kill. Do not
attribute these to a specific job without correlated traces.

| Service | RSS / PSS KiB, summed | cgroup current / peak / cap MiB | inactive file MiB |
| --- | ---: | ---: | ---: |
| Web master + worker | 294152 / 278125 | 306 / 330 / 330 | 29 |
| Reports | 74700 / 65399 | 69 / 170 / 245 | 0.7 |
| Monitoring | 158756 / 149344 | 150 / 164 / 200 | 0.5 |
| PostgreSQL | 235112 / 110935 | 388 / 470 / 470 | 134 |
| Caddy | 28052 / 28048 | 30 / 62 / 70 | 0.1 |

RSS double-counts shared pages. Peaks are not simultaneous. Web explicitly
passes --workers 1 despite WEB_CONCURRENCY=2. Compose resource defaults
differ. Report process had another 85 MiB proportional swap. Seven of nine
timers show the scheduled-jobs lock, including backup, storage, receipts and
mail. Health and disk checks are separate. Mail dispatch, feedback and
recovery use disposable containers. Persistent workers can overlap the lock.

PostgreSQL 16.15, database 2,639,797,271 bytes, shared buffers 96 MiB,
work memory 4 MiB, max 100 connections, only probe active in both samples.
9,790,730 block reads, 1,155,561,447 hits, 25,403,392 temp bytes and zero
deadlocks. No pg_stat_statements. The summary queue had 479,637 sequential
scans, zero recorded inserts and no live rows estimated. Workbook had
949,555 scans and one insert. Form E had 479,671 index scans. The latter
two report queues had zero pending, late and failed in the health sample.
No per-query timing or representative HTTP P95 was available. Two proxy
duration records cannot establish user latency.

Monitoring uses 10 per turn, 5 s busy and 300 s idle. Over 24 h, 2,032
logged workspace results selected 8,990 and returned 8,990 current, zero
reported errors. 916 nonempty turns took 2,560.3 s summed (3.51 loans/s
during those turns). Last four selected zero. Health showed no missing
scopes or errors. This does not prove universal coverage or backlog age.
41,118 snapshot updates in cumulative database statistics. The V14
currentness predicates and successful_due_at confirm daily invalidation.

Root 49 GiB, 17 GiB free, 64% used. Docker images 6.238 GB, volumes
5.42 GB, container layers 19.31 MB and current JSON logs about 13 MiB.
Five operational dumps occupied 2.3 GiB. Preserve all five for review.

## Recovery findings

Installed timer 08:00 and 16:00 UTC persistent, stale threshold 17 h.
Seven-day journal search found 19 finishes and seven failures including
manual activity. Last applied receipt at 10:00:12 UTC retained nine remote,
four local including two uncovered, and reported 3,200,393,384 orphan
bytes. The 16:00:06 local dump is 482,973,991 bytes. The service timed
out at 16:15 after streamed encryption/upload took 280.378 s and publication
readback started. Health reports timeout. No evidence of a verified 16:00
point. Earlier completions show 72.8-98.5 s stream, 31.4-38.2 s publication
readback, 49.7-50.3 s latest readback, 31-32 s per expiry readback when
needed and 763-812 MiB service peaks. Dump uses nice and custom -Z1.
Stage evidence combines encryption and upload. Cache can contribute to peaks.
The 15-minute unit budget still bounds all stages including retries.

Keep two recent local plus all uncovered and the remote latest three plus
seven UTC dates. At 0.483 GB per copy four additional weekly and twelve
monthly distinct points add about 7.73 GB before growth and overlap.
[Cloudflare Standard pricing](https://developers.cloudflare.com/r2/pricing/)
at $0.015 or $0.0185/GB-month implies roughly $0.12 or $0.14 monthly
before rounding, free allowance, operations, private media and taxes.
Confirm actual tariff. An extra 57 GETs per pass on this size is a
latency trade-off. Do not delete orphans or change retention on this estimate.

WAL archiving is off. 943,019,401 WAL bytes since 22 Dec 06:53 UTC,
about 0.256 GB/day or 1.8 GB/week raw at that mean. No change across
the short late-night samples. Segment switches, peaks, base copies,
restore time, archive gaps, timeline handling and stalled upload disk growth
remain untested. Keep full dumps. Require isolated point-in-time recovery
including a missing-segment failure before reconsidering WAL.
