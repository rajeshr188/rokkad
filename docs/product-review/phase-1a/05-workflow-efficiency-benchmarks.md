---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Counter benchmarks and load observations

Use this as a baseline for changes, not a race. Read [browser usability audit](04-browser-usability-audit.md) first. Logged Playwright calls in the existing browser harness and temporary live-server cases. The numbers describe the tested path, not a theoretical minimum.

**Notation.** A = observed clicks including checkbox/check actions. S = dropdown selections. F = filled fields/characters, with named keys separate. Playwright fill replaces text in one operation. Characters are a transcription proxy, not physical keystrokes. Visits include start and end, including changed tabs or results. Direct starts omit navigation. No deliberate mouse-wheel gestures were needed by the automation. Auto-scroll, human scrolls, gaze time, human keystrokes, estimated human seconds and measured owner times are **unmeasured**. No pass/fail against human targets yet. Keep the 13 provisional goals until the owner exercise. Exclude weighing, conversation, money handling and printer delays.

|Task and target|Start → finish, visits|A / S / F and keys|Observed timing and outcome|Friction or control|
|---|---|---|---|---|
|Ticket 5 s|Active list → one result, 2|0 / 0 / 1×7 + Enter|492 ms navigation first byte, 1 result|Opening ticket is another action. Preserve prior filters.|
|Borrower 10 s|Active list → matching tickets, 2|0 / 0 / 1×18 + Enter|509 ms first byte, 4 results|Identity decision remains. Direct profile took 531 ms first byte.|
|Quote 10 s|Overview → dated estimate, 3|2 / 0 / 1×10|2.42 s actions, date changed|Distinguish recorded balance and settlement.|
|Interest 20 s|Open payment form → ₹10 receipt, 2|1 / 0 / 1×2|359 + 598 ms POST and follow-up GET|Payer prefilled. Verify before saving.|
|Partial 30 s|Overview → overpayment → valid partial, 3|3 / 0 / 3×30 total + 2 keys|4.81 s actions, rejected once then saved|Retain payer and error focus. Combined ₹100 + ₹10 from open form took 2 fills, 1 click, 315 + 464 ms server.|
|Simple release 45 s|Header → review → confirmed, 3|3 / 0 / 0|4.06 s actions|Two clicks and one handover check. Blocker must precede this check.|
|Repeat issue 60 s|Borrower and series preselected → saved, 2|2 / 0 / 6×34 total + upload|237 ms action calls only, post-save wait excluded|Description, gross, net, purity, appraisal, allocation. No repeat borrower entry.|
|New issue 120 s|Setup review → borrower list → create → profile → new loan → saved, 6|6 / 1 / 7×58 total|3.17 s action calls only|Extra name and party type. Test quick creation before changing.|
|Rates 20 s|Open new rate → saved, 2|1 / 1 / 3 fills, 8 price characters and date cleared|1.49 s actions|Source already created. Daily confirmation is a distinct path.|
|Highest risk 15 s|Live comparison → top row, 1 direct|0 / 0 / 0|524 ms first byte, highest current LTV. Separate health view took up to 12.58 s server.|No current assessments. LTV alone cannot rank repayment risk.|
|Overdue 10 s|Monitoring destination → first row, 1 direct|0 / 0 / 0|1.21 s first byte in first repeat run|Oldest first. Opening customer action additional.|
|Reprint 10 s|Ticket endpoint → PDF, 1 request|Direct HTTP via browser, UI count unknown|435 ms, 17,083 bytes|Verify copy selection and printed output with owner.|
|Location 10 s|Exact-ticket vault URL → BOX9, 1 direct|0 / 0 / 0, ticket supplied in URL|398 ms first byte|Manual path requires search input and Find. Separate placement test confirmed BOX-B.|

Action times sum instrumented calls and built-in waits only. They exclude explicit expectations, screenshots and some asynchronous completion. First-byte values use Navigation Timing. Server values cover request signals. They cannot be compared as end-to-end human timings.

### Longer journeys

