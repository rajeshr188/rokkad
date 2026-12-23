---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# What already exists

**Baseline** · 22 December 2026 · `df62c73f01df96301a33744e7c096da2d2a30b70` on `work/shared-vault-count`. Reviewed from a clean checkout. The review branch starts at the same commit. Local main and cached origin/main were `9edc7273`. [Status](../../STATUS.md) records deployment at `1a386950`. No production requests or fresh fetch. Between that baseline and the review are operational/backup and development housekeeping changes, then team counting (`e693eb2d`, migration 0141) and zones, blind pass, recounts and signed snapshots (`df62c73f`, 0142). Treat those as candidate functionality.

[Route catalogue](evidence/routes.csv) indexes 395 literal named path declarations, with source lines and handlers. Counts include aliases, previews and mutations, not 395 screens. It covers Loans (245), Party (34), Rates (12), Notify (12), portability (32) and selected workspace entry points (60). Dynamic mounts, permissions, feature switches and retired redirects affect reachability. The Loans workspace wrapper reuses ordinary routes. Use this map for owner tasks, not every internal endpoint.

B = browser exercise, sometimes a direct URL. C = implementation inspection. T = current automated test. See [browser usability audit](04-browser-usability-audit.md) for boundaries. Paths below are relative to `/w/<workspace>/`, with loan paths relative to `loans/`.

|Owner intent|Existing surface and entry|Coverage and boundary|
|---|---|---|
|Open shop|Sign-in, workspace picker, Settings → Setup, numbering, preferences, team, billing, roles|B single-workspace landing, setup and admin. Separate business context from navigation. No live billing.|
|Configure lending|Licence → series → lending rules, inherited defaults, partial month, metal terms, fees, monitoring, ticket setup|B first loan, sample and overrides. C chronological minimum, gaps and reservations. Preserve series-specific terms.|
|Find or add customer|Borrowers, party detail, contacts, addresses, identity, photos, loan history, statement search|B create, invalid/valid phone, address, camera, repeat history. C merge and duplicate handling.|
|Issue|New loan, existing borrower shortcut, article rows, earlier agreement, payout, document history|B issued, edited, earlier loan. C eligibility and series defaults. Ticket number alone need not identify a loan.|
|Find pledge|Loans → Loans / Releases / Collateral, quick actions, history and filters|B search, pagination, actions, export. See matrix below.|
|Serve customer|`current/<pk>/` overview, payments, collateral, documents, More loan actions|B balance, dated payoff, receipt, cancellation review, correction, release, renewal. C lost ticket and agent exceptions.|
|Close separately|`releases/settlements/`, earlier return, paper entry, later pickup|B selection, ticket paste, actual interest, adjustments, holds, partial success, reload. C workbook paste and paper exceptions.|
|Take one combined payment|`releases/close/`, batch selection and history|B landing. C combined allocation and supporting references. Separate intent from independent payments.|
|Control physical stock|Vault & Storage → stock, locations, packet grouping, verification list/detail, evidence, resolution, notice|B count, duplicate, missing, signed completion. C team, blind and resolution. B label response.|
|Manage prices and risk|Buying prices strip, Rates, Monitoring → overdue, Loan health, Live rate impact, Portfolio metrics|B current and trial prices, unassessed state, overdue and filters. C individual refresh, notices and policy amendments.|
|Decide who to call|Maturity, overdue, interest ageing, notices, reminders, borrower contacts|B queues and notice landing. C print/bulk preparation. No customer contact or real message sent.|
|Explain performance|Home → Today, Business overview, Loan health. Reports → balances, summary, daybook, monthly, exposure, concentration, upcoming maturities, exceptions|B report selection, source links and large-job gate. No complete books, cash-on-hand or profit claim.|
|Print|Form D, document history and reprints, labels, Form E, releases, notices, PDF, Excel|B samples and downloads. C statutory variants. Physical alignment and language need printer acceptance.|
|Leave or recover|Settings → Business Data → workbook, encrypted copy, preview and restore|B enabled exchange. Older generic GET endpoints returned 410, direct GET to POST-only copy actions 405. These probes do not establish broken menu links.|

## Search coverage

[PawnLoanFilter](../../../apps/tenant_apps/loans/filters.py) and the [loan URL map](../../../apps/tenant_apps/loans/urls.py) separate ordinary loans, retained evidence and custody.

|Key|Where and how|
|---|---|
|Exact or partial ticket, borrower name|B free text, one, 99 and four active results respectively. C aliases, draft number and retained references.|
|Mobile, customer code, licence, series|C free text includes primary phone, code, licence number and series code. Dedicated licence and series filters exist. Verify secondary phones and spelling variants with owner.|
|Loan dates, metal, overdue, risk|C date range, metal, performance filters. Severity and coverage bands live in monitoring and portfolio views.|
|Release date, item, location, custody|Use releases, collateral and vault views. Exact ticket in vault. No single current filter combining these with active loan search was identified.|
|Original amount, outstanding range, LTV order|Showing balances is distinct from filtering them. No numeric principal range in PawnLoanFilter. Use rate impact for ranked LTV. Verify actual operator sorting needs before adding columns.|

Keep [workspace authority](../../architecture/control-plane-contracts.md), [isolation](../../constitution.md), [ordinary lending rules](../../domain/pawn-mvp-workflows.md) and [audit evidence](../../adr/2026-12-22-shared-vault-count.md). Django views, Bootstrap, existing HTMX fragments, selectors and services already cover this product. No replacement stack is indicated.
