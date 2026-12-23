---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Implementation sequence

Read [prioritised findings](09-prioritised-findings.md) for item-level acceptance and [regression and verification plan](12-regression-and-verification-plan.md) for test methods. Estimates are engineering days for one developer including focused tests, excluding owner availability, infrastructure and release observation. Split when a gate fails.

|Boundary in order|Business result and change|Depends on|Effort and regression exposure|Acceptance and verification|
|---|---|---|---|---|
|A1 custody hotfix F03|Prevent premature handover with eligibility and local error|Existing hold service|2–4, high payment coupling|V2 blocked before action, race denied and clean pickup passes browser and DB checks|
|A2 valuation fix F01|Stop relying on missing security, retain all debt|Shared unresolved definition|3–5, high totals risk|V1 and shock reconciliation pass before enabling affected verdicts|
|A3 recovery compatibility F02/F12|Retain trustworthy proof after restore or explicitly gate incompatible copies|Exact vault schema and source identity design|1–2 interim, 5–10 durable, high integrity risk|D1 verified across IDs and tamper tests. Gate shared-count release on durable path|
|A4 terms review F04|Avoid disputes, approve worked examples|Owner agreements|1, high if logic changes|Sign T1 matrix before any separate rule proposal|
|B daily quick wins F05/F07/F15|Faster triage with honest unavailable state, dated balances and preserved search|Reconciled denominators|2–4, medium filter risk|L1 totals tie and lookup trials pass, release as display-only slice|
|C batch F06|Avoid retries through row prerequisites|Series and permission checks|3–5, high duplication risk|Mixed B1, late changes and retry pass independently|
|D counter F10/F13|See borrower debt while issuing, trace payments and corrections|B and A4|4–7, high identity and lifecycle risk|Same-name, new, repeat, renewal and correction scripts tie to receipts. Split issuance and servicing PRs|
|E performance F08|Reduce waiting during review and export|Repeatable target-size fixture|2–5 diagnosis, medium to high query risk|Profile immediately. Ship each measured improvement separately with parity and two-user timings|
|F portfolio F09|Go from shock or overdue to a specific customer and back|A2, B and E measurements|4–8, high filter and price risk|All five shocks, unknowns and filtered totals reconcile across pages|
|G reports and setup F11/F14|Avoid wrong print scope and import confusion|Representative paper and legacy file|2–4, medium compatibility risk|Preview equals print and spreadsheet, incompatible preview writes nothing|
|H responsive pass F07/F15|Keep critical values and errors in view|B–G patterns|2–4, medium keyboard risk|Repeat four widths, zoom and real phone. Release small template changes|
|I acceptance all|Approve a working shop day|Candidate revision and isolated copy|2–3 plus owner, high integration risk|Run [owner acceptance checklist](11-owner-acceptance-checklist.md) and [regression and verification plan](12-regression-and-verification-plan.md), resolve blockers and record SHA before release decision|

**Smallest noticeable daily change** after safety gates is B plus C. Start with an unavailable label, clear dated amount, return to results and naming the missing series. Leave richer exposure, reusable scenario navigation and query changes to measured follow-ups. Begin recovery and agreement checks in parallel with safety review. No new platform required.

**Integration.** Keep this review on docs/phase-1a-owner-audit. Refresh remote state before integration. Compare work/shared-vault-count against clean main. PR the vault-dependent fixes against the candidate first or rebase the plan onto integrated main once available. Check which defects reproduce on main before a separate production fix. Use one short-lived branch per coherent slice, beginning fix/phase-1a-held-pickup. Keep Phase 1B jewellery separate. Coordinate shared URLs, base templates, models and migration heads before edits. Use a separate worktree only for concurrent isolation. Run exact-revision checks and review diffs before each PR, then fast-forward a clean main after merge. Deployment requires separate authorization and verified recovery. Roll back display changes independently. Never roll back by discarding signed history.
