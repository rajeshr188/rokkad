---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# Counter measurements

> Earlier candidate evidence. For the current interest decision, measurements and release conditions see [final acceptance v2](11-final-acceptance.md).

Compare the [audit](../../product-review/phase-1a/05-workflow-efficiency-benchmarks.md). Same synthetic 3,002 active records, 25 results per page. Windows Chromium with offline Bootstrap and the pinned Hyperscript asset. Heights are CSS pixels. Machine timings exclude real reading, decision and physical handling time.

|Viewport|Before|After|First row starts at|
|---|---:|---:|---:|
|1366 × 768|5,843|3,049|582|
|1920 × 1080|5,819|3,009|582|
|768 × 1024|5,850|4,191|596|
|390 × 844|7,896|5,745|692|

[Desktop register](evidence/register-desktop.png) and [mobile register](evidence/register-mobile.png). A separate 683 × 384 layout check simulated reduced CSS space. No document overflow on these fixtures. Mobile still needs scrolling to see all amounts. The first page now shows accepted recorded principal, interest and total without the balance toggle. Payoff opens a dated quotation, with existing agreement checks. The register still distinguishes historical rows lacking a usable current position. A ticket lookup used one fill, Enter, then one Payoff click, followed by Back to the retained query. Oldest-first and no-result paths ran separately.

## Independent settlements

Separate synthetic lists, same-day ordinary paid returns, one browser, actual sequential Django submissions. Elapsed time starts before visiting the entry form and ends after confirmation of the last success. Includes page changes. The subsequent reload and database checks are outside the timer. Each batch uses one comma-separated fill and Add and review, then Select page, Mark returned, confirm and Save per page, plus Next between pages. Count checkboxes as clicks. No manual keyboard steps, explicit wheel input or repeated ticket entry. Playwright scrolls controls into view. Human effort is unmeasured.

|Loans|Pages|Clicks|Initial visit through review, s|Through final result, s|
|---:|---:|---:|---:|---:|
|20|1|5|1.16|9.41|
|50|3|15|1.31|25.33|
|100|5|25|1.21|47.65|
|200|10|50|1.35|93.96|

Earlier evidence stopped at review for the larger sizes. Each page now returned the expected number saved. Last-page reload offered no completed ticket for resubmission. A dropped response after a real commit stopped a separate three-row sequence. Reload exposed two eligible rows. Both saved. Database checks found exactly 373 releases and 373 payments, each over 373 distinct loan IDs. Duplicate input and 201 tickets produced no selectable rows.

The separate mixed 20 included one hold, six tickets in register B without release numbering and 13 ready. All 13 saved. Reload left six payment-only choices, each requiring explicit selection. No release sequence was allocated in review. Unit tests also removed numbering eligibility between review and POST and verified rollback. A sequence may still exhaust after review. The locked allocator remains authoritative.

After compacting the sheet and distinguishing an unknown last result from confirmed saves, repeated the mixed case, 20-ticket save (10.17 seconds) and lost-response test. [Retry result](evidence/retry.png) shows the first ticket already closed and only two additional saves. The timings for larger lists precede this presentation adjustment.

## Repeated counter actions

Desktop Chromium action sums from the same case boundaries as audit 05. These include automation waits inside calls and exclude separate expectations, page settling after the last action, screenshots and real operator decisions. The candidate ran alongside regression workloads. Do not interpret a difference of milliseconds as a user improvement.

|Flow|Audit seconds|Candidate seconds|Clicks including checks / selections / fills and characters|Transitions and recovery|
|---|---:|---:|---|---|
|Dated quote|2.42|2.005|2 / 0 / 1 x 10|Overview to dated form to estimate.|
|Partial payment|4.81|4.059|3 / 0 / 3 x 30 plus two keys|One excess amount rejected, then corrected.|
|Payment correction|Unmeasured|5.068|6 / 0 / 3 x 62|Menu, review, reason, void, record replacement and save.|
|Collect and release|4.06|3.436|3 / 0 / 0|Inspect ticket, confirm physical handover, submit.|
|Repeat borrower|0.237|0.228|2 / 0 / 6 x 34 plus upload|Borrower and series already supplied. No re-entry.|
|First new borrower|3.17|3.631|6 / 1 / 7 x 58|Setup, list, create, profile, loan and saved record.|

The main gain is visible information and earlier rejection, not fewer required confirmations. The counters above do not measure human typing or scroll gestures. Browser automation scrolls into view. Use the 13 targets in the original audit with a stopwatch, including borrower search, interest only, daily prices, top risk, overdue, ticket reprint and physical location. No human target is marked achieved.

## Repeat under competing load

The 20, 50, 100 and 200 ticket runs took 16.91, 47.66, 92.96 and 161.58 seconds respectively. The same outcomes held for 373 distinct payments and releases including three interrupted cases. The separate mixed run had 13 ready, six payment only and one hold. Measure human handling separately.
