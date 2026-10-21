---
status: implemented-locally
owner: loans
updated: 2026-10-20
tags: [loans, reports, performance]
related: [../adr/2026-08-09-loans-pilot-report-and-document-boundary.md, ../domain/pawn-loan-financial-read-models.md]
---

# Portfolio summary request timeout

## Confirmed evidence

The owner reports an error opening Reports / Portfolio summary. A scoped read-only
production log check confirms a worker timeout for the summary endpoint with report
date 19 October 2026. Production still runs revision
17df4ee292d908e2703ee1f8435215100679035f. The reviewed origination commit is local
and is not the running application.

At 23:55:41 IST on 19 October, Gunicorn logs WORKER TIMEOUT followed by Error
handling request for the Portfolio summary URL. At 23:55:42 it logs worker
SIGKILL with its generic possible-memory warning. That warning alone does not
establish an out-of-memory kill. The trace shows worker abort during source
contract/schema validation, rather than a normal financial validation exception.

Only sanitized exception frames, timeout lines and the application revision were
returned. No database query, customer-record export, application/data mutation,
deployment or financial posting was part of the production inspection.

## Previous code path

Before this fix, the summary branch of
[the report selector](../../apps/tenant_apps/loans/selectors/reports.py)
calls get_pawn_loan_reports, which materializes the complete Workspace loan
queryset and related evidence. build_pawn_loan_reports builds portfolio rows,
accruals, payments, restated releases/renewals, custody and integrity findings,
with evidence-quality labels enabled.

The summary template displays just active count, overdue count, outstanding
principal and integrity-finding count. It nevertheless pays for the complete
bundle, including closed historical loans and work needed by other report formats.

The production abort occurs inside loan_evidence_quality, then
transaction_completeness, imported closed-position reading, opening/closed archive
validation and recursive history-schema validation. The report also calls
transaction_completeness separately when constructing the portfolio row.
Repeated per-loan history/evidence validation and full-portfolio materialization
are avoidable costs for this screen. The stack proves where the request was
interrupted; it is not a measured breakdown of every contributor's duration.

## Local correction

The summary branch now uses a small
[summary selector](../../apps/tenant_apps/loans/selectors/portfolio_summary.py)
that iterates loans in batches of 100 and retains only aggregate results. It uses
the ordinary calculate_pawn_loan_balance function with all saved financial events
and the saved calculation policy. It does not load collateral/custody, releases,
renewals or evidence-quality labels, which cannot change its displayed financial
fields. The complete report bundle remains available to its other consumers.

The scope remains all ordinary Workspace loans, including closed loans and drafts:
active count reflects current state, while principal and overdue balances use the
selected report date. This does not replace recorded balances with forecast
exposure, include Khata or invent zero balances before imported cutovers.
Unsupported balances are counted and the summary explicitly marks its principal
and overdue totals incomplete.

Closed-origin and primary retained-source rows are joined with each batch. The
existing source reader reuses these ORM relation caches, retaining the same
document, hash, provenance and source checks plus explicit Workspace/loan binding
checks for joined objects. Secondary compact-source references remain scoped
database reads. There is no persistent cache, evidence-validation bypass or new
financial formula.

The expensive findings-count card becomes a link to the existing paginated
Integrity findings report, with an explicit disclosure that summary does not run
a full integrity audit. It never substitutes a fabricated zero for that audit.

## Verification and limits

The reusable [fictional performance gate](../../scripts/check_portfolio_summary_performance.py)
runs through Django test settings. It creates a valid legacy closed-origin,
retained-source and opening-event graph with eight retained source records per
loan, leaving database immutability/identity guards enabled. Fixture construction
is outside the timed request. It checks canonical sample balances, constraints,
query batching, unavailable counts and an authenticated summary HTTP request.

A 10,000-import local run on the task container (1.4 CPUs, 1.5 GiB memory limit)
returned HTTP 200 in 8.38 seconds. The preceding selector run took 8.662 seconds
and used 102 queries:
one joined loan cursor plus one event query for each batch. Earlier measurements
were 0.715 seconds/12 queries for 1,000 imports and 8.177 seconds/102 queries for
10,000 imports, with sampled incremental RSS of 23.25 MiB and 65.47 MiB respectively.
The final selector run sampled 65.04 MiB incremental RSS. These are fictional
local measurements, not a production SLA or a bound on every
loan's event/source size. Larger or materially different histories may still
justify measured background execution; this fix adds no worker or timeout change.

Regression tests compare the summary to the full bundle across native/recorded
loans, receipts, closed imports and selected dates. They cover unknown pre-cutover
positions, bad evidence, joined-source identity/hash validation, restricted-role
reads, Workspace boundaries, fixed batch query counts and the visible incomplete
totals/separate-audit disclosures. Existing report/export, closed-position,
terminal and report UI regressions pass: 261 test executions in the final suite.
Authenticated localhost summary returns HTTP 200; existing entry/edit/review
screens also pass. Five-file Python quality, supported-app import boundaries,
repository hygiene, whitespace checks and 2,808 current documentation links pass.

This is a local application fix. No migration, financial write, role grant,
production worker setting or production deployment is part of this change.
