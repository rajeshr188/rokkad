---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# Phase 1A refinement

Integration branch `work/phase-1a-product-refinement` starts at [audit](../../product-review/phase-1a/00-executive-summary.md) checkpoint f59275b4 on df62c73f. Local and remote main matched 9edc7273 at kickoff. The candidate includes e693eb2d and df62c73f with migrations 0141 and 0142. F02 depends on those signed reports. F03 and F01 affect paths unchanged from main. Keep jewellery work separate. No production changes.

|Milestone|Findings and work|State|
|---|---|---|
|1A.1|F03 pickup, F01 exposure, F02 recovery, F04 terms, F05 coverage|First F03/F01 guard implemented. Next F02 signed copy round trip, then F04/F05 and remaining custody surfaces.|
|Continuous|F08 performance|Baseline from audit 05. Restricted browser risk read 12,540 then 572 and 543 ms. Two grouped metal reads consumed 5.3 and 6.3 seconds. Trace plans before dashboard expansion.|
|1A.2|F07, F15 navigation and register|Pending|
|1A.3|F06 independent settlements|Pending full 20/50/100/200 saves and recovery|
|1A.4|F10, F13 borrower, loan, correction and custody flows|Pending|
|1A.5|F09 dashboard, portfolio, price simulations and recovery priorities|Pending|
|1A.6|F11, F12, F14 setup, data ownership, reports and print|Pending|
|1A.7|Cross-screen consistency, regression, browser and handover evidence|Pending|

Keep existing interest semantics pending the owner's F04 agreement decision. Physical paper, actual operator timing, two-person shop rehearsal and release approval remain with the owner. No release while custody and recovery checks are open.

## Initial evidence

[Original prompt](../../product-review/phase-1a/evidence/perf-hold.png) and [new guard](evidence/held-pickup.png) on the synthetic BOX9 ticket. Chromium confirmed the message and absent confirmation. The scale probe had an unrelated placement selector timeout and blocked external hyperscript. Recheck both during acceptance. Four focused Django tests passed including late submission, resolution, and two 520-rupee debts. Another 87 tests passed across collateral media, owner reports, dashboard health and current interest. Remaining checks include other release paths and concurrent browsers.

Risk snapshot V14 requires a refresh of earlier derivative assessments to avoid trusting pre-fix coverage. Do not rewrite saved terms or count history. Live impact keeps known excluded debt visible even while a later count is open.
