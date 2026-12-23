---
status: active
owner: project
updated: 2026-12-23
tags: [loans, acceptance, verification]
---

# Final acceptance v2

Start with [practice tasks](12-practice-shop.md) and [screen comparisons](10-product-design-review.md). The original audit and first refinement package are historical baselines. This review supersedes the earlier request for an F04 decision. The owner approved both methods and deferred individual article returns. The scope remains whole-ticket custody under C48, including payment before pickup and independent release of multiple tickets. Existing historical evidence remains readable.

## Agreement decision

Choose Settings, Loan setup, Lending rules, New loan defaults at business scope. Only the setup administrator may save. Licence and register overrides cannot select a different basis. The method applies to new ordinary simple agreements, including successors. Use outstanding principal unless the wording and local rate rules specifically permit otherwise.

The existing PawnLendingSettings overrides carry the default. The signed payout review binds the resolved choice. The current-state issue command prepares and activates the agreement atomically. An obsolete review must be refreshed. The saved agreed_interest_terms JSON contains interest_basis. A payment changes principal and recorded interest separately. The projection keeps each original allocation as its period base for ORIGINAL, including differently rated items, until all principal is paid. OUTSTANDING uses each period's opening balance. Advance deductions, fractional periods and rounding remain separate. Missing basis on known prior simple agreements uses the old calculation without rewriting historical terms. Missing rules stay unknown. Dated and compound paths are outside this switch.

The setup, issuance review, detail, collection, quote, renewal and agreement summary carry the distinction. The ticket payload registers the new label. Check each actual fixed layout for field placement. Existing printed documents are not regenerated. The workbook reader accepts older headings and the current writer adds interest_basis. Older software may reject the additional heading. Keep original archives. A rollback reader must understand every new agreement before writes resume.

|Complete periods and payment|Original gross|Outstanding gross|Principal left|
|---|---:|---:|---:|
|50,000 at 1%, repay 10,000 after one of three months|1,500|1,300|40,000|
|1,00,000 at 2%, repay 30,000 after two of four months|8,000|6,800|70,000|

The second example settles at 78,000 or 76,800 before any credits, fees or previously paid interest. The 12 calculation tests include legacy fallback, leap-year boundaries, advances, multiple rates, repeated reductions and termination. A database test issued three tickets across two preference changes and read all saved bases back.

These rates are arithmetic examples. They do not establish permitted pricing. The [Tamil Nadu statute and amendment history](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf) and [project statutory trace](../../domain/pawn-mvp-statutory-traceability.md) require checking later notifications. Before use, obtain the operative rate order, check the measurement base after repayment, each item rate, permitted charges, ticket wording and applicable licence with qualified local counsel. No operative rate or approval for a fixed base was established here.

## Reconciliation

The owner training site has two licences and series, 3,506 loans including closed scale records and a renewal. A separate restricted role rehearsal in that database ran reassess_pawn_loans_pass from outside a transaction. It started with 3,005 unassessed, processed 30 batches of 100 plus five and ended with zero pending, stale or errors. V14 had 3,005 current assessments. One unresolved custody exception prevents complete security coverage.

|Check|Result|
|---|---|
|Active and held|3,005 active = 2,985 positive balances + 20 paid and held|
|Comparison|2,984 comparable + one uncertain + 20 settled|
|Recorded dues|87,095,260 comparable + 7,600 excluded = 87,102,860 in both dashboard and risk summary|
|Recorded interest and overdue amount|1,638,660 interest and 60,500,200 monitored overdue|
|Example pair|350 principal left and 10 recorded interest each. Dated additional interest 14 on outstanding, 20 on original. Dashboard uses the recorded amounts|
|Gold 8,000 and silver 100|1,043 individual shortfalls totalling 17,059,700|
|Trial gold 7,200 and silver 90|1,192 shortfalls totalling 19,665,140. Trial does not change saved prices|

Run the restricted worker after an authorised upgrade. Use reassess_pawn_loans with the explicit workspace ID in bounded batches and monitoring_status for coverage. Compare counts, values, exception lists and the dated as-of value before trusting dashboard coverage. A current result may still lack security evidence. Never substitute a zero price for unpriced stock.

## Capacity

An internal Docker network used PostgreSQL 17 at 384 MiB and a 640 MiB application container with one synchronous Gunicorn 23 worker. No exposed service ports. Application source came from 53a8232e with matching locked dependencies. The 3,502-record fixture differs from the owner rehearsal. An initial ANALYZE preceded a new worker. All responses returned 200 from the same worker.

|Request|Wall seconds|App ms|SQL executions|
|---|---:|---:|---:|
|First risk|4.861|2,665|66|
|Repeat risk|0.366|361|64|
|Business view first / repeat|0.125 / 0.108|121 / 104|53 / 53|
|Lookup first / repeat|0.280 / 0.200|276 / 196|61 / 61|
|Form E workbook, 226,002 bytes|6.051|6,043|450|
|Lookup started 200 ms into export|6.072|223|61|

