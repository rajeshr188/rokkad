---
status: active
owner: project
updated: 2026-12-29
tags: [loans, monitoring, reports, recovery, acceptance]
---

# Phase 1A.1 architectural completion audit

**Decision — accept the direction, withhold architectural sign-off and deployment.**
There is a working simplification of exception processing, a shared report
claim, a faster monthly query and a better recovery-age check. The normal
launch path still does daily reassessment. No permanent process, report
queue, monitoring table or backup stage disappeared from the default.
The [local VM](../plans/phase-1a1.md#local-whole-vm-rehearsal) ran the
scheduled variant. Production scale and recovery remain unproven.

Read this alongside the [acceptance record](../plans/phase-1a1.md),
[accepted local decision](../adr/2026-12-29-portfolio-review.md) and
[earlier host observations](lean-cloud.md). The audit distinguishes
the frozen implementation from corrections made after it. The tables
through the regression comparison describe their named revisions. Use
the [integrated handover](../plans/phase-1a1.md#integrated-local-handover)
and the [PR 97 results](../plans/phase-1a1.md#hosted-verification)
with the updated matrix below for the current decision. The local
and hosted tests used fictional data. No production inspection.

| Decision | Finding |
| --- | --- |
| Architectural simplification | Partial. One pilot replaces one experiment. The candidate is smaller than PR 93 but larger than deployed source. Unchanged eligible loans avoid date-only rewrites only in review. |
| Functional implementation | The workflow exists end to end locally. One broken diagnostic and unsafe wording in the census were corrected after the checkpoint. A reliable scheduled pilot and verified recovery cycle are outstanding. |
| Local correctness | Specific regressions, workload comparisons and the lifecycle below provide evidence. Earlier overlapping runs missed the broken default command. No full integrated guarantee. |
| Repository and tests | PR 97 preserved 3,334 loan occurrences. Its full workflow took 23.7% less elapsed time than PR 92. Monitoring case time fell 26.0% in this sample. |
| External capacity | Unverified. Whole-host 2 GB acceptance is necessary. Retain that size until proven. 1 GB remains secondary. |
| Deployment | Hold. Preserve the deployed release, original candidate, recovery artifacts and current daily writer. |

## Which changes belong to this phase

| Key | Frozen source | Meaning |
| --- | --- | --- |
| A | `6e7c4f7c439d96191edfa5790cb453c93b7c84dc` | PR 88, last documented production source |
| B | `25873c9924b15be8f200b85b73ae423aaae80697` | PR 93 comparison branch, common ancestor with C at 090edba1 |
| Base | `3c403bf819e9baf035b361b840b5df7d6987df90` | Integrated source immediately before the 13 phase commits |
| C | `454ad6f20c506371d24aedd0e2efa051fb147940` | Requested checkpoint on work/phase-1a1-simplification |

The inventory used the full tracked Git diffs and blob contents, with
separate review of the writers, readers, service launchers and tests.
Reproduce the change totals with `git diff --no-renames --numstat A C`
using the hashes above. Each cell gives changed paths and inserted / deleted
lines. The middle column compares two endpoints, not a merge or rollback.

| Change category | A to C | B to C | Base to C |
| --- | ---: | ---: | ---: |
| Application Python | 86 +4,805 / −2,475 | 17 +403 / −779 | 19 +822 / −609 |
| Operational and support scripts | 2 +17 / −6 | 2 +17 / −6 | 2 +17 / −6 |
| Templates | 42 +265 / −248 | 19 +153 / −142 | 3 +31 / −14 |
| JS and CSS | 3 +58 / −9 | 2 +57 / −8 | 0 |
| Tests, fixtures and measurements | 90 +6,276 / −2,360 | 16 +551 / −1,119 | 15 +1,207 / −710 |
| Migrations | 2 +285 / −0 | 0 | 0 |
| CI | 2 +29 / −3 | 1 +8 / −2 | 2 +29 / −3 |
| Documentation | 21 +1,080 / −123 | 11 +783 / −633 | 9 +754 / −32 |
| **Total** | **247 +12,783 / −5,192** | **68 +1,972 / −2,689** | **50 +2,860 / −1,374** |

**Attribution matters.** PRs 89–91 and 94–96 brought release records,
lending and portability changes, repayment term preflight and shared
list controls. From A, `models/products.py`, `services/product_catalog.py`,
`web/product_setup.py`, `seed_default_loan_products.py` and the product
card, list and version-form templates disappeared. The five removed URLs
covered product list, seed defaults, version creation, activation and
retirement. Migrations 0143 and 0144 established agreed terms, renamed
LoanProductVersion to LegacyRepaymentTerms and removed LoanProduct after
data transfer. Historical identifiers and servicing remain. None of
these seven file removals, five routes or migrations are phase savings.
B predates the final preflight and shared-list work.

### Fixed tree inventory

Files / physical lines, including blank lines. These independent counts
use `git ls-tree -r` and `git cat-file --batch`. Count each blob by path
using splitlines. The narrower keyword sample in the earlier plan answers
a different question. Do not add nested rows or count a benchmark as
application code.

| Scope | A | B | Base | C |
| --- | ---: | ---: | ---: | ---: |
| Application Python | 940 / 182,924 | 938 / 185,630 | 938 / 185,041 | 938 / 185,254 |
| Operator and support Python and shell | 45 / 7,197 | 45 / 7,197 | 45 / 7,197 | 45 / 7,208 |
| HTML templates | 491 / 20,744 | 490 / 20,750 | 491 / 20,744 | 491 / 20,761 |
| static/js and static/css source | 70 / 19,093 | 70 / 19,093 | 70 / 19,142 | 70 / 19,142 |
| Deployment files including Compose and Dockerfile | 18 / 457 | 18 / 457 | 18 / 457 | 18 / 457 |
| Python tests and rehearsals | 525 / 177,324 | 527 / 181,808 | 527 / 180,743 | 527 / 181,240 |
| Migration paths | 262 / 20,054 | 264 / 20,339 | 264 / 20,339 | 264 / 20,339 |
| Tracked Markdown | 1,264 / 280,380 | 1,268 / 281,187 | 1,266 / 280,615 | 1,268 / 281,337 |
| Workflows and three CI helpers | 5 / 834 | 5 / 854 | 5 / 834 | 5 / 860 |
| Loan monitoring services | 11 / 2,352 | 11 / 2,520 | 11 / 2,352 | 11 / 2,458 |
| Loan monitoring selectors | 7 / 1,445 | 7 / 1,743 | 7 / 1,445 | 7 / 1,482 |
| Review and status commands | 2 / 302 | 2 / 393 | 2 / 302 | 2 / 341 |
| Policy and risk model modules | 2 / 291 | 2 / 291 | 2 / 291 | 2 / 291 |
| **These 22 monitoring modules** | **4,390** | **4,947** | **4,390** | **4,572** |
| Form E and summary job services plus command | 3 / 752 | 3 / 752 | 3 / 752 | 3 / 730 |

Application covers `manage.py` and Python in accounts, apps, django_project,
helpers and pages. Exclude migrations, test directories, test modules,
testing.py, browser_acceptance.py and fixtures. Tests include Python
benchmarks, browser fixtures, monitoring_load_fixtures, layout, capacity,
performance, efficiency, journey and new-loan checks, check_form_submit_guard
and standard_ticket/practice. The broader test diff also includes 13 JS
tests and two fixture files in inventory. Other Python and shell scripts
are support tools except ci_changes, ci_loan_tests and check_ci_result.
Counts exclude vendor assets, binaries and ignored local results.

The 22-module subset selects loan services and selectors containing
`risk` or beginning `monitoring_`, models/monitoring and models/risk,
monitoring_status and reassess_pawn_loans. It excludes shared valuation,
dashboard, rate impact, signal and domain modules already counted above.
Services cover policy creation and review, alerts, borrower notices,
channel readiness, email and WhatsApp pilots, jobs, scheduling, snapshots
and valuation. Selectors cover live risk, comparison, inputs, policy,
readiness, individual assessment and portfolio. No whole selector,
service, route, setting, model, command, template or dependency was
removed between Base and C. Loan URL path calls were 248 / 243 / 243
and loan management command modules 22 / 21 / 21 across A / B / C.

C added 213 application lines versus Base and saved 376 versus B. The
22 monitoring modules grew by 182 versus A and shrank by 375 versus B.
`live_risk.py` fell from 404 to 290 lines versus A, scheduling from 176
to 154. Comparison grew from 93 to 244 for the read-only action census.
The job service went from 123 to 196 for paged review and failure handling.
The extra code buys bounded screening, alert evidence and diagnostics.
There is no basis for claiming a smaller production application overall.

## Monitoring in operation

| Mechanism | A | B | C |
| --- | --- | --- | --- |
| Risk calculations | One policy and classification domain, three reader families | Same, with additional forecasting | Same, shared delinquency bands and live Loan health totals |
| Required saved state | Initial and ongoing V14, events and alerts | Same plus deadline proofs | Same V14 shape, no new proofs |
| Scheduling choices | 2, daily and explicit quiet | 3, daily, quiet and material | 2, daily and explicit one-shot review |
| Per-loan time state | Due hint, failure count, evidence expiry, optional quiet deadline | Also material deadline proof | Due hint, failure count and evidence expiry remain |
| Steady processes for these workloads | 2 workers | 2 | 2 |
| Restricted worker commands | 2, both can exit | 2 | 2, review exits |
| Monitoring models | 4 core | 4 | 4 |
| Deferred report stores / consumers | 3 / 1 | 3 / 1 | 3 / 1, shared claim for two |
| Database backup | 1 independent scheduled pipeline, 0 residents | Same | Same |
| Production launch settings | 4 monitor controls, one report interval | Same | Same |

### Financial facts and readers

The accepted current balance supplies outstanding principal, recognized
interest and fees. For a supported active loan, add these once. An estimate
of interest payable later is separate. Maturity uses the agreement date
plus calendar months. Positive unpaid debt is due on that date. Days past
due (DPD) starts the next day. The bands are 1–29, 30–59, 60–89 and 90+.
Performance uses the applicable policy thresholds. A band crossing and a
policy classification change are distinct observations.

1. Detailed live metal positions use [current_position](../../apps/tenant_apps/loans/selectors/current_position.py),
   [live_risk](../../apps/tenant_apps/loans/selectors/live_risk.py),
   monitoring_inputs and collateral_valuation. Check Workspace, accepted
   source and date, interest review, agreement, licence policy, custody,
   unresolved verification, purity, net weight, quote validity and per-item
   currency rounding. LTV is exposure divided by positive eligible value.
   Full shortfall is the positive part of exposure less that value.
   Unknown valuation produces no valid low-risk ratio.
2. [rate_impact](../../apps/tenant_apps/loans/selectors/rate_impact.py)
   uses narrower bulk inputs for dashboard_health, directory_metrics,
   loan and borrower ranking, owner_reports collateral exposure and price
   simulation. It reuses maturity, performance, LTV and metal rules. The
   optimized control flow remains distinct. Trial rates never replace
   committed quotes. [monitoring_comparison](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/selectors/monitoring_comparison.py)
   cross-checks both coverage readers, eligible detail and current V14.
   Missing current assessments are counted separately. A zero mismatch
   count alone says nothing about excluded loans.
3. Historical, scheduled and appraisal-dependent positions may require
   dated obligation, payment, appraisal and policy evidence. The writer
   can fall back to financial_inputs, exposure, delinquency and the
   appropriate valuation. A historical LTV basis can differ from accepted
   exposure. Validate saved amounts and currency before use. Keep
   unavailable history explicit. A blocked or disputed observation cannot
   demonstrate coverage recovery.

Most of this architecture predates this phase. Changes include replacing
two private DPD bucket functions with [one definition](../../apps/tenant_apps/loans/domain/delinquency.py),
using it for transitions, escalation and dashboard counts, creating each
bulk reading once and sharing live totals between overview and Loan health.
A loan can be issued, paid and valued with **zero risk snapshots**.
The Loan health page still presents two views of the book. Financial totals
are live for eligible positions. The saved assessment summary, work filters,
alert list and parts of readiness are operational evidence. Pending rows
receive a live reading only for the visible page. Filtering by saved severity
can miss a freshly deteriorated unreviewed loan. See [operations](../../apps/tenant_apps/loans/web/operations.py)
and [risk_portfolio](../../apps/tenant_apps/loans/selectors/risk_portfolio.py).

### What still gets written

- [LoanMonitoringPolicy](../../apps/tenant_apps/loans/models/monitoring.py)
  holds versioned Workspace and licence rules. The separate agreement
  terms and LoanPolicySnapshot are source evidence. They serve a different
  purpose from a derived loan risk assessment.
- [LoanRiskSnapshot](../../apps/tenant_apps/loans/models/risk.py) remains a
  one-to-one mutable full observation with amounts, flags, class, provenance,
  input and assessment fingerprints, dates, status, error and retry state.
  Both operational writers still initialize it even on a low-risk loan.
  LoanRiskEvent has a non-null protected snapshot reference. LoanRiskAlert
  retains its opening and resolution event links. These requirements
  justify an anchor and previous policy, band and condition. They do **not**
  establish a need for every copied amount and explanation on every ordinary
  loan. No narrower storage layout was proven safe for existing readers,
  recovery or audit. No historical rows were rewritten.
- [risk_signals](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/risk_signals.py) and source
  services mark affected observations stale in the source transaction.
  Future inputs can advance hints. Even a tiny applicable price revision
  can update thousands of rows. These writes hold an existing publication
  fence and protect saved readers. Worker DML below excludes this cost.
- The deployed-style launcher [start_monitoring](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/scripts/start_monitoring.py)
  passes explicit IDs or eligible discovery, batch 10, busy delay 5 s and
  idle delay 300 s by default. A singular scope alias remains. No launch
  setting selects review. Daily work prioritizes missing rows then due,
  non-current rows. [risk_scheduling](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/services/risk_scheduling.py)
  still stores the earlier of midnight and the next evidence boundary.
  It repairs missed hints every 300 s and delays errors by 5, 15 and 60
  minutes capped at midnight. Unchanged active loans can still be
  republished every day in this mode.
- The explicit `reassess_pawn_loans --workspace-id ID --review-portfolio`
  pilot refuses automatic scope, repetition and elevated database roles.
  [risk_jobs](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/services/risk_jobs.py) fixes a
  high-water loan ID, pages active IDs in key order, checks access and
  date, and skips still-current V14 observations. For pending positions it
  compares exposure, policy, performance, severity, action, flags, DPD band,
  known coverage, full shortfall presence and open alert kinds/severities.
  Historical and unsupported cases, missing baselines, changed conditions,
  prior risk-notice links and retryable errors fall through to the
  [locked writer](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/services/risk_snapshots.py).
  Notice exclusion is conservative and includes historical links.
  The [local writer update](../adr/2026-12-29-reuse-reviewed-position.md)
  reuses eligible calculated positions after verifying their inputs and
  inserts each loan's new events together. The [measurements](../plans/phase-1a1.md#review-publication-cost)
  apply to the local working tree only.
- **Unchanged eligible loan** — the next date can change DPD inside a band.
  The scan may read it but leaves the old values and date alone, including
  an unchanged open alert. A stale or dated row can remain pending.
  A same-day repeat still reads IDs. There is no extra persisted cursor,
  timestamp renewal, deadline extension or alert replay. A payment or
  other source write can still invalidate the old row before this decision.
- Under the loan lock, recheck the pending selection, date, Workspace,
  state and source fingerprints. First publication also fences the
  Workspace. Commit observation, deduplicated [transitions](../../apps/tenant_apps/loans/domain/risk_transitions.py)
  and [staff alerts](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/apps/tenant_apps/loans/services/risk_alerts.py)
  together. Initialization opens applicable work. Later deterioration
  creates work or changes its severity without replacing the source.
  Unknown LTV or DPD cannot clear corresponding work. A confirmed cure
  links the resolving event. A shortfall crossing inside a single band
  has its own event. When the band moves, the band event carries coverage
  metadata. There is no new owner task ledger.
- Legacy risk reminders are retired for current-state lending or accepted
  positions through [pawn_notices](../../apps/tenant_apps/loans/services/pawn_notices.py).
  Where still supported, risk_communication_readiness and risk_borrower_notices
  require active loan, open alert, current supporting assessment, channel,
  consent, policy, authorization and a confirmed fingerprint. Immutable
  source links and request identities guard retries. No review sends a
  notice or reconstructs a missed communication.

The earlier `_schedule_quiet`, `quiet_midnights` and intentional quiet
reconciliation exemption are gone. PR 93's material pass, Workspace claim,
safe-night forecasts, price-only screening, proof and deadline writes
are absent. Their JSON keys are no longer interpreted. Old evidence remains
intact. Manual one-loan and bounded batch refreshes are explicit operator
actions, separate from scheduler modes.

### What a smaller observation would have to preserve

| Field group | Consumer and consequence |
| --- | --- |
| Workspace, loan, row identity and observation date | risk_snapshots, protected LoanRiskEvent references, composite guards and recovery preserve the link to the observed loan. |
| Policy, flags, DPD, performance, severity, action and assessment fingerprint | risk_jobs screens changes, risk_transitions compares old and new and risk_alerts maintains identities. A warning alone need not have an alert. |
| Exposure, eligible value, ratio and coverage provenance | Screening compares accepted debt and shortfall. Validated provenance avoids rounding a crossing away. Detail, coverage reports and historical readers also need evidence. |
| Due, overdue, maturity countdown, explanations and financial JSON | risk_portfolio aggregates overdue, live_risk supports saved detail, monitoring_comparison checks maturity, and risk_portfolio.html renders explanations. The exact daily amounts are not all needed for comparison. These fields share the historical and operational row. |
| Status, contract, evidence expiry, recorded times, input fingerprint and error | Currentness, valuation reuse, source rechecks, diagnostics and communication guards must fail closed. |
| Refresh hint and failure count | Default scheduling and error retry. Review skips deferred failures but still reports them. |

The smallest safe step here was to skip republication. Dropping columns
or populating partial V14 rows would require a compatibility decision,
reader changes, tests for saved work and a recovery rehearsal. There
is no authorization to retire stored evidence.

### Gold loan traced locally

A temporary Django test reused CurrentStateOriginationTests.command,
recorded SQL operations and called the common writer directly after
selected changes. The dates were simulated and the test rolled back.
This verifies the business sequence separately from the restricted
portfolio and RLS tests. Amounts are illustrative INR. The loan used
one fine gram, six months, 2% monthly and warning / breach / critical
ratios of 70% / 80% / 90%. Breach is strictly above 80%.
All steps are Workspace scoped. The table lists principal records rather
than every permission, fingerprint or transaction query.

| Operation | Reads | Writes and observed result |
| --- | --- | --- |
| Issue 500, price 1,000 | Party, licence, series, numbering, lending and economic settings, borrower address and authority | Create PawnLoan, PawnCollateralItem, accepted PawnLoanCurrentBalance and LoanChangeLog. Advance LoanNumberSequence. Invalidation matched zero observations. No risk row. |
| First observation | Loan, balance, custody, rates, verification, appraisal, monitoring policy, agreement and source histories | Insert one snapshot and ASSESSMENT_INITIALIZED event. LTV 50%, no alert. |
| Price falls to 600 | Rate source, affected metal items and active loans | Insert Rate and mark the existing snapshot stale. Separate review updates it, inserts three events including status and opens a high LTV alert at 83.33%. |
| Pay 100 principal | Locked loan and balance, accepted terms, item allocation, interest position and auction state | PawnLoanPayment, revised balance, change log and stale marker. The first period recognized 10 interest. Exposure 400 + 10 = 410. Review at 68.33% resolved the same alert with evidence. |
| Maturity day, value 500 | Agreement dates, current balance, fresh quote, previous condition and alerts | Rate and invalidation, then observed 82%, DPD 0. Medium maturity and new high LTV work. Time alone makes no payment. |
| One day late, value 450 | Same sources and policy thresholds | 91.11%, DPD 1. Original maturity and second LTV work escalated to high and critical. One new high DPD alert. |
| Day 90, value 400 | Same plus prior DPD and coverage bands | 102.5%, shortfall 10. DPD work escalated to critical with the same identity. The still-critical LTV condition now had a deficit. |
| Confirm and settle | Locked balance, authority, beneficiary, auction and release holds, custody revision, sequence, items and prior release | Unconfirmed payoff was rejected. Explicit fictional interest confirmation at 60 gave total 460. Final payment, balance and change logs, release number, PawnLoanRelease and ReleaseItem, custody event, item returned to customer, CLOSED loan and zero balance. No borrower notice. |

See [issue](../../apps/tenant_apps/loans/services/current_state_origination.py),
[payment](../../apps/tenant_apps/loans/services/current_state_payments.py)
and [release](../../apps/tenant_apps/loans/services/current_state_closure.py).
**Closure finding.** The final snapshot was STALE and three rows still
had status OPEN. The active work view and scan excluded them. The census
classifies them as inactive_review. Closure is a servicing fact, not an
observed risk cure. No automatic resolution or historical mutation was
introduced. On reopening the loan needs reassessment. Count inactive
records separately and confirm their disposition with the owner.

### Detection and measurement limits

The owner chose observation of current conditions within 15 minutes in
normal operation. Committed quotes, corrections and payments survive.
A dip and recovery between reads can leave no observed alert. The
reversal test demonstrates that limit. After interruption repeat the scan.
A skipped claim, deferred failure, interruption or elapsed scan over 900 s
produces a command failure. A scan can finish late before raising.
[worker_health](../../apps/orgs/services/worker_health.py) is best effort,
container-local and opt-in. The collector checks the start timestamp and
scope against the active set reported by the report worker. A one-shot
container disappearing, a missed start or waiting before dispatch needs
independent durable observation. No one-shot scheduler is installed.

The [matched comparison](../plans/phase-1a1.md#three-missed-days-on-a-mixed-book)
used integrated daily behavior as a proxy for A. No production workload
was replayed. At 4,000 loans, small move plus three missed days, repricing
and immediate repeat, excluding initialization and invalidation:

| Mode | Refreshed | SQL | DML statements / rows | Wall / Python CPU s | Peak test MiB | Evidence MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily proxy | 6,667 | 395,662 | 22,531 / 22,531 | 654.325 / 429.188 | 309.3 | 33.02 |
| PR 93 | 2,935 | 196,942 | 15,942 / 21,465 | 330.913 / 210.656 | 291.1 | 30.24 |
| Review | 2,668 | 179,897 | 15,333 / 15,333 | 279.418 / 184.437 | 271.2 | 35.02 |

That is 32% fewer affected rows than daily and 29% fewer than B.
The same 7,198 non-status events and 4,531 open alerts matched per loan
by type and, for alerts, severity. Review still ran 851 statements on
repeat against 12 in each alternative. Allocated storage was higher.
No permanent RAM, disk or WAL saving follows. These large tests preceded
the shortfall metadata fix. A 100-loan repeat and targeted crossing tests
covered that change. No large three-way run has verified the final tree.

At 9,000, first publication took 894.261 s, a small move 5.791 s and
restart with repricing 553.771 s, followed by a 3.735 s zero-write repeat.
A ten-minute wait plus 553.722 s to the last alert would take 1,153.722 s
before startup. It fails a five-minute scan allowance. Separate initial
publication from normal operation. Rehearse immediate restart through a
clean repeat within 900 s as a proposed budget. It does not excuse the
missed days or prove a production SLA.

## Reporting and scheduled work

A and B already used [one report command](../../apps/tenant_apps/loans/management/commands/prepare_pledge_book_reports.py)
with three durable job families. C retains that command and all three.
Ordinary reads, reprints, single statements and bounded direct exports stay
synchronous. [Report views](../../apps/tenant_apps/loans/web/reports.py)
probe for more than 1,000 loans for monthly business and portfolio summary.
[Form E](../../apps/tenant_apps/loans/web/pledge_book.py) has immediate
limits of 1,000 for PDF and 500 for Excel. These thresholds predate C.
There is no new universal size classifier. Large direct exports outside
these paths still need workload evidence.

| Store | Why it remains | Claim, output and interruption |
| --- | --- | --- |
| [PledgeBookReportJob](../../apps/tenant_apps/loans/services/pledge_book_reports.py) | Statutory PDF / Excel with source and storage checks | Session claim, locked status, requester and source rechecks before publication. Scoped private storage key, one-day validity. Interrupted RUNNING work fails and is cleaned. Expired artifact sweep includes an hour of grace. |
| [LoanReportJob](../../apps/tenant_apps/loans/services/loan_report_jobs.py) | Monthly and portfolio summaries reuse the authorized readers | Read-only repeatable-read computation, reauthorize before READY. Digested DB result, subsequent authorized download. Expires after one day. Fail abandoned RUNNING work, request again. |
| [SimpleBusinessWorkbookJob](../../apps/tenant_apps/data_portability/simple_business_jobs.py) | Exchange, preview, export and restore have different write and ownership boundaries | Row claim and transaction rollback. COPY / EXPORT use a consistent snapshot. Import needs fresh committed facts after locks. Bounded sweep of 20 expired jobs, scoped cleanup, 24-hour lifetime. A killed process cannot guarantee storage rollback. Check for orphan files. |

**Implemented.** C replaces two claim implementations with
`loan_report_jobs.claim_report`. Check role, select up to ten oldest
candidates, try a nonblocking advisory lock using a separate namespace per
family, hold through claim and publish, then release. Session loss releases
the lock. Workbook cleanup and candidate lookup now share a transaction.
No idle second workbook transaction. Empty rounds dropped from 37 to 27
SQL statements per tested Workspace, with no writes or advisory claims.
`test_idle_report_round_needs_no_claim_or_write` caps this at 30.
No evidence of fewer wake-ups, reduced resident RSS or fewer queues.

**Measured.** The monthly balance query in
[owner_reports](../../apps/tenant_apps/loans/selectors/owner_reports.py)
reads the one-to-one balance from the filtered loan instead of rejoining
the loan for its date. Retain missing and preview positions and distinguish
daily principal evidence. The initial 2,500-loan run took 132.916 s.
A restricted plan replay went from 40.942 to 0.959 s in one database.
The other two pairs were 20.390 to 3.275 and 20.925 to 4.755 s.
Separate end-to-end calculation samples took 1.854 s at 2,500 and
6.452 s at 5,000. At 10,000 retained histories the query workload took
22.169 s. Statistics and contention varied. These are local measurements,
not a general speedup factor. [Delivery rehearsal](../plans/phase-1a1.md#monthly-statement-follow-up)
measured warm pickup at 0.023–0.029 s and completion at 1.955–2.381 s,
cold pickup at 4.710–4.865 s and completion at 7.412–8.653 s.
Cold peak was about 140 MiB. Dispatch was immediate in both experiments.

**Pending.** No report command startup change. The existing loop still
enumerates all Workspaces, processes up to one per family per round and
backs idle sleep from 5 to 30 seconds. SIGTERM allows claimed work to
finish subject to container grace. Long jobs can still delay later scopes.
A one-shot invocation does not drain a backlog automatically. There is no
validated maximum completion time. The ten-minute queue warning covers
loan jobs and workbook exports, not every import. Warm pickup is a real
benefit. Resident necessity and the acceptable wait remain unproven.

### What is still running

[Production Compose](../../docker-compose.production.yml), both launchers,
Django settings, dependency files and deploy configuration did not change
from A. The proxy and database are separate from the application Compose
file. This is a source inventory plus earlier observations, not a fresh
host process list. The two application workers have optional profiles
and were resident in the documented installation.

| Component | Need, bounds and open decision |
| --- | --- |
| Caddy, Gunicorn / Django, PostgreSQL | Continuous interactive traffic, TLS, storage, transactions and forced RLS. Earlier current / peak MiB 30 / 62, 306 / 330, 388 / 470. Web limit 768 MiB. |
| Monitoring | Observe exceptions without an owner opening a page. 0.35 CPU and 512 MiB, previous 150 / 164 MiB. Earlier Linux cold start 25–27 s. Daily loop retries per loan, bounded batches, interrupted claims roll back. No business requirement for a permanently warm process if a reliable schedule meets the 15-minute observation rule. Preserve the resident default until that is proven. |
| Reports | Heavy generation outside web requests. 0.5 CPU and 512 MiB, previous 69 / 170 MiB. Keep for measured startup advantage and current pickup mechanism pending queue-age evidence. |
| Backup | Independent timer and same-pipeline lock, exits after capture, publication and rotation. No permanent worker. A failed cycle needs immediate investigation and verified retry. |
| Other operations | Migration is an owner-only transient command. Host checks, disk, mail, storage inventory, subscription and receipt work use separate existing commands or timers. Retain authorization, data custody and failure boundaries. No new orchestrator, broker, overlapping writer or global work lock. |

The two worker caps are ceilings, not reservations. Earlier host readings
were 825 MiB available of 1,967 and 244 MiB swap used. Peak readings are
asynchronous. Neither adding them nor using an app-only container
demonstrates safe overlap. The 1,000-loan local overlap of payments, CSV,
review and dump establishes functional coexistence only. There is no new
host-level staggering or common admission control. Use measured overlap
and job age before changing limits or removing either worker.

## Backup and recovery

**The backup pipeline was not optimized in this phase.** A, B and C share
the same [scheduler wrapper](../../scripts/run_operational_backup.py),
[capture](../../scripts/production_operational_backup.py),
[publication](../../scripts/publish_operational_backup.py) and
[off-site completion and retention](../../scripts/finish_off_server_backup.py).
The changed production logic is detection and presentation.

1. An independently triggered, privileged job serializes capture and
   publication under the operational lock. A local compressed custom dump
   uses nice 10, compression level 1, 30 s lock wait and 300 s process
   timeout. Refuse low space at 5 GiB or less. Sync the partial, verify
   the restore catalogue, hash the file, publish the checksum, dump and
   completion metadata atomically per file. The local dump requires
   private custody. A catalogue listing is not a restore.
2. Package deployment evidence with the dump and encrypt with age. The
   default stages a complete ciphertext. The existing optional
   `ROKKAD_BACKUP_STREAM_UPLOAD=1` streams sequential 8 MiB multipart
   chunks, avoiding a second full local ciphertext. It still needs the
   dump, buffers and host cache. Validate source stability and read back
   the remote artifact against size and digest before accepting completion.
   Neither path proves independent key access.
3. Remote policy retains the newest three plus the latest available point
   per UTC day over seven days, taking their union. Local policy keeps
   the newest two **and every uncovered dump**. Require matching retained
   remote identity, checksum and size before expiry. Protect checkpoints,
   partials, unrelated files, runtime anchors and unmarked objects.
   The floors are not storage caps. Earlier observed six local and nine
   remote generations included five uncovered local copies.
4. [Backup health](../../scripts/check_backup_health.py) rejects reversed
   verification order and warns above four hours. The existing five-hour
   critical path remains. [Collector](../../scripts/collect_system_health.py)
   and [console](../../apps/orgs/services/system_health.py) now use the
   verified generation timestamp. A fresh retry of an old dump cannot
   reset the age. Missing evidence or failed service work cannot count as
   success. Local receipts do not continuously verify remote availability.

The earlier attended run recorded 489,051,337 dump bytes, 489,192,232
encrypted bytes, 48.394 s upload, 38.298 s readback and about 1.09 GB
service peak including cache. These are inherited observations. No change
in compression, throughput, backup frequency, retention or memory has been
demonstrated. Extra cycles increase transfer, verification and potentially
uncovered local storage. At that sample size eight uploads per day alone
would send about 3.91 GB per day before readback and rechecks.

**Minimum recovery change.** The documented twice-daily installation
cannot guarantee a verified point aged at most four hours. An hourly
comment in the dump script and an unapplied four-hour timer example are
not installation evidence. Even four-hour starts leave no allowance for
capture, transfer, verification or delay. Rehearse the existing full
pipeline every three hours, with a measured execution timeout and slack.
The earlier 25 min 17 s incident exceeds the recorded 15-minute timeout.
The proposed 45-minute run plus 15-minute delay uses the entire remaining
hour. Reserve additional retry margin or shorten the interval if needed.
Require independent failure alerts, a verified retry before expiry, and
aligned recoverable media, configuration and runtime. Do not apply the
timer or retention changes here. Revisit WAL only if measurements show
full captures cannot meet the objective. WAL cannot restore attachments.

The 74 offline checks exercised encryption, tampering, interruptions,
health and retention. Local database restore and the historical synthetic
Linux exercise do not establish a two-hour recovery of the actual system.
Time from incident declaration through independent retrieval and decryption,
matching image, media and configuration, restore, statistics, restricted
startup and reconciliation of balances, custody, sequences, attachments
and audit links. Keep communications and real payments disabled.

## Repository and test consolidation

The phase retired executable forecasts, not the supporting loan histories.
No production quiet_until_v1, material_v1, defer-quiet or material CLI
path remains in C. PR 93's extra eligibility, correction, cache and
scheduling conditions were never shipped here. Keep the commit for
comparison and release recovery, not a second writer. No runtime table,
setting, queue, generic abstraction, scheduler or dependency was added.
The new command option is restricted to an explicit pilot. The aggregate
census exists to judge which saved work still needs an owner decision.
The CLI, comparison and safety paths all add maintenance.

### Corrections made during the audit

1. The original read-only command regression failed on **C** with
   `KeyError: deferred_material`. `monitoring_status` tried to read
   three missing fields from monitoring_readiness. Neither special
   comparison mode exercised that code. Removed deferred_material,
   deferred_quiet and oldest_due_at from the default output, restoring
   Base's contract. Existing pending timestamps are not a reliable
   clock for the oldest unreviewed exception.
2. The profile at C attached a generic collection or follow-up action
   by alert kind even for inactive and unsupported loans. It now
   directs inactive records to history reconciliation without contact
   and unsupported groups to evidence review. Extended the existing
   close/reopen and expiry tests. No change to who can communicate.
3. Removed `rebuild_current_risk_snapshots`, an unbounded force-refresh
   loop with no tracked caller outside two date-rejection tests. No
   command, registry, operator procedure or supported reader used it.
   Retain single publication, bounded batch and worker date guards.
   The tests still exercise those entry points. An out-of-tree import
   of the old helper would need updating.

These changes reduce production Python by 16 further lines compared
with C (three status lines and 18 rebuild lines removed, five net
profile lines added). The 22 modules now contain 4,556 lines. The
post-audit application has 938 Python files and 185,238 lines. All
three corrections are local, outside the frozen comparison.

### What the test counts mean

| Measure | A | B | Base | C |
| --- | ---: | ---: | ---: | ---: |
| Python test and rehearsal definitions | 5,511 | 5,527 | 5,516 | 5,519 |
| Under loans/tests, definitions only | 3,044 | 3,055 | 3,049 | 3,049 |
| Discovered loan occurrences | 3,329 | 3,340 | 3,334 | 3,334 |
| Three shard counts | 1,006 / 1,157 / 1,166 | 1,060 / 1,132 / 1,148 | 1,019 / 1,121 / 1,194 | 1,018 / 1,122 / 1,194 |

Definitions count lines declaring Python test_ methods or functions in
the test scope above. Discovery includes inherited cases. In isolated
source extracts with contract files, [ci_loan_tests](../../scripts/ci_loan_tests.py)
`--plan-only` checked assignment and multiplicity on each tree. This
is no test pass or runtime estimate. The earlier report of 3,332 cases
was intermediate. The two audit assertions extend existing scenarios.

Across the Base-to-C test paths, 12 method names left and 15 entered.
Changes by responsibility:

| Earlier coverage | What C retained or added | Reason |
| --- | --- | --- |
| Three rollover forecast tests in test_monitoring_operations | Two live-versus-daily expiry and policy-scope cases | Drop hypothetical deadlines. Preserve actual evidence boundaries. |
| Three quiet-scheduling tests | Three review cases covering unchanged open work, expiry, observed and reversed quotes, lock, interruption and shortfall | Test observations rather than proof fields. |
| Quiet command scope | Explicit portfolio scope plus a 900 / 901 s aggregate overrun case | Reject accidental repeat or automatic activation. |
| Two populated evidence migration tests | One test runs invalid links under rollback, checks unchanged evidence and absent trigger/migration, then performs valid upgrade on that database | Eliminate one historical schema build without losing negative coverage. |
| Separate summary report setup, teardown and restricted role | Inherit ReportWorkerCase from the Form E tests, add idle-round bound | Preserve real role, death and private result checks. |
| Three retired worker rollover benchmarks | Four opt-in stopped-worker, overlap, mixed-midnight and gap methods | Preserve capacity checks off the routine path. |
| Existing monthly, owner and origination fixtures | Monthly delivery scale test, preview exclusion and live amount assertions | Expose slow plans, stale totals, request and download regressions. |
| Four-hour-old backup treated as healthy until next cycle | Exact boundary and one second late, collector and console assertions | Reject a fresh receipt for an old point. |
| Existing UI / CI coverage | Monitoring evidence walkthrough and path selection regression | Exercise owner-visible summaries and status changes. |
| Hosted PR 92 to PR 97 | Three additional Chromium cases ran, seven system health cases joined boundary and four encrypted stream cases joined the operator suite. | Verify visible risk evidence, late or missing work and backup handling on the PR tree. The full workflow still requires all eight database jobs. |

Pure DPD, LTV, transition and alert mapping tests remain at domain level.
Workspace access, row locks, source rollback, historical migration refusal,
storage expiry, links and recovery still require the actual database or
filesystem. Browser checks and operational rehearsals cover distinct
failure modes. Larger test code by itself is not a coverage gain.

### CI execution cost

[Workspace checks](../../.github/workflows/workspace-checks.yml) keep
conservative docs, loan presentation and full selection. Full selection
has six families and eight matrix entries including three loan shards.
The [selector](../../scripts/ci_changes.py) also sends monitoring paths
to Chromium. Foundation now includes a third browser case when selected,
boundary includes system health, and the quality job ensures age tools
and tests the encrypted stream. Draft PRs skip the gates. The publish
workflow is unchanged. No runner was removed. Existing job isolation,
per-job dependencies, databases and class-level balancing remain. The
publisher and retention tests cover distinct stages. Expensive capacity
experiments stay outside ordinary checks. Keep them on the release gate.

The prior [integrated run](https://github.com/rajeshr188/rokkad/actions/runs/52457668564)
took 18 min 18 s. Its three loan shards took 16:59, 15:02 and 14:33.
Portability took 16:10. PR 93's recorded run was skipped. The earlier
69 / 564.947 s and 84 / 817.751 s local runs included different labels
and contention. Do not compute an improvement from them or add them to
the comparisons below. Refresh the shard timing profile only after
like-for-like measurements. No evidence supports dropping a correctness
job, weakening a browser gate or sharing a mutable test database across
runners.

### Matched module run and audit regressions

Ran the same five loan modules on frozen source extracts in sequence
using Python 3.14, Django test settings and local PostgreSQL.
The modules were risk_evidence_guards, risk_transitions, risk_alerts,
delinquency and reassess_pawn_loans_command. Counts reflect each
revision's actual cases, not equal test IDs. The command sets differ.
The timing column excludes initial database setup but includes real
per-test historical schema builds. Separate local databases shared one
PostgreSQL instance and other checks were active. Treat these single
observations as diagnostic, not a controlled estimate of CI speed.

| Source | Passed | Test seconds | Setup seconds | Populated migration tests, seconds |
| --- | ---: | ---: | ---: | --- |
| A | 40 | 315.631 | 217.574 | 124.645 refusal + 109.136 valid |
| B | 41 | 246.984 | 3.284 | 178.754 combined |
| C | 40 | 191.304 | 3.022 | 117.228 combined |

B already combined both migration outcomes. C carries that consolidation
forward. The combined case asserts bad references, rollback and untouched
evidence before applying and verifying the valid upgrade. Reducing the
number of database builds is demonstrated. C took 39.4% less test time
than A on these five modules. The migration cases alone account for
116.553 of the 124.327 seconds saved. Even the identical combined
fixture varied substantially across B and C. A had a cold initial schema,
B and C had reusable test databases. This cannot establish the proposed
30% reduction in monitoring-related CI.

Discovery first failed on the CI-only database-name guard and then on
missing bundle contracts in the temporary extracts. The reported plans
use an explicit local CI discovery name and each revision's contract
files. All four corrected plan-only invocations succeeded. The five-module
test runs used separate Django test databases.

Post-audit PostgreSQL runs passed 137 cases in 389.597 s across readiness,
work views, default status, date boundaries, command scope, scheduling,
alerts, transitions, delivery readiness, concurrency-sensitive operations,
evidence time, presentation and dashboard. A separate 76 cases in 42.619 s
covered directory balances, all-page exports, borrower ranking, metal
separation, owner reports and report selectors. The earlier 95-case run,
focused checks and ad hoc trace overlap. No cumulative coverage count is
claimed. These checks preceded hosted CI. A full host rehearsal is outstanding.

## Acceptance matrix

This matrix tracks the full release. For the [next milestone](../plans/phase-1a1.md#next-milestone),
the owner deferred four-hour backup frequency verification. The existing
finding remains open for release review. The two-hour independent restore
test remains required for whole-server acceptance.

After the local writer change, 43 criteria pass within the stated scope,
10 are retained with justification, 4 fail and 17 remain blocked.
The local Linux trial failed the combined latency criterion. The revised
service passed the catch-up budget locally. End-to-end scheduled shock
timing moves from FAIL to BLOCKED pending a representative host run.
PASS includes local or hosted evidence as specified. BLOCKED means
validation or approval is outstanding, including the optional 1 GB
comparison. The [release decision](../plans/phase-1a1.md#operational-decision)
separates prerequisites from pilot checks. The 74 criteria and thresholds are unchanged.

Scope is local unless the row specifies a host or production. PASS requires
positive evidence. FAIL records an unmet criterion. BLOCKED needs
external access, a decision or a subsequent approved release step. RETAINED WITH JUSTIFICATION identifies a present dependency,
without granting permanent exemption. Contract numbers refer to the
anti-overengineering contract. Test names refer to the loans tests unless
otherwise noted. The earlier [test and measurement record](../plans/phase-1a1.md#verification-runs)
gives individual runs and limits.

### M0 and M1 — baseline, minimum design and boundaries

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 1, 7. Baselines and attribution | PASS | Tree and full diff inventories above. Base separates lending and list changes from phase work. |
| 1, 6. Dependency and process inventory | PASS | Launchers, Compose, model modules, operational scripts and commands above. No added service, queue, library, setting or schema. |
| 6, 9. Current operating baseline | BLOCKED | Only historical host samples and receipts. Capture current memory, connections, disk, job age and backup duration on approved infrastructure. |
| 2. Accepted facts and derived measures | PASS | current_position, domain/ltv, live_risk and gold trace separate accepted exposure from unaccepted payoff. |
| 1–3. Why prior state exists | RETAINED WITH JUSTIFICATION | Event snapshot FK and previous policy, flags and bands are needed. Alerts alone miss non-actionable warnings. Keep protected links. |
| 2–3. Proof of minimal full snapshot content | RETAINED WITH JUSTIFICATION | [All fields and consumers](../adr/2026-12-29-portfolio-review.md#minimum-state-and-compatibility). Pilot selects 11 named columns and the PK. Existing V14 publication remains complete for fallback, evidence and dated readers. No narrower persisted format or schema change. |
| 1, 3. One publication path and release rollback | PASS | Same locked refresh, no competing new daemon, explicit one-shot restriction and documented rollback. Operational exclusion of the daily writer requires pilot setup. |
| 1, 10. Final architectural choice | PASS | Owner selected periodic review. ADR records the compatibility minimum, single writer and retirement boundary. Timers, SLA and release approval are separate. |

### M2 — financial calculation

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 2. Live reads without a saved baseline | PASS | test_current_state_origination, test_live_risk_boundary and the traced payment. Supported detail and bulk reads agree. |
| 2. Metal inputs and shared thresholds | PASS | domain/risk, domain/delinquency, rate_impact, test_monitoring_valuation_basis, test_monitoring_evidence_time and test_ltv_exceptions. Retain gold, silver, per-item precision, custody and verification limits. |
| 2. Missing or disputed inputs | PASS | test_monitoring_work_views, test_monitoring_completeness and risk_scheduling expiry case. Unknown does not prove a cure or safe valuation. |
| 2. Overview, health totals and directories | PASS | dashboard_health, directory_metrics, compare_batch and stopped-worker samples at 1,000 / 4,000 / 9,000. Supported coverage matched. |
| 2. Collateral report, shock and ranked reads | PASS | owner_reports collateral_exposure, rate_impact, directory_metrics and test_owner_reports. Source check and fictional samples support these paths. |
| 2. Every filter, page, borrower and metal export under worker stoppage | PASS | [Local probe scope](../plans/phase-1a1.md#owner-review-and-evidence-boundaries) covers the active risk filters, pages, both LTV directions, borrower maxima, mixed metals, unavailable values and matching Excel amounts. Empty archive filters do not certify historical imports. Real population remains a separate gate. |
| 2. Historical and appraisal dependence | RETAINED WITH JUSTIFICATION | risk_portfolio, assessment_evidence, exposure and test_monitoring_valuation_basis require dated sources. Never substitute today's quote for historical proof. |

### M3 — observation, alerts, history and communication

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 3. Bounded whole-book review | PASS | risk_jobs._review, explicit scope checks, upper ID, keyset traversal, bounded errors and skipped count. |
| 3. Unchanged accepted loan and unchanged open alert in pilot | PASS | test_risk_scheduling and immediate 4,000 / 9,000 repeats. No date-only publication for an eligible unchanged position. |
| 3. Eliminate daily writes in normal launch path | FAIL | start_monitoring still launches daily. Deliberate temporary fallback pending measured host acceptance. Retire successful due hints and their repair with the last daily scope. |
| 3. Quiet and material deadline proofs | PASS | No active proof keys, forecast writer or material turn in C. No historical deletion. |
| 3. Retry hints, reconciliation and source invalidation | RETAINED WITH JUSTIFICATION | risk_scheduling, risk_signals and test_monitoring_concurrency. Required for default worker and stale evidence fencing. Source write volume remains. |
| 3. Material transitions and identities | PASS | DPD, performance, maturity, LTV, policy, unknown evidence, failure recovery and shortfall cases in test_risk_transitions, test_risk_alerts, test_risk_integrity_recovery and test_risk_scheduling. |
| 3. Reversals between observations | PASS | Owner selected current condition. Committed dip and reversal survived. No invented historical event. |
| 3. Settlement history and owner action | RETAINED WITH JUSTIFICATION | Gold trace and close/reopen test. Inactive alerts are excluded from active work. Corrected census prevents collection guidance. Confirm handling before any conversion of old rows. |
| 3. Authorization and duplicate communication | PASS | test_risk_communication_readiness, test_risk_evidence_guards and test_current_state_origination. Existing consent and evidence requirements remain. Review creates no notices. |
| 3. Correct basic operator diagnostic on current candidate | PASS | The failure at 454ad6f2 is preserved above. c342c28f removed the stale keys. test_read_only_command_requires_explicit_context_and_reports_without_refresh exercises the default output. |
| 3. Default status and inactive/unknown guidance after audit | PASS | Existing default-command, close/reopen and quote-expiry tests passed with corrected output. |
| 3, 6. Failure, lock, retry and overrun signaling | PASS | test_reassess_pawn_loans_command and test_risk_scheduling cover access denial, interrupted claim, backoff and deadline boundary. |
| 3, 6. Durable missed-start detection for one-shot review | PASS | worker_health, collect_system_health, test_scheduled_receipt_requires_writable_host_mount and test_review_timer_cannot_be_masked_by_daily_health. Persistent receipt, separate service status, missing and 360/361 s cases tested locally. Actual timer dispatch remains a host gate. |
| 3, 9. Ten-minute starts plus five minutes under shock | BLOCKED | [Revised local catch-up](../plans/phase-1a1.md#final-local-9000-loan-comparison) took 204.423 s after an injected interruption. The previous 939.824 s run had competing tests. Verify the actual trigger, process restart, source writes and alert visibility on a representative loaded host. |
| 3, 9. Ordinary commit-to-alert delay within 15 minutes | BLOCKED | First automatic Linux sample took 222.67 s through last alert creation including timer wait. Verify actual commit visibility, missed triggers and oldest unreviewed condition across representative Workspaces. |
| 3, 9. Recovery after prolonged interruption | PASS | Three-calendar-day fictional gap, linked cures and zero-write repeats. Host restart and worst-case bound remain outside this result. |
| 3. Real open-alert validity, age and required actions | BLOCKED | Aggregate command exists. Use only an authorized isolated copy, reconcile stale and inactive groups with live facts and owner expectations. |

### M4 — reporting, backup and coordination

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 4. Proportionate dispatch and shared claims | PASS | web/reports, web/pledge_book, loan_report_jobs and test_loan_report_jobs. Bounded synchronous paths remain. |
| 4. Physical queue consolidation | RETAINED WITH JUSTIFICATION | Three stores have distinct artifact, digest and transactional import lifecycles. No migration benefit demonstrated. |
| 4. Private results and interruption | PASS | test_pledge_book_reports, test_loan_report_jobs and workbook tests exercise role, scope, revocation, expiry, corruption, cleanup and failed claims. |
| 4. Idle cost and local monthly latency | PASS | 37 to 27 idle SQL. Restricted monthly plan replay and post-fix scale checks met the local 30 s gate. |
| 4. All large direct exports and acceptable wait | BLOCKED | [Direct probes](../plans/phase-1a1.md#large-direct-exports). Full PDF retained by owner. A 4,000-row PDF took 12.938 s to render. Directory Excel took 17.564 s at 9,000. Cannot guarantee counter responsiveness without web contention tests. |
| 4, 6. Necessity of a permanently warm report worker | BLOCKED | Warm startup advantage measured. Agree maximum pickup/completion time and compare scheduled versus resident under contention. |
| 5. Independent capture, encrypted off-site verification and retention | RETAINED WITH JUSTIFICATION | Existing lock, catalogue, hashes, age, readback, completion marker and coverage policy. Offline regressions preserve guardrails. |
| 5. Failed, skipped or stale verification visible | PASS | test_backup_health and apps/orgs/test_system_health check failure and generation age. No credit for fresh retries of old points. |
| 5. Reduced backup CPU, transfer, memory or storage | RETAINED WITH JUSTIFICATION | Existing lock, compressed dump, encrypted off-site verification and retention remain intact. No measured reduction. Owner retained the approach pending a combined Linux cycle and cost evidence. |
| 5, 9. Verified recovery point within four hours | FAIL | Deferred from the next milestone. Installed cadence in release evidence is too sparse. Review separately before any schedule change. |
| 5. Local restore and Linux offline checks | PASS | 74 checks and 1,000-loan restored database with forced RLS. No credit for independent whole-system retrieval. |
| 5, 9. Independent restore within two hours | BLOCKED | 194 s from fresh local guest launch through PR 97 fictional restore and web probes. Requires actual off-site retrieval, separate key custody, matching runtime, configuration, media and full reconciliation. |
| 5. WAL or extra continuous service | RETAINED WITH JUSTIFICATION | Keep the existing dump approach for rehearsal. No evidence yet requiring continuous archiving. Reassess only if measured full cycles fail. |
| 6. No global lock or extra resident service | PASS | Compose unchanged. Separate loan, job and backup locks. Local overlap exercised concurrent payments, export, review and capture. |
| 6. Coordinated peaks and workload staggering | BLOCKED | Local dump, report and review overlapped. Full remote publication, large PDFs and sustained traffic still need measurement before scheduling changes. |
| 6, 9. Permanent process savings | BLOCKED | One fewer resident and 131 MiB more minimum available memory in the small C trial. The default retains both. Confirm representative peaks, alert coverage and report startup before retirement. |

### M5 — repository, tests and CI

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 7. Full inventory and attributable removals | PASS | Frozen diff and file breakdown, including inherited changes and command/service counts. No invented queue or schema reduction. |
| 7. Less complexity than B | PASS | One fewer scheduling mode, no material proof and 375 fewer lines in the specified modules at C. |
| 7. Reduced production footprint versus A | FAIL | No reduction in workers or report stores. Application Python grew by 232 lines versus b56a345e at PR 97, with another 146 net lines locally. The [candidate inventory](../plans/phase-1a1.md#footprint-at-the-local-candidate) includes pilot safety overhead. |
| 7. Historical paths and release anchors | RETAINED WITH JUSTIFICATION | Existing appraisal, scheduling, recovery, migration and evidence paths have consumers. Keep B as a comparison ref. No destructive cleanup. |
| 8. Remove redundant setup and obsolete cases | PASS | Reused ReportWorkerCase, one populated schema for both outcomes, retired forecast tests. See before/after coverage map. |
| 8. Lowest appropriate level and real boundaries | PASS | test_delinquency, test_ltv, test_risk_transitions and test_risk_alerts for pure decisions. PostgreSQL tests remain for RLS, immutable references, source rollback, advisory locks and upgrade refusal. |
| 8. Whole-suite occurrence accounting | PASS | Four independent discovery plans above. Integrated discovery and three local shards matched all 3,334 occurrences. [Durations and revision limits](../plans/phase-1a1.md#regression-results-and-decision). |
| 8. Overall CI speed and provisional 30% monitoring target | PASS | [Hosted comparison](../plans/phase-1a1.md#hosted-comparison-method) shows 25m 59s to 19m 50s, 5.4% fewer runner seconds and 26.0% lower monitoring case time. The provisional 30% was missed against the comparable PR. Credit is for demonstrated improvement only. |
| 8. Separate expensive rehearsals | PASS | Opt-in scripts/check_monitoring_worker_efficiency.py and check_owner_report_performance.py remain separate from routine CI. Release evidence must still be collected. |
| 8. Exact-revision browser, security and release gates | PASS | [PR 97 checks](https://github.com/rajeshr188/rokkad/actions/runs/52495696195) passed the required result gate on the f5f85e81 tree. All eight database jobs, browser, restricted runtime and image checks passed. The skipped docs-only job receives no credit. The main-only release artifact and operational approval remain outside this PR result. |

### M6 — integrated acceptance and stopping rule

| Contract and criterion | Result | Evidence, consequence and smallest remaining action |
| --- | --- | --- |
| 2, 9. Fictional scale and material identity | PASS | 1,000 / 4,000 / 9,000 exercises, two licences and mixed metals. Three-way parity was measured at 4,000. Variants were not all exercised at every size. |
| 2, 9. Current issue, partial payment, confirmation, release | PASS | SQL trace above, test_current_state_origination and test_monitoring_completeness. Loan closure retains distinct history. |
| 2, 9. Renewal, correction, custody, history and exchange | PASS | Existing origination, correction, LTV, restored history, workbook and owner-copy runs in acceptance record. Coverage spans several local revisions. |
| 3, 9. RLS, concurrent sources and interruption | PASS | Restricted monitoring_operations, monitoring_concurrency, risk_evidence_guards and signal rollback. The added direct-rate case failed before the signal lock and passed after it. Two concurrent scans, repricing and 20 payments converged to 133 matching alerts. No production-derived data used. |
| 9. Final mixed-book verification at release revision | BLOCKED | Both metals, three days and interruption were exercised locally after integrating main. Recheck at the exact approved release revision under host load. The large sample predates the direct-save lock correction. |
| 9. Representative multi-Workspace workload | BLOCKED | Multiple scopes were tested separately. Need approved representative mix of real action histories, borrowers and appraisal sources before generalization. |
| 9. Local interactive thresholds | PASS | Stopped-worker 9,000 sample lookup / payment / Dashboard / Loan health P95 0.672 / 0.038 / 1.045 / 1.837 s. Twenty observations each. Payment was service time. |
| 9. Combined host latency | FAIL | Scheduled lookup P95 1,006 ms under combined load on 2 GB Linux. Require under 1 s and counter, Dashboard and Loan Health under 2 s. Repeat with representative traffic, full exports, redirects and payment HTTP. |
| 9. Memory, disk, swap, CPU and kills | BLOCKED | Local whole-VM samples cleared 20% available memory and free guest disk with no OOM. WAL, CPU, swap and I/O measured. Production-sized book, private storage, real backup cycle and sustained load remain open. |
| 9. Import, restore and sustained backlog | BLOCKED | ANALYZE and restricted reads after synthetic restore succeeded. Measure oldest work and payment and report latency through representative import and catch-up. |
| 9. Secondary 1 GB evaluation | BLOCKED | No equivalent host. Optional after the primary result. No downsizing recommendation. |
| 9. Automated owner navigation | PASS | Offline Chromium evidence and summary, report and console checks in the implementation record. Inspect saved versus live warnings at narrow and wide widths. |
| 9. Actual owner understanding | BLOCKED | Walk through capital, shortfall, unavailable values, borrower priority, maturity, both price shocks, private reports, inactive history and recovery health. Confirm acceptable delays. |
| 10. Deployment and reversal procedure | PASS | [Release sequence](../plans/phase-1a1.md#release-sequence-and-recovery) retains the compatible image, forward-only migration limits, media, evidence and daily fallback. |
| 10. Operational rollback rehearsal | BLOCKED | Populated upgrade, exclusive daily takeover and separate matched PR 88 restore passed on fictional data. Verify the actual release set, full drain and post-cutover transaction reconciliation before approval. |
| 10. Stop changing architecture and release | BLOCKED | Mandatory host, recovery, integration and owner decisions remain open. No automatic deployment or further architecture cycle. |

## Minimum next decisions

The original goal stopped because its mandatory external evidence was
unavailable under the local-only and fictional-data instructions. That
does not certify architectural completion. The default diagnostic defect
also shows why passing subsets must not close a release gate.

1. **Local engineering.** The field review, durable pilot receipt and
   collector changes are in the integrated handover. Keep the V14
   contract. Rehearse service isolation, coverage, failure and return to
   daily processing before changing any live execution.
2. **Local verification.** At the final integrated revision repeat
   cross-screen comparisons, large mixed-metal repricing, failures and
   representative direct exports. Recheck the actual candidate after
   any integration. No open-ended performance rewrite.
3. **Data authorization.** Approve a private isolated copy for the
   read-only profile and reconciliation. Keep only aggregates. No
   production queries, external messages or private commits.
4. **Linux infrastructure.** The local 2 GB VM is available. Confirm
   physical space and authorize independent retrieval. Rehearse concurrent
   traffic and independent restore within two hours. Test service timeout,
   restart, cold start and missed monitoring schedules there. A separate
   1 GB comparison is secondary.
5. **Hosted CI.** PR 97 targets b56a345e. Keep its tested revision
   identifiable. Refresh main and verify any changed candidate before
   integration. Only a separately approved main build can provide the
   release artifact.
6. **Owner acceptance.** The direction is accepted. Agree shock,
   restart and report deadlines. Confirm treatment of inactive history
   and perform the owner walkthrough.
7. **Production authorization.** Separate decisions for merge, data
   changes, backup schedule, pilot isolation and deployment. No action
   follows automatically from approval of this audit. Stop simplifying
   when the agreed criteria pass.
