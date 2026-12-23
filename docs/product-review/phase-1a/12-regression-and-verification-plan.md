---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Verification protocol

Baseline outcomes are in [browser usability audit](04-browser-usability-audit.md) and [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md). This is a proposed repeatable release suite. Temporary instrumentation is outside version control. A passing historical suite does not establish these new gates.

1. Record SHA, dependency lock, browser, asset availability, flags, roles, schema heads, timezone and fixture date. Use isolated loopback PostgreSQL and uniquely named disposable test databases. Verify effective host and database before running. Never point at business databases. Use project test settings and restricted runtime for browser requests and adversarial DML. Keep owner privileges confined to schema setup.
2. Start with the [existing harness](../../../django_project/browser_acceptance.py) and the fixture recipe in [browser usability audit](04-browser-usability-audit.md). Run the interest tests and browser cases with their project prerequisites enabled. Confirm executed counts and skips. Example test selections from the project environment follow.

~~~powershell
python manage.py test apps.tenant_apps.loans.tests.test_current_state_interest --settings django_project.settings.test
python manage.py test django_project.browser_acceptance --settings django_project.settings.test
~~~

3. Exercise actual forms with synthetic service-created tickets for writes. Use separate scale snapshots for reads. Retain sanitised before/after views, status, row IDs mapped to fictional labels, timings, counts and database assertions. Repeat at 390, 768, 1366 and 1920 pixels. Use separate browser contexts and transactions for competing users.

|Gate|Adversarial case and required invariant|
|---|---|
|Custody F01/F03|Two tickets with identical prices, mark one Missing and sign. Check summary, drill, filter, export and new count. Hold between GET and POST. No handover or partial posting. Resolve and verify immutable original plus refreshed value. Repeat wrong location, later pickup and mixed selection.|
|Collaboration|Two authorised counters scan same packet simultaneously, then different packets. Enforce one effective result, attributed history, zone and blind restrictions. Revoke one mid-session. Race completion and scan, reject stale writes. Owner alone finalises.|
|Recovery F02/F12|Restore encrypted copy into empty workspace with different IDs. Compare counts, money, event links and source proof. Reject wrong key, altered bytes, unauthorised report, repeated restore and cross-workspace references. Include older unsigned snapshot and missing member mapping.|
|Terms F04/F13|Freeze dates, compare [portfolio and decision support](06-portfolio-and-decision-support.md) examples to independent arithmetic. Cover leap date, advance, minimum, backdate, concession, selected articles, renewal, cancellation, original receipt and reprint. No historic mutation.|
|Batch F06|Paste 20/50/100/200/201, duplicate and unknown. Verify pagination, independent commits, series failure, interrupted response, retry and duplicate submit. Sum unique receipts, cash collected and remaining due separately.|
|Counter F07/F10/F15|New and existing borrower, similar names, draft error, masked contact, Back and reload. Compare search by ticket, mobile and alias. No stale identity or missing amount at zoom.|
|Portfolio F05/F09|Recompute denominators, grams, principal and individual positive gaps before aggregation. Vary one metal and both. Remove one rate and policy. Assert unknown labels, no writes and filtered totals across pages.|
|Reports F11/F14|Compare first, middle and last row, totals, date boundaries, rounding, Unicode and pagination across screen, PDF, Excel and paper. Check expiry, interrupted job and rejected import with zero writes.|
|Isolation all|Two workspaces, owner, editor, viewer, revoked and anonymous. Swap ticket, report, download and job IDs under restricted role. No leaked counts, files or mutations. Run existing RLS and registry tests on the exact merge candidate.|

### Performance gate F08

Measure fresh import and steady state separately. Repeat with 1 and 2 operators plus export worker on a representative 1 GB limit. Capture first byte, usable render, SQL count/time, slow plans, worker backlog and combined peak memory for at least 30 samples per path. Report median, p95 and worst. Compare with [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) and owner targets. Require no timeout, memory kill, unbounded row queries or changed totals. Investigate any repeated 12-second stall before sign-off.

Run full applicable Django and browser suites, migration drift, documentation checks and owner rehearsal on the exact candidate. Archive pass/fail/skip, sanitized evidence, unresolved decisions and rollback procedure. Verify recovery before any separate deployment review.