The overlapping lookup spent approximately 5.85 seconds outside request processing. It would be visible at the counter. Prefer bounded exports outside busy periods. Preserve batching until a streaming alternative proves the same workbook totals and evidence. The previous >10-second observation did not recur here. Do not attribute the difference to a code speedup. Application cgroup peak was 454,127,616 bytes including test machinery. Database peak was 237,121,536 bytes. Their sum is an upper bound on simultaneous measured usage. No worker restart, timeout or OOM was observed during requests. Host OS, production traffic, background workers, proxy and static delivery were outside this budget. Repeat with all services and realistic peak load before release.

## Recovery matrix

|Evidence|Outcome or required action|
|---|---|
|Current encrypted business copy|Owner-copy and workbook checks passed after registering the ticket field. A separate original-basis rehearsal restored the preference, agreement, private synthetic document and payment allocation.|
|Older workbook without basis|Known simple rules retain the prior convention. Do not invent missing terms.|
|Signed count with original keys|Validate the original report, mapped IDs and restoration receipt. Keep the original evidence and keys. Historical contributors gain no access.|
|Missing key, unsigned completion or unfinished shared count|Do not rely on restore. Keep the source, finish open counts there and retain a compatible reader.|
|Historical real-shop archives|No private production copies or signing secrets were used. Rehearse each actual generation on an isolated authorised target before migration.|

## Local review and integration

Open http://127.0.0.1:8765/accounts/login/ on this computer. Use the email and random password in the local Windows profile file supplied separately. The review ZIP contains no access file. Use separate profiles for the two practice counters. Keep this loopback test instance private. Use fictional records only. It is temporary and has no persistent background job service. The restart script in the original checkout is .tmp/ownerreview/Start-Practice.ps1. Run it from PowerShell only after the existing site stops. It prepares fresh data and replaces the local logins. Keep acceptance notes separately. Browser tests used pinned local Bootstrap assets. Normal browsers need access to the configured asset hosts.

Local branch work/phase-1a-product-refinement retained f445dc85, the audit checkpoint f59275b4 and the vault migrations 0141 and 0142. Remote main was 9edc7273 when checked. No jewellery branch matched the remote query. Keep jewellery independent and recheck any new migrations, shared permissions, numbering, rates and custody assumptions at integration. Follow [release and rollback](09-integration-and-release-readiness.md). Require clean exact-head CI before integration. No approval, push, merge or deployment is implied.

## Verification record

The application revision is 53a8232ed7912dd752f27a5363f3ab149c6b1b1e. Later changes through d2cd23f24369cba2ae94edf3aef21fb053e97a9a affect test fixtures, test coverage and migration test cleanup only. The archive README identifies the documentation commit.

- All 3,869 distinct Django cases in apps.tenant_apps.loans.tests and apps.tenant_apps.data_portability.tests passed at d2cd23f2 with django_project.settings.test and PostgreSQL. The process stopped during the run. Only exact test IDs with an unambiguous individual OK were credited from the first log (1,894). A fresh migration and the same discovery ran the other 1,975, including any ambiguous output. Django reported OK in 4,162.787 seconds for that second group. The two lists match discovery with no gaps or duplicate IDs. This is split coverage. A single uninterrupted CI run remains an integration gate.
- The cases include calculation, scope, permission, custody, corrections, duplicate and concurrency guards, ticket rendering, workbook and encrypted business copy tests. The new interest examples and existing workflow regressions are complementary. They do not exercise every permutation of rate, device and historical record.
- 318 cross-application tests passed on a newly migrated database. Scope included Party, Rates, Notify workspace isolation and acceptance, settings, onboarding, tenancy registry, shell rendering and first loan through reprint.
- 72 JavaScript tests passed. Chromium and Django completed 20 journeys including two-person count and encrypted recovery. The restored verification report opened with HTTP 200. The delayed search retained the latest ticket and focus. Search also worked without JavaScript. See [Product Design and interaction results](10-product-design-review.md) for keyboard sorting and settlement evidence.
- No new migration was required. The local checks complement remote CI. They do not certify every service, device, paper layout or real-shop archive.

### Issues investigated

Ticket rendering initially rejected the new field. Registering the binding corrected it. Historical browser tests then found two paragraphs where the test expected just the payoff amount. They now target the amount and still check the exact sum. The old pagination test assumed 20 records. Its replacement exercises 51 records across two pages. The ticket fixture now supplies saved terms and verifies both printed descriptions and the legacy case.

The first combined run on a reused database reported one pagination failure, a missing test fixture attribute and seven monitoring errors. A historical migration test had been restoring the 0086 function instead of the installed definition including 0089 schedule changes. Cleanup now restores and compares the exact installed definition. The 15 focused migration and lifecycle checks passed. Both affected local test databases were restored after confirming the superseded function and migration history. No live schema was changed.
