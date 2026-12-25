---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Prioritised findings

Evidence keys refer to [browser usability audit](04-browser-usability-audit.md), [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) and [portfolio and decision support](06-portfolio-and-decision-support.md). B browser, T tested rule, C code, H inference. Frequency estimates describe opportunities for harm, not observed shop incidence. Effort S up to two engineering days, M three to five, L one to two weeks, subject to design and verification. Regression risk follows effort. Source paths below are relative to [loans](../../../apps/tenant_apps/loans/) unless linked.

## F01 · P0 · Valuing a missing packet

Live rate impact, V1 B twice, selectors/rate_impact.py and services/physical_verification.py C. Both tickets remained comparable after signed Missing. ₹64,800 still supported ₹520 due. Each affected valuation can understate exposure. Require visible exceptions and retain debt. Join unresolved evidence in bulk before valuation. Minimum safe interim action is withholding an unqualified coverage verdict. M, high. Pass when the example shows one comparable, one exception, both debts accounted for across shocks, filters and exports. A new session cannot clear a prior hold. Resolve with reason and recover comparison without rewriting the count.

## F02 · P0 · Evidence after recovery

Business Data → restored count → print, D1 B. Source 200, target 409. Rare restore, potentially every subsequent proof request. [Copy](../../../apps/tenant_apps/data_portability/owner_copy.py) remaps records while services/verification_report.py validates signed identity. Identity mismatch is a likely mechanism to trace. Preserve fail-closed behaviour. Authenticate and retain original evidence with explicit provenance and validated mapping. Interim option is a compatibility block at preview with source archive instructions. L, high. Pass round trip into different IDs, verify source signature, distinguish old unsigned records, reject tampering, test count policy, roster and observation references and ensure no imported editor gains authority.

## F03 · P0 · Physical handover prompt

[Recorded loan](../../../templates/loans/current_state/detail.html), web/current_state_actions.py, V2 B. BOX9 prompted completed handover before rejecting the save. Every held pickup risks physical loss despite correct server refusal. Show the blocker beside the packet and suppress handover until eligible. At minimum disable this action with a reason. M, high. Pass when mouse and keyboard cannot confirm a known hold, late holds still fail atomically with a focused inline error and cleared confirmation, and unaffected eligible items retain existing behaviour.

## F04 · P0 decision pending · Partial principal

Payment → next quote, T1 T and [terms](../../domain/pawn-mvp-workflows.md) C. A reduced next base can differ by ₹200 from a fixed-base expectation. Every applicable partial payment risks a dispute if the agreed convention differs. Obtain owner examples by agreement family and show basis and effective date. Minimum is a signed example before changing any rule. S for validation, high regression risk for calculation changes. Pass when examples reconcile across boundary dates and reprints. No demonstrated misposting.

## F05 · P1 · False reassurance

Home → Loan health and Business, L1 B, selectors/dashboard_health.py. Every morning, zero assessed can look like zero problems alongside 2,066 maturity arrears. An owner could skip collections. Show assessed/eligible, unknown and as-of date before counts. At minimum replace unsupported zero with unavailable. S, medium. Reconcile 3,002 active records, 20 paid-held and 2,982 open debts against each label and drill. Separate maturity from interest age.

## F06 · P1 · Late numbering errors

Independent settlements, B1 B, services/independent_settlements.py. Six of 19 attempted rows lacked a sequence after review. Mixed-series days risk repeated entry and mistaken retries. Validate prerequisites per row before confirmation, name the missing series and retain authoritative save checks. At minimum improve the row error and retry link. M, high. Rehearse 20 with one hold and six incomplete rows, save 13 once, repair then retry six without duplicating money or receipts.

## F07 · P1 · Finding today's balance

Active list → detail, L2 B and [screen and capability inventory](02-screen-and-capability-inventory.md). Entry principal leads, current amounts require a toggle. Each lookup risks reading the wrong figure or losing position across 121 pages. Put ticket, borrower, dated balance and next action together. Start with a compact existing balance mode and explicit labels. M, medium. Exact and ambiguous searches must keep filters and scroll on return, distinguish settled-held and avoid per-row queries.

## F08 · P1 · Unpredictable waits

Risk and Form E, [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) B. Two risk requests exceeded 12 s, another took about half a second. Form E reached 450 SQL executions. Busy reviews can stall a worker. Profile plans and repeated reads before changing selectors. Minimum is instrumented repeat testing. M for diagnosis, high for query changes. Require matching totals, bounded query growth and agreed latency under two users on target hardware.

## F09 · P1 · Choosing whom to call

Monitoring, health and [live comparison](../../../templates/loans/pawn/live_rate_impact.html), L1/L3 B. Daily triage crosses three destinations. A maturity queue alone misses price shocks. Link existing views with retained filters and explicit reason, debt, shortfall and available contact history. Start with named deep links. M, medium. From a fall scenario open affected tickets, identify borrower, return to the same scenario and distinguish unpriced from low risk.

## F10 · P1 · Repeat lending

Borrower → issue, A2/L2 B, [current user journeys](03-current-user-journeys.md). Existing selection works. Exposure review and new appraisal compete for attention on every repeat pledge. H risk of overlooking other debt. Show existing exposure and unresolved issues beside the selected person. Minimum is a returnable profile link. M, medium. Two similar names must stay distinguishable, changing borrower must refresh totals and preserve no prior person's details, saved terms and print must agree.

## Further improvements

|ID, priority, screen and evidence|Frequency and consequence|Change, minimum and pass condition|Effort and regression|
|---|---|---|---|
|F11 P2 setup and workbook preview A1/D1 B|Occasional conversion, legacy product requirement confuses new operators|Separate older workbook guidance from current setup. At least name incompatible columns. Preview must explain dependencies before any write.|S low|
|F12 P2 Business Data D1 B, owner_copy.py|Periodic backup, download may suggest proven recovery H|Separate prepared, downloaded and verified recovery. At least show expiry and verification instructions. Expired file can be regenerated without claiming restore.|S medium|
|F13 P2 correction and historical entry A3 B, [current user journeys](03-current-user-journeys.md) C|Occasional mistake, duplicate workaround H|Link applicable correction from receipt, or explain restriction there. Verify original and replacement trace in reports and denied roles.|M high|
|F14 P2 print and downloads [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) B|Daily reprints and month end, wrong scope or paper H|Show selection, size and limits before generation, minimally label scope. Compare preview, physical print and filtered total including second page.|S medium|
|F15 P3 navigation and amounts L1/L2 B, [ui and information architecture](07-ui-and-information-architecture.md) H|Repeated scanning, unfamiliar terms|Use consistent owner vocabulary and Indian grouping, starting with one list. Confirm full amounts and keyboard labels at narrow width.|S low|

Defer jewellery, accounting, automatic collection messages and new policy settings. Preserve independent row outcomes, duplicate protection, signed history and restricted permissions. Remove redundant navigation choices only after checking actual owner use.
