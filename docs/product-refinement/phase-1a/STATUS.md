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
|1A.1|F03 pickup, F01 exposure, F02 recovery, F04 terms, F05 coverage|F03/F01 initial guard db66abc7. F02 restored signed counts verified in 46f2b3a9. [F04 decision](03-owner-decisions.md) documented with 10 passing interest tests. F05 dashboard reconciled. Two-session and whole-ticket checks recorded below.|
|Continuous|F08 performance|Baseline from audit 05. Restricted browser risk read 12,540 then 572 and 543 ms. Two grouped metal reads consumed 5.3 and 6.3 seconds. [Grouped query and plan](05-performance-results.md) measured. Vault and workbook follow-up measurements appear in the same report.|
|1A.2|F07, F15 navigation and register|Compact register and navigation verified in Chromium and 65 directory tests. See [benchmarks](04-workflow-benchmarks.md). Repeat zoom, long names and navigation at acceptance.|
|1A.3|F06 independent settlements|F06 preflight and recovery verified across four batch sizes. Register 3f117455, coverage 4ed6c0c0.|
|1A.4|F10, F13 borrower, loan, correction and custody flows|Borrower panel shows maturity and unresolved custody alongside identity. Chromium switched between two similar names with four loans each. Only the first showed a discrepancy. 36 origination checks passed. Preview shows metal sensitivity when fully priced. Loan details now explain correction paths and receipt restrictions. Chromium replayed a [duplicate](evidence/duplicate.png) and [resumed](evidence/resumed.png) a shared count. Separate 390px sessions submitted one packet, received one accepted observation and one conflict, then reopened to find one pending. Final owner read showed two verified, zero pending and one contribution per login. Real scanner rehearsal remains open. The 114-test run found seven cases of one register test failing after compaction. Restored explicit unavailable LTV. Six focused tests passed including the affected test, cash offsets and release recovery. A further 95 passed including count privacy, HTTP boundaries and independent counters. The new multi-article warning was checked before a two-article renewal.|
|1A.5|F09 dashboard, portfolio, price simulations and recovery priorities|Scenario totals and return to filtered results verified in 6b2a7579. Oldest-first monitoring now shows days late, current principal, recent recorded receipt, latest notice schedule and a separate custody warning on visible rows. Local 3,002 active run returned 200 in 1.99 s with 47 SQL executions.|
|1A.6|F11, F12, F14 setup, data ownership, reports and print|Workbook dependencies, download expiry, restore rehearsal and Form E scope clarified. 97 checks passed. [Rendered second page](evidence/pledge-page-2.png). Shop paper pending.|
|1A.7|Cross-screen consistency, regression, browser and handover evidence|Verified locally across runs. See [summary](01-implementation-summary.md), [checks](07-browser-verification.md) and [release gates](09-integration-and-release-readiness.md).|

Keep existing interest semantics pending the owner's F04 agreement decision. Physical paper, actual operator timing, two-person shop rehearsal and release approval remain with the owner. No release while custody and recovery checks are open.

## Initial evidence

[Original prompt](../../product-review/phase-1a/evidence/perf-hold.png) and [new guard](evidence/held-pickup.png) on the synthetic BOX9 ticket. Chromium confirmed the message and absent confirmation. The scale probe had an unrelated placement selector timeout and blocked external hyperscript. Subsequent checks exercised placement and used pinned Hyperscript. Four focused Django tests passed including late submission, resolution, and two 520-rupee debts. Another 87 tests passed across collateral media, owner reports, dashboard health and current interest. See final browser evidence for release and shared counting checks.

Risk snapshot V14 requires a refresh of earlier derivative assessments to avoid trusting pre-fix coverage. Do not rewrite saved terms or count history. Live impact keeps known excluded debt visible even while a later count is open.

## Recovery evidence

F02 reproduced Wrong verification session on encrypted copy restore. The signed payload binds both original workspace and public count ID. The restore allocates both anew. The original bytes and download remain unchanged. A separately authenticated restoration receipt binds the verified digest to the new session, mapped item and observation IDs, policy and event references. Historical team names carry no membership authority. Preview and restore both check read-back. The full owner-copy module passed 11 tests including blind team history, recount, resolution, substitution and tampering. Chromium on two fictional workspaces returned 200 for the restored printable report (formerly 409). The same browser run showed one comparable loan and 1,040 known dues including 520 outside comparison.

Keep the original workspace for unsigned historical completions, missing signing keys or unfinished team counts. Preview refuses unsupported evidence. Complete shared counts in the source before export. Do not deploy until legacy recovery compatibility and rollback have been reviewed.

## Assessment coverage

The [revised dashboard](evidence/health.png) shows 3,002 active ordinary records, 2,982 positive recorded debts and 20 paid awaiting closure. The vault separately showed 20 paid packets. Zero usable assessments now yields unavailable delinquency. One query groups financial status and coverage and the drill-down excludes the same settled set. 79 dashboard, business and collateral checks passed before the final paid-filter adjustment. Combined coverage follows in the verification report. Require exact-revision CI at integration. The [live exposure example](evidence/missing-impact.png) excludes unavailable security.
