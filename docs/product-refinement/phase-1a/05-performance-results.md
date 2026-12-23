---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# F08 · Restricted local measurements

> Earlier candidate evidence. For the current interest decision, measurements and release conditions see [final acceptance v2](11-final-acceptance.md).

Windows Chromium live-server test, same synthetic 3,002 active and 500 closed loans as [audit benchmarks](../../product-review/phase-1a/05-workflow-efficiency-benchmarks.md). Elapsed milliseconds from Django request start to finish. The first request followed population, later ones reused the fixture. No database restart or controlled cache eviction. Runtime role, offline Bootstrap. Browser and database processes excluded from Python working set.

|Risk administration|Pass 1|Pass 2|Pass 3|SQL executions|
|---|---:|---:|---:|---:|
|Original audit|12,578|12,372|497|65–66|
|Reproduction|12,540|572|543|65–66|
|Grouped by licence and metal|650|559|549|64–65|

Two nested loan subqueries for metal counts consumed 5.304 and 6.336 seconds on the first reproduction. One grouped query scopes both tables to the current workspace and joins on loan ID. EXPLAIN showed a hash join then hash aggregation. Four monitoring view tests passed. The measured benefit is on the slow first pass. Warm readings are similar. Neither run establishes capacity on a 1 GB server. Form E took 450 executions and 4.24 seconds in the reproduction. See the workbook retest below.

### Dashboard and vault

On the same restricted browser fixture, the deferred health response took 4,630 ms with a second full summary and balance join. Selecting the register breakdown only when assessed and using balance membership subqueries brought this request to 278 ms. The business fragment still took 4,220 ms including a 3,314 ms current-balance read. The paid packet page took 18,613 ms even after paging keys before joined data. Using the same Boolean membership test as the stock totals brought it to 409 ms for 20 paid packets. All-stock took 352 ms. See later measurements under overlapping load.

## Live price comparison on the audit fixture

[Both metals down 25%](evidence/comparison.png). The six Chromium GETs used 55-56 queries and roughly 2.8-3.4 s server time locally. Gold-only and silver-only also returned 200. The loan link and explicit return restored the 25% decline and shortfall filter. Prices are read-only. A regression with 84,000 in security against 70,000 due still shows a 6,000 deficit on one ticket. One borrower's surplus cannot cover another.

|Fall|Comparable metal value INR|Principal LTV|Below dues|Affected principal INR|Sum of gaps INR|
|---|---:|---:|---:|---:|---:|
|0%|122385600|69.82%|1043|40155500|17059700|
|5%|116266320|73.50%|1043|40155500|18239780|
|10%|110147040|77.58%|1192|46104500|19665140|
|15%|104027760|82.15%|1341|51681500|21347680|
|20%|97908480|87.28%|1341|51681500|23171440|
|25%|91789200|93.10%|1483|56289500|25104200|

Against [audit 06](../../product-review/phase-1a/06-portfolio-and-decision-support.md), 2981 of 3002 qualify. Twenty are settled. One disputed ticket contributes 7600 to 87101640 known dues but its 7500 principal, 7600 dues and 43200 base security leave the matched comparison. It previously had surplus at every price, so affected counts and deficits match. Dues LTV moves from 71.16% to 94.88%. Excluded value is uncertain. No sale haircut or accrued quote is implied.

## Output reconciliation

The restricted live-server run alongside other test suites read 3,502 active and closed tickets across two licences. The 126-page PDF used 30 SQL calls and 3.449 seconds. Every page repeated the title and extraction found every ZZ identifier exactly once. [Page two](evidence/pledge-page-2.png) repeats the column headings, workspace and generation time. Text stayed inside the columns and footer for these short fictional names. Physical margins remain unverified.

The workbook used 451 calls and 8.448 seconds under this load. Its scope sheet ran through 23 December. Openpyxl found 3,502 entries after two header rows. Original principal totalled 100,626,000 INR, equal to 175 cycles of 20 amounts averaging 28,750 plus two 500 issues. Earlier measurements were faster. The query count is still material. The selector hydrates at most 100 loan graphs per batch with several separate evidence reads, roughly 36 batches across the two licences. Retain the memory bound until profiling on the 1 GB target. Use the filtered Form E workflow for large registers. A summary PDF is not the statutory Form E output.

## Statistics and overlapping requests

Repeated on a newly populated disposable database with another regression process running. Synthetic 3502 loans, 4202 items. Owner connection ran ANALYZE on the three fixture tables only. All requests used restricted live-server sessions. Client milliseconds include setup and scheduling.

|Request|Before ANALYZE|After|Repeat|
|---|---:|---:|---:|
|Risk administration|10541|538|670|
|Exact ticket|618|637|522|
|Price comparison|946|890|1004|
|Overdue queue|1260|1356|888|

The first risk request spent 3974 ms inside Django, 2822 in the grouped join. The earlier fast run did not eliminate the slow tail. The rest of the client delay is unattributed. Keep statistics maintenance and cold-load tests in the staging plan. Do not run ANALYZE inside a web request.

Two clients sharing a session launched price comparison and exact lookup together. Both returned HTTP 200 in about 4 seconds each including client overhead. Server measurements were 1695 and 1707 ms. Process working set grew from 222.3 MiB after seeding to a 306.3 MiB peak. These numbers exclude Chromium and PostgreSQL. The threaded local test does not reproduce single-worker queuing or prove a memory budget.
