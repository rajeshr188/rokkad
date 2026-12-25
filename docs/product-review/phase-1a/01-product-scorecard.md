---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Owner scorecard

Each dimension uses 0 absent or unusable, 2 severe failure, 4 material gaps, 6 workable with friction, 8 reliable in sampled paths, 10 comprehensive evidence across normal and adverse cases. Odd scores interpolate. U means insufficient evidence. F covers functions, I implementation quality including safeguards, Ux ease of use, R readiness to release on local evidence. All are out of ten, provisional judgments. R cannot certify deployed capacity or compliance. A P0 overrides averages. See [browser usability audit](04-browser-usability-audit.md), [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) and [prioritised findings](09-prioritised-findings.md).

|Area|F|I|Ux|R|Evidence and reason|
|---|---:|---:|---:|---:|---|
|Onboarding and setup|8|7|6|6|A1 completes, several prerequisites before first ticket|
|Navigation|7|7|5|6|L1 different destinations for monitoring|
|Dashboard|7|6|5|5|L1 useful search, coverage subordinate to zero|
|Borrower management|8|7|7|6|L2 profile and related tickets, ambiguous identities need trials|
|Loan issuance|8|8|6|7|A2 desktop and phone complete, repeat context costs time|
|Search and retrieval|8|7|6|6|L2 good exact match, 99 partial matches and tall cards|
|Loan servicing|8|8|7|6|S1 and T1 allocations work, agreement check outstanding|
|Settlements and renewals|8|7|5|4|S1 works, V2 physical prompt unsafe|
|Bulk operations|8|7|6|5|B1 independent saves, late setup failures|
|Physical custody|9|7|6|4|V1–3 strong evidence and locate, downstream hold gaps|
|Corrections|6|U|U|U|Inventory paths, insufficient end-to-end reversal evidence|
|Reports|8|6|6|5|Exports delivered, expensive Form E and F02|
|Printing|7|6|6|U|PDF and label delivered, paper untested|
|Data portability|7|5|6|3|D1 restore succeeds but proof fails|
|Decision support|7|6|5|4|L3 simulation works, missing still valued|
|Portfolio management|7|7|6|5|Metal split and balances, scattered concentration context|
|Risk monitoring|7|5|5|3|F01 and F05 can conceal exposure|
|UI consistency|7|6|6|6|Shared forms, inconsistent feedback position V2|
|Desktop usability|8|7|6|6|A2 works, long lists F07|
|Mobile usability|7|6|5|5|Phone counter passed, high scroll cost, device trial pending|
|Performance|6|5|5|U|F08 long tail, deployment resources unmeasured|
|Operational confidence|7|6|5|4|V3 one receipt, D1 proof continuity failure|
|Overall product simplicity|7|7|6|5|Core day achievable, repeated navigation and concepts|

Highest confidence attaches to observed outcomes. Ease, frequency and learnability need [owner acceptance checklist](11-owner-acceptance-checklist.md). No composite score can compensate for a failed custody gate.
