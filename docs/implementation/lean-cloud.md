---
status: active
owner: operations
updated: 2026-12-27
tags: [capacity, recovery, monitoring]
---

# Lean cloud baseline and acceptance

## Installed evidence on 25 December UTC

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

A second read-only sample at 00:48 UTC on 26 Dec still found a failed
backup service, last exit 16:15 UTC and next run 08:00 UTC. WAL bytes
were unchanged and only the database probe was connected. Available RAM
was 1,111,140 KiB, free swap 134,428 KiB. The web, reports, monitoring and
database cgroups held about 67, 131, 96 and 14 MiB of swap respectively.
No new cgroup OOM kill observed. Low resident memory during quiet hours
can mask pages that need to return when staff resume work.

At 01:31 UTC the same timeout and next run remained in systemd. The
existing health receipt showed zero missing scopes, monitor errors,
pending, late and failed report or export jobs. Available memory was
1,111,328 KiB, free swap 134,940 KiB and disk free 17,246 MiB.

### External observation

The operator-side collector started at 01:37 UTC, 26 December, for up
to seven days. It uses the existing pinned SSH destination and reads
aggregate counters over stdin. No installation, timer, customer query,
application change or output file on the host. A local process holds
the reviewed code and writes JSON lines to the ignored task directory.
Retain this checkout through 2 January 2027 while sampling. It will not
survive a local reboot. The 5-minute interval may miss spikes. Missing
observations, cumulative counters and health receipt age need review.

For this capture run the local summary from the task checkout.

```
python scripts/sample_host_capacity.py --summary .tmp/lean-capacity-20261226-week.jsonl
```

For a single future sample use `python scripts/sample_host_capacity.py
--ssh OPERATOR_ALIAS`. Add `--week` with stdout redirected to a new
private local JSONL file only for another scheduled observation. Avoid
duplicate observers. The cap is 2,016 attempts, each limited to 45 s.
Use the existing pinned host. Confirm container names on a different
deployment. The observer reads cgroup v2 CPU, memory, swap and OOM,
host disk, swap counters, worker and backup health and PostgreSQL aggregate
statistics under read-only settings with a two-second statement timeout.
RSS, PSS and proportional swap are KiB, hourly. Other cgroup and disk
sizes are bytes. Database connections include the probe. A healthy backup
receipt contains the remote evidence timestamp. The source recovery age
still requires the verified manifest. A timeout supplies no such proof.

The first successful scheduled reading found 46.02% RAM available and
34.63% disk free. Reports had 17,589 KiB PSS plus 134,632 KiB SwapPss.
The DB retained its historical OOM count. Only differences within a boot
or valid WAL statistics interval count toward the run. Six tests cover
redaction, parsing, missed intervals, resets and bounded scheduling.
The first attempted launch hit Python 3.12 syntax incompatibility after
3.14 formatting. It was stopped and replaced. Keep the host probe usable
on Python 3.12. Scheduled sampling does not collect request logs, prove
latency or determine actual exception queue age.

The first eight scheduled observations spanned 01:37-02:12 UTC on
26 December. The longest interval was 301 seconds. All eight reported
backup timeout. The minimum available RAM and free disk were 46.02% and
34.63%. No incremental host OOM kill, WAL byte change or swap-out was
observed. The swap-in counter grew by 90 pages. This quiet window does
not represent trading or backup demand.

Through 03:52 UTC, 15 observations included a 4,424-second gap. The
minimum available RAM and free disk were 45.71% and 34.61%. PostgreSQL
peaked at two connections including the observer. Host swap-in and
swap-out increased by 1,143 and 451 pages. No additional host OOM kill
or WAL growth appeared. All 15 backup readings still showed timeout.
Monitoring receipts were at most 295 seconds old and queue receipts
116 seconds old. None showed missing coverage, errors or queued work.
Cumulative changes span gaps when counters remain valid. Peaks cannot
describe activity during a gap.

Through 07:57 UTC, 64 samples included the same gap and no failed
connections. No additional host OOM kill was recorded. Minimum available
RAM and free disk were 40.48% and 33.55%. Swap-in and swap-out increased
by 4,832 and 10,819 pages. PostgreSQL peaked at two connections and
generated 5,888,248 WAL bytes across the observed intervals. All 64
monitor receipts showed zero missing scopes and errors. All report
and export queue readings showed zero pending, late and failed work.
The backup status still reported timeout at all 64 observations.

The local summary counts intervals longer than ten minutes separately
from failed SSH attempts. It estimates each working set as cgroup usage
less inactive file bytes, bounded below by zero. Individual peaks may
occur at different times. Queue figures are peaks across observations,
including repeated receipts. Missing or future timestamps contribute no
readings. Check receipt age before interpreting a zero count.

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

### Age of the applied remote point

