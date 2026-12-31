---
status: active
owner: project
updated: 2026-12-31
tags: [monitoring, reports, backup, acceptance]
---

# Phase 1A.1 implementation and acceptance

This is the single tracker for the [portfolio review decision](../adr/2026-12-29-portfolio-review.md).
The [completion audit](../implementation/phase-1a1-completion-audit.md)
separates inherited work from phase changes, records a default command
failure at 454ad6f2 and supersedes the earlier architectural assessment.
Use its criterion-level matrix for sign-off.
The phase started on main at 3c403bf8. Main was fetched again at b56a345e. Draft PR 93 remains at 25873c99.
Its run 52453225286 was skipped. PR 88 at 6e7c4f7c is the latest
[documented deployment](../STATUS.md#phase-1a-production-release---27-december-2026).
No fresh production inspection or deployment is implied.

## Next milestone

On 30 December the owner approved [parallel milestones](milestone-0-consolidation.md#parallel-milestones),
superseding the 29 December order. PR 97 merged at 439a96b1 under 0A.
The following operational checks belong to 0B and remain required before release.
Keep the architecture fixed and test the scheduled review on an isolated
2 GB host. Use the existing daily worker as the fallback.

- Measure the 9,000-loan catch-up against five minutes, including restart.
  Record actual timer delay and time to the last alert.
- Keep lookup P95 below one second while payments and reports run together.
  Check financial results, alert continuity, notice safety and isolation.
- Demonstrate scheduled operation without a resident monitor and rehearse
  the return to daily processing without overlapping writers.
- Independently restore an approved off-site recovery set and reconcile it
  within two hours.

The owner deferred verification of the four-hour backup frequency for this
milestone. It does not block completion of these tests. Track that target
separately in the [release assessment](#next-authorized-steps-required-for-release).
Existing backup schedules, age warnings, retention and integrity checks remain in force.

Resolve demonstrated release issues and review the results before rollout.
Deployment is a separate decision. Retain the daily worker at deployment,
validate the scheduled pilot, then retire the worker and obsolete scheduling
code only when every scope qualifies.

## Loan health during catch-up on 31 December

The page sorts alert IDs before fetching the borrower and event rows for
the selected 25. The pending count comes from the same saved totals as
the displayed current count. The monitoring command still reads the full
retry queue. The summary groups financial validity separately from
freshness. Both must pass for amounts to count. Same-day status alone
cannot establish freshness. Eligibility still checks the contract,
valuation and evidence deadline. Reads never advance the observation date.

The lab verified the [PR 103 main image](https://github.com/rajeshr188/rokkad/actions/runs/52806182788)
at f30778fe against its archive, revision and ordered layers. An offline
Ubuntu guest ran PostgreSQL 16 with 2 GiB and one vCPU. The lab expanded
99 fictional active loans to 9,000 across two registers, upgraded through
0145 and made an initial assessment. It then advanced three days and
repriced both metals. The revised web worker mounted the four changed
Python files over the verified image. No worker or deployment code changed.

With every observation out of date, four warm Loan health reads per
version ran in original, revised, revised, original pairs. Median Django
request time fell from 1.262 s to 0.837 s. Median saved summary time fell
from 336 ms to 74 ms. The original measurements included a 3.130 s
outlier. Local tests also ran on the host. These small diagnostic samples
exclude the proxy and do not establish release capacity.

**Combined trial.** After the local regression suite stopped, the lab
used 256 report CPU shares and the existing limits. The three-second
one-shot timer launched the pilot. It was interrupted after more than
125 saves and restarted. Twenty warm sets through the proxy overlapped
monitoring, an encrypted local dump, monthly and collateral PDF work
and a payment. More payments followed during recovery. An earlier
harness held the request transaction open and was discarded. Each
report admission and payment now commits separately.

| Counter screen | Median | P95 | Target |
| --- | ---: | ---: | ---: |
| Loan search | 0.630 s | 1.266 s | < 1 s |
| Shortfall dashboard | 1.292 s | 2.390 s | < 2 s |
| Loan health | 1.758 s | 2.442 s | < 2 s |

The monthly report was observed ready in about 4 s and the PDF in
about 103 s from admission. These are polling times. Retest under a
representative mixed workload. An encrypted dump inside the guest
does not establish off-site recoverability.

## Faster evidence checks and counter reads on 30 December

The follow-up to [PR 102](https://github.com/rajeshr188/rokkad/pull/102)
keeps the [review contract](../adr/2026-12-29-reuse-reviewed-position.md).
Read the same fields in fixed parameterized PostgreSQL statements on the
screening page and again under each loan lock. A change still invokes
the detailed reader. The writer reads current evidence, deadlines,
permissions and balances on each claim. Keep the independent history
and physical verification checks.
Apply the current financial eligibility of a group to its coverage and
amount counts. Reuse a validated return link only on the same request
for the same Workspace slug and candidate URL. Reuse at most 512 maturity
calculations within a single portfolio read.

The offline guest used one vCPU, 2 GB and unchanged CPU ceilings of 0.35
for monitoring, 0.5 for reports, 0.6 for PostgreSQL and 0.85 for the web
worker. It ran the tracked application source at ac0c53d1 with an
overlay of the five changed application files for the revised runs.
The initial assessment used the merged code after migration through
0145. This tests code and
workload behavior. It does not verify a release image or a live server.

**Matched checks.** Both evidence fields matched across 9,000 fictional
loans in a read-only snapshot. The complete saved-summary results also
matched on a partially assessed book. In a copy three days later with
both metal prices changed, the original and revised workers each ran
two comparable 300-loan batches in original, revised, revised, original
order. Each batch saved 260 changes, added 990 events and resolved 260
alerts. Open alerts fell by 230 in each batch.

| Version | Elapsed per batch | Worker CPU per batch |
| --- | ---: | ---: |
| ac0c53d1 | 10.373 and 11.114 s | 3.633 and 3.897 s |
| Revised | 7.702 and 7.569 s | 2.666 and 2.643 s |

Mean elapsed time fell 28.9%. This excludes startup, timer delays and
concurrent clients. Quiet comparisons used the same data with monitoring
and reports stopped. Each screen sample covers 20 warm requests through
the local proxy. P95 is the nineteenth sorted time.

| Load | Lookup P95 | Dashboard P95 | Loan health P95 |
| --- | ---: | ---: | ---: |
| Quiet original | 0.311 s | 0.650 s | 1.429 s |
| Quiet revised | 0.232 s | 0.556 s | 1.007 s |
| Revised catch-up with host contention | 2.311 s | 3.653 s | 7.867 s |
| Revised daily worker and PDF after host tests | 0.688 s | 1.310 s | 2.592 s |
| Revised catch-up with host tests stopped | 0.939 s | 2.274 s | 3.213 s |
| Revised daily worker and PDF repeat | 0.850 s | 1.391 s | 2.015 s |

Both default-priority runs started from the same 9,000-loan checkpoint, advanced
the guest clock three days, repriced both metals and applied two payments
closing one loan. A timer started the review. The harness stopped its
container after at least 100 saves, restarted it, captured an encrypted
local dump and requested monthly and PDF reports alongside screen reads.
Each run used the same caps. The first overlapped local regression tests
and an observed 91% CPU load on the host. The second followed the end of
the Windows tests. The host had been observed at 14% use. These samples
do not establish the cause of every timing difference.

| Revised worker | Timer to last alert | Replacement scan | Minimum available RAM |
| --- | ---: | ---: | ---: |
| Host under contention | 479.83 s | 411.75 s | 870 MiB |
| Local tests stopped | 271.86 s | 234.35 s | 870 MiB |

The 300 s budget passed on the quieter repeat with 28 s to spare. Do
not infer an unconditional pass. Neither run ran out of memory. The
second PDF downloaded in 0.085 and 0.097 s once prepared. Warm P95
excludes service startup. The first lookups after container start
took 8.07 and 2.91 s in the two runs. Include warm-up in readiness checks.

Both replacements reviewed 8,999 active loans with zero skips and zero
errors. Each ended with 7,196 open and 7,798 resolved alerts, no missing
event links and no notices. All 8,998 supported coverage comparisons and
7,798 comparable current observations matched. The historical path covered
one loan. The remaining 1,200 observations kept an earlier date without
material changes. Balance and custody controls agreed, the serviced ticket
was closed, the other Workspace was empty and an overlapping scheduled
writer was refused while daily monitoring was active.

**Report priority experiment.** The next trials changed only the
relative CPU priority of the existing reports container in the guest.
Each started from the same saved checkpoint. A lower weight gives other
busy containers more turns on a contended CPU. The report ceiling stayed
at half a core. No live or checked-in deployment settings changed.

| Guest report setting | Last alert | Catch-up P95 for lookup, dashboard, Loan health | Daily P95 for the same screens |
| --- | ---: | --- | --- |
| Default, weight 100 | 271.86 s | 0.939 / 2.274 / 3.213 s | 0.850 / 1.391 / 2.015 s |
| 256 shares, weight 35 | 263.63 s | 0.869 / 1.426 / 2.509 s | 0.300 / 1.002 / 1.870 s |

Using 256 shares, the daily worker and PDF sample met all three warm
screen targets. The pilot still missed Loan health by 0.509 s. Alert
and financial checks matched. The monthly report waited about 21 s for
generation to start compared with about 8 s at default priority. The
first observed PDF download after queueing took place within 84 s
versus 65 s during catch-up, and within 60 s versus 44 s during daily
processing. These are polling observations, including preparation and
waiting for the next download check.

At 64 shares (weight 12), the monthly report took 78 s to start
generation. It occupied the single job slot throughout all 20 screen
samples. The PDF was not admitted during that interval. A later retry
succeeded. A host interruption also made the timing unreliable. Exclude
this failed trial from comparisons. Do not choose the lowest weight.

For the next **isolated** rehearsal, apply the following optional Compose
override to the reports service only. Confirm the effective weight and
the existing half-core ceiling in the lab. Compare against the unchanged
configuration on the identical checkpoint.

```yaml
services:
  reports:
    cpu_shares: 256
```

Keep daily monitoring. Retest on the exact integrated image with varied
workspaces, additional report arrivals and representative equipment.
Review acceptable report wait before adopting any priority change. Reduce
the remaining Loan health time under overlapping work and require repeat
passes before switching to the pilot. Operator and recovery acceptance
remain separate release checks.

## Counter load and catch-up on 30 December

This follow-up used 9,000 fictional loans on an isolated 2 GB, one-vCPU
guest. It exercised the upgrade, three missed days, both metal prices
moving, two payments closing one loan, interruption and restart, reports
and an encrypted local backup. It did not use off-site data. The baseline
used fc7be674. The second run mounted the revised source over that build,
upgraded through 0145 and raised only the trial review CPU ceiling from
0.35 to 0.65 of one core. Retest the integrated image at deployment limits.

| Measure | Baseline | Revised trial | Requirement |
| --- | ---: | ---: | ---: |
| Replacement scan alone | 383.562 s | 306.769 s | Included below |
| Scheduled start to last alert | 414.74 s | 332.85 s | At most 300 s |
| Lookup P95 with reports | 37.209 s | 1.168 s | Below 1 s |
| Longest lookup | 38.859 s | 1.333 s | Observe |
| Dashboard P95 during review | — | 2.333 s | Below 2 s |
| Loan health P95 during review | — | 3.825 s | Below 2 s |

The timer fired on time in both runs. The first run needed roughly 31 s
before the replacement scan started. The revised trial took 26 s to that
point. Both replacements reviewed 8,999 active loans with zero skips or
errors. The last resolution time comes from the saved alert timestamp
relative to scheduled start. The pilot remains outside the allowance.

In the baseline, two direct PDFs hit web worker timeouts. Lookup P95
during catch-up without those requests was 0.765 s. In the revised run
the first client used the wrong origin and received a CSRF rejection.
With the client origin corrected, 20 sets of requests began about 44 s
after the scheduled start. The prepared PDF downloaded twice in 0.099
and 0.232 s, excluding preparation. A separate full 9,000-loan render
took 45 s and peaked near 183 MiB. This is a comparison across different
request timing and CPU limits. It cannot isolate either change.

The revised guest was about 95% busy with less than 1% I/O wait,
at least 845 MiB available and no out-of-memory kills. In separate quiet
300-loan batches with 260 updates each, the lower CPU ceiling took
11.8–14.2 s and the higher ceiling took 5.9–6.3 s. The gain varied under
competition. Profiling 100 loans found about 5.3 of 11.9 instrumented
seconds in locked source checks. Preserve these checks against concurrent
payments and quote changes. In a partially assessed book the revised
Loan health summary matched all totals and both breakdowns and reduced
two sample query times from 1.15–1.58 s to 0.60–0.65 s.

After restart 7,798 alerts were resolved and 7,196 remained open. No
alert event links were missing and no notices were created. All 8,998
supported live coverage comparisons and 7,798 comparable current
observations matched. One loan followed the historical path. For
unchanged positions, 1,200 observations kept their old date.

The daily worker then resumed. An attempted overlapping pilot was
rejected. Thirteen daily batches selected 130 loans with zero errors,
adding 130 status events. Alert links, balances, custody and notice
counts stayed stable. A second PDF downloaded in 0.043 and 0.063 s
after preparation. The following P95 measurements each used 20 sets
of requests on the same guest. The idle sample followed the daily run.

| Load | Lookup | Dashboard | Loan health | Report page |
| --- | ---: | ---: | ---: | ---: |
| Daily monitoring and queued PDF | 1.141 s | 2.055 s | 3.935 s | 0.466 s |
| Monitoring and report preparation idle | 0.373 s | 0.787 s | 1.825 s | 0.149 s |

Keep daily monitoring and the current production limits. For the next
experiment, separate report load from CPU quota changes, reduce repeated
source-query work under the existing locks and measure the slow Loan
health queries on a fully assessed book. Repeat the concurrent lookup,
payment, dashboard, report, restart and alert checks on the exact image.
Keep the independent recovery and operator checks open.

## Review publication cost

The local follow-up to PR 97 uses the [checked position](../adr/2026-12-29-reuse-reviewed-position.md)
for eligible metal loans. The review uses one read-only database view per
page. After comparing conditions, it reads source histories only for loans
that need publication. The same source checks run again with the loan and
observation locked. A changed input sends that loan to the ordinary reader.
The alert writer inserts a loan's transition events together, with separate
identities and the same previous-event link. No schema or launcher change.

The initial profile used the existing restricted
`scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_review_after_gap`
with `MONITORING_MODE=review` and `MONITORING_SIZE=125`, plus a local SQL
counter. Across the four steps and test verification, 234 publications
incurred 468 history reads and 532 event existence reads before the 532
event inserts. The profile counts include fixture and verification work.
Use the measured review intervals below for the comparison.

This is a service test on fictional loans and local PostgreSQL. It includes
a three-day gap, changes to both metals, interruption after a committed page
and restart from the beginning. It excludes the timer, launcher, source
invalidation, a real process restart and concurrent counter requests. The
process memory peak includes fixtures and any database setup. Counts of
affected rows and write statements describe different costs. A multi-row
insert preserves each event. The immediate repeat can still read due hints
for unchanged loans without a material change to record.

| 125-loan profile | Saved | SQL | Write statements | Rows | CPU s | Elapsed s | Last alert s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original catch-up | 108 | 7,628 | 657 | 657 | 5.906 | 9.065 | 9.064 |
| Revised catch-up | 108 | 2,585 | 359 | 657 | 2.031 | 3.494 | 3.494 |
| Original repeat | 0 | 53 | 0 | 0 | 0.062 | 0.074 | None |
| Revised repeat | 0 | 56 | 0 | 0 | 0.062 | 0.100 | None |

An intermediate 9,000-loan run collected source histories before screening
the page. Catch-up took 241.755 s with 177,023 SQL statements. The repeat
used 2,530 statements. The final page transaction defers history reads
until the comparison identifies rows requiring a save. This retains a
consistent basis for the final comparison even if a payment commits
during screening. The 125-loan repeat went from 66 statements in the
intermediate version to 56. Both made zero writes.

### Final local 9,000-loan comparison

| Review step | Saved | SQL | Write statements | Rows | CPU s | Elapsed s | Last alert s | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Initialize | 9,000 | 215,054 | 32,097 | 32,097 | 157.609 | 267.971 | 267.970 | 292.1 |
| Small gold move | 1 | 2,168 | 2 | 2 | 2.703 | 3.974 | None | 305.5 |
| Earlier shock and restart | 7,800 | 545,855 | 47,995 | 47,995 | 609.406 | 939.824 | 939.822 | 376.8 |
| Revised shock and restart | 7,800 | 177,288 | 26,098 | 47,995 | 120.859 | 204.423 | 204.422 | 320.6 |
| Earlier repeat | 0 | 1,901 | 0 | 0 | 2.672 | 4.002 | None | 378.7 |
| Revised repeat | 0 | 2,080 | 0 | 0 | 1.938 | 2.823 | None | 320.6 |

The 9,000 due hints at restart included 1,200 positions with no material
change. The first alert committed at 0.235 s. The interruption came at
2.279 s after 87 saves. All four stages matched the earlier event and
alert counts by kind, affected rows, backlog hints and assessment counts.
The shock recorded 7,799 critical LTV recoveries, 900 delinquency entries
and 2,699 DPD band changes. There were 3,599 overdue and 3,599 maturity
alerts still open. Supported live comparisons, alert identities, linked
recoveries and the zero-notice check passed.

SQL fell 67.5% and write statements fell 45.6% for the shock. The repeat
cost 179 more SQL statements, including the bounded read transactions.
CPU, elapsed time and peak memory describe these runs only. The old run
shared PostgreSQL with regression tests. The final catch-up ran after the
other tests completed. Neither result predicts whole-server latency.
The 300 s service budget passed locally with 95.577 s to spare. Retest
with actual timer wait, process startup, source writes, representative
Workspaces and simultaneous counter activity on the approved host.

The final local checks used three disjoint groups of 161, 21 and 5 tests
under Django test settings. All 187 passed. This includes work and alert
visibility, retry, competing writers, restricted roles, populated upgrades,
event immutability, notice eligibility and dispatch, live screens and exports.
Payment between screening and claim reduced debt from 925 to 225 and
avoided a false alert. A corrected quote prevented a false recovery.
Crossing a scheduled quote boundary after inserting events rolled back
the observation and all associated work. The retry used the new price.
Simulated prices and a mismatched Workspace could not publish. The
ordinary and reviewed evidence matched in the fixed-time parity test.
The earlier 51-case run overlaps these checks. No full CI rerun is implied.

This change removes duplicate calculations at runtime. The temporary
coexistence of review and daily selection still has a maintenance cost.
The three application files grew by 146 net lines over ba782f40. No
additional process, table, cache, configuration or queue was introduced.
Keep the daily launcher and the separate report worker until the integrated
host, recovery, representative data and owner checks pass.

## Local whole-VM rehearsal

**Decision on 29 December 2026 — hold release.** The architecture direction
is accepted and frozen. This rehearsal at checkpoint 4ab64959 used only
fictional data. The owner could not identify an approved production backup.
No production access, new production backup, remote publication, merge,
spend or deployment. Keep the [74 decisions](../implementation/phase-1a1-completion-audit.md#acceptance-matrix).
The letters here denote **operating configurations**, separate from the
historical source comparisons in the audit.

### Environment and workload

- Separate QEMU/KVM guest inside Ubuntu 22.04 WSL on a Windows i5-12500H
  laptop. Ubuntu 24.04.5, Docker 29.1.3, PostgreSQL 16.15 and Caddy
  2.11.4. One virtual CPU, 2,048 MiB total (1,967 usable), 512 MiB swap,
  50 GiB sparse virtual disk. At least 42,531 MiB available on the guest
  root filesystem during the three end checks. About 21.5 GiB left on
  the physical Windows volume after recovery. Budget the full encrypted set, expanded
  database, media, WAL, temporary files and second disk before a real run.
- Used the [documented limits](../implementation/lean-cloud.md) for web,
  monitoring, reports, DB and proxy of 330/200/245/470/70 MiB. Single
  sync Gunicorn worker. PostgreSQL shared buffers 96 MiB, work memory
  4 MiB, 100 connections. Daily batch 10, busy 5 s, idle 300 s. Retained
  the shared five-second report command and all existing queues.
  Hardware, virtualization, storage cache, swap, exact CPU entitlement,
  current host overrides and OS parity remain unverified against Linode.
  Private HTTP via Caddy, no public TLS, client WAN, production timers,
  provider services or external delivery. Restricted QEMU networking,
  guest outbound and forwarding drops, internal Docker network, separate
  temporary credentials, owner migrations and restricted runtime.
- A used the verified PR 88 archive at 6e7c4f7c (image 07d80bf2f154),
  the last documented deployment. B and C used the verified PR 97
  package at f5f85e81 (image c172ef0ae339). B retained daily monitoring.
  C stopped that writer before using an explicit Workspace review with a
  persistent receipt and five-minute systemd timer. No launcher changes.
- One assessed template with 100 active loans, two licences, both metals
  and 151 open alerts. Separate DB clones. B applied 0143 and 0144, then
  C cloned its upgraded starting state before trading. ANALYZE per clone.
  Each DB was about 35 MB versus about 2.64 GB in earlier host evidence.
  Used the same synthetic rates, two payments and zero-balance closure.
  Verified 525 to 400 to zero, CLOSED and collateral WITH_CUSTOMER.
  Service calls completed around dispatch. These timings do not establish
  payment HTTP latency or simultaneous database lock contention.
- One sequential A/B/C trial. After warm-up each ran 20 authenticated
  GETs per route through Caddy, two concurrent full collateral PDF
  requests, a queued monthly report and one local encrypted dump.
  DB and PDF work shared the VM with the HTTP client, sampler and
  temporary Django command driving the transactions. To compare catch-up
  promptly, restarted the A/B monitor after commit and explicitly started
  C's unit. This removes normal polling delay. The backup used the same
  immediate local capture in all three. The installed A/B schedule and
  proposed C recovery schedule were **not** reproduced end to end.

### Measured comparison

| Metric | A deployed image | B PR 97 daily | C PR 97 scheduled |
| --- | ---: | ---: | ---: |
| Resident background roles / stack containers | 2 / 5 | 2 / 5 | 1 / 4 |
| Sample window, seconds | 34.7 | 35.2 | 36.2 |
| Start / minimum MemAvailable, MiB | 971 / 779 | 950 / 766 | 1,093 / 897 |
| Sampled peak used, MemTotal minus MemAvailable, MiB | 1,188 | 1,201 | 1,070 |
| Mean busy CPU / I/O wait, % | 91.8 / 0.5 | 90.5 / 1.7 | 90.8 / 0.3 |
| Peak swap used, MiB / OOM kills | 0.26 / 0 | 0.26 / 0 | 0.26 / 0 |
| Guest block reads / writes, MiB | 58.52 / 8.53 | 47.40 / 15.20 | 0.71 / 13.18 |
| DB commits / rollbacks in window | 994 / 1 | 1,023 / 1 | 906 / 1 |
| Cluster WAL delta, bytes | 390,111 | 843,116 | 1,100,761 |
| Lookup P95, ms | 622 | 732 | **1,006** |
| Risk Dashboard P95, ms | 331 | 761 | 501 |
| Loan Health P95, ms | 1,255 | 790 | 698 |
| Collateral report P95, ms | 258 | 303 | 530 |
| Two PDF completions, ms | 462 / 417 | 429 / 417 | 397 / 749 |
| Queued monthly creation to generation, s | 21.45 | 6.21 | 18.37 |
| Dump, encryption and local checksum, s | 1.76 | 2.17 | 2.24 |
| Encrypted dump bytes | 2,186,456 | 2,184,352 | 2,184,352 |
| Price commit to last recorded resolution, s | 87.26 | 84.73 | 27.12 |
| Snapshot updates / risk events / alert updates through catch-up | 211 / 269 / 85 | 211 / 269 / 85 | 198 / 256 / 85 |

Half-second Linux samples, nearest-rank P95. Used memory approximates
pressure. Brief peaks can be missed. Differences in cache warmth, worker
pickup and DB statistics flush affect these observations. Only C finished
the shock in the sample window. A/B had resolved seven alerts at that
point. Compare full catch-up counts separately from window WAL and commits.
The timing uses application resolution timestamps, not an independent
transaction visibility probe. C had 131 MiB more minimum available memory
than B and one fewer resident, with a cold command, timer, scope control
and receipt to operate. No demonstrated CPU saving. Lookup missed the
strict sub-second threshold. Do not infer production throughput or a
scaling factor from this run.

All three agreed on a sorted digest of 99 active positions covering
exposure, DPD, maturity distance, collateral, LTV, flags, performance,
severity and action. Compared A's refreshed evidence with candidate live
reads and the historical path. B and C each matched live directory
coverage for 98 ordinary loans. One historical loan used saved evidence.
C reviewed 99 and refreshed 86 including the historical case, skipped
zero and reported zero errors. Thirteen ordinary positions had no current
snapshot. Their old stored values explain the different raw snapshot
digest. All 151 alert IDs, loan links, kinds, source event IDs, severities
and statuses matched, 85 resolved and 66 open. No notices existed.
An unrelated empty scope saw no loans or alerts. This cannot certify
real histories, acknowledgement, existing communications, appraisal
coverage, document continuity or representative multi-Workspace isolation.

### Timer and recovery evidence

A second gold quote on C committed at 11:17:43 UTC. The timer fired at
11:21:06. The command began at 11:21:17 and finished its scan in 8.081 s.
It reviewed 99, selected 46, skipped zero and reported zero errors.
The 45 new alerts brought the open total to 111. The last recorded
creation was 222.67 s after commit. That includes dispatch and startup.
This one observation meets 15 minutes. It gives no worst-case bound.
The second 20-request lookup P95 was 476 ms with a different overlap,
so the 1,006 ms miss stands. Twenty ordinary loans then lacked current
snapshots. The census flagged dated evidence on an existing overdue
alert. Review current evidence before acting. No permission to send
follows from an old alert, a timer success or a restored database.

The unchanged pass reviewed 99 in 0.116 s of command work, selected
zero and left risk table insert/update/delete counters unchanged. Stopped
both timers. Daily monitoring processed a first ten-loan batch with zero
errors and preserved the live digest and alert counts. The guest-only
unit refused a competing run while daily was active and left its prior
receipt unchanged. This demonstrates a sequential handoff. Production
would still require exclusive scope control, failure reporting independent
of a fresh receipt and confirmation through backlog drain. No prolonged
outage or large catch-up was certified. Preserve the earlier 939.824 s
exceptional result and original source history. Review observes current
conditions and can miss a price crossing that reverses between runs.

Four additional systemd starts approximately one minute apart used
fictional PostgreSQL custom dumps piped to age. All four local ciphertext
checksums matched again at shutdown. A deliberately truncated copy was
rejected and an intact copy decrypted and listed. The local tests used
disposable credentials and separate destinations. No retention deletion.
Local capture omitted production packaging, upload, completion markers,
independent remote download and guarded rotation. Prior offline tests
cover retention logic. Preserve uncovered and protected points. The
[retention decision](../adr/2026-11-16-lean-four-hour-backups.md)
requires verified coverage before expiry. Accelerated runs cannot prove
four-hour recovery-point coverage. Use the [retry budget](#next-authorized-steps-required-for-release)
for a sustained rehearsal including one failure and a verified retry.

### Fresh restore and fallback

The handoff contained separate encrypted settled dumps from A and C,
one encrypted fictional media tree (one file), local configuration,
checksums and the offline image set. C's recovery point preceded the
second gold quote. The temporary age identity stayed outside the source
disk and was supplied over the local operator channel. All material
remained on the same physical computer. No off-site failure domain,
independent human key recovery or production data was tested.

Shut down the source first. Booted a new writable disk from the clean
Ubuntu and tools base with no source disk attached. The clock included
boot, local transfer, digest checks, loading both images, fresh database
and restricted role setup, decryption, native restore, ANALYZE, media
verification, static collection, saved evidence reconciliation and
authenticated probes. PR 97 took **194 seconds** through lookup, risk
Dashboard, Loan Health, collateral report and PDF. The subsequent
PR 88 fallback took **68 seconds** on this warm recovery guest, with
its own empty database, compatible dump and image-specific static volume.
Both restored datasets matched the original 99-position digest and 151
alert identities. Both retained the zero-balance closure and custody
release. All RLS tables had forced policies (169 candidate, 170 old).
Runtime had neither superuser nor bypass privileges. Empty-scope
reads saw no loans or alerts. No invalid indexes or OOM kills observed.
The final cross-release live digest check followed the timed probes.

Startup warned about the test email configuration, debug toolbar
middleware, HTTPS redirect and HSTS. Test mail and external routes were
disabled. Validate actual TLS and settings separately. Both guests are
off and the two disk overlays passed offline consistency checks. Retain
the local WSL rehearsal files outside Git. These timings exclude building
the clean OS, off-site acquisition, full private media, later transaction
replay and owner validation. They do not close the two-hour gate.

### Operational decision

**Hold the production deployment and keep both default workers.** Accept
the architectural direction. No change to application code on the basis
of one boundary miss. Validate the miss at representative scale before
choosing any correction. The small VM run cannot resolve the four-hour
failure, independently establish the two-hour restore target or retire
the monitor across Workspaces.

1. **Before release approval**, identify one completed encrypted recovery
   set, private media, runtime and matching configuration. Use separately
   authorized read-only retrieval and owner-controlled key access via
   [the recovery procedure](../flows/off-server-database-recovery.md#actual-restore-acceptance).
   A release image alone contains no portfolio. Use secure references
   only. Check space, local data protection and destination isolation
   before import. Keep credentials, private records and raw traces out
   of Git, CI and synced storage.
2. On that copy reconcile the full financial book, appraisal and historic
   cases, active and inactive alert census, actions, acknowledgements,
   delivery history, documents and custody. Complete the owner walkthrough.
   Time the independent restore through reconciliation. Defer backup
   frequency verification to separate release work. Include full PDFs, report pickup and payments
   under multi-Workspace contention. Reproduce or clear the lookup miss
   and test prolonged recovery through backlog drain. Obtain owner
   decisions for exceptional delay and report wait. Verify exact release
   image, integration checks and matching rollback set before deployment.
3. **Only with separate authorization**, stage PR 97 with daily and reports
   first. Confirm the actual Linode overrides, proxy path, scheduler and
   baseline before cutover. Verify production-specific timings, headroom
   and operator alerts during a monitored pilot. Isolate one scope from
   all daily writers before starting periodic review. Compare lag, failed
   receipts, queue age, exports and recovery points across multiple
   cycles. Retain daily for other scopes. Removing the last daily process
   requires every scope to qualify. Warm report retirement, 1 GB sizing
   and further code reduction can wait.
4. **Rollback** on financial divergence, unauthorized access, missing
   alerts, a missed normal deadline, repeated latency misses, resource
   exhaustion or lost recovery coverage. Suspend the pilot, stop its
   timer and drain the one-shot. Verify exclusion before resuming daily,
   reconcile through quiet and preserve source and action history.
   For an application rollback freeze writes, preserve post-cutover
   transactions and restore a compatible pre-migration DB, image, static
   files, configuration and media to an isolated target. Reconcile later
   transactions and obtain authorization before routing traffic. Never
   reverse 0143/0144 in place or attach the old application to the upgraded
   database. Keep communications disabled through reconciliation.

## Local staging package

On 29 December 2026 the owner authorized local preparation only.
The ignored file `outputs/phase-1a1-stage-f5f85e81.zip` contains the
Linux amd64 image, manifest, existing verifier, checksums, local check
record, offline owner review and instructions. SHA-256 of the ZIP is
`347e229d93c6d4b11839c3c02936f5ecac2f960f9d22a6911049494ed2b4b765`.
All eight members were read back and checked. Keep it private.

The existing release_artifact tool built from the PR 97 commit using
git archive. The included verifier checked the image graph and revision
without a checkout. Docker Desktop ran the local build by immutable
image ID with temporary PostgreSQL 16 on an isolated loopback network.
Fresh migrations, runtime grants, restricted startup, static collection,
a fictional Workspace, one bounded review with private receipt, an idle
report pass and the sequential daily fallback succeeded. The temporary
database stopped. This empty-book check establishes startup only. No
independent restore, populated upgrade, host capacity or production
artifact approval follows. Keep the 74 decisions unchanged.

## Hosted verification

On 29 December the owner authorized the push and unmerged
[PR 97](https://github.com/rajeshr188/rokkad/pull/97) for CI.
The reviewed head is `f5f85e815a381eea189864184101877251d6cca4`.
GitHub's temporary test merge `56a1fa0b9fc286acc788909ce6f406daff44f80f`
has parents b56a345e and f5f85e81. Its Git tree
`fee771e5d1556692c72ee8df24fa05a5519f1bda` matches the candidate.
The three files changed after 62f075fc were documentation only.
PR 93, Jewellery and the release recovery checkout remain separate.
Only fictional data is authorized. The host rehearsal, real alert
census, independent restore, owner acceptance and rollout remain open.

**PR checks passed on the first attempt.** The
[final gate](https://github.com/rajeshr188/rokkad/actions/runs/52495696195/job/162415403416)
required all selected checks. Selection, Python quality, eight database
jobs and the gate passed. The documentation-only job was skipped.
The full workflow checked links, hygiene and browser fixtures. Foundation
validated schema and startup restrictions, ran three Chromium cases,
built the image and checked its runtime and static assets. Image retention
is a separate main-only step. No deployable artifact is claimed.

**Matrix at hosted verification** — 43 PASS, 4 FAIL, 17 BLOCKED and 10 RETAINED WITH
JUSTIFICATION. The two M5 changes cover the measured CI improvement and
applicable PR checks. The provisional 30% target was missed against PR 92.
The original local counts and experiment reports below are historical.

The local foundation job at f5f85e81 passed 91 cases in 118.845 seconds
using the same test labels as the workflow, including all three Chromium
cases together. Reused local test database setup took 1.355 seconds.
This overlaps earlier browser checks. No additional loan-suite coverage
is inferred. The 56-file diff selected full checks including browsers.
Ruff, formatting for 42 changed Python files, hygiene, preserved archives
and the offline browser fixtures passed locally.

### Hosted comparison method

Use the successful PR 92 run as the primary comparison. Its head b3f41d49
and the b56a345e push have identical trees. Keep the push as a separate
sample of runner variation. Only the main workflow saves a release image.
Elapsed time runs from workflow start to last update. Sum the elapsed
seconds of non-skipped jobs for runner time before any billing rounding.
Shard times include database setup and teardown. The setup column sums
Django's reported database setup across the three loan jobs.

| Run | Attempt | Elapsed | Runner seconds | Loans 1 / 2 / 3 seconds | Setup seconds |
| --- | ---: | ---: | ---: | --- | ---: |
| [PR 92](https://github.com/rajeshr188/rokkad/actions/runs/52457745154) | 1 | 25m 59s | 5,521 | 1,490 / 944 / 1,005 | 424.326 |
| [Main push](https://github.com/rajeshr188/rokkad/actions/runs/52461288310) | 1 | 26m 48s | 6,472 | 1,569 / 1,402 / 1,398 | 531.453 |
| [PR 97](https://github.com/rajeshr188/rokkad/actions/runs/52495696195) | 1 | 19m 50s | 5,225 | 1,136 / 959 / 971 | 376.989 |

Sum the printed Django case durations in the loan job logs once per
occurrence, excluding shared setup and teardown. Use the same monitoring
and [five-module](../implementation/phase-1a1-completion-audit.md#matched-module-run-and-audit-regressions)
groups as in the local handover. These groups overlap and have different
membership across revisions. Do not sum groups or add repeat runs.

| Run | Loan occurrences | Monitoring cases / seconds | Five modules / seconds |
| --- | ---: | ---: | ---: |
| PR 92 | 3,334 | 224 / 543.900 | 40 / 205.634 |
| Main push | 3,334 | 224 / 643.630 | 40 / 216.601 |
| PR 97 | 3,334 | 223 / 402.237 | 40 / 88.229 |

Against PR 92, elapsed time fell 6m 09s (23.7%) and total runner time
fell 296 seconds (5.4%). The slowest job was loan shard 1 in both PRs.
The spread across loan jobs fell from 546 to 177 seconds. Total
monitoring case time fell 26.0%. The same comparison against the main
push gives 37.5%. The two baseline trees match, so use the PR comparison
and treat speed as a sample. Runner speed and setup cost also varied.
The five-module reduction of 57.1% does not describe all monitoring.
The two populated evidence tests took 196.086 seconds together on PR 92.
The combined refusal and valid upgrade took 80.886 seconds on PR 97.
The 216 matching monitoring IDs took 443.060 and 398.087 seconds.
One retained ID includes the new combined test, so even identical IDs
do not imply identical work.

| Coverage | PR 92 | Main push | PR 97 |
| --- | ---: | ---: | ---: |
| Three loan shards, Django test seconds excluding setup | 2,861.683 | 3,677.465 | 2,524.813 |
| Report cases / seconds | 94 / 23.318 | 94 / 34.028 | 95 / 24.114 |
| Backup health, publish and local and remote retention, cases / seconds | 61 / 0.582 | 61 / 0.460 | 61 / 0.387 |
| Mixed operator suite including backup pipeline, cases / seconds | 45 / 0.237 | 45 / 0.232 | 49 / 0.157 |
| Foundation / boundary / billing / rates / portability cases | 88 / 513 / 352 / 44 / 903 | 88 / 513 / 352 / 44 / 903 | 91 / 520 / 352 / 44 / 903 |

PR 97 executed 1,018 / 1,122 / 1,194 distinct loan IDs, matching the
plan. Of 3,334 IDs on each PR, 3,326 match. Eight old IDs left and eight
entered. See the [coverage map](../implementation/phase-1a1-completion-audit.md#what-the-test-counts-mean).
Foundation added three browser cases relative to these runs. Boundary
added seven system health cases. The mixed suite added four encrypted
stream cases and includes release and messaging tests, so its timing
cannot be attributed to backup alone. Repeated infrastructure checks
across runners are excluded from case counts. No backup or report
capacity conclusion follows from these regression times.

## Integrated local handover

**Decision on 29 December 2026.** Accept the portfolio-review direction.
Keep deployment on hold. The initial authorization covered local
integration, fictional data and complete direct PDFs. The subsequent
[hosted verification](#hosted-verification) supersedes the local-only
Git status below. PR 93 remains the comparison only.

The local implementation candidate is
`62f075fca7ce22b6f001239ee6a0e5b18de17614`.
Local merge 18780cdb combines c342c28f with verified main b56a345e,
including the counter and vault changes. The audit still compares PR 88,
PR 93 and frozen 454ad6f2. The [updated 74 criteria](../implementation/phase-1a1-completion-audit.md#acceptance-matrix)
are the decision record. The sections from M0 onward retain the earlier
experiments and their original conditions.

~~~text
Counter -> authorized Django requests -> scoped PostgreSQL
    balances + dates + custody + policy + quotes -> live risk, lists, trials
    history and appraisal evidence -> dated compatibility reads
    source saves -> invalidate affected evidence inside the transaction
                        |
daily resident OR bounded review, exclusive by Workspace
    -> screen -> lock and recheck exceptions -> V14 row + events + alerts
    -> separate consent, evidence, approval and delivery checks for notices
    -> host health collector <- timer status and private review receipt
Reports -> direct reads and downloads OR one restricted resident
    -> Form E files | summary results | Business Data workbooks
Host backup timer -> compressed capture -> encrypted upload -> verified readback
    + private media + matching image and configuration -> independent restore
~~~

### Footprint at the local candidate

Using the [frozen audit definitions](../implementation/phase-1a1-completion-audit.md#fixed-tree-inventory),
the 22 modules total 4,390 lines at PR 88, 4,947 at PR 93, 4,572 at
454ad6f2 and **4,570** at 62f075fc. The last is 377 lines smaller than
PR 93, 180 larger than production. The signal and collector are outside
that subset. No resident process or database table was removed.

| Same scope | Main b56a345e | Integrated 62f075fc |
| --- | ---: | ---: |
| Application Python files / lines | 938 / 185,203 | 938 / 185,435 |
| Support Python and shell files / lines | 45 / 7,197 | 45 / 7,257 |
| Python test and rehearsal files / lines | 527 / 180,822 | 527 / 181,504 |
| Migrations, files / lines | 264 / 20,339 | 264 / 20,339 |
| Deployment files / lines | 18 / 457 | 18 / 457 |
| Report commands and job services, lines | 752 | 730 |
| Monitoring services / selectors / commands / model modules | 11 / 7 / 2 / 2 | 11 / 7 / 2 / 2 |

The reduction concerns repeated work and competing scheduling rules.
The application grew by 232 Python lines versus integrated main.
The durable check adds one operator path and one private replacement
file for the pilot. Per-loan schema, history and production settings
are unchanged. Preserve compatibility routes, jobs and tests while
their demonstrated readers and operational responsibilities remain.

### What changed after integration

- The [field review](../adr/2026-12-29-portfolio-review.md#minimum-state-and-compatibility)
  distinguishes the comparison inputs from the full compatibility record.
  The pilot selects only 11 named snapshot fields and the PK. It bypasses
  the command's daily reconciliation bookkeeping. Currentness still guards
  saved reads, exception claims and communication. There is no new schema,
  worker, queue, algorithm, migration or infrastructure dependency.
- An overlap probe exposed a first-publication race. Pausing after the
  last source check and saving a quote directly in another transaction
  left one CURRENT row disagreeing with live risk. The ordinary authorized
  quote service and workbook import already lock the Workspace. The
  shared rate and policy signal now takes the same NO KEY UPDATE lock
  before selecting affected rows, including for direct model saves.
  One extra lock query per applicable source save protects the first
  publication. Subsequent invalidation remains set-based. Retain the
  lock order and the worker's nonblocking first claim. The existing
  restricted concurrency test now includes the direct rate writer.
- An optional operator path tells the existing collector to expect the
  bounded review. A missing receipt cannot fall back to a healthy daily
  report. [Host procedure](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/docs/flows/platform-console.md#bounded-portfolio-review-rehearsal)
  covers a new start, failure, missed dispatch, recovery and reversal.
  Test doubles supply unit status locally. The installed production
  configuration is unchanged. The five-minute test interval reduces
  maximum wait by 300 seconds relative to the original proposal.
  Startup plus a complete ordinary scan must fit the other 600 seconds.
  Do not overlap scans or assume the timer replays missed work. Require
  an immediate review on recovery and a follow-up scan for commits
  behind its cursor. Continue servicing through per-loan commits and
  skipped locked loans. Retry every error or skip. A source moving and
  reversing between observations can still escape detection.
- The full operational V14 contract remains necessary for now. Replacing
  complete initial evidence with a partial row would break saved readers
  and the daily fallback. Once the last pilot scope is accepted, remove
  daily dispatch, repair and successful due hints together, with rollback
  through the prior compatible release. Keep evidence expiry, failed-work
  retry and source fencing. No destructive cleanup follows automatically.

### Local observation and counter evidence

Fictional PostgreSQL, Python 3.14, restricted review role. The extended
`WorkerEfficiency.test_review_after_gap` uses both licences, mixed items,
an appraisal case and a simultaneous shock to both metal rates after
three calendar days. The very high silver quote intentionally forces
crossings. It is a stress input. Interrupt after one 100-loan page,
restart immediately from the beginning and compare against live facts,
initial work IDs, confirmed resolution links and notice counts.

At 1,000, initial publication took 68.137 s. A small gold move refreshed
one compatibility loan in 0.518 s. The disrupted shock took 69.416 s
including the first 5.859 s before restart, with 866 critical LTV cures,
100 new delinquency events and no notices. Repeat took 0.471 s, with
no writes. The first version counted refreshes only after restart.
The larger run counts both portions. A nonzero count of past daily
hints is expected and does not measure unresolved pilot exceptions.

The 9,000-loan run shared the local PostgreSQL instance with the loan
test shards for most of its duration. This was a service-level stress
test with an injected interrupt. It excluded command startup, scheduled
wait, per-source invalidation and process relaunch. RSS is the process
high-water mark including fixture construction. Cluster WAL includes
other tests and is unsuitable for attribution.

| 9,000 loans | Elapsed s | CPU s | Peak MiB | Refreshed | SQL | Rows written |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initialize | 952.971 | 637.000 | 347.7 | 9,000 | 539,534 | 32,097 |
| Small gold move | 6.543 | 4.516 | 376.8 | 1 | 1,994 | 2 |
| Three-day gap, both metals and restart | 939.824 | 609.406 | 376.8 | 7,800 | 545,855 | 47,995 |
| Repeat | 4.002 | 2.672 | 378.7 | 0 | 1,901 | 0 |

The interruption came at 11.093 s after 87 committed publications.
The last alert committed at 939.822 s. The writer recorded 7,799
critical LTV cures, 900 delinquency entries and 2,699 DPD bucket changes.
3,599 DPD and 3,599 maturity alerts remained. All supported live
comparisons, existing identities, resolution references and the no-notice
check passed. The 1,200 still-due hints produced no new work on repeat.
The previous 553.771 s sample used a smaller shock and different load.
Neither time is a host guarantee. Do not infer a regression ratio.

**The exceptional interval failed.** A 300 s wait plus the earlier
553.771 s scan would leave 46.229 s for startup and other delay. Even
with zero wait, the new shock exceeded 900 s. Five-minute starts are
a rehearsal proposal only. Initialize before activation and check the
established book. Flag an overrun, finish the scan and follow up
immediately once. If overload persists, investigate and restore the
exclusive daily fallback under the approved pilot procedure. Do not
create an overlapping retry loop. Measure time to the last exception
and counter latency together on Linux before agreeing an exceptional
limit. The ordinary 15-minute target remains unchanged.

The 1,000 and 9,000 tests began before the direct-save fix. In the
post-fix 125-loan test, 87 publications committed before interruption,
108 in total. The shock took 14.448 seconds, with 107 LTV cures and
zero repeat writes. A separate 80-loan race used two simultaneous scans,
20 principal payments and one direct repricing. The two scans reported
37 and 38 skips and 2 and 5 errors respectively. These counts overlap.
Immediate retry selected three loans, completed all three and left
zero selections on repeat. All 79 live positions and all 133 open alerts
matched. One compatibility loan remained separate. No notice was created.
Payment service P95 was 0.082 seconds. An earlier run using record_quote
also converged. This exercises claim recovery, without simulating dispatch
or permitting competing services in a pilot.

### Large direct exports

The owner kept complete PDFs after reviewing the timings. No new cap,
delivery migration or queue. A single busy web worker can delay other
users. The [earlier host study](../implementation/lean-cloud.md) recorded
one web worker. The following is local Python time during other test
activity. It excludes authentication, network and browser download.
High-water memory includes the test runner and earlier formats.

| Active loans | Coverage selection | CSV render | Excel render | PDF render | LTV-ranked directory Excel, end to end |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 0.194 s | 0.015 s | 0.308 s | 2.638 s | 1.811 s |
| 4,000 | 0.405 s | 0.111 s | 1.060 s | 12.938 s | 7.315 s |
| 9,000 | 0.618 s | 0.101 s | 1.950 s | Unmeasured | 17.564 s |

Reproduction used WorkerEfficiency.seed_current with mixed items,
a second series, half as many fictional borrowers, gold 3,000 and
silver 110, plus one compatibility record. After ANALYZE, use
get_owner_report with export enabled, _owner_dataset and
render_report_dataset in sequence. Use export_loan_directory on active
ordinary loans sorted by descending LTV. Peak at 4,000 rose from 212.0
MiB after Excel to 341.9 MiB after PDF. At 9,000 the process reached
298.2 MiB without the large PDFs. At that size borrower concentration
selected 4,501 rows in 2.417 s and Excel took 0.750 s. Upcoming maturities
selected 900 in 3.489 s and PDF took 1.633 s. Interest ageing enforced
its existing 1,000 limit and rendered 1,000 rows to PDF in 2.867 s.
Cash and exception fixtures had no activity, so they provide no volume
proof. Existing queues and their claim and expiration boundaries remain
as described in M4. Warm pickup is a reason to keep the report resident
pending the combined host comparison. No idle wake-up reduction claimed.

### Owner review and evidence boundaries

The offline Chromium walkthrough at 390 and 1365 px checked live and
saved detail, Loan health, visible overdue days and shortfall, missing
support and separate 20% gold and silver trials. A misleading count
showed zero unknown when one loan lacked a usable assessment. The
shortfall card now counts every unvalued eligible loan. The separate
prepared report and platform fixtures verified waiting, ready, expiry,
download, fresh and overdue recovery points and Workspace-owner denial
of platform health. Owner comprehension and acceptable waits remain open.

With monitoring stopped, 122 accepted loans over two licences and one
historical case exercised 18 LTV order, metal and performance combinations.
For each combination every 25-row page matched the ordered loan IDs and
LTV percentages in the complete Excel download. The unfiltered set had
122 accepted tickets, gold 81 and silver 52, including 11 mixed tickets
in both. A separate 246-loan accepted fixture plus one compatibility
record checked the highest per-borrower LTV and matching Excel ordering
for 124 parties on three pages. Eleven further selections checked ticket,
licence, series, borrower ID and search, both date limits, bronze and
combined, historical and review records. The latter two and bronze had
no matches. No snapshot was generated. Real
portfolio prevalence and historical exceptions remain unverified.

### Regression results and decision

One local loan suite on the integrated tree, using the three class lists
from ci_loan_tests --plan-only, separate reused PostgreSQL test databases,
Django test settings, Python 3.14 and --durations=0. All lists started at
13:55:38 IST. The last runner finished at 14:41:59, about 46 min 21 s
including command startup. Discovery and actual count were both 3,334.
No skipped tests were credited. This is the complete **loan** suite,
excluding non-loan CI jobs. The source included the narrow comparison and
health changes. The processes started before the final signal lock,
Loan health wording and last collector file guard. Focused checks below
cover those changes. Only a future exact-head workflow can certify the
whole release revision.

| Shard | Passed | Database setup s | Django test s | Runner total s |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,018 | 2.119 | 2,635.023 | 2,639.613 |
| 2 | 1,122 | 2.020 | 2,770.536 | 2,775.104 |
| 3 | 1,194 | 1.995 | 2,520.843 | 2,525.400 |

- Adding reported **case** durations across shards gives 992.242 s for
  223 tests in monitoring_*, risk_*, live_risk_boundary and
  reassess_pawn_loans_command. The five audit modules account for
  163.623 case seconds across 40 tests. This excludes shared setup and
  teardown and cannot be compared directly with the earlier standalone
  315.631 / 246.984 / 191.304 second A/B/C runs. Retain the earlier
  39.4% sample improvement, with its stated limits.
- For directory_export, owner_reports, loan_report_jobs, report_exports
  and pledge_book_reports, 95 cases sum to 79.079 s. Linux offline
  discovery in the local age image passed 62 backup checks in 2.387 s
  and 12 separate off-site retention checks in 0.491 s versus the prior
  74 in 1.664 s. Neither proves a resource improvement or recovery SLO.
- The direct-rate regression failed before the shared lock. The interim
  38-test run passed the database race but one signal mock failed three
  date subcases because it omitted the new lock context. The corrected
  25 unit checks passed in 0.316 s. The 83-test follow-up including
  quote concurrency, RLS, workbook exchange, signal scope, first
  publication and system health passed in 83.994 s. The 36-test follow-up
  with the browser, filters and 125-loan restart passed in 114.074 s.
  These include local probes and overlaps. Do not add them to discovery.
- CI selection, shard and application boundary checks passed 38 in
  6.104 s. Quality covered 42 changed Python files. The earlier main
  workflow took 18 min 18 s. Hosted candidate duration, installation,
  image build, browser and release checks remain unmeasured. Local
  concurrency and database reuse preclude a hosted percentage claim.

**Matrix outcome at local handover** ? 41 PASS, 4 FAIL, 19 BLOCKED
and 10 RETAINED WITH JUSTIFICATION. The failures are daily publication
in the normal launcher, the original shock allowance, the installed
backup cadence and the footprint reduction versus production. These
rows have different business consequences. Daily fallback is intentional,
and footprint reduction is a comparison, not a reason to delete required
evidence. Production is blocked independently by capacity, recovery,
owner decisions and exact-revision checks.

### Next authorized steps required for release

1. Obtain access to an isolated, approved representative copy and perform
   the aggregate alert census. Reconcile validity, age, new versus existing
   work, inactive history, appraisals and owner action without contacting
   borrowers or publishing private rows.
2. On isolated 2 GB Linux with about 50 GB disk, measure the entire stack
   and timer including cold startup, missed starts, single-service
   exclusion, first publication, both-metal repricing, restart, concurrent
   payments, large direct exports, queued jobs and backups. Enforce the
   M6 latency and headroom gates below. Verify across Workspaces. The 1 GB
   comparison is optional. No local evidence supports downsizing.
3. **Review backup frequency separately from the two-hour restore.**
   Rehearse encrypted generation, remote publication, independent readback
   and guarded retention. Start near three hours only if successful time,
   delay and a failed attempt plus retry fit in 60 minutes. A 45-minute
   failure plus 15-minute delay leaves no retry time. If necessary test
   two-hour starts with up to 10 minutes dispatch, 45 minutes failed
   attempt, 10 minutes retry delay and 45 minutes success. That envelope
   leaves 10 minutes before four hours, subject to matching media and
   runtime coverage. Measure costs before adoption. Independent restore
   remains required in [0B](#next-milestone).
4. The owner approved development integration under 0A. Resolve O1, refresh
   main and repeat applicable checks on the reviewed head. After
   integration require the exact main workflow and matching tested image.
   Obtain owner acceptance of service limits,
   recovery and the Chromium walkthrough. Follow the [release and rollback
   sequence](#release-sequence-and-recovery). No pilot, production timer, retention,
   worker or deployment change is authorized.

## M0 and M1 inventory

~~~text
Caddy -> Gunicorn / Django -> Workspace context -> PostgreSQL with forced RLS
    accepted balances + custody + rates + policy -> live screens / exports
    historical inputs + appraisals -> dated readers / compatible assessments
    monitoring -> assessment -> immutable transition -> open staff work
    independent approved notice -> Notify v2 -> provider receipts
    report requests -> restricted report command -> private artifact or result
host timer -> pg_dump -> encryption -> off-site readback -> guarded retention
    separate media, configuration and image custody -> independent restore
~~~

| Requirement | Implementation and decision |
| --- | --- |
| Current position and pricing | current_position, collateral_valuation, monitoring_inputs and risk classify live_risk. rate_impact batches the same maturity, performance, LTV and metal rules for lists, borrower ranks, shock and dashboard_health. Check unknown and excluded loans separately. |
| Operational observations | risk_snapshots owns locked publication, source fingerprints, errors and events. risk_alerts owns source identities, severity and confirmed recovery. risk_signals and source services invalidate inside the source transaction. Retain the row lock fence and stale markers for evidence readers. |
| Compatibility and authority | risk_portfolio and assessment_evidence guard saved reads. monitoring_readiness and monitoring_status explain availability. risk_communication_readiness and risk_borrower_notices require fresh support and separate consent, authorization and review. Old saved evidence cannot authorize a send. |
| Daily compatibility | risk_scheduling repairs due hints and backs off failures by 5, 15 and 60 minutes. Missing records, late invalidations, first publication, manual refresh and older agreements still need safe recovery. No schema retirement. |
| Lightweight work | Dashboard, details, directories and ordinary owner reports remain request reads. Individual tickets, statements, direct CSV/XLSX, print and saved reprints keep their existing access and integrity checks. Large synchronous paths still require size and latency verification. |
| Background generation | prepare_pledge_book_reports runs Form E PDF/Excel, portfolio JSON summaries and Business Data workbook jobs. The first two share session claims. File cleanup differs from clearing a digested result. Workbook imports need fresh locks and exports need consistent snapshots. Keep three existing tables and one command. |
| Backup | run_operational_backup, production_operational_backup, publish_operational_backup, retain_operational_backups and check_backup_health separate capture, publication, expiry and local evidence. Keep the scheduler lock, sequential encrypted upload and full readback, protected generations, two local plus uncovered, three remote plus seven daily. No new WAL service. |

### Historical baseline

The [host study](../implementation/lean-cloud.md) measured 1,967 MiB
total, 825 MiB available on resample and 244 MiB swap used. Cgroup
current/peak MiB were web 306/330, reports 69/170, monitor 150/164,
PostgreSQL 388/470 and Caddy 30/62. Peaks were asynchronous. Database
size was 2,639,797,271 bytes, one active probe, 100 connections allowed.
Summary, workbook and Form E scans were 479,637, 949,555 and 479,671
respectively with empty queues at sampling. They are cumulative counts.
The worker selected 8,990 in 24 hours. Cold monitoring took 25–27 s
on the earlier Linux host. Local Docker Desktop exposes about 7.6 GiB.
It cannot certify a complete 2 GiB or 1 GiB host.

Web, proxy and database must serve interactive requests. A warm monitor
drains daily work in batches of ten with 5 s busy and 300 s idle delays.
The warm report service avoids repeated Django startup and polls at 5–30 s,
one job per family per Workspace per round. Ten minutes is the current late
queue diagnostic. PostgreSQL releases session claims on death, workers
fail interrupted RUNNING jobs and clean results. Workbook transactions
roll back. Health and disk checks run separately. Scheduled storage, mail,
receipts and backup are transient. Keep bounded Docker and journal logs,
review disk, images, media volumes and recovery holds before housekeeping.

## M2 and M3 local results

The owner selected a normal observation interval of at most 15 minutes
on 29 December. Observe current conditions and retain committed history.
Flag missed scans. A move and reversal between observations is outside
the guarantee. A successful scan never implies continuous surveillance.
Long outages compare the last observation with the current book. Earlier
prices and actions remain available for investigation. Never recreate
unobserved incidents, infer earlier debt or replay a communication.

The fictional rehearsal uses an explicit one-shot
`reassess_pawn_loans --workspace-id ID --review-portfolio --batch-size 100`
under a restricted role on isolated local data. Production activation
remains unauthorized. The high-water ID bounds each book. Pages use
the active Workspace context. A still-current V14 needs no new decision.
Pending positions use live risk. Missing baseline, incompatible sources,
changed conditions, unsupported evidence and existing notice links use
the established per-loan writer. It rechecks active state, locks, source
fingerprints and time boundaries. Publication, events and alerts commit
together. No new per-loan deadlines or deferral proofs. Full evidence
is retained for the first observation because event links are mandatory
and a previous policy and condition are needed even before a breach.

The shortfall regression initially lost both transitions at a constant
critical severity. On a debt of 925, collateral values of 1,000, 900,
925 and 950 should record entry and exit once each. The common writer
uses validated coverage evidence. A band change carries the shortfall
indicators in event metadata. A crossing inside one band records
`COLLATERAL_SHORTFALL_CHANGED` with the previous and new booleans.
The original LTV alert stays open until the policy breach clears.
Missing coverage cannot establish a shortfall cure. No historical backfill.

Rate changes still mark old evidence stale inside the source transaction.
A changed price without a change in condition can leave that evidence
stale. Live financial reads reflect the quote. Saved status filters,
assessment diagnostics and reminders remain conservative. The saved pending
count is **not** the review backlog. Read the review start, result,
skipped claims and errors. Repeat failed or interrupted scans. A failed
loan keeps its existing retry delay while other loans progress. Count a
loan waiting for retry as skipped so that the scan cannot report success.
Do not run automatic discovery alongside this pilot on the same book.

### Comparable 100-loan experiment

Fictional local PostgreSQL, one legacy loan plus 99 accepted loans,
one initialization then a small gold move from 3,000 to 3,010, two
midnights and a move to 6,000 on day three. Fresh Django processes,
batches of 100. Measurements below exclude seeding, initialization,
source writes, audit and startup. Python CPU and process high-water
memory include different amounts of runner overhead. Other tests were
active. Daily uses the production algorithm on integrated source, not
a new deployment of PR 88. The material run used the preserved checkout.

| Algorithm | Refreshes | SQL | DML statements / rows | CPU s | Wall s | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | 400 | 21,272 | 935 / 935 | 31.625 | 45.460 | 198.4 |
| PR 93 material | 132 | 8,835 | 592 / 814 | 13.625 | 18.964 | 203.1 |
| Review | 122 | 8,222 | 577 / 577 | 11.266 | 15.673 | 193.4 |

Daily and review cluster WAL deltas were 20,457,368 and 2,233,744
bytes. Concurrent databases, checkpoints and full-page writes make these
unsuitable for attributing savings. The earlier harness did not sample WAL.
Review initialization cost 11.954 s and 6,012 statements. The four further
scans took 0.319, 1.494, 4.093 and 9.767 seconds. The small move only
refreshed the compatibility loan. Repricing cleared 79 critical breaches.
All runs compared live amounts and classification by loan, verified open
kind and severity and ended with 39 maturity and 39 delinquency alerts.
Technical status changes differ as expected. Separate tests check original
source identity, unknown valuation, confirmed recovery and skipped locks.
No extrapolation to a production detection or memory guarantee.

After correcting the retry count, the 100-loan repeat again produced
122 refreshes and 577 DML statements in the four follow-up scans.
It took 21.157 s. These times vary under concurrent local testing.

### 1,000-loan review

The same sequence with 999 accepted loans and one compatibility case
used a peak of 217.1 MiB in the runner. Elapsed time per step starts
at dispatch of the review. It excludes waiting for a scheduled start.

| Step | Refreshed | SQL | DML | Wall s | Last alert commit s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initialize | 1,000 | 59,734 | 3,497 | 152.285 | 152.285 |
| Small move | 1 | 294 | 2 | 1.968 | No alert write |
| Midnight 1 | 101 | 7,790 | 801 | 22.776 | 22.775 |
| Midnight 2 | 300 | 19,024 | 1,096 | 56.905 | 56.521 |
| Reprice | 800 | 52,632 | 3,898 | 158.104 | 158.103 |

The last step produced 799 critical LTV cures and 700 severity changes.
The test checks loan-level live classifications, alert severity, retained
identities and linked resolutions. The price invalidation still leaves
1,000 due hints after the small move. A scheduler based on that count
would repeatedly visit unchanged loans. Use the scan outcome instead.

### Three missed days on a mixed book

Use `test_review_after_gap` on separate disposable databases, with
MONITORING_SIZE=4000 or 9000 and MONITORING_MODE=daily or review. One
Workspace per run, two licences and one retained appraisal case. The
accepted loans rotate across 2,666 or 6,000 fictional borrowers, each
with one or two loans. Every third accepted loan is silver only, every
twelfth has both metals. The rest are gold only. Silver stays at 110.
Observe gold at 3,000 and then 3,010. Advance the observation clock to
midnight three calendar days later, change gold to 6,000 and repeat
immediately. This simulates missed observations, not a real host outage.

The large runs used the service before the additional shortfall evidence
at 89c21858. The 100-loan repeat used that change. The daily and review
runs use the same integrated service, with 100-loan batches. For 25873c99
the local test copy passed `material=True` and checked that deferred
evidence had a future deadline and material_v1 proof. No edits to that
checkout. All processes shared a local PostgreSQL instance. Wall times
include contention and exclude seeding, quote invalidation, independent
audit, timer delay and startup. These are single observations.

| 4,000 loans | Initialize s | Small move refreshes / s | Catch-up refreshes / s | Last alert commit s from restart | Repeat s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Daily | 410.328 | 2,667 / 262.168 | 4,000 / 391.325 | 391.231 | 0.832 |
| PR 93 material | 421.609 | 268 / 36.636 | 2,667 / 290.964 | 290.780 | 3.313 |
| Review | 409.390 | 1 / 2.763 | 2,667 / 274.452 | 274.451 | 2.203 |

| 4,000 after initialization | SQL | DML statements / affected rows | Python CPU s | Wall s | Peak process MiB | Final evidence MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | 395,662 | 22,531 / 22,531 | 429.188 | 654.325 | 309.3 | 33.02 |
| PR 93 material | 196,942 | 15,942 / 21,465 | 210.656 | 330.913 | 291.1 | 30.24 |
| Review | 179,897 | 15,333 / 15,333 | 184.437 | 279.418 | 271.2 | 35.02 |

Peak includes test infrastructure and earlier steps. Final storage is
allocated space for snapshot, event and alert tables including indexes
and TOAST via pg_total_relation_size. Fewer writes did not reduce this
allocation. Concurrent WAL includes the other databases. On repeat review
read all 4,000 IDs and ran 851 statements against 12 in the other modes.
It left 1,333 due hints for unchanged positions. Every repeat wrote zero
rows and generated zero events.

At all four steps the 4,000-loan runs matched on the multiset of open
alerts by fixture ordinal, kind and severity, and new events by ordinal
and type excluding technical STATUS_CHANGED. The local comparison used
the accepted loan creation order and a separate key for the retained
event stream. Open accepted-loan alerts stayed at 6,264 through the
small move. Catch-up produced 7,198 material events including 2,133
critical cures, 400 delinquency entries and 1,199 DPD band changes.
The remaining 4,531 alerts comprised 1,333 critical LTV, 1,599 maturity
and 1,599 delinquency. Within each run the harness checked live accepted
amounts, classifications, alert and source IDs, linked resolutions and
the absence of borrower notices. No raw traces are committed. This does
not establish identical timestamps or historical event payloads.

| 9,000 review | Refreshed | SQL | DML rows | CPU s | Wall s | Last alert commit s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initialize | 9,000 | 539,534 | 32,097 | 610.141 | 894.261 | 894.261 |
| Small move | 1 | 1,994 | 2 | 4.000 | 5.791 | No alert write |
| Three days and gold repricing | 6,000 | 400,623 | 34,495 | 362.609 | 553.771 | 553.722 |
| Repeat | 0 | 1,901 | 0 | 2.422 | 3.735 | No alert write |

The 9,000-loan test process peaked at 377.4 MiB. Initial open work on
accepted loans was 14,097. Catch-up recorded 4,799 critical LTV cures,
900 delinquency entries and 2,699 DPD band changes. It left 10,198 open
alerts. These cases deliberately concentrate overdue and undersecured
loans. Staff workload cannot be inferred from this distribution.

**Timing limit.** The owner requires a normal review within 900 seconds.
A ten-minute start interval leaves 300 seconds for dispatch and work.
Only 5.739 seconds remained even with immediate dispatch for first
publication at 9,000. Establish the baseline before enabling a pilot.
The measured combined shock and catch-up exceeded the 300-second budget
by 253.771 seconds. With a full ten-minute wait the last alert would
arrive after 1,153.722 seconds plus startup. This is a scenario calculation,
not observed dispatch latency. Three missed calendar days remain a gap.

For rehearsal, require immediate catch-up on restart and measure through
the final alert and a clean repeat. Test a 15-minute recovery budget from
restart (553.771 + 3.735 seconds locally leaves 342.494 seconds for
startup and contention). Flag the original missed reviews regardless.
This is a proposed test limit, not an agreed exception. Repeat under load
with both metals repriced and actual scheduling. Neither the combined
shock nor a quiet scan proves a production upper bound.

### Financial reads with monitoring stopped

Twenty observations per operation per size, nearest-rank P95 in seconds.
Local Django test client including rendering for GETs, service time for
payments. Two licences, gold and silver, one historical exclusion, synthetic
loans concentrated on one borrower. This is not a realistic customer mix.

| Active | Lookup | Payment | Dashboard | Loan health | Shock calculation | Peak MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 0.327 | 0.044 | 0.456 | 0.790 | 0.070 | 212.8 |
| 4,000 | 0.445 | 0.029 | 0.572 | 0.974 | 0.153 | 218.1 |
| 9,000 | 0.672 | 0.038 | 1.045 | 1.837 | 0.323 | 224.7 |

Health used six queries at each size. The read-only comparison matched
999, 3,999 and 8,999 accepted loans against the optimized coverage readers.
For reproduction use the named methods `test_stopped_worker_scale`,
`test_mixed_midnights` and `test_overlapping_work` in
`scripts.check_monitoring_worker_efficiency.WorkerEfficiency` with the
Django test settings on disposable local databases. For mixed midnights
set MONITORING_SIZE, MONITORING_SMALL_MOVE=1 and MONITORING_MODE to
daily or review. Run material only at the preserved checkpoint.

## M4 reporting and recovery

Keep live financial summaries and individual documents on their established
paths. Monthly and portfolio summary selection probes beyond 1,000 loans.
Form E limits are 1,000 for PDF and 500 for Excel. Larger jobs stay on
the restricted worker. It checks actor and Workspace again at publication.
Summary generation uses a read-only repeatable-read transaction and a
digested result. Form E rechecks sources and private storage. The shared
session lock is distinct per family. Only one claimant can publish.
An expired or interrupted result requires a fresh request. Workbook
cleanup now runs with selection. An idle round exits before opening a
second workbook transaction. Empty three-family rounds fell from 37 to
27 captured SQL statements, with no job writes or advisory claims.
Workbook import and export isolation and private cleanup remain separate.

The 2,500-loan monthly statement took **132.916 s** on an initial
unanalyzed load and missed the 30 s gate. After ANALYZE it took 0.618 s.
Another run without explicit analysis took 2.187 s. Each used 24 queries
and matched closing principal. Statistics, caches and host contention
were not independently controlled. Keep the initial failure visible.
After import or restore, refresh planner statistics under maintenance
authority and retest the actual filtered report. The opt-in measurement
in scripts/check_owner_report_performance.py accepts MONITORING_ANALYZE=1.

### Monthly statement follow-up

Before the fix, a restricted-role replay of the 2,500-loan search
estimated one matching row. PostgreSQL planned a nested loop through
the filtered book for each accepted balance and joined the loan table
again for the agreement date. A single loan query now follows the
one-to-one accepted balance. The complementary selection includes loans
with no balance and unaccepted migration previews. Daily reconciled
cash continues to use dated principal evidence.

| Local test database | Previous query (s) | Direct relationship (s) |
| --- | ---: | ---: |
| Local | 40.942 | 0.959 |
| Benchmark | 20.390 | 3.275 |
| Operations | 20.925 | 4.755 |

Each column used three concurrently launched test processes on the
same PostgreSQL instance, a separate fictional test database per process,
the same existing scale fixture and a restricted reader. Times include
EXPLAIN sampling, without explicit ANALYZE. The plan confirms repeated
loan joins and the test reproduced a timeout. There was no plan capture
in the initial 132.916 s run, so its full delay remains unattributed.
Do not infer comparable speedups on other distributions or hosts.

Uninstrumented CurrentOwnerReportScale.test_current_scale used 24
queries each at 1,000, 2,500 and 5,000 loans, taking 0.741, 1.854 and
6.452 s respectively. The 2,500-loan run with ANALYZE took 0.822 s.
OwnerReportScale.test_owner_scale checked 10,000 imported closed loans
in 22.169 s with 126 queries and preserved unavailable-history warnings.
All passed the same 30 s gate and closing principal checks.

QueuedOwnerReportScale.test_monthly_delivery reuses the restricted report
fixture with 2,500 matching accepted loans and one excluded retained loan.
It confirms the large-job path, reads the checked result, verifies closing
principal of 1,250,000 and downloads a private XLSX. A separate rehearsal
launched prepare_pledge_book_reports once per request in fresh Python
processes scoped to the fictional Workspace and restricted database role.

| Execution | Statistics refreshed | Pickup (s) | Through completion (s) | XLSX (s) |
| --- | --- | ---: | ---: | ---: |
| Warm summary pass | No | 0.029 | 1.955 | 0.177 |
| Warm summary pass | Yes | 0.023 | 2.381 | 0.125 |
| Cold report command | No | 4.865 | 8.653 | 0.239 |
| Cold report command | Yes | 4.710 | 7.412 | 0.122 |

Pickup runs from job creation to generation start. Completion includes
pickup, generation and publication, plus process exit in the cold runs.
XLSX is a subsequent local Django client request. Both workers were
dispatched immediately. The cold processes peaked at 140.2 and 140.3 MiB.
No timer delay, other queued work or competing backup was simulated.
Keep the warm worker until the full-host queue meets the agreed delay
including polling, cold starts and simultaneous requests.

### Backup policy recommendation

Only verified generation time counts toward the four-hour target. A new
receipt for an old dump can no longer give a healthy console reading.
At 14,401 seconds the host check warns. The existing five-hour critical
threshold remains. Failed service work or inconsistent evidence cannot
turn green. A local check cannot prove current remote bytes or media.
Keep the independent host timer, native compressed dump, bounded multipart
option, encrypted publication and readback before expiry. Scheduled
attempts alone do not establish a recovery point. The documented twice-daily
profile cannot meet four hours. Even four-hour starts leave no verification
margin. The PR 88 record includes a 25 min 17 s run and restoration of
the 15-minute timeout. The slower run would exceed that limit.
Rehearse a **three-hour** interval with a 45-minute execution budget and
15 minutes for dispatch delay, only after authorization. A failure still
needs an immediate alert and a verified retry before the previous point
expires. Measure combined database, media, runtime and configuration age.
Preserve all protected checkpoints. Compare actual transfer and retention
cost before adoption. Revisit WAL only if full captures cannot meet the
objective on the measured host. WAL alone cannot recover media.

## M5 maintenance and coverage

The fixed inventory includes tracked Python, HTML, YAML (.yml), systemd,
shell and Markdown paths matching monitor, risk, delinquen, report, backup,
rate_impact, current_position, dashboard_health, simple_business_jobs,
system_health or worker_health, plus changed paths. Count physical lines,
including whitespace. Separate test modules, explicit monitoring and report
benchmarks, migrations, documentation and CI selection from production.
The test count below is named test methods in that scope, not executed cases.

| Revision | Production files / lines | Test files / lines / methods | Migration files / lines | CI files / lines |
| --- | ---: | ---: | ---: | ---: |
| PR 88 | 92 / 16,070 | 54 / 25,654 / 557 | 13 / 589 | 2 / 545 |
| PR 93 | 92 / 16,677 | 54 / 27,068 / 568 | 13 / 589 | 2 / 565 |
| Main | 92 / 16,074 | 54 / 25,949 / 557 | 13 / 589 | 2 / 545 |
| Candidate | 92 / 16,315 | 54 / 26,446 / 560 | 13 / 589 | 2 / 571 |

The net increase over main includes the restricted, aggregate-only alert
census and clearer health and financial evidence. The census covers age,
kind, severity, support, last relevant event, outstanding notice and action.
The reduction against PR 93 comes from avoiding a third mode, deadline
proofs and a second scheduling pass. No new table or runtime dependency.

| Mechanism | Daily release and main | PR 93 | Candidate |
| --- | --- | --- | --- |
| Financial paths | Detailed live, narrow bulk, dated compatibility | Same three | Same three, common DPD bands |
| Monitoring choices | Daily and experimental quiet | Daily, quiet, material | Daily and explicit portfolio review |
| Long-lived monitoring and report commands | 2 | 2 | 2 default, pilot exits |
| Core monitoring records | Policy, snapshot, event, alert | Same 4 plus deadline proofs | Same 4, no quiet or material proofs |
| Deferred report families / consumers | 3 / 1 | 3 / 1 | 3 / 1, one shared session claim for 2 families |
| Report execution styles | Live, immediate artifact, queued | Same 3 | Same 3 |
| Compose monitor controls | Scope, batch size, busy and idle seconds | Same 4 | Same 4 |
| Backup workers / timer | 0 resident / 1 independent | Same | Same |

### Regression map

| Invariant | Before | Candidate evidence and consolidation |
| --- | --- | --- |
| Amounts, corrections, renewal, release and custody | Current-state workflows and live boundary tests | Same workflows now assert live and narrow exposure and LTV without snapshots. |
| DPD, maturity, expiry and policy change | Transition, scheduling and forecast tests | Keep real expiry, maturity and policy observations. Retire only the forecast expectations. Check actual rollover with the mixed fixture. |
| Escalation, valid cure and alert identity | risk_alerts, risk_integrity_recovery and risk_transitions | Retained. risk_scheduling also checks missing evidence, source preservation, price changes, retry and zero notice creation. |
| Restricted access, locks and rollback | monitoring_operations, concurrency, risk_signals and evidence guards | Retain PostgreSQL. Add owner refusal and locked review. Run invalid-link rollback and successful populated historical migration on the same disposable schema. |
| Queues, actors, expiry and interruption | loan_report_jobs, pledge_book_reports, owner_copy, simple_business_data | Shared restricted report fixture. Retain family-specific source, access, storage, CSRF, expiry, isolation and crash tests. Bound idle SQL. |
| Publication, encryption and retention | Backup pipeline, publication, health and retention | Linux run includes age round trip, wrong key, tampering and multipart interruption. Check age at 14,400 and 14,401 s. Include stream and console checks in CI. |
| Communication boundaries | risk_communication_readiness and immutable notice links | Retained. Manual approval and current evidence remain required. No send in review or screen. |
| Owner flows | Existing detail browser job | Add monitored screens to the same Chromium install and test database. Keep scale and restore rehearsals as named release runs. |
| Dispatch and exclusive coverage | Container receipts | test_system_health adds private receipt failure, absent start, conflicting scope, age, retry and independent service state. The command tests distinguish daily repair from portfolio review. |
| First publication under a price change | Worker lock tests for service writers | test_monitoring_operations also pauses a direct rate save after the final fingerprint. test_risk_signals preserves applicable scope and rollover checks. |
| Mixed collateral recovery | Single metal move after a gap | The opt-in review rehearsal changes both metals, interrupts after a committed page, then checks live facts, stable alerts, confirmed cures and a write-free repeat. |
| Valuation gaps and price trials | Gold browser fixture | check_monitoring_evidence_layouts adds the unvalued-loan count and silver trial without another browser install. |

The [baseline main run](https://github.com/rajeshr188/rokkad/actions/runs/52457668564)
took 18 min 18 s from creation to final update. Eleven successful jobs,
one skipped documentation job. Loan shards took 16:59, 15:02 and 14:33.
Portability took 16:10. Keep conservative selection and required jobs.
An intermediate discovery found 3,332 loan cases. Repeating discovery on
454ad6f2 found 3,334 across 1,018, 1,122 and 1,194 cases. Estimated times
are not measurements.
The owner requested a local checkpoint, so hosted improvement remains
unmeasured. Do not claim a 30% CI saving.

### M6 owner walkthrough

**PR 97 owner review.** The local offline walkthrough contains eleven
fictional examples at both widths. Its first seven use the application
tree at f5f85e81. The final four are the earlier report and platform
examples described below. The local file is
`outputs/phase-1a1-owner-review-expanded-f5f85e81.html`. Its 22
embedded images and section links loaded offline at both widths.
Keep generated screenshots out of Git.

For the added priority check, two separate borrowers each had 900 INR
principal outstanding and a six-month agreement. On 29 December the
seven-day report included DEMO-21, due on 1 January, and excluded
DEMO-22, already 45 days overdue. In Loan health the latter's critical
collateral breach and two high alerts preceded the medium maturity
warning for DEMO-21. Four work items represented two borrowers.
Chromium confirmed the row order at 390 and 1365 px. The notice count
did not change. The first probe selected a hidden dropdown option.
The corrected probe checked visible text. This is an additional local
walkthrough outside CI. Owner interpretation, treatment of inactive
history and acceptable operating delays still need confirmation.

Offline Chromium, fictional Django responses, 390 and 1365 px. Open the
risk overview, expand completeness, review the shortfall list and follow
the affected loan. Inspect Loan health and a missing valuation separately.
Run the gold price shock. The fixture verifies the live row and overdue
days, financial labels, coverage warning, trial shortfall and horizontal
fit. For approval repeat with the owner across multiple borrowers, both
metals, approaching maturity, alert prioritization, prepared downloads
and the separate platform recovery status. The browser test is automated
evidence only.

In a separate local browser run at both widths, request a monthly
business report, check the waiting message, run one restricted worker
turn and open the prepared result. Verify the records timestamp, expiry
and XLSX action. With a separate platform administrator, check a fixture
with two late jobs, then a verified backup aged 60 s and one aged 14,800 s.
The overdue warning and separate restore caveat were visible. A Workspace
owner received HTTP 403. These two manual rehearsal cases reused the
report and console fixtures and are outside the CI count.

### Concurrent servicing and restore

On a local database with fresh planner statistics, start the restricted
review, CSV export, 20 principal payments and a custom-format PostgreSQL
dump together. The 1,000-loan run completed review in 134.082 s and
rendered 1,001 CSV rows in 1.136 s. Payment P95 was 0.189 s. Capture
took 6.391 s for 2,240,317 bytes. After all four operations completed,
restore into a new empty database in one transaction. The elapsed time
from initial dispatch through checking 1,000 restored rows and forced
RLS on the loan table was 146.007 s. The archive is a consistent snapshot
and can predate concurrent payments. This checks neither their later
inclusion nor full accounting reconciliation.

The first attempt timed out during removal of the disposable database
while PostgreSQL waited for a checkpoint. Allow 600 s for that teardown
only. The repeated test completed including cleanup. The measured time
excludes teardown. No off-site transfer, private media or image recovery
is included. The earlier Linux host samples showed backup memory peaking
around 1.09 GB including cache and previous web and database cgroup kills.
Do not add those peaks or infer host capacity from this smoke test.

### Release sequence and recovery

1. Keep the candidate local. Recheck main and the release receipt before
   integration. On authorization run the full PR gates at the reviewed
   revision, including all relevant safety, browser and operational jobs.
   Record each conclusion. A cancelled or skipped job is not a pass.
2. Rehearse the populated forward-only lending migrations and restore
   before any deployment. Preserve the matching database, media, previous
   images, static files and configuration. Capture sequences and forced
   RLS, run ANALYZE after import or restore and verify restricted reads.
3. Release live calculations first with daily monitoring. Verify a
   transaction, document, balances, DPD, exposure, missing coverage,
   rankings and rates. Compare source and alert identities read-only.
4. Only after authorization isolate one Workspace from all daily writers.
   Run the explicit review with the restricted role. Avoid two writers.
   Rehearse five-minute starts on an established book, allowing ten
   minutes for dispatch and scan. The previous ten-minute launch plan
   left five minutes, less than the earlier 9,000-loan shock.
   Record start, finish, oldest pending exception and alert commit lag.
   Configure the persistent host-visible review receipt and compare
   it with service state. The resident container check alone cannot
   prove ephemeral dispatch. The existing 12-minute stale warning is
   conservative. A one-shot failure, missing receipt or skipped claim
   requires investigation and a repeat. A long interruption or price shock
   needs a separate measured bound before wider adoption.
5. Only after verifying exceptions, evaluate the shared report path with
   simultaneous servicing, claims, downloads and backup. Keep the current
   CPU and memory caps until the full host has headroom. Stagger heavy
   exports and backup if needed. Use independent limits and failure alerts.
   Change backup timing only after separate approval and recovery proof.
6. Retire the resident monitor or report worker only after measured cold
   starts, catch-up, shutdown and independent monitoring clear acceptance.
   Recheck web, job age, failure receipts, disk, swap, logs and verified
   recovery after each step.
7. Roll back the pilot by stopping its trigger and process, restoring the
   compatible daily configuration and reconciling stale rows in bounded
   turns. Restore the matched application version only on a compatible
   schema. Migration 0144 cannot be reversed by switching images. A full
   restore requires a separate decision and matching checkpoint. Preserve
   event and action identities, opt-outs and receipts. Never erase history,
   mark old evidence fresh or replay notices to obtain a clean status.

## M6 local acceptance record

**Release decision on 29 December 2026 — hold.** The branch is
`work/phase-1a1-simplification`. Local milestones are 3c92868f (audit
and ADR), c081ef57 (live calculations), 92881217 (portfolio review),
41adf877 (reports and backup health), c676bb74 (tests and CI) and
c95a5ebd (retry visibility). The initial evidence checkpoint is 8acac01d.
The later quote test at deda3214 checks separate commits of a dip and
reversal between scans. Both quotes survive without creating an alert
or transition. The later observed dip produces exactly one critical event.
The monthly statement change is 519c8c3c. The command deadline check is
f8356080. The shortfall evidence change is 89c21858.
During testing the local main and cached origin/main advanced to b56a345e
with the separate counter changes. This branch still starts at 3c403bf8.
Recheck both sets of origination assertions on integration. No results
here include that later main revision. There is no candidate PR, hosted
result, merge or deployment.
The owner requested local work with fictional data only. The ADR remains
proposed. Keep the daily release and recovery anchors.

### Verification runs

Python 3.14.3 with local PostgreSQL and Django test settings except for
the separate Linux and script checks. These are overlapping runs during
development. Times exclude database setup. Do not add their counts or
treat them as one run of the final revision.

| Run | Passed | Seconds |
| --- | ---: | ---: |
| Main scheduling, alerts, transitions, worker efficiency, Form E and summary jobs | 69 | 564.947 |
| Candidate same groups plus command tests | 84 | 817.751 |
| Financial workflows, live boundary, portfolios, dashboard, work views, presentation and Chromium | 132 | 291.364 |
| Evidence guards, populated upgrade, operations, signals, concurrency, recovery, communications, evidence time, completeness and system health | 84 | 1,085.673 |
| Business workbook and owner copy | 26 | 75.941 |
| Offline Linux backup, stream, publication, health and retention with age | 74 | 1.664 |
| CI selection, shard assignment, result gate and application boundaries | 38 | 7.016 |
| Mixed review at 1,000 loans | 1 | 461.210 |
| Overlap and database restore including teardown | 1 | 269.324 |
| Scheduling, command and system health rerun | 33 | 148.436 |
| Mixed review at 100 loans after retry correction | 1 | 46.469 |
| Additional local Chromium report and platform checks | 2 | 26.238 |
| Price reversal, locked writer and interrupted review | 1 | 9.726 |
| Monthly report with 10,000 retained histories including load | 1 | 95.547 |
| Queued monthly report with private download, warm | 1 | 16.347 |
| Separate cold command and download rehearsal | 1 | 26.982 |
| Post-fix origination, corrections, LTV exceptions, owner reports and job safety | 184 | 537.878 |
| Owner reports with unaccepted preview parity | 33 | 18.464 |
| Review command deadline and system health | 21 | 0.193 |
| Mixed 4,000 daily / material / review, separate test processes | 1 each | 1,097.880 / 785.342 / 722.350 |
| Mixed 9,000 review, three-day catch-up and repeat | 1 | 1,516.057 |
| Observed shortfall, lost lock, interruption and expired coverage | 3 | 39.949 |
| After shortfall change, scheduling, alerts, transitions, integrity, evidence guards, communication readiness, monitoring operations and concurrency | 77 | 687.346 |
| 100-loan gap and repeat after shortfall evidence change | 1 | 30.973 |

The local candidate timing includes more tests and competing migration
and restore activity. It does not show a runtime improvement. An early
backup test incorrectly expected a warning at exact runtime start.
Equality is valid. The test still rejects a generation one microsecond
before startup. Backup health and CI script tests passed on repeat
(54 in 4.784 s). Python quality checks covered 37 changed files.
See the monthly statement follow-up for post-fix release measurements.

### Acceptance matrix

This earlier summary records its original checkpoint. Use the
[74-criterion audit](../implementation/phase-1a1-completion-audit.md#acceptance-matrix)
and [local Linux results](#local-whole-vm-rehearsal) for current decisions.

Pass means the stated scope was observed. Fail means a measured or
documented requirement was missed. Blocked means evidence is still
needed. No skipped, cancelled or missing run counts as a pass.

| Criterion | Result | Evidence or consequence and minimum next action |
| --- | --- | --- |
| Minimum architecture, scope and rollback design | Pass | One existing command per workload, shared financial rules, no new scheduler, runtime dependency, table or migration. Keep protected evidence and separate authorization boundaries. |
| Live accepted financial position with monitoring stopped | Pass | Fictional workflows and the three scale runs matched supported positions. Unknown coverage remains visible. Historical and appraisal records keep dated evidence. |
| Bounded review, unchanged days and open work | Pass | Unchanged accepted positions avoided date-only publication. Initial, notice and compatibility assessments remain necessary for linked history and current communication evidence. |
| Alerts, history and authorized communication | Pass | Tested progression, unknown evidence, confirmed cure, stable source links, concurrent writes, interruption and retry. The review creates no borrower notices. |
| Restricted database and job safety | Pass | Focused forced RLS, lock, invalid migration, recovery, expiry and access tests passed. No authority to retire older schema or records. |
| Matched fictional comparison | Pass | The three algorithms agreed on loan-level events and open work at 4,000. This comparison excludes technical invalidation events and measures one synthetic workload. |
| Representative volume and real alert census | Blocked | Synthetic ages, debt and transactions cannot establish real action volume. Rehearse varied Workspaces and appraisal history. Only with authorization run the aggregate alert profile on an isolated copy and adjudicate unsupported alerts. |
| Five-minute scan allowance under shock | Fail | 9,000-loan catch-up took 553.771 s. A ten-minute wait can breach 15 minutes. Test immediate restart and measure both-metal repricing before choosing a trigger. |
| Normal detection within 15 minutes and outage recovery | Blocked | Elapsed scan time omits scheduling and full-host contention. Verify persistent receipt collection and missed starts, inject interruptions and measure oldest unresolved work and last alert commit at peak repricing. Confirm the recovery bound from those runs. |
| Proportionate report execution | Pass | Small requests stay synchronous. Reuse restricted generation and one claim mechanism for both long-running loan families. The workbook retains distinct write transactions. |
| Local report latency | Pass | The original 30 s benchmark passed after removing the redundant loan join. Warm and cold dispatch both produced the expected private result. |
| Report backlog and worker retirement | Blocked | Single jobs omit polling and contention. Measure pickup and completion under full-host load, agree a delay and retain the resident service until a replacement meets it. |
| Backup safeguards and failure visibility | Pass | Local tests exercised publication, encryption, tampering, wrong key, retention and stale verification. A failed unit cannot turn green through a recent receipt. |
| Four-hour verified recovery point | Fail | Documented schedule has gaps beyond four hours. Rehearse a shorter authorized cycle with verification, eligible retention, alerting and retry margin before changing any timer. |
| Independent recovery within two hours | Blocked | A local database restore cannot prove off-site recovery. Independently retrieve matching database, media, runtime and configuration with separate key custody. Time through restricted startup, reconcile balances, custody, sequences, attachments and evidence. |
| Background coordination and resident cost | Blocked | Concurrent smoke and cold report tests passed locally. Measure cold starts, overlapping peaks and resource headroom with actual host limits and timers before staggering work or removing residents. |
| Repository simplification and test coverage map | Pass | Reused fixture and lock paths, removed quiet forecasting and avoided material proofs. Retained census, error reporting and backup checks explain the increase over main. |
| Full regression, security gates and CI efficiency | Blocked | Local-only instruction prevents hosted comparison. After authorization refresh main, review the diff and open a non-draft PR. Require applicable full jobs on the exact integrated revision and compare like workloads, repeats, durations and runner minutes. |
| 2 GB Linux host and 50 GB disk | Blocked | No equivalent isolated host. Run the complete stack with proxy, web, PostgreSQL, workers, backup, logs and checks. Verify lookup P95 below 1 s, payments, Dashboard and Loan health below 2 s, at least 20% available RAM and disk, no kills and correct results. Record swap, CPU, WAL, I/O and backlog during restore and sustained trading. |
| 1 GB evaluation, secondary | Blocked | No matching whole host. Keep the 2 GB target. Repeat the same workload only where authorized. No downsizing recommendation. |
| Owner walkthrough and product acceptance | Blocked | Automated navigation passed. Review real operating priorities with the owner on fictional examples, including borrower ranking, both metals, approaching maturity, missing coverage, alert actions, downloads and recovery warnings. |
| Integrated acceptance and rollout | Blocked | Recovery schedule and missing gates prevent approval. Resolve the rows above, recheck rollback artifacts and obtain separate rollout authorization. |

Defer WAL archiving, further queue consolidation, schema retirement and
capacity beyond the agreed book sizes unless the evidence identifies a
specific unmet requirement. Stop simplifying once mandatory gates pass.
