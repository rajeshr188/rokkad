---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# F08 · Restricted local measurements

Windows Chromium live-server test, same synthetic 3,002 active and 500 closed loans as [audit benchmarks](../../product-review/phase-1a/05-workflow-efficiency-benchmarks.md). Elapsed milliseconds from Django request start to finish. The first request followed population, later ones reused the fixture. No database restart or controlled cache eviction. Runtime role, offline Bootstrap. Browser and database processes excluded from Python working set.

|Risk administration|Pass 1|Pass 2|Pass 3|SQL executions|
|---|---:|---:|---:|---:|
|Original audit|12,578|12,372|497|65–66|
|Reproduction|12,540|572|543|65–66|
|Grouped by licence and metal|650|559|549|64–65|

Two nested loan subqueries for metal counts consumed 5.304 and 6.336 seconds on the first reproduction. One grouped query scopes both tables to the current workspace and joins on loan ID. EXPLAIN showed a hash join then hash aggregation. Four monitoring view tests passed. The measured benefit is on the slow first pass. Warm readings are similar. Neither run establishes capacity on a 1 GB server. Form E still needs profiling (450 executions, 4.24 seconds in the reproduction).