The candidate [operator check](../flows/off-server-database-recovery.md#read-only-operator-health-check)
reports the age of the dump identified by the last applied receipt.
The retention tool takes its check timestamp before planning and readback.
That time cannot establish the recovery point or the completion time.
The new field uses the UTC generation in the verified record, ignores
a newer local dump and omits the age for missing, inconsistent, future
or concurrently changing evidence. It does not check the bucket again.
A publication-only run has independent evidence and can be newer.

The offline Linux suite passed all 72 backup and six observer cases.
At 14,400 seconds the point remained inside target. At 14,401 seconds
the field flagged the excess while the five-hour health check remained
OK. A recent check on a five-hour-old generation and a newer local dump
preserved the full 18,000-second remote age. No changes to the console
receipt, schedule, protection policy or exit codes.

### Attended publication

On 26 December the owner approved a single encrypted backup to the
existing private R2 bucket with readback and no expiry. Used the installed
publication-only entry point under the shared scheduled-job lock and
backup lock. The installed destination matched the operating configuration.
The temporary one-shot command ran with a 45-minute ceiling. No timer,
script, application or retention configuration changed.

The dump at 04:06:48 UTC was 485,993,641 bytes. Its catalogue passed.
Streaming encryption and upload took 44.738 s. Full remote readback took
19.143 s, verifying 486,139,976 encrypted bytes by length and SHA-256.
Completion at 04:09:15 UTC took 147 s from generation time. A separate
read of the remote completion record matched the saved receipt. Object
length, dump digest, recipient and running application image matched.
The unit reported 567.4 MiB peak memory and zero peak unit swap.

All five prior dumps and sidecars remained present with unchanged dump
lengths. Retention receipt and audit fingerprints matched their pre-run
values. No expiry ran. Leave the unverified 16:00 generation protected.
The normal service still showed its prior timeout and the next scheduled
start remained 08:00 UTC. This used the installed reader and omitted the
retention stage. The first 21 operator observations through 04:22 UTC
still reported the previous scheduled timeout, including after manual
verification. The aggregate WAL counter increased by 792,454 bytes over
the observation window. Minimum available RAM was 45.71%, disk free
33.68%, and host OOM count unchanged. The five-minute sampler missed
most backup stages. Use the unit journal and remote receipt for this run.
It establishes one verified database publication. The
previous verified generation was 25 December 09:56:51 UTC, a gap of
18 h 09 min 57 s. Four-hour coverage, independent restore and private
media acceptance remain outstanding.

### Scheduled backup on 26 December

The existing timer fired at 08:00:02 UTC. Observed the unit, aggregate
journal timings, local metadata and host counters over pinned SSH.
No manual invocation, remote object access or configuration change by
the observer. The 08:00:32 UTC dump contained 486,005,636 bytes and
passed the archive catalogue check. The publication receipt recorded
486,150,216 encrypted bytes and confirmed download verification. The
source timestamp, digest and size matched local completion. The marker
recorded verification at 08:03:26 UTC. The receipt file was written at
08:03:27 UTC. The installed streaming stage took 56.338 s,
publication readback 24.775 s and retention planning 15.788 s.

The generation gap since the attended dump was 3 h 53 min 44 s.
At publication the prior point was 3 h 56 min 39 s old. This single
interval met the target because of the extra attended run. The new
source crosses four hours at 12:00:32 UTC, well before 16:00 UTC.

At 08:02:48 the backup cgroup used 592,842,752 bytes, including
477,753,344 inactive file bytes and 103,624,704 anonymous bytes.
At 08:04:12 those figures were 838,320,128, 779,554,816 and
43,970,560 bytes. File cache accounts for much of the usage in these
two samples. They cannot establish the mix at peak or the effect on
counter latency.

From 07:57:03 to 08:12:02 the host swap-in and swap-out counters
rose by 7,583 and 31,368 pages. Web swap grew from 72.8 to 130.4 MiB.
No new host OOM kill. Database CPU increased by 77.2 seconds in the
first 299-second interval alone. A 559-second gap between the next
observations limits the peak estimate. Other work overlapped this
window. At 08:05:38 the mail dispatch and recovery units were activating
with less than 0.25 MiB each and both named the scheduler lock. These
measurements cannot establish the wait time or the cause of swap activity.

The second readback of the latest encrypted object started at 08:03:43
UTC. The service timed out at 08:15:02 UTC after 900 seconds with no
completion of that stage. The unit peaked at 946,528,256 bytes and
10,674,176 bytes of swap. The applied receipt and retention audit still
had their 25 December modification times. No expiry stage ran. Seven
local dumps remained, including the unverified 16:00 generation from
25 December and the attended point. Free space was 16,296 MiB.
The timer next showed 16:00 UTC. A successful publication receipt and
failed scheduled unit can coexist. Neither establishes a tested restore.

Preserve both readbacks and investigate the long transfers. The journal
does not establish whether storage, the connection or the client stalled.
At 08:17 UTC the 68th external observation showed the new timeout.
Minimum free disk across the samples was 32.71%. The OOM counter
remained unchanged.

The offline Linux backup image lacks boto3. Used the local 1.43.98
client against a loopback HTTP fixture with synthetic credentials and
486,150,216 generated bytes. With a one-second read timeout the
candidate verified the first full pass in 58 GETs and 2.105 s. On
requests 17 and 29 of the second pass the server sent 1 MiB plus
8 KiB, then paused for 1.5 s. Each retry resumed at the last hashed
byte with If-Match. The second full SHA-256 matched in 60 GETs and
4.275 s. Three consecutive stalls stopped after three GETs in 3.070 s
with a read timeout. No production access during this experiment.

The loopback simulation exercises the client only. An inactivity
timeout does not bound a slow transfer that continues making progress.
Require a separate private test bucket, realistic latency and total
timing against 900 seconds before installation. Do not run the combined
service to repair its status or remove protected copies.

### Slow readback investigation

The read-only 08:37 UTC check on 26 December found a single continuous
GET reader on the host. Both clients set a 15 s connection timeout and
120 s read timeout. The body reader requests 1 MiB at a time. There is
no offset or throughput trace on the installed reader. Since 19 December
UTC all eight logged streaming starts completed. Five of eight publication
readbacks, three of four latest readbacks and all four expiry readbacks
had matching completion counts by stage. Successful publication reads
took 15.000-38.210 s and successful latest reads 2.719-50.250 s. These
are aggregate stage counts across runs, including earlier interventions.

A Linux loopback test on an isolated network sent 64 KiB every 50 ms
after the first MiB. Reading 8 MiB took 1.077 s despite a 0.5 s socket
timeout. A 0.25 s test deadline interrupted the slow response, resumed
at byte 1,048,576 and verified the full digest in 0.271 s. This reproduces
one mechanism that can exceed the unit budget. Missing byte progress
prevents attributing the production stall to that mechanism.

The candidate gives each range body 30 s on the Linux operator main
thread. It arms a timer around blocking reads only. If another alarm is
in use, or outside this environment, it checks time between chunks.
Header waits and provider retries still count against the unit limit.
Log only the offset, attempt, error class and resume or stop decision.
All 73 offline Linux backup tests passed. A real R2 timing test remains.

The latest download protects a separate decision. The publisher checks
the object before recording completion. The retention process subsequently
loads the retained set and verifies fresh remote coverage before expiry.
A previous digest or an unchanged ETag does not prove the currently
retrievable bytes. The finisher already groups identical marker keys
within this pass. Keep the independent checks. On a run with nothing to
expire, skipping the latest read would also change what the applied
health receipt certifies. Consider that only with a separate receipt
contract. Do not enable expiry based on a publication receipt alone.

### Evening backup and owner verification

On 26 December at 16:00 UTC the scheduled job captured a 486,035,623-byte
dump at 16:00:13. Streaming encryption and upload took 497.992 s.
Publication readback hit three ReadTimeoutError exceptions after
139,460,608, 146,800,640 and 152,043,520 bytes. The service exited with
status 1 at 16:12:09 UTC before retention. Eight local dumps remained.
No new completion marker was present. The earlier 08:00 marker and
object size still matched the prior receipt.

Two later GET-only reads of the 486,180,936-byte object matched each
other by SHA-256 in 27.23 and 11.14 seconds. The original encrypted
digest was lost when the publisher exited. With owner authorization,
streamed the pinned object over SSH for authenticated age decryption on
the owner's computer. Checked the dump header, length and SHA-256 against
the rehashed production dump, backup metadata, image binding and all four
configuration hashes. No archive or extracted file was saved. The
identity stayed local. No marker was fabricated, no expiry ran and
database restoration remains untested for this generation.

The 5def0208 reader halves 8 MiB reads down to 2 MiB after partial timeouts.
It allows six retries per artifact and stops at three consecutive
failures without progress. ETag pinning, exact offsets, digest checks
and the 30 s body deadline remain. All 74 backup and retention checks
passed across Linux and the local age roundtrip. The 900 s unit ceiling
left 171 s at failure. A longer limit alone would not fix retry exhaustion.
Keep the current ceiling pending full-cycle timing including shared-lock
wait and additional coverage reads. Two reads at the observed slow
379 s plus a 498 s upload would already take over 20 minutes, so a
successful quick recheck cannot establish reliable scheduled completion.

Installed only the approved reader under both locks at 22:43 UTC on
26 December. Verified the normalized source and site path, prior file
digest (sibling suffix `.pre-5def0208`), publication and retention imports,
unchanged timeout and next firing, eight dumps and HTTPS 200. The prior
failure remains visible. No service restart, manual backup, permission
change, marker repair or retention action was performed.

## Local acceptance report

Isolated Docker Desktop internal network, Linux amd64, PostgreSQL 16
at 470 MiB, shared buffers 96 MiB, 0.6 CPU. One sync Gunicorn worker at
330 MiB without swap and 0.85 CPU. The test driver had 850 MiB and one
CPU. Docker Desktop itself had about 7.6 GiB and 251 GiB storage. No
production secrets, uploads, sends or third-party traffic in the rehearsal.
These component limits do not reproduce a whole 2 GB, 50 GB VM or its IO.
Candidate files were overlaid on the local dc1813f9 runtime for the first
HTTP tests. Use the final exact image for release acceptance.

### Foreground

Two fictional shops each had 32 issued current loans, 20 partial payments,
one historical loan and saved assessments. Two simultaneous authenticated
clients used a restricted role. Each cycled through four URLs, with one
warm-up and 12 measured cycles each. Seconds below are nearest-rank P95
of 24 observations per route including response transfer, without TLS.
The directory requested a ticket and the borrower URL requested overdue
ordering. The dashboard and portfolio still used saved V14 health.

| Run | Lookup | Dashboard | Loan health | Borrowers |
| --- | ---: | ---: | ---: | ---: |
| Concurrent test processes | 0.556 | 0.411 | 0.762 | 0.592 |
| Test processes plus dump | 1.015 | 0.752 | 1.179 | 1.267 |
| Separate run | 0.396 | 0.298 | 0.492 | 0.447 |
| Separate run plus delayed dump | 0.586 | 0.393 | 0.623 | 0.534 |

Dump runs started a nice 10 compressed pg_dump, with a three-second delay
in the final run. Catalogues had 4,311 lines. Duration of actual overlap
was not instrumented. The mixed lookup exceeds target. No causal attribution
to backup alone. Web cgroup high-water 326,471,680 bytes (311 MiB) versus
330 MiB. No observed local OOM kills. Ordinary whole-host 20% memory and
disk reserves require staging measurement.

Service-call P95 for issue was 0.479/0.773 s and payment 0.106/0.217 s
in shops A/B. Timed inside fixture transactions, including query capture.
These exclude HTTP and final commit. The two-second transaction SLO remains open.
The 48-test directory, ranking, exports, current settlement, renewal, release,
shared vault concurrency, reconciliation and Loans RLS selection passed.
Eighteen report tests include interrupted claims, retries, output cleanup
and cross-Workspace denial. In a 1,000-entry restricted SELECT-only probe,
the 86-page compact Form E PDF took 5.144 s and Excel 3.473 s. All ticket
numbers matched across formats. Peak test process RSS 218,696 KiB includes
fixtures and PDF inspection. A first assertion omitted the workbook caption
row. Rechecked 1,002 rows including caption and headings. Keep large work
off the request path. See the [later worker exercise](#report-worker-interruption).
Retain the existing volume limits and rehearse the largest export on staging.

### Report worker interruption

Local isolated a949cd24 application, internal HTTP without external ports,
one sync web worker at 330 MiB and 0.85 CPU, restricted report worker at
245 MiB and 0.35 CPU, PostgreSQL 16 at 470 MiB, local test media. One
fictional register contained 2,000 native loans and 2,000 events.

Stopped the disposable worker with SIGKILL after observing RUNNING. The
claim released, no artifact was published, and restart marked the job
FAILED with cleanup recorded. The private download returned 409. A new
CSRF-protected request was observed running by 5.570 s and ready by
17.452 s, sampled about once a second. Maximum status latency was 0.325 s.
The 839,353-byte PDF downloaded in 0.088 s. Digest, all 2,000 distinct
ticket numbers on 171 pages, loan and event counts and absence of
permanent books, entries and batches passed.

The synchronous full Excel export took 2.445 s. All numbers and principal
values matched. A second authenticated client normally took 0.049-0.060 s
to read status. Sent 0.4 s into the export, it waited 2.112 s. This is
one observation of head-of-line blocking. The cgroup peaks after restart
were 178.8 MiB web and 174.1 MiB reports with no OOM kill.

### Background Excel comparison

Repeated on the same synthetic register with the changed files mounted
read-only over the same base image. Separate web processes handled the
baseline and candidate. Each had one synchronous worker. No real services,
browser rendering, TLS, static files or external storage in this exercise.
The driver sent cookies and CSRF tokens over the isolated HTTP network.

| 2,000 entries | Synchronous download | Background preparation |
| --- | --- | --- |
| First observation | 2.445 s, second request 2.112 s | POST 0.112 s, ready by 16.248 s, longest of 23 warm status probes 0.179 s |
| Repeat without other test suite | 2.598 s, second request 2.251 s | POST 0.056 s, ready by 8.871 s, longest of 13 warm probes 0.095 s |

The worker startup and polling interval affect availability. The first
background run overlapped separate tests sharing PostgreSQL. The cold web
status request took 2.590 s. Subsequent status samples started after the
POST, roughly 0.6 s apart. Each download matched the stored digest, all
ticket numbers and all principals. Longer time to the finished workbook is
the trade-off for keeping the counter available. These are individual
observations, insufficient to claim a production P95.

A second licence added 500 entries. Its filtered workbook downloaded
immediately in 0.777 s with only that licence and all 500 identifiers.
The combined 2,500-entry request was accepted in 0.064 s, observed running
at 17.562 s and ready at 24.245 s. Maximum status latency across 36 probes
was 0.112 s. All ticket, licence and principal associations matched.

Adding one loan to the second licence moved its filtered export to the
background path. GET showed a confirmation without creating a job. The
CSRF-protected POST took 0.094 s. The first observed RUNNING state at
29.558 s illustrates the idle polling cost. At 30.882 s the workbook
was ready. It contained exactly the 501 selected tickets and principal
amounts. Maximum status latency was 0.118 s over 46 probes.
All 96 Form E tests passed together, including permission revocation,
source changes after storage, same-key retries, scope, expiry, forced RLS
and permanent book behavior. Observed cgroup peaks were 174.4 MiB web and
160.9 MiB reports after restart with zero OOM kills. Verify a large history-rich register under
combined staging demand, including storage latency and the 50,000-entry
per-licence ceiling. Do not infer spare host capacity from these peaks.

### Polling, transfer and recovery

Preview monitoring (200 MiB limit) processed one outstanding loan per
shop and then selected zero in each. A controlled container stop and start
produced a newer heartbeat, both scopes, zero selected and zero errors.
Reports (245 MiB) indicated no failed, pending or late work. Sampled
137 MiB monitoring during startup and 144 MiB reports. No worker cgroup
OOM event observed. This checks process restart and idle convergence.
Mid-job termination is covered separately by the interrupted-claim tests.

A simulated wait trace with five empty passes, one workbook and two empty
passes produced 5, 10, 20, 30, 30, 5, 5, 10 seconds. Steady idle maximum
drops from 720 to 120 passes/hour before processing time. Confirm actual
CPU and pickup times on the installed configuration. This does not remove
the resident process or guarantee proportional RAM savings.

One Linux run on 460 MiB of synthetic zero bytes as a post-compression
input used real tar and age with a local file sink. Staged encryption,
source hash and copy took 16.61 s. Multipart streaming and source hash took
10.75 s, removing one 482,473,160-byte staged ciphertext. Sequential range
readback took 3.08 s and a second pass saving a restore copy took 10.47 s.
Python peak RSS 37,664 KiB excludes the age child and page cache. Different
I/O paths and concurrent tests make these directional observations. No R2
throughput guarantee. Run network acceptance before adopting the reader.
69 offline Linux tests covered wrong keys, tampering, failed publication,
retries, rotation and expiry.

A follow-up used boto3 1.43.98 against an HTTP server on loopback with
fictional credentials and synthetic bytes. The server cut two large
responses short and required If-Match on every retry. A 483,087,704-byte
read verified in 60 GETs. Cutting a 4,000,000-byte read short revealed
that the initial whole-object response did not retain its ETag. Its
resumed range was rejected by the test server. The reader now keeps
that identity and refuses partial continuation without it. Full SHA-256
and length checks still apply. Repeating the small case verified in two
GETs with interruption and one GET without. The large test passed again.
All 70 offline Linux backup cases passed, including the new regression.
These tests measure client behavior only. The installed reader is unchanged.

A separate native custom dump of the two shops was 2,191,395 bytes. The
encrypted multipart roundtrip, both verifications, decryption, byte equality,
empty-database restore and row and sequence reconciliation took 34.12 s
including a separate encrypted media archive. Compared all 469 public tables
and sequence entries combined, including 66 loans, 40 payments and 64
snapshots. Recovered both photo files in a separate root with another age
identity and checked size and digest against restored references. The
restricted application started on the restored database. This is a small
same-cluster rehearsal with simulated off-site storage. It does not prove
independent production key custody, current media coverage, new-host role
recreation, four-hour RPO or two-hour RTO.

### Live reads and migration gate

Per shop the 32 individual risk reads took 448 queries and 1.47/2.13 s.
A full V14 refresh including writes took 1,824 queries and 6.53/9.08 s.
The first live batch used six queries and median 0.029/0.078 s over ten
samples each. The read-only comparison on restored data matched all 64
current loans with two historical loans excluded. No V14 writes or alerts
come from comparison. Current positions use accepted interest and fees.
The agreed servicing projection remains a separate payoff calculation.

116 monitoring regressions passed on the shared-rule extraction including
concurrent writers, lifecycle, recovery, ageing, upgrades and policy changes.
Six command and work-view tests passed. A subsequent six-case check covered
current parity, disputed interest, stale and scheduled quotes, payment,
midnight, corrected weight, custody, gold/silver trials, unavailable metal,
5,000-loan ordering and collateral metrics. Tests are overlapping selections,
not a count of distinct full-suite executions.

The restricted scale probe used 9,000 minimal single-metal current rows,
one licence, one current quote and one held item each. The first fixture
had a 100-day-old quote. It correctly failed the known-LTV assertion.
With fresh evidence and 250 per batch, the first implementation used
216 queries in 4.893/5.593 s alongside other tests and 3.365/2.683 s
in isolation. Reading item fields as tuples and resolving policy once
per scope took 2.254/2.055 s. Batches of 1,000 reduced this to 54 queries
and 1.913/1.868/1.743 s. Peak test RSS rose from 207 to 218 MiB including
setup. The comparison uses 1,000 at a time in a separate process. These
are selector measurements without aggregation, comparisons, HTTP or page
rendering. They do not clear the two-second dashboard P95. Keep portfolio
reads and scheduled V14 work until the combined path meets that target.

Reproduce on a disposable PostgreSQL test cluster from a source checkout
with the development dependencies and test-only role creation privileges.

```sh
python manage.py test scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_live_risk --settings django_project.settings.test --keepdb
```

This opt-in test verifies known LTV and bounded queries under a restricted
role. Its repeat with both idle workers present used 216 queries in
2.378-2.922 s at 250 and 54 queries in 1.885-1.990 s at 1,000. Peak RSS
was 206.7 and 219.8 MiB respectively. Three samples do not establish P95.

## Repository inventory and decisions

Tracked paths recounted at 22a1952c. Effective routes and model registration
use the earlier Django 6.1.2 test startup. No URL, app or schema change
since that inspection. Resolved recursively through
URLResolver and URLPattern, including admin and aliases. Compare the deployed
settings before retiring any URL. 14 urls.py files, 1,191 resolved patterns,
1,180 distinct paths and 536 callbacks. No identical path/callback pair.
13 views.py and 108 web package modules. 491 HTML files under templates,
57 JavaScript files under static. Package module counts omit initializers.
Of 3,927 tracked paths, the only addition or removal since the 4dfe28dc
inventory is `templates/loans/statutory/pledge_book_excel.html`. The
Form E Excel view renders it. Keep it with the report worker change.

233 registered models, 12 models.py files and 38 model package modules.
75 selector modules at that count, 76 after extracting the shared live comparison,
237 service modules,
81 project commands of 117 total, 249 migration modules. There were 467
`test_*.py` files and 1,489 tracked docs paths including 258 under archive.
13 systemd files, with additional installed host units outside the tree.
42 installed apps including Django, allauth, orgs, subscriptions, tenancy,
configuration, onboarding, platform mail and WhatsApp, Party, Loans, Rates,
Notify v2 and data portability. 39 direct runtime pins and 62 locked packages.

Settings inspection found current-state issuance and Workspace slug switches,
Business Data, Standard practice, account and platform email, checkout and
recurring billing, three platform WhatsApp switches and two sandbox identity
switches. Preserve activation and switch-off servicing tests. No new flag.
No remote jewellery branch matched at the initial Git check. Avoid shared
schema or release changes during concurrent work without comparing both heads.

| Class | Reviewed candidates and decision |
| --- | --- |
| 1 Active | Current servicing, Rates facade, report queues, forced RLS, monitoring signals, valuation, V14 scheduler, overdue and notice eligibility. Keep. |
| 2 Historical | Legacy financial fold, opening and paper cohorts, appraisal and lower-of, historical directory and original ticket formats. Keep. Old active loans exercised alongside current ones. |
| 3 Recovery or regulatory | All migrations, risk events, receipts, Form E, original documents, media, 54 contract files, installed host operator bindings and rollback anchors. Keep. Startup actually failed with contracts omitted in the first disposable copy. |
| 4 Redundant work | Fixed idle scans and restarted full-body transfers. Replaced locally. Preserve independent publication and expiry reads because they validate different decisions. |
| 5 Safe to retire from image | Archived documentation and development/host tooling outside the Docker runtime list. Tracked source remains available. Release image contained about 42 MiB of docs and 1.5 MiB of scripts. Candidate contained 820 KiB and 44 KiB. |

Tar image preview reduced virtual size by 40,270,782 bytes. The host publisher
runs separately. The image retained application source, contract data, assets,
translations and startup/provisioning scripts. Checked restricted startup,
static collection, two restored scopes and pip check. Local test configuration
warned about mail, HSTS, HTTPS redirect and debug toolbar middleware. Recheck
against actual release configuration. No proven whole-package or template
retirement. django-redis remains selectable through CACHE_URL. Dynamic template
selection, permissions, issued formats and optional recovery paths preclude
filename-based deletion. Archived historical records remain in docs/archive.

### Saved consumer checklist

| Group | Current dependencies and cutover condition |
| --- | --- |
| Directory and borrower ranking | Live LTV on eligible current loans in directory, directory_metrics and pawn_reads, including exports. Live Non-performing filter and borrower count for the same cohort. Keep verified saved compatibility. |
| Dashboard and portfolio | Collateral metrics and dashboard worklists use projected positions locally. Administration, saved worker status and alert readiness remain on V14. |
| Reports and work lists | Owner exposure and downloads use live calculated loans. Retain saved operational evidence in reports, operations, evidence_quality, release_inventory and monitoring_readiness. Reconcile background and dated outputs including historical exclusions. |
| Exception and communication | risk_alerts, risk_jobs, risk_scheduling, risk_signals, risk_refresh, risk_communication_readiness and notice_delivery_readiness. Preserve freshness, locks, transition history, suppression and consent. |
| Recovery and detail | Active current-state detail reads live calculated risk and the last saved time. Keep appraisal compatibility, pawn_recovery, risk_snapshots, risk_valuation, explicit refresh and provenance. |

A future scheduled exception pass must wake at actual maturity, DPD thresholds,
rate and appraisal effect or expiry and on source invalidation. A daily scan
under a new timer would still repeat the work. Compare backlog drainage,
restart and the oldest exception under contention before changing the resident
worker or removing any midnight deadline.

## Committed build and fresh-cluster rehearsal

Built revision 983f6b7c from its Git archive, without pushing. The image
label matched the full commit. Local virtual size was 426,627,384 bytes,
39,901,143 bytes smaller than the local release baseline (8.55%). The
preview figures above are separate. Package consistency, expected content,
restricted startup, static collection and both comparisons passed. Recheck
the four configuration warnings above in staging.

Restored the byte-verified decrypted fixture into a newly initialized
PostgreSQL 16 cluster with a 470 MiB cap on an internal network. Used an
empty database, single-transaction restore without source grants or owners,
then the owner-only provisioning script to create the restricted login.
This fixture uses the disposable cluster administrator as schema owner.
Never transfer that privilege to web or workers. Verified 170 forced-RLS
relations, no superuser or bypass on the runtime login, all 469 relation
and sequence checks, both media sizes and SHA-256 hashes, restricted startup
and 64 matches again. About 65 s elapsed from cluster creation to comparison,
including correcting the test-only age binary lookup. This excludes fetching
an off-site artifact, key retrieval and incident response. Production also
requires its own roles, privacy journal, grants and release compatibility.

Two restored authenticated sessions, one sync worker, same caps, test
settings, 24 timed responses per route. P95 in seconds was 0.416 lookup,
0.285 dashboard, 0.623 loan portfolio and 0.512 borrower order. Then each
shop submitted 16 payments through the normal detail form with CSRF.
An initial origin mismatch was rejected with 403 on both clients. With the
correct internal HTTP origin all 32 committed, each principal fell by 10,
each revision advanced once and untouched balances were unchanged. P95 was
0.575 s POST and 0.870 s including the redirected detail response. A nice
level 10 custom level 1 dump ran 2.60-3.50 s into the 15.13 s payment run
and listed 4,311 catalogue lines. This overlaps the database stage only.
Web peak was 188,375,040 bytes with no cgroup kill. No real TLS, external
media delivery, off-site upload or full-sized database in this timing.

Before catch-up the restricted comparison recorded 16 matches and 16
missing current snapshots per shop. At 200 MiB and 0.4 CPU, three
one-shot V14 passes selected 10, 7 and 0 per shop, with no errors.
Afterwards the 64 current loans all matched again. Two historical positions
remained outside comparison. Worker peak was 152,797,184 bytes without an
OOM kill. The first cross-shop test expected a 403 or 404. All eight
unauthorized route probes instead redirected to the Workspace chooser
with membership warnings. Without a Workspace the restricted role saw
zero loan rows and zero current balances.

## Live LTV ranking follow-up

The directory, borrower rankings, Excel and rate impact no longer need an
up-to-date saved assessment for an accepted calculated-metal LTV. The
same ordered projection supplies a complete set of items for each loan.
Keep the full risk selector for comparisons involving classification, days,
flags and evidence. The narrower read cannot establish parity for those.

The opt-in scale test above now also measures the restricted LTV projection.
With zero-row fixture statistics a first cursor fetch exceeded 70 s and
was cancelled. The plan estimated one match and intersected item loan and
Workspace bitmaps inside a nested loop. Autovacuum cannot see the test's
uncommitted bulk load. As in the existing scheduling probe, analyze the
fictional tables before switching to the restricted role. PostgreSQL then
estimated 8,911 matches and used ordered joins. These measurements apply
to a populated database with current statistics. Evaluate plans after bulk
imports or a fresh restore and update statistics with the database owner
before serving traffic. No planner settings changed on the host.

Five restricted 9,000-loan reads took 0.182-0.486 s at five queries.
One price trial took 0.268 s and five queries. The full risk comparison
selector took 1.908-2.649 s in groups of 1,000 at 54 queries. Peak RSS
including fixtures was 207.2 MiB after LTV, 209.4 after the trial and
219.0 after the full calculation. The projected timings exclude search,
sorting the directory references, page hydration, rendering and the network.
The old V14-only read could not rank these loans before refresh.

64 directory and export tests passed, including the new screen, payment,
repricing, borrower maximum, export and mid-read price-change case.
Stable saved assessments remain required for historical and appraisal
cohorts. A separate test forces a physical hold and checks its resolution.
Nine focused cases passed, including the highest LTV on the last of 5,000
loans before pagination. The test with conflicting snapshot values checks
the V14 performance filter at this checkpoint. The next change below
moves that filter to live readings for calculated-metal loans.

### Collateral metrics follow-up

The opt-in restricted probe also checks 9,000 current rows plus a historical
loan without a usable saved result. The initial all-metal read took 0.588 s
and filtering a CASE expression for gold took 14.990 s. An experimental
15 s statement limit also interrupted Django teardown. Direct held-metal
predicates replaced the CASE filter, with no database setting change.
A clean rerun including teardown passed. Eight statements took 0.318 s
for all metals and 0.327 s for gold. Directory LTV took 0.189-0.358 s and
price impact 0.265 s. The full assessment still took 1.927-2.133 s at
1,000 per batch. These are selector observations on the disposable fixture.
Later dashboard results appear in the [worklist review](#loan-health-dashboard-and-measured-worklists).

11 focused checks passed and a subsequent overlapping selection of 31
tests covered dashboard, directory, exports and collateral. Checks included
a saved appraisal mixed with live metal, a stale compatibility assessment,
disputed interest, a warning changing to shortfall, a mixed pledge,
missing prices, held-metal groups and an empty usable population.

### Rendered scale probe

The same optional test now includes Django test client rendering. Runner
limited to 330 MiB with swap disabled and 0.85 CPU. PostgreSQL remained at
470 MiB and 0.6 CPU. JIT disabled in the fixture transaction. One authenticated
restricted session, 9,000 synthetic accepted positions concentrated on one
borrower plus one historical loan. Current rows have no V14 assessments.
The dashboard and health list numbers describe their default routes on
that sparse evidence, not a fully assessed or live-classification workload.

The first borrower LTV request took 2.720 s and 246 queries. Its maturity
counts loaded balances and custody in batches of 100 beyond what LTV
needed. A single projected read now checks the presence of accepted debt,
dates and review state for current loans. The same calendar-month rule
and historical balance reader still apply. The equivalent first request
then took 0.422 s and 66 queries. The separate 31-case selection checked
maturity, communication and export behavior, including the due date and
first overdue day. No message sent.

Each route used one query-counted warm-up then 20 serial renders.
Nearest-rank P95 and maximum in seconds exclude network, a Gunicorn
master, simultaneous requests and real storage. Peak RSS was 261.1 MiB
including the fixtures and test runner. The cgroup reached its memory
limit and reclaimed pages, with zero OOM events. This cannot certify
whole-host memory margin. The test uses the local test settings and
reported the expected missing collected-static directory warning.

| Page | Warm-up queries | P95 | Maximum |
| --- | ---: | ---: | ---: |
| Loan LTV descending | 70 | 0.890 | 0.901 |
| Borrower LTV | 66 | 0.559 | 0.708 |
| Gold collateral, within warning limit | 50 | 0.651 | 0.691 |
| Live price trial | 44 | 0.874 | 1.012 |
| Default dashboard | 53 | 0.081 | 0.086 |
| Loan health | 62 | 0.419 | 0.563 |

### Non-performing and borrower count

The same disposable 9,001-loan fixture was repriced below recorded
principal without a V14 refresh. The restricted count included all
9,000 current loans and excluded the historical one without sufficient
evidence. Six statements took 0.335 s on one run. The preceding serial
20-render P95s in seconds were 1.047 for loan LTV, 0.624 for borrower
LTV, 0.823 for gold, 0.683 for price trial, 0.055 for the default dashboard
and 0.400 for loan health. Same sparse snapshot caveat. Peak test RSS
262 MiB. Full comparison reads took 1.942-2.067 s per 9,000 in groups of
1,000 before rendering. The ranked loan page exceeded one second here.
These samples do not establish a causal difference between builds.

11 focused tests passed including a one-paisa shortfall, the exact DPD
threshold, fees, disputed interest, unavailable collateral, conflicting
saved classification and the existing historical predicate. The broader
run completed the scale probe but exposed a historical assessment test
double missing date and scope fields. Updated the fixture and added
licence and Workspace mismatch checks. All 32 non-scale tests passed
on rerun, covering current position, portfolio, transitions and assessment.

### Candidate image after directory changes

Built the local Git archive of e68ab16975c4a8871ddc402de39fc5a2e1372ad7
and verified its revision label. Local image ID
`sha256:0feaf1482c5c48b6972e07346786bb62ab2b86d7dbb482740fe510d78b77011b`.
426,660,146 bytes versus 466,528,527 for the baseline, down 39,868,381
bytes (8.55%). Dependency check, archive exclusions, separate owner role
provisioning, restricted startup on the disposable migrated database,
static collection and availability of the comparison command passed.
The four test configuration warnings above remain. No release or new
recovery certification. Runner and PostgreSQL final cgroup counters showed
zero OOM kills. The runner reached the limit 754 times cumulatively across
the test sessions. This is a reclaim counter, not a count of failed requests.

### Loan health dashboard and measured worklists

The earlier default dashboard timings above measured the shell. The new
probe explicitly requests `view=risk&section=full&work=transactions`.
It checks 4,500,000 of accepted exposure, 9,000 usable valuations, one
register with 9,000 live positions and a 9,000-row worklist without
transaction proof. Only 25 visible loans and borrower names are loaded.
The historical record without assessment stays outside those figures.
This test uses the same restricted, serial 330 MiB runner and 470 MiB
PostgreSQL limits as the rendered page probe.

With no saved current rows the first render took 0.680 s and 63 queries.
20 repeat renders gave 0.735 s P95 and 0.852 s maximum. The loan and
borrower rankings in this run were 0.848 and 0.693 s P95 respectively.
A further cost probe copied one synthetic V14 payload to the 8,999 other
current loans and refreshed planner statistics. This measures query cost
only. Never treat the copies as proof of parity. Initially the first
render took 1.555 s, with two follow-up renders no slower than 1.068 s.
Skipping saved JSON checks for live positions using SQL CASE reduced the
observed first render to 1.011 s. The next 20 gave 0.878 s P95 and 0.929 s
maximum. Neither probe represents a concurrent service or a whole VM.

114 tests passed together on a disposable migrated cluster, including
historical summary query budgets, restricted Workspace checks, saved
compatibility, a policy change to appraisal, partial payment, a price
shortfall, stale quotes, ageing across all four DPD bands, mixed register
exposure, disputed interest, comparisons and transaction evidence. No
monitoring lifecycle or alert suppression changes.

### Full Business overview

The existing overview loaded every loan, policy, event history, balance
and collateral state to sum two recorded amounts. On 9,000 current loans
and one historical loan, the first full Business overview took 3.450 s,
109 statements and 307.1 MiB peak runner RSS. A scalar read of accepted
balances plus bounded historical folds returned the same 4,501,000 INR
of principal in 0.875 s and 72 statements, with 211.2 MiB peak RSS.
Both single runs used a 620 MiB test cap, 0.85 CPU, full risk calculations
and an isolated PostgreSQL instance. The higher cap was for measurement.

With 330 MiB restored, 47 checks passed together, including the combined
9,001-loan probe and posted, reversed, disputed, imported and future-dated
positions. The runner and database reported zero OOM kills. Peak runner RSS
was 264.8 MiB. Twenty serial renders per page gave 0.838 s P95 for full
Business overview, 0.789 s for full Loan health without saved current rows
and 0.862 s after populating synthetic V14 payloads. The default shell took
0.089 s. Ranked loans reached 1.048 s, borrowers 0.739 s, gold collateral
0.942 s and price trial 0.762 s. These are separate workloads without
concurrency, TLS or independent whole-host resource measurements.

### Owner coverage and directory regression

Current collateral exposure now shares dashboard positions. Only compatibility
rows load V14 payloads. Keep the 50-row screen and 10,000-row export cap.
The restricted scale scenario selected 9,001 rows with eight queries in
0.644 s and rendered a 357,785-byte workbook in 2.042 s total. This measures
selection and Excel generation without HTTP transfer. The historical row
had no usable assessment. The combined 56 tests also covered CSV, PDF,
a new price, a custody hold, disputed interest and owner access restrictions.

For rankings only, skip DPD and maturity calculation. In the same run,
20 serial requests per page gave these P95 seconds under the previous limits.

| Page | Earlier | With narrow ranking read |
| --- | ---: | ---: |
| Ranked loans | 1.048 | 0.776 |
| Ranked borrowers | 0.739 | 0.636 |
| Gold collateral | 0.942 | 0.758 |
| Price trial | 0.762 | 1.140 |
| Business overview | 0.838 | 0.904 |
| Loan health without current V14 | 0.789 | 0.943 |
| Loan health with simulated current V14 | 0.862 | 1.036 |

Peak runner RSS was 276.2 MiB. Other pages also varied, so do not attribute
the full difference to the code or project these numbers onto the host.
Full live reads for 9,000 loans in batches of 1,000 took 2.037-2.107 s
and 54 queries. Keep that comparison off the foreground request path.

Five console health tests passed including the five-hour cutoff.
The extended comparison test then detected a missing directory or
dashboard row even with a matching saved assessment.

### Loan detail verification

All 24 selected PostgreSQL tests passed after the detail change. The
initial live fingerprint matched the subsequent manual V14 refresh. A
lower buying price produced critical risk on GET with the old saved
value untouched. Tests also cover revision mismatch, missing custody,
disputed interest, a switch to appraisal, stale and incomplete evidence,
renewal, paid closure, ticket loss and chronological numbering. These
functional tests do not measure detail latency under contention.

A git archive of 2d5ad257 built a 426,691,842-byte image with the
matching revision label. The isolated smoke run reprovisioned the runtime
role, checked dependencies, restricted web startup, static collection,
operator exclusions and comparison command availability. The same four
test-configuration warnings remain. Neither PostgreSQL nor the test runner
recorded an OOM kill in this series. The disposable database was removed.

### Pending assessments in Loan health

The administrative table now shows a live position for supported pending
loans on the selected page. Keep saved monetary totals, severity filters,
assessment age, errors, open alerts and reminder eligibility independent.
The read leaves all rows unchanged. In the fictional case an accepted
exposure of 925 against collateral repriced to 500 showed 185% LTV
immediately. The saved status remained STALE with no new alert. Other
cases covered missing or stale valuations, disputed interest, evidence
changing during the read, mismatched Workspace and date, historical
loans and an appraisal override.

The old readiness selector assumed an appraisal could be needed when
an accepted loan had no saved method. Use the same effective basis as
the live selector. Group methods per licence and held metal, batch the
policy read and calculate pending counts and dates in one aggregate.

| Local PostgreSQL fixture | Before | Candidate |
| --- | ---: | ---: |
| Readiness, one active licence | 16 queries | 10 queries |
| Readiness, six active licences | 31 queries | 10 queries |
| Status selector, six licences without unused disclosures | 31 queries | 5 queries |

The status selector returned identical queue, retry and financial fields
to the page. Counts exclude command startup and Workspace acquisition.
On a 52-loan single-metal fixture, each HTTP request issued 60 queries
with exactly one live batch for the displayed pending IDs. The two-row
page took 0.393 s and the 50-row page took 0.222 s in that order. These
are individual local Django test-client observations. No P95 or deployment
claim follows. All 53 selected monitoring, communication and access tests
passed. Set `ROKKAD_MONITORING_MEASURE=1` for aggregate measurements
in `apps.tenant_apps.loans.tests.test_monitoring_work_views` under
Django test settings. Daily V14 processing remains necessary.

### Rollover rehearsal

On the restricted PostgreSQL fixture, `monitoring_status --compare-live`
now estimates `quiet_at_midnight`. Treat this as an upper bound on possible
savings from known inputs, subject to new writes, queue races and evidence
checks. Unknown or incomplete evidence never counts as a quiet loan. See
[worker semantics](../architecture/monitoring-worker-lifecycle-and-scaling.md).

Run the opt-in rehearsal on the isolated test database.

```
python manage.py test scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_rollover --settings django_project.settings.test --keepdb
```

The initial rehearsal used 32 unflagged accepted positions, one historical
loan, ten per turn and real single-loan claims. Each V14 came from the
worker. The comparison used 32 statements and 0.112 s. The worker refreshed
all 33 at the next simulated midnight in 2.453 s and 1,996 statements.
All 32 predicted quiet loans retained their prior transition count and
had no open alerts. An hour later a lower buying quote withdrew all 32
matches. Real catch-up in 4.448 s and 2,736 statements produced all 32
critical events and breach alerts. No rows were skipped in the experiment.
The workload intentionally concentrates one metal, one policy and one
borrower. Do not extrapolate the quiet fraction to production.

A separate real refresh sequence crossed eight local midnights. No transition
occurred during the seven inclusive fresh days. The eighth day correctly
produced a valuation error transition. Separate checks covered a maturity
warning, new policy, price effective at midnight and divergent projections.
All 17 baseline scheduling and transition tests passed, including migration
rollback and re-upgrade. After the change, 20 checks passed including
open-alert exclusion, borrower communication eligibility and a repeated
rehearsal. Comparison, rollover and repricing took 0.069, 2.551 and
4.447 s respectively with the same query counts.

The forecast is diagnostic only. Future-dated writes created after a pass,
administrative evidence, alert eligibility and reconciliation remain gates.

### Exception pass after midnight

Run `test_rollover` above with
`scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_rollover_new_inputs`.
Both use fictional positions, a restricted role and in-memory photo storage.
The script is outside the production image. It reads all active loans in
pages of ten, using a fresh live calculation after midnight. Only positive,
unchanged, low-risk accepted balances with usable evidence, no open alert
and no pending quote can defer a write. Compare the underlying evidence,
including policy, quote and item identities. Use the existing scheduled
single-loan claim for everything else. Never advance a date or due hint.

| Consecutive local test steps | V14 writes | Statements | Seconds |
| --- | ---: | ---: | ---: |
| First midnight, ordinary worker | 33 | 1,600 | 2.291 |
| Second midnight, exceptions only | 1 | 162 | 0.268 |
| Ordinary worker resumes | 32 | 1,506 | 2.341 |
| Third midnight, exceptions only | 1 | 162 | 0.268 |
| Price drop one hour later | 33 | 2,214 | 4.151 |

Both quiet passes refreshed the historical loan. After the second midnight,
all 32 live projections agreed, all 32 saved assessments were visibly old
and the ordinary worker recovered them without new transitions. The prior
rehearsal used the model's default quote time, bound before the simulated
clock advanced. It tested repricing but could not establish the effective
date of that write relative to rollover. An assertion on the unchanged
rows caught this. The final test explicitly gives the quote the simulated
effective time. Both script cases passed on rerun. Nine related scheduling,
concurrency and evidence checks passed in the earlier run.

At 8f2a9dee the price signal left yesterday's 32 rows untouched because
it only targeted assessment dates from today forward. They
were already due. The fresh pass still detected all 32 critical transitions
and breach alerts. The ordinary worker then found no outstanding claims.
Separate checks kept a new equal-price quote, an upcoming intraday quote,
a changed policy and a pending notice in scope despite unchanged LTV.

The smaller write count does not eliminate the full read. This comparison
used consecutive simulated midnights on one small book, with no concurrent
writes during a page. It only defers one day. A repeated scan must bound
detection time for changes behind the cursor, and administrative readers,
reminders and notices still require current evidence. Keep daily processing
active while those gates remain open.

### Multi-day deadlines

Run `scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_indexed_midnights`
with the same isolated test settings as the rollover rehearsal.
`monitoring_status --compare-live` retains the next-day count and adds
`quiet_loan_nights`. Sum the whole quiet days before the first known
warning or scheduled change per eligible loan. Price age is inclusive.
The maturity warning starts on the threshold day. Stop before a scheduled
quote's local date or a policy start, and after the inclusive policy end.
Check both the Workspace and licence scopes even if an override could
make one change irrelevant. Treat that extra work conservatively.

At 12da2487 only the script set multi-day hints. After comparing every accepted loan
in the small book with V14 and both live projections, it sets the same
day-eight expiry for the 32 identical positions. Time the initial check
and hint update separately. Run the ordinary ten-loan selection and claims
with reconciliation off inside this test. Audit the full book separately
after each pass. The selection still checks for unassessed active loans.
The experiment avoids a full financial recalculation. It does not prove
constant query cost at scale.

| Local PostgreSQL case | Reassessments | Statements | Seconds |
| --- | ---: | ---: | ---: |
| Daily rollover in the paired run | 33 | 1,600 | 1.906 |
| Read-only comparison before deferral, paired fixture | 0 | 32 | 0.077 |
| Compute and seed test hints once | 0 | 16 | 0.043 |
| Each of seven quiet midnights | 1 | 120 | 0.158-0.191 |
| First expired day | 33 | 2,175 | 3.154 |

Only the historical loan refreshed each quiet day. All 224 deferred
readings remained visibly out of date. Live projections agreed and the
32 initial events remained unchanged. Day eight produced exactly 32
valuation error entries, unknown coverage and no invented LTV. All 32
new V14 results agreed. Restart with normal reconciliation found no work
after expiry. A shared quote can still concentrate work on one day.

A separate regression first reproduced a newly scheduled policy leaving
a day-eight hint untouched despite taking effect on day three. The fix
shortens later hints in the same source transaction. A future change adds
one conditional update per affected future date and metal or policy scope.
It leaves today's assessment intact. The policy triggered a maturity
alert on day three. Rolling it back restored the original hint. A silver
quote left the gold loan alone. The gold quote triggered a midnight check
and an exact intraday reassessment with a breach alert. A later quote
did not delay the earlier one.

All 62 selected PostgreSQL tests passed, including the historical policy
upgrade, failure backoff, bounded reconciliation and the two rollover
experiments. Both the price and policy writers waited on a real worker
lock and preserved the earlier midnight hint after the worker committed.
The repeat used 1,600 statements in 2.140 s for the daily run and 120
in 0.168-0.273 s for each quiet night. Expiry took 2.959 s.

### Quiet worker pilot

The current `test_indexed_midnights` uses the worker to publish deadlines
and enables startup reconciliation at every midnight. For an isolated
pilot, add `--defer-quiet` to `reassess_pawn_loans` with an explicit
`--workspace-id` and a batch size of ten. The option rejects automatic
discovery. No installed command, default schedule or receipt changed.

A fresh per-loan commit remains due by midnight unless a subsequent
bounded pass can lock the Workspace and available projections, verify
agreement with both live reads and save a matching deadline. An
interruption before that commit leaves ordinary daily work intact.
A new error, price, policy, open alert or inconsistent deadline cannot
rely on a prior deferral. Checks use the current contract and any
scheduled evidence instant on the saved date. Original assessment dates
and flags stay visible. Daily rollback repairs deferred rows in bounded
turns. No schema change or queue migration.

In a restricted PostgreSQL run with 32 accepted loans and one historical
loan, initial assessment plus scheduling took 3.825 s and 2,214 statements.
Each of seven simulated midnight passes refreshed only the historical
loan in 0.181-0.379 s and 134 statements. All 224 live comparisons agreed
without relabelling the saved rows. On day eight all 32 missing valuations
were detected. Expiry took 3.634 s and 2,228 statements. The pilot adds
work during catch-up and shared expiry. Test these peaks on a larger book.

The 26 selected tests passed, covering opt-in scope, earlier deadlines,
open alerts, error backoff, changed hints, rollback, repricing and daily
follow-up for a new critical alert. Three further checks passed with
the explicit scope guard. A locked Workspace kept the daily deadline,
a mismatched Workspace was rejected, and the comparison and seven
midnights passed again (0.163-0.220 s per quiet turn).
This does not establish reminder or
admin acceptance on a live portfolio. Keep the pilot disabled in production
until those checks and representative foreground latency pass.

### Selective reassessment review

On 27 December 2026 at 06:44 IST the restricted read-only comparison
covered 6,426 active loans across eligible workspaces. All current
assessments agreed with the live calculation. Both coverage projections
agreed for all 6,426. No missing, excluded or historical positions were
reported. Only 632 (9.8%) qualified for the next midnight, leaving 5,794
outside the pilot. Across the forecast there were 1,194 potential loan
nights of deferral before known changes. A new quote or transaction can
shorten that window.

A separate aggregate read found 634 unflagged loans and 5,379 loans with
open alerts. Flagged loans and open alerts overlap. Do not infer the
reason for an individual deferral from these counts. The pilot still
checks for a matching daily deadline and an available lock. A forecast
is an upper bound on avoided refreshes, not measured CPU or cost savings.

The candidate shares the worker's deferral check with monitoring readiness.
The admin and status command show deferred loans as a subset of pending
assessments. A new open alert or changed deadline invalidates that count.
A saved date remains unchanged until reassessment. Borrower risk notices
still require current evidence. No production pilot or scheduling change.

The restricted local PostgreSQL selection passed 40 tests. A second
11-test run covered the mixed fixture, rendered count, rollback and
borrower notices, including repeated checks. The seven-night fixture
refreshed one historical loan each night, then all 33 at valuation expiry.

The mixed fixture used three quiet positions, 29 with high exposure and
one historical position. Open alert membership stayed unchanged, all
32 live coverage comparisons matched and the three older rows stayed
visibly out of date. These were successive simulated days on one local
fixture, without concurrent counter work.

| Turn | Refreshed | SQL statements | Seconds |
| --- | ---: | ---: | ---: |
| Daily | 33 | 1,600 | 2.322 |
| First selective pass | 33 | 1,672 | 2.528 |
| Next selective pass | 30 | 1,491 | 1.954 |

Compared with repeating the daily statement count twice, the two
selective passes saved only 37 of 3,200 statements. This illustration
does not measure production costs. Keep the pilot off pending evidence
of sustained savings, acceptable foreground latency and reminder parity
across actual rollover conditions.

### Concurrent prices and policies

The rollover rehearsal exposed a race in ordinary daily processing too.
On the isolated PostgreSQL fixture, pause a restricted worker after its
final source check and commit an authorized price or policy change on
another connection. Both changes escaped invalidation when the visible
row was dated yesterday. Both also escaped when the worker was about to
publish its first row. Each left an obsolete assessment marked CURRENT
for today. A separate test reproduced a PostgreSQL deadlock when the
quote command waited for the worker to publish a critical transition.

The [candidate decision](../adr/2026-12-26-lean-cloud.md#concurrent-monitoring-writes)
keeps the existing claim and evidence model. The tests use PostgreSQL
blocking PIDs to check that a late writer actually waited. The worker
finishes its transition, then the committed source makes the new row
STALE and due. When a writer holds the Workspace first, a busy first
assessment can be retried without recording a false financial error.
The protection for a missing row depends on using the authorized quote
and policy commands or the Workspace-locked import path. Direct model
inserts cannot substitute for these commands.

In the first corrected local run, 33 initial assessments used 2,082
statements versus 2,049 previously. The extra lock is only needed on
first publication. The full daily refresh still used 1,600 statements
and took 2.182 s. Both test-only exception passes used 162 statements
and took 0.268 and 0.251 s. All 32 older rows became STALE at the new
price while retaining the midnight due time. The next pass produced
all 32 critical events and alerts. The final 44-test selection passed,
including competing quotes and confirmations, restricted Workspace
isolation, first publication under contention, rollback, retries,
future inputs, bronze valuation and both rollover cases. The two quiet
passes repeated at 0.308 and 0.258 s against 2.535 s for a full refresh.
The query counts were unchanged. Ordinary scheduling remains active.
Recheck first-assessment contention and source write latency during
concurrent counter operations before release.

### Worker source queries

Before and after each refresh, V14 reads seven independent sets of
corrections, reviews, events, schedules, obligations, allocations and
schedule changes. Returning seven counts and greatest IDs with PostgreSQL
UNION ALL removes six round trips per check. Joining the underlying rows
would multiply counts. No history, fingerprint input, lock or invalidation
is removed. Keep the Workspace predicate in every branch and forced RLS.

Isolated restricted timing, 0.85 CPU and 330 MiB test runner with the
470 MiB PostgreSQL container. Seven groups of 15 reads per variant
alternated order on each of two loans. Compare the full assessment and
valuation fingerprints on every iteration. Median milliseconds per read
below are medians of group means. No production rows were used.

| Trial | Historical baseline | Candidate | Accepted baseline | Candidate |
| --- | ---: | ---: | ---: | ---: |
| Django combined query | 17.973 | 13.978 | 14.257 | 14.043 |
| Parameterized PostgreSQL | 15.341 | 9.751 | 15.943 | 9.263 |

Both trials reduced statements from 13 to seven. The small difference for
accepted balances in the first trial did not justify the ORM construction
cost. Retain the second version. Only model metadata supplies table names.
Loan identity, Workspace, source names and correction kind are bound values.

In the 33-loan rehearsal, each completed refresh saved 12 statements,
six before and six under lock. Initialization fell from 2,445 to 2,049
statements, midnight processing from 1,996 to 1,600 and repricing from
2,736 to 2,340. The final run took 2.886, 2.079 and 3.976 s respectively.
The reduced query count is repeatable. These short synthetic timings do
not establish an improvement on the installed host.

All 40 selected checks passed, including actual corrections from four
origins, restricted role checks, quote and policy races, reversal, source
rollback, stale failures, concurrent claims, evidence expiry and all 32
critical alerts. A first fixture attempted to insert incomplete correction
evidence. The database rejected it. The final test uses the authorized
correction workflow and retains the guard.

## Integrated candidate rehearsal

Built `a949cd24e8729045c7abcfdddcf1f48e4a958987` from its Git archive.
The local revision label matched. Virtual size 426,706,205 bytes versus
466,528,527 at the local release baseline, down 8.54%. Provisioning,
restricted startup, dependency consistency, operator exclusions and static
collection passed on the disposable cluster. Four configuration warnings
remain for mail, debug toolbar, HSTS and SSL redirect.

Two synthetic shops each held 32 command-issued accepted loans and one
historical loan. The timing driver used the task's application sources.
Web, monitoring and reports used the exact candidate image and restricted
login, fictional configuration and an internal Docker network. No external
ports. Web had one synchronous Gunicorn worker and 330 MiB, monitoring
200 MiB and reports 245 MiB. PostgreSQL had 470 MiB and 96 MiB buffers.
The report worker was polling with no submitted exports. Runtime static
files were not served during the timed requests. The first plain HTTP
attempt failed CSRF checks with zero payments. Replaced the worker with
a local TLS endpoint, verified its test certificate and kept CSRF enabled.

Each of two concurrent authenticated HTTPS clients warmed up the six read
routes and repeated them in sequence for 12 rounds. Each round included a
new payment and redirected detail. Wall-clock seconds across 24 requests
per operation, nearest-rank P95. POST and POST with detail overlap.

| Operation | P95 | Maximum |
| --- | ---: | ---: |
| Loans ranked by LTV | 0.738 | 0.781 |
| Borrowers ranked by LTV | 0.549 | 0.643 |
| Business overview, full | 0.438 | 0.457 |
| Loan health, full with transaction worklist | 0.436 | 0.457 |
| Trial gold buying price | 0.316 | 0.403 |
| Loan detail | 0.489 | 0.697 |
| Payment POST | 0.307 | 0.420 |
| Payment including redirected detail | 0.656 | 0.676 |

The common client window lasted 32.345 s. A nice 10 custom level 1 dump
started 10.330 s into it and lasted 0.894 s. Its 2,188,699 bytes listed
4,311 catalogue lines. Restored into a new empty database in the same
cluster using one transaction. Four payments per shop were visible in
the restored copy, twelve per shop in the source at completion.

In this fixture a 10 principal payment on 500 also recognized 10 interest.
An initial test expectation omitted this charge. The recorded payment,
change log, balance revision and live exposure agreed on both databases.
Paid positions had 490 principal, 10 interest and zero fees. Others still
had 500 principal. Checked all 64 accepted exposures and metal values.
The restricted connection saw no balances outside a Workspace and exactly
the correct 32 positions per shop when given all 64 IDs. No cross-shop
results. After payment both live projections matched all 64 while 24
saved assessments were unavailable. The resident worker woke after the
300 s idle pause and selected 10, 2 and 0 per shop. Payment-to-assessment
lag ranged from 172.426 to 197.613 s. All 64 then matched V14 again, with
two historical loans excluded and no errors.

Zero cgroup OOM kills. Observed high-water marks were 311.6 MiB web,
155.4 MiB monitoring, 148.1 MiB reports and 469.1 MiB PostgreSQL. The
database peak includes earlier fixture and test work. Do not add peaks
or infer host headroom. This tests a small database, local TLS, two
sessions and a short dump. It does not replace separate private-media
recovery, full encrypted publication under load, real proxy and large
export contention or a measured 2 GB / 50 GB staging host.

### Worker interruption and recurring startup

Local Linux containers at `06c950c1` ran on an internal network with two
fictional trial shops, 32 accepted loans and one historical loan per shop.
The test used constrained PostgreSQL 16 (470 MiB, 0.6 CPU), production
settings with test credentials, a restricted login and ten loans per shop
per turn. Runtime preflight ran before each new process. The measured
monitor cap was 200 MiB, 0.4 CPU, no swap.

* Four separate one-shot containers processed 10, 10, 10 and 3 loans per
  shop. They ran for 47.43, 49.19, 53.54 and 47.51 s. Three further empty
  runs took 43.24, 45.07 and 44.92 s including startup and exit. Even an
  empty run used 17.24-17.92 CPU seconds. Peak cgroup memory across all
  seven was 171.6 MiB. No OOM kills or application errors.
* Both projections matched all 64 eligible positions. A synthetic gold
  quote decline from 3,000 to 500 invalidated both shops. A separate
  fixture process held the sixth snapshot lock. After PostgreSQL showed
  the monitoring child waiting on that lock, the harness killed that
  child. Four accepted positions had committed critical events and open
  alerts. The blocked loan remained stale and immediately reclaimable.
* A clean resident process assessed the remaining 28 and 33 loans,
  including one historical loan in the second shop, within 67.53 s of
  container start. All 64 accepted positions matched both projections
  again. Each had exactly one critical entry event and one open LTV alert.
  The historical pair stayed separate. Peak memory was 155.7 MiB with
  zero OOM kills. The next idle turn took 0.506 s across both shops and
  recorded a healthy receipt.

Retain the resident monitor. At one pass per five minutes the fourth
batch starts 15 minutes after the first, even before startup and service
time. A fresh process also resets reconciliation and the one-shot path
does not publish the resident heartbeat. Recheck startup on native Linux
before extrapolating these local CPU timings. This experiment compares
invocation costs and recovery. It does not demonstrate identical demand
between initial assessment and price-change work.

## Chennai staging rehearsal

On 26 December the owner approved one temporary encrypted shared-CPU
Linode (1 CPU, 2 GB RAM, 50 GB disk, Ubuntu 24.04). Base billing is
USD 0.018/hour up to USD 12 per month before tax until deleted. The
existing cloud firewall accepts all inbound traffic. The separate guest
firewall denied inbound except SSH with public-key authentication. Verified
the boot console key during SSH login and checked listeners again after Docker
installation. No public application ports, live integrations, production
data or backup keys. Use a separate authorization for teardown.

The local and remote Docker engines reported different image IDs. The
entire compressed archive, all root filesystem layer digests and the full
revision label for `06c950c1` matched. Applied 288 migrations to empty
PostgreSQL 16 with an isolated owner. Production settings with random
test secrets passed restricted preflight and static collection with the
same four configuration warnings. A private Caddy proxy terminated TLS
with its own CA trusted by the clients. One sync Gunicorn worker served
both shops. Limits in MiB were 470 database (96 MiB shared buffers),
330 web, 200 monitoring, 245 reports, 78 proxy and 510 test driver.
No container swap. The host reported 1,967 MiB RAM and 495 MiB swap.

Each shop had 100 accepted loans issued by service commands and one
historical loan. Per-shop service P95 was 0.168 and 0.166 s inside
fixture transactions. A third shop held 2,000 fictional Form E rows.
These minimal register fixtures lack a loan-level frozen policy link.
Automatic discovery selected 50 of them and correctly recorded errors.
Preserved the failed run and scoped the staging monitor to the two
issued-loan shops. Report processing continued across shops. This is
not an acceptance result for historical monitoring.

### Two concurrent counters

Two authenticated clients on the same host exercised six warmed HTTPS
routes, a CSRF-protected principal payment and the redirected detail
in each of 16 rounds per shop. Each column shows nearest-rank P95 seconds
for 32 requests per operation. The last row includes the POST.

| Route | Initial catch-up + jobs | Ordinary A | Lower caps + jobs | Ordinary B | Original caps + jobs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Loans by LTV | 2.204 | 0.796 | 1.334 | 0.967 | 1.439 |
| Borrowers by LTV | 1.828 | 0.676 | 1.214 | 1.230 | 1.394 |
| Full business overview | 1.764 | 0.673 | 1.148 | 0.702 | 1.788 |
| Full loan health and worklist | 2.077 | 0.691 | 1.442 | 0.654 | 1.263 |
| Trial price | 1.013 | 0.525 | 0.713 | 0.520 | 0.701 |
| Loan detail | 1.480 | 0.908 | 0.940 | 0.606 | 0.932 |
| Payment POST | 1.343 | 0.366 | 0.674 | 0.490 | 0.584 |
| Payment including detail | 2.288 | 0.881 | 1.256 | 0.812 | 1.437 |

The first two client windows were 87.13 and 55.78 s. Host sampling
every three seconds including warm-up recorded 35 and 22 samples.
Minimum available memory was 34.61% and 39.60%, free disk at least
84.82%. Both runs had zero OOM kills, swap movement and PostgreSQL
temporary byte growth. WAL grew by 1,083,556 and 278,514 bytes. Peak
database connections including the observer were four and three.
Peak sampled working sets during the first run in MiB, rounded down,
were 94 database, 178 web, 150 monitoring, 153 reports, 26 proxy
and 264 driver. Peak sampled PSS in the same order was 68, 177, 147,
156, 49 and 266 MiB. Peaks are independent and sampling can miss spikes.

Each combined run requested a 2,000-entry workbook and captured a
database and private-media backup during the payment window. The first
run included monitor startup and the remaining initial backlog. Default
test limits were 0.35 CPU monitoring and 0.50 reports. The third run
temporarily used 0.15 and 0.22 CPU with 128 shares each. It took
72.25 s. With 28 samples the minimum available memory was 34.36%, free
disk 84.78%, WAL growth 1,090,417 bytes and peak connections four.
The workbooks in runs one and three took about 17 and 47 s from
request until the worker logged completion, including idle pickup.
Check the cost to report readiness before prioritizing foreground work.

Reverted to the original CPU caps and default weight. Ordinary B ran
56.97 s with 23 samples, 38.69% minimum available RAM and 84.78% free
disk. The two ordinary runs added 16 new payments per shop apiece
while the resident monitor slept. The following combined runs both
started about 20 seconds before its regular wake-up. This gives the
last run a more comparable backlog to the lower-cap run. Different
loan IDs, shared CPU availability and queue timing still vary.

The original-cap control lasted 74.54 s. Its 29 samples recorded at
least 33.20% available RAM and 84.74% free disk, 982,455 bytes of WAL
growth and at most four database connections. This workbook finished
about 11 s after request. During all five windows swap and database temporary bytes stayed
unchanged and no OOM kills occurred. No container restarted. The host
had 13 pages swapped out since boot, zero swapped in and zero OOM kills.
All three synthetic database and media pairs passed digest rechecks.
The three workbooks shared one ordered data digest. After 160 payments,
both comparisons matched every accepted loan and both monitored shops
had zero pending assessments and a zero-error receipt. The separate
report-only shop's 50 errors remained visible.

Keep the original limits for further testing. Both warmed combined
runs met the sampled latency targets. Lower caps improved payment
completion but slowed Loan health. The first combined run missed
multiple targets and included monitor startup. Avoid starting multiple
heavy jobs during catch-up. Repeat with larger data and longer windows
before choosing limits or drawing a causal conclusion. Stopped the test
containers after reconciliation and retained the host and test data.
The idle report process required a forced stop after the 60 s grace
period (exit 137, OOM flag false). The monitor exited normally.

### Worker startup on the Linode

The same two synthetic shops had no outstanding assessments at the start
of each trial. From the Docker run request, poll logs at 0.35 s plus
command overhead until both initial turns complete. Read the CPU usage,
peak and current memory from the cgroup before SIGTERM. All seven
processes ran under the 0.35 CPU and 200 MiB limits. Every first turn
selected zero, reported no errors and exited cleanly on stop. No OOM.

| Startup method | First round, s | CPU seconds | Peak MiB | After round MiB |
| --- | ---: | ---: | ---: | ---: |
| Original | 35.20 / 36.79 | 12.20 / 12.69 | 155.1 / 155.2 | 144.2 / 144.2 |
| Run command in preflight process | 19.61 / 19.63 | 6.64 / 6.67 | 155.2 / 155.2 | 154.9 / 154.9 |
| Precompile application modules | 26.86 / 25.14 | 9.26 / 8.72 | 150.8 / 150.6 | 143.4 / 143.2 |
| Precompile and share process | 14.29 | 4.88 | 150.6 | 150.3 |

Original and shared-process tests ran in forward then reverse order.
Precompiled runs followed, with one shared-process sample last.
During the first cached run an additional low-CPU image inspection ran.
Shared CPU and page cache effects limit comparisons. Keep separate
processes. Reusing the preflight interpreter retained more memory after
the first round. Clearing the interpreter also discards migration and
preflight state before running the command.

The candidate builds bytecode as the application user. It keeps source,
test files, restricted checks, existing process boundaries and disabled
runtime cache writes. The staging layer over 06c950c1 held 1,216 cache
files totalling 11,600,925 bytes. Verified a cache hit with verbose
import. The local 8e818c9a preview with the Dockerfile change grew from
426,724,399 to 438,326,777 bytes. All 1,216 generated files were outside
test modules. Package consistency and the non-root identity passed.
The cost recurs per distinct image layer. Retain recovery images.

### Counter searches and alert recovery

On the same private host the precompiled image served the web and both
workers. The report command was the checksum-verified 8e818c9a file
mounted read-only. The two synthetic clients searched by loan number
and checked the matching detail link and absence of a different loan's
link. Before starting either worker, 64 searches had P95 0.710 s,
maximum 0.757 s. This is a warmed, search-only result.

Two additional combined trials used the same caps as the original
Chennai run, with the monitor starting at the beginning of the client
window. Repriced gold from 3,000 to 500 before the first trial and
back to 3,000 before the second. Both changes immediately invalidated
202 assessments. Each time all 200 accepted loans reflected the new
value before starting the worker. The next table gives nearest-rank
P95 seconds across 32 requests per row and trial.

| Route | Price drop, default shares | Recovery, 128 worker shares |
| --- | ---: | ---: |
| Loan number search | 1.362 | 1.075 |
| Loan detail | 1.469 | 1.017 |
| Loans by LTV | 2.393 | 1.823 |
| Borrowers by LTV | 2.085 | 1.456 |
| Full business overview | 1.752 | 1.360 |
| Full loan health and worklist | 1.959 | 1.366 |
| Trial price | 1.333 | 0.979 |
| Payment POST | 0.816 | 0.830 |
| Payment including detail | 2.182 | 1.555 |

Client windows lasted 112.06 and 106.04 s. The two 2,000-entry
workbooks were ready in 18.26 and 12.86 s. Both artifact checksums,
ordered pledge numbers, totals and worksheet data digests reconciled.
Synthetic database and private file capture through local encryption
and verification took 5.20 and 3.07 s. No remote publication.

| Host measurement | Drop | Recovery |
| --- | ---: | ---: |
| Samples every 3 s | 41 | 40 |
| Minimum available memory | 35.38% | 35.83% |
| Minimum free disk | 84.66% | 84.61% |
| Swap pages in / out | 14 / 5,335 | 4 / 5 |
| WAL bytes added | 2,075,803 | 729,680 |
| Peak database connections including observer | 5 | 5 |
| OOM kills / PostgreSQL temporary bytes added | 0 / 0 | 0 / 0 |

Container samples were incomplete during startup. Host measurements
cover warm-up and client windows, excluding the tail of catch-up.
Both workers had 128 CPU shares in the recovery trial, mapping to
cgroup weight 21 versus 100 for web. The first ten-loan batch finished
about 36 s after the start request with default shares and 103 s
with the lower weight. The first worker drained its backlog in about
133 s. By then all 200 accepted loans had one critical entry and one
linked open breach alert each. The historical loans were excluded from these counts.
Both projection comparisons matched all 200. None qualified as quiet.

The recovery worker drained both shops in about 195 s. Confirmed all
200 alerts resolved through linked critical cure events and no open
alerts remained on those positions. Both comparisons again matched
all 200, now forecast quiet. The two historical loans stayed separate.
An early payment assertion ran while the clients were still posting.
After the run all 224 payments reconciled, including the 32 second
payments, accepted principal, interest, exposure and revisions. The
monitored shops finished with zero errors. The report-only shop still
had 50 errors. Stopped all containers. The patched report worker exited
zero in 3.16 s. The idle test driver running sleep required a forced
stop after five seconds, with no OOM. Retained all test artifacts.

Keep the existing CPU settings. Both combined trials missed lookup
targets and the lower weight delayed proactive work. The second trial
also differed in price direction, payment revision, concurrent checks
and shared CPU conditions. These observations do not establish the
effect of shares alone. Avoid planned backup and export overlap during
restarts and large repricings. Retest with controlled arrivals and
separate load generation before adopting scheduling changes.

### Report worker shutdown

The follow-up branch change handles SIGTERM in the repeating report
command on the main thread. Interrupt idle sleep, finish an active
queue operation, close its connections and check the stop flag before
starting another queue. Restore the prior handler on exit. Keep the
one-shot path and adaptive polling bounds. The container grace period
still applies to long operations. Preserve interrupted-claim recovery.

Local Linux tests mounted the changed command over the 06c950c1 runtime
with a 245 MiB limit, 0.5 CPU and the restored restricted role. After the
first idle receipt, Docker stop returned in 3.57 s with exit zero. For
a separate 2,000-row workbook, the driver confirmed RUNNING before
sending SIGTERM. Docker stop returned in 10.16 s with exit zero. The
job became READY. Verified its stored checksum, every pledge number and
the same ordered data digest as the staging workbook. Neither test
reported an OOM. Repeat with the final packaged image before release.

### Independent synthetic restore

During the first window, the level 1 custom dump took 1.72 s and the
capture through local encrypted verification took 3.43 s. The dump
catalogue had 4,311 lines. Separate age ciphertexts for the database
and private media were 2,405,619 and 8,399,048 bytes. Only the public
test recipient went to staging. Retrieved the ciphertexts over pinned
SSH to the operator machine in a separate failure domain. Verified
both encrypted and plaintext SHA-256 values and both individual 4 MiB
fictional files against pre-capture hashes. This used direct transfer
and generated private files. It did not test R2, independent production
key access, real private objects or recovery of the production release.

At 05:29:55 UTC started a fresh local PostgreSQL 16 cluster. Confirmed
zero public tables, restored in one transaction without source grants
or owners, provisioned the restricted runtime role and checked 170
forced-RLS relations and 469 public tables and sequences. By 05:31:50
restricted startup and application reconciliation passed. The first
harness assertion compared exposure to principal alone. Corrected it
to include 10 of outstanding interest on paid positions. Verified the
expected 490 principal, 500 exposure, revision 2, payment, collateral
value, distinct numbering and cross-shop isolation. The two payments at
capture reconciled, while the original run completed 32. All 200 live
positions were available. In the restore 116 had matching current V14,
84 were awaiting refresh and none differed. The coverage comparison
matched all 200.
A later restricted pass drained the 84 pending assessments in 6.54 s
across both shops using batches of ten. All 200 then matched both
comparisons. Verified SELECT on public tables, USAGE on sequences
and enabled RLS on every forced relation.
On staging all 200 matched by the post-run check.

The queued workbook survived recovery. A single restricted pass on the
restored database reproduced every pledge number from 00001 to 02000,
the total and the ordered worksheet data digest. Both artifact hashes
matched their own stored receipts. Recovery checks completed within
four minutes including report replay with a prepared local image and
key. This small exercise cannot establish the production RTO.

### Issuance, settlement, renewal and vault rehearsal

The final two-counter trial reused the private TLS proxy and precompiled
staging application. The counter code matched e1433d68. Enabled current
lending just for the two fictional shops in the trial web container.
The original saved settings stayed unchanged. Restored the ordinary
0.35 and 0.50 CPU limits and 1,024 worker shares. Both resident workers
were up. The monitor slept through the client window. No concurrent
backup or workbook generation in this run.

Two clients completed 12 rounds each over 78.88 s. In each round they
issued a new loan, placed and moved two existing pledges, settled and
returned one, and renewed the other with a top-up. Used the signed
payout and renewal reviews, CSRF, the displayed balance revision and
the custody and borrower confirmations. Timings are nearest-rank P95
in seconds. Each save column starts with the final POST. The last
column includes fetching the redirected page. Entry, amount review
and customer decision time are outside the save measurements.

| Action | Samples | Save | Save through detail |
| --- | ---: | ---: | ---: |
| New issue | 24 | 1.433 | 2.297 |
| Settlement and release | 24 | 1.451 | 2.256 |
| Retained collateral renewal | 24 | 1.453 | 2.303 |
| First placement | 48 | 0.544 | Unmeasured |
| Box transfer | 48 | 0.483 | Unmeasured |

Close review took 1.528 s and renewal preview 0.600 s at P95. Keep
the two-second transaction gate open for all three journeys through
detail. Profile the save and the following GET separately under two
clients. The 29 three-second samples had at least 37.58% available
memory and 84.56% free disk, four or fewer database connections,
2,641,422 bytes of WAL growth, zero temporary byte growth and zero OOM
kills. These short same-host client runs do not establish peak demand.

Both shops rejected another shop's detail ID and foreign box. Verified
each register assigned PL-00102 through PL-00125 in order and retained
the correct next number. The first check incorrectly assumed the
chronological sequence field. Both fixtures use the ordinary allocator.
Checked REL-00001 through REL-00012 per shop against the actual
settlement payment, 490 principal plus 10 interest, zero balance and
customer handover. Each renewal carried 490, added 100, paid out 90
after interest, closed the original and put the successor in the same
box. One repeated confirmation per shop returned the same successor.
All 168 storage movements reconciled, including workflow removals and
successor placements. The two shops now have 248 payments in total.

The first comparison during catch-up still lacked 14 current snapshots
per shop. The next comparison after three turns of 10, 10 and 4 per
shop matched both projections across all 200 accepted active positions
with zero worker errors. Keep the two historical positions separate.
The report-only fixture's 50 incomplete positions remain excluded.

### Selected loan detail tabs

The previous page returned the HTML of all four sections, including
handover forms and photographs, when the browser requested only one.
Use the existing server-side tab links and prepare only the visible
section. Overview retains the live calculation and borrower shortcuts.
Payments retains the payoff, handover, correction and hold controls.
Clear the payoff date when switching tabs so the dated calculation
cannot keep the user in Payments. Show invalid submissions on the
relevant tab. Keep permissions, blocked pickup, release holds, custody
summary and navigation shared. Preserve the existing fragment redirect
for older collateral links.

Read payment correction eligibility outside Payments with an existence
check for recorded payments excluding the auction entries. On Payments
reuse the displayed rows. Only load photographs and parent locations
on Collateral and recent changes on Documents. The separate Edit Loan
page owns the current correction UI. Removed unused blank position and
per-item correction forms from detail. Retained both POST handlers for
compatibility, including revision checks.

The first 90-test run had seven failures from a shared assertion for a
photo link hidden on Overview. Check photographs on Collateral,
exceptional handover controls on Payments and Form H on Documents.
The updated 135 tests passed across origination, payments and counter
workflows. New coverage checks for unused reads, tab isolation, unknown
tabs, payoff navigation and validation on a mismatched incoming tab.

The local Django client used the restricted role, the restored
synthetic fixture and plain static-file resolution. These are complete
GET responses, including middleware. Counts include CSRF forms.

| Page | Bytes before / after | SQL statements before / after | Forms before / after |
| --- | ---: | ---: | ---: |
| New loan overview | 74,931 / 42,880 | 77 / 75 | 20 / 9 |
| Successor overview | 74,760 / 42,743 | 78 / 76 | 20 / 9 |
| Completed release documents | 46,162 / 31,254 | 66 / 60 | 6 / 3 |
| Payments | 76,173 / 58,793 | 75 / 59 | 20 / 15 |
| Collateral | 77,662 / 34,951 | 75 / 60 | 20 / 6 |

For an end-to-end comparison, cloned the local final rehearsal
database twice. Used the same e1433d68 image, mounting just the
candidate view and template read-only in the second web process.
Each version had one sync Gunicorn worker at 330 MiB and 0.85 CPU
without swap. A private TLS proxy served two concurrent clients.
The clones shared the 470 MiB PostgreSQL 16 container. No monitor,
report or backup load during either trial. Replayed issue, placement,
transfer, settlement and renewal with actual CSRF and signed reviews.
Each shop repeated its first renewal confirmation per trial.
Verified access denial for the other shop's ticket and box.

Nearest-rank P95 seconds from final POST through redirected detail.
The first pair ran the baseline first with 24 operations per row per
version. The second ran the candidate first on another 20 per row
per version. Do not pool the two pairs or compare local seconds with
the Linode as if the hardware were equivalent.

| Journey | First baseline | First candidate | Repeat baseline | Repeat candidate |
| --- | ---: | ---: | ---: | ---: |
| New issue | 1.897 | 1.235 | 0.970 | 0.886 |
| Settlement | 0.852 | 0.603 | 0.580 | 0.551 |
| Renewal | 1.182 | 0.884 | 0.941 | 0.858 |

The candidate was faster in both orders. The smaller second-pair
differences and changes in POST-only timings suggest substantial
variation outside the GET. Peak web cgroup usage was 186,621,952
bytes before and 184,389,632 after, with zero OOM kills. Both versions
reconciled the original and replayed workflows, including 146 payments,
34 settlements, 34 renewals and 238 movements per shop. Active ticket,
exposure, balance revision and severity digests matched across both
copies. Keep the Linode latency gate open until a representative retest.

### Final local recovery and staging handoff

Stopped the test application and workers. Captured the quiescent test
database, complete media tree and diagnostic archive with the original
synthetic public recipient. Stopped the remaining staging containers.
The operator machine holds six sets of encrypted captures in the
ignored Lean Cloud checkout under `.tmp/lean94`. All 13 ciphertexts
(66,288,702 bytes) passed SHA-256 verification. Independently decrypted
them with the local test key and checked every plaintext digest. The
evidence archive includes all eight client timing and sample pairs.
Preserve the checkout and separate local synthetic key volume. Do not
commit the captured data or secrets.

With the image and key already available, a fresh 470 MiB PostgreSQL
16 container started at 06:32:59 UTC. Checked zero initial public
tables, restored in one transaction without source ownership or grants,
and provisioned the restricted runtime. By 06:33:58 the e1433d68
archive image had passed runtime checks with the four existing fixture
warnings. The balances, ticket identities, transitions of custody,
payments and two projections reconciled again. Verified all seven
media files by digest, including both synthetic private files and five
Form E workbooks. Checked each workbook against its stored hash, all
2,000 ordered pledge numbers, row digest and totals. Stopped the local
test containers and preserved the copies.

The owner confirmed deletion of the temporary Chennai host after this
rehearsal. Rechecked all 13 ciphertexts against the six local manifests
after deletion. All digests matched and the separate test key volume
remained present. Further investigation uses the restored copy.
A later representative acceptance run still needs isolated capacity.
This test does not establish production RTO, independent production
key access, R2 media recovery or sustained RPO.

### Attended service and capacity evidence

At 23:00:07 UTC on 26 December (04:30 IST on 27 December) the owner
approved a single normal service run including policy expiry. It completed
at 23:04:02 UTC. The 489,051,337-byte dump produced 489,192,232 encrypted
bytes. Upload took 48.394 s and readback 38.298 s. Retention independently
verified the latest generation in 11.117 s and three older copies in
10.689, 11.008 and 10.746 s. Three local and three remote copies expired.
Six local dumps remained, including five with no retained remote coverage.
Nine completed remote generations remained. Preserve the unmarked objects.

Rechecked the local dump hash, remote size and completion marker. The
applied receipt matched the new dump. Service result was success and
health was OK. Three readers, TLS, restricted DB role, 170 forced-RLS
tables and disk reserve passed host preflight. The 900 s timeout and
timer remained unchanged. The service peaked at 1,094,656,000 bytes
including cache. One successful run closes the incident but does not
establish the four-hour recovery target or sustainable peak headroom.

Host sysstat provided 1,000 samples over 168 hours ending 26 December
22:50:59 UTC. Longest gap was 20 minutes. Minimum available RAM was
31.17% using the current 2,015,196 KiB denominator, also the minimum
across 825 samples since reboot. Swap reached 495.98 MiB and non-idle
CPU P95 was 58.68%. Kernel records identified two Gunicorn and one
PostgreSQL cgroup kills on 21–22 December. Sampled host headroom
cannot exclude transient cgroup pressure. The external observer missed
15:27–22:30 UTC on 26 December. The 42 host samples within this gap
showed at least 44.55% available RAM but contain no request latency.

### Merged image and recovery rehearsal

[PR 87](https://github.com/rajeshr188/rokkad/pull/87) merged as
f9aa2b90e86bf05c0495d849ce5cd4914c9dc2b8 with the tested source tree.
[Main CI](https://github.com/rajeshr188/rokkad/actions/runs/52025906127)
passed all 11 applicable checks. Kept original artifact 17942386459 with
its attestation and extracted the existing linux/amd64 manifest without
rebuilding. Verified all 19 layers and local Docker import. Local release
receipts under the operator's Rokkad releases folder include the original
archive, platform manifest, local import and synthetic recovery results.

| Identity | SHA-256 |
| --- | --- |
| CI image tarball | `ba8d0443d3bcb92dbff0d30b0443039a2aa56fe5fe8146128696f1b85c161c1f` |
| Single-platform tarball | `6e6063178d87e1c913c7ce32c4463f4f11eb38bf1738de0bf02f71c118471e15` |
| Image configuration | `bbd5af7dc9b9d115ad22ef1709bb58b852483355f49c9317a295931768dde201` |

On 27 December at 00:05 UTC restored the encrypted synthetic Chennai
capture to an empty PostgreSQL 16 instance on an internal-only network.
Database and application limits were 470 and 490 MiB. Restore completed
at 13.3 s and restricted startup at 33.5 s. All seven media hashes passed.
Verified five workbooks with 2,000 ordered rows and totals each. Per shop
reconciled 12 issues, 12 releases, 12 renewals, 124 payments and 84 custody
movements. Both shops had 100 supported loans and one historical loan.

The first check after midnight found no current snapshots despite full
live coverage. A fresh rehearsal checked both states. Daily processing
refreshed 202 loans without errors, then selected zero on a second pass.
Both projections matched all 200 supported positions after catch-up.
Rechecked books, balances and custody. Validation ended at 95.6 s with
no container OOM kills. Temporary containers stopped. The test used
pre-positioned synthetic files, key and image. It excludes external
retrieval, production-scale private media and representative peak traffic.

### Production release on 27 December

The owner approved deploying the verified PR 87 image above with daily
monitoring, temporary maintenance and rollback on failed release checks.
The owner accepted the outstanding peak-load retest and independent
production restore risk and authorized one normal post-release backup
including eligible expiry.

| Check | Observed result on 27 December 2026 UTC |
| --- | --- |
| Maintenance | 00:44:45 to 00:57:36, 771.1 seconds including drain and reopening. All nine previously active timers resumed. |
| Recovery checkpoint | Encrypted media covering 32,694 objects, quiesced database and receipt verified off site. Previous image, static volume and configuration retained. |
| Application | Replaced dc1813f9 with f9aa2b90 on web, reports and monitoring. Engine ID `sha256:e89555cfa5d6bff8a0f7b0f3deec5193f49bb5f1cc464df8d4d04870cbee31d1`. Static digest matched. Empty migration plan. |
| Data | Matching inventory across 167 tables, loan sequence positions and RLS settings. Restricted scope and payoff checks passed. |
| Runtime recovery | Downloaded the encrypted runtime from R2, decrypted and loaded it, and verified the engine ID before reopening. The prior restore evidence remains historical. |
| Scheduled service run manually once | 00:54:18 to 00:57:34. Local and remote dump evidence matched. Publication and retention readbacks passed. Existing policy applied, protected checkpoints preserved. |
| Live acceptance | External and local HTTPS 200. Three readers with zero restarts. Monitoring reported zero errors and reports showed no late jobs. Host preflight passed with backup health OK, restricted role and 170 forced RLS tables. |

The mail watchdog reported `recent_bounced` before and after the release.
Review the existing bounce separately. No mail gate, monitoring mode,
schedule or retention policy changed. The four-hour recovery point objective
remains unmet by the twice-daily schedule. Full independent recovery with
private media and repeat peak-load acceptance remain open.

## Release, rollback and acceptance

### Decisions and prerequisites

| Work | Required before proceeding |
| --- | --- |
| Recovery incident | Cleared by the attended full run. Confirm subsequent automatic runs and measure recovery point age. Additional manual production runs require separate authorization. The installed job also applies retention. Do not invoke the combined unit to perform a backup-only action. |
| Restore and load acceptance | An isolated 2 GB / 50 GB host, disposable private object storage, independent key custody, private media and an approved representative dataset. Keep real customer communications and payment integrations disabled. |
| Exception schedule | Reconcile both live comparisons, active alerts and communication eligibility on representative data through rollover and evidence expiry. Prove bounded restart and backlog recovery. |
| Production release | Explicit approval for the precise image, site-specific host scripts and timer changes after the acceptance gates. A successful build does not authorize any of them. |

### Deployment sequence

The application release above is complete. Obtain separate owner authorization
for additional production changes, retention changes or artifact disposal.

1. If a backup times out, open an incident. Recheck the installed unit
   result, latest verified remote generation time, last applied receipt,
   newly generated dumps, disk space and active locks. Preserve incomplete
   uploads and all unverified copies. Do not assume a local dump is a
   recovery point. If the gap persists, prioritize an attended verified
   recovery point using the approved host bindings. Do not run expiry
   or replace an object to clear a failing status.
2. Review the diff from current main, including concurrent jewellery work.
   Require exact-revision CI, test the archive image and its rollback
   counterpart with restored data, and record release hashes, static
   manifests and operator files. No schema change required. Keep operator
   programs outside the web container. Test If-Match, ETag, Content-Range,
   interrupted reads, upload and both full digests against a dedicated
   private test bucket with a disposable non-customer object. Record end
   to end times under load, including lock wait. Require margin inside
   the installed 900 s timeout before changing any host reader.
3. Follow the [independent recovery procedure](../flows/off-server-database-recovery.md)
   on an isolated clean host. Use authorized read-only retrieval, separate
   identities, the exact encrypted image and configuration and an independent
   private-media copy. Deny outbound messages, real payments and live storage
   writes. Validate every required media key, digest, length and ownership
   against restored references. Reconcile balances, sequences, issued
   documents, releases, vault, evidence and restricted-role isolation.
   Time from declared incident to usable service including retrieval,
   startup and verification. Repeat monthly and on recovery changes.
4. On an approved change window, preserve the installed paths, versioned
   operator files, receipts and configuration. Validate the host publisher
   separately from the application release. Do not install repository
   defaults over site-local paths. Keep the existing shared scheduler lock.
   Offset storage scans, exports and maintenance from the backup window.
   Record contention as a missed run. Never silently skip a backup. Keep
   persistent report and monitoring workers during this evaluation.
5. After successful publication and recovery, review the existing
   `deploy/systemd/rokkad-production-backup.timer.d/70-four-hourly.conf`
   with the owner. Confirm six UTC firings and persistence, matching
   host health, console and independent failure alerts. The five-hour
   grace check is not an RPO measure. Track the age of the newest
   recoverable source timestamp, including verification delay. A strict
   four-hour ceiling may require shorter spacing. Keep retention intact.
6. Coordinate the Form E worker and web version. The previous worker
   only understands PDF requests. Keep new Excel submissions closed until
   the matching worker is ready. Before planned rollback, quiesce new
   requests and drain Excel jobs. Preserve their metadata and artifacts.
   Previous web code cannot serve these temporary Excel downloads.
   Retain compatible access and cleanup through their normal lifetime.
   For emergency rollback record any unavailable downloads and allow
   fresh authorized exports. Never rewrite the stored file type.
7. Release the approved application through the existing release workflow
   with the tested static bundle and one sync worker. Check restricted
   startup, both worker receipts, real queue pickup, scoped counter and
   reporting smoke checks, recovery-image acceptance and the next verified
   backup. Do not activate automatic live comparisons on the small host.
   Do not deploy the console threshold in isolation from operations.

Stop rollout on an isolation breach, financial discrepancy, incorrect
custody, numbering, missing evidence, worker stalls, a verification failure,
OOM or sustained latency regression. Preserve evidence. Quiesce affected
work, restore the last compatible application image, static bundle, worker
configuration and affected host scripts from their recorded versions.
Recheck startup, roles, queues, compatibility and next backup. Keep explicit
failure alerting during a schedule rollback. Never roll back business
transactions, restore over newer writes, discard unverified copies or
silently relax recovery checks. Data recovery requires a separate incident
decision and an isolated validated restore.

### Remaining acceptance record

Extend the Chennai trial through opening, close, midnight, overdue and
evidence transitions with representative portfolios. Repeat interruption
under load and use full-size encrypted off-site storage and readback.
Complete external observation and supplement the journal and health
receipts on staging. Every five minutes record
timestamped aggregate cgroup memory, inactive file, OOM, host availability,
swap deltas, disk free, WAL deltas, DB connections, oldest due work and
backup age. Sample process PSS less often. Collect per-route timings without
identifiers, credentials, payloads or URLs. Report sample counts, P95 by
workload, peaks and gaps. No continuous sampler was installed in production.

| Target | Decision |
| --- | --- |
| No OOM, ordinary available RAM and free disk at least 20% | Short staging runs passed. Historical kills and observed production swap activity require a sustained run. |
| Lookup P95 below 1 s | Both ordinary runs passed for detail. Initial catch-up plus backup and export reached 1.480 s. Search-only passed. Both combined repricing trials missed the search target. |
| Transaction P95 below 2 s | Ordinary payment with redirect passed. Initial combined P95 was 2.288 s. All three other counter saves passed before redirect. Including detail, P95 was 2.256-2.303 s. |
| Dashboard and portfolio P95 below 2 s | Ordinary trials passed. Initial combined Loan health and loan ranking exceeded 2 s. Production-scale demand remains unproven. |
| Latest data, complete parity and preserved alerts | Partial. Dashboard financial reads are live for eligible positions. Administrative evidence, exception delivery and daily expiry remain on V14. |
| Four-hour RPO, RTO below two hours | RPO failed at observation. A small independent synthetic restore passed. Production-scale data, key, media and runtime recovery remain open. |
| No financial, operational or isolation regression | Targeted checks passed. Require complete release gates and the representative run before approval. |