- Setup through sample review and return logged 23 clicks, two checks, eight selections, one upload and 25 fills (170 characters), 21 navigation events and 14.79 s action calls. This includes optional scope and fee exploration. It is not the required minimum.
- Correction from More actions through review, reason, void and replacement took six clicks, three fills (62 characters), five navigations and 4.65 s action calls. The reason and new payer/amount were entered. Check that a second active receipt cannot be mistaken for the replacement.
- Two independent loans took two row checks, entry to independent mode, select page, mark returns, exclude one handover, change actual interest, attempt confirmation, Enter to advance, choose concession, reconfirm and submit. Reload then four actions completed the later pickup. The combined option must stay separate.
- Renewal from a prepaid-interest, partially repaid loan used the default term and register. Review → confirmation check → save, three actions. No re-entry of the retained articles. Two receipt rows remained after refresh before renewal.
- A two-packet count used Start, two scans, one Missing selection, two saves, Complete and report. A repeated scan in the large session gave a duplicate warning with no extra count. Errors and work division matter more than raw speed.

### Batch capacity

|Exact tickets pasted|First-page rows / pages|Review navigation first byte, ms|Disposition|
|---:|---:|---:|---|
|20|20 / 1|624|19 eligible, 13 saved, 6 numbering failures, 1 preblocked|
|50|20 / 3|598|review only|
|100|20 / 5|718|review only|
|200|20 / 10|660|review only|
|201|0|263 in separate run|rejected|

Each review started on an empty list with one paste and one Add and review click. Twenty eight-character-or-shorter identifiers do not equate to twenty clicks. Each page requires a fresh selection, decision on return, validation of differences and confirmation. The 20-row review occupied 3,743 CSS px at 1366×768. Nineteen sequential requests took 330–729 ms each. The harness included deliberate waits, so no precise batch elapsed claim. Re-entering the six failures after reload needs another review. Pasted changes are expressly excluded from the resume link. [Selection and lock logic](../../../apps/tenant_apps/loans/services/independent_settlements.py).

### Performance on a restricted local test server

Three consecutive passes against the same calculated-policy fixture, same order, 1366×768. Request start to finish in ms, executed SQL counts via one Django wrapper on each connection. Excludes static requests and Chromium. These are small samples with a freshly populated test DB, not percentiles.

|Page|Pass 1 / 2 / 3 ms|SQL count|What to check first|
|---|---|---|---|
|Loans|557 / 452 / 429|59–60|Keep 25 rows and optional balances.|
|Overdue|1206 / 1212 / 730|44–45|Profile queue construction and pagination together.|
|Loan health administration|12578 / 12372 / 497|65–66|12,370 and 12,160 ms inside SQL in first two. Investigate plan and fresh-load statistics before adding indexes.|
|Live rate impact|499 / 587 / 451|48–49|Selector builds comparable rows before filtering. Avoid recalculating at every keystroke.|
|Vault|2650 / 450 / 440|54–55|Separate run took 12,718 ms. Distinguish count, grouping and storage reads.|
|Loan balances report|1004 / 542 / 534|52–53|Separate run took 4,481 ms. Avoid loading this on Home.|

Form E Excel returned 220,594 bytes in 4.91 s with 450 executions counted during the request. Pledge summary PDF 303,575 bytes in 1.61 s, 31 executions. Matching active-loan Excel 304,970 bytes in 4.04 s, 66 executions. Label preview returned a 4,323-byte PDF in 984 ms. Monthly business offered background preparation with 24-hour availability. Detailed interest-ageing downloads advertise 1,000 loans, other detailed downloads 10,000 rows. File signatures and delivery do not certify printed content.

Windows test-process working set was 222.4 MiB after setup and peaked at 338.0 MiB by pass three. This includes ORM fixtures and test code and excludes separate PostgreSQL and browser processes. It cannot certify a 1 GB Nanode. A 12-second synchronous request can hold one worker throughout. Reproduce with freshly imported and analysed data, normal web role, resource limits and two overlapping requests. Inspect repeated SQL and peak memory before optimizing. Preserve existing background preparation, bounded pages and access checks. No infrastructure expansion justified by this sample.
