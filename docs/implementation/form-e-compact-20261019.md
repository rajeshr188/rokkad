---
status: active
owner: loans
updated: 2026-10-19
tags: [form-e, pledge-book, reporting, pdf, performance]
---

# Compact current pledge-book PDFs

The owner authorized implementation on 19 October while explicitly keeping both
the current-report shortcut and the permanent physical-book workflow. See the
[decision](../adr/2026-10-19-compact-current-form-e-reports.md). Work is isolated in
`work/origination-ux-20261018` with the preserved origination/LTV/list changes.
It is included in the owner-authorized local commit; production has not changed.

## Experience and output

The Form E page offers licence, optional series, loan dates, activity-through date
and layout, with **Download PDF** as the primary action and **View entries** as
the alternative. Compact A4 landscape is the new-form default; compact A3 and the
two original spacious A4 layouts remain available. Existing bookmarked queries
that omit layout keep the original facing-A4 meaning. Permanent books, saved
reviews/batches, their layout choices and exact reprints remain separately linked
and unchanged. No compact layout is silently admitted into an existing physical book.

Current compact reports retain all 12 columns. Rows fit their contents rather than
reserving 27/42 mm of handwriting space. A normal fictional sample fits 15 entries
on A4 landscape; this is an observation, not a guaranteed per-page count. Large
particulars use per-cell continuation with repeated loan reference and headings.
The row-table fast path must never be used for a taller-than-page row because the
underlying table engine can report completion while clipping such a row.

The register uses dated payments/releases and original article particulars,
including reviewed corrections. It does not load a vault-movement history or
post a collateral handover. Ordinary recorded release is shown concisely; an
explicitly unconfirmed handover stays a labelled financial settlement. Unknown
owners/recipients remain unknown. Reversals, concessions, renewal/source warnings
and original proceeds remain supported evidence rather than inferred new cash.
Grouped warning references and per-loan source references follow the register.
No evidence note or complete column is removed to force compactness.

## Reader and generation boundaries

Compact screen review shows at most 100 entries and the full eligible count.
Compact downloads allow at most 10,000 eligible loans; narrower scope is required
above that. The original spacious preview and pending physical-book queue retain
their 100-entry behavior. Paid-out/opening evidence, not merely ACTIVE state,
establishes eligibility. Closed operational loans remain eligible; unadmitted
archive claims without licence/series mapping are counted separately.

Origin eligibility uses existing indexed event-existence checks rather than a
wide distinct join. The date ordering uses the earliest relevant event subquery.
Only ordered IDs are selected for the whole scope; model graphs and events,
snapshots, release lines, ticket evidence and correction rows are hydrated in
100-loan groups. Actual corrected items are fetched in a group only for affected
loans. The source-particulars facade keeps its existing 100-loan boundary. Existing
correction-chain validation is retained; cached read attributes do not replace it.

The PDF renderer receives projected rows and makes no ORM queries. It reuses one
text/table layout per ordinary row, uses temporary files for PDF/source-note
storage, and returns an open temporary PDF to FileResponse. Closing the response
closes/removes the temporary file. Error paths close the active device/native
writer before temporary-directory cleanup, including on Windows. Nothing is
registered as a new issued book or kept as a permanent customer artifact.

The request keeps its existing Workspace transaction context. A final check rejects
a download when selected loan/event/change-log/ticket evidence changes during
generation. This is a retry safeguard, not serializable whole-Workspace reporting;
late entries can change a later download. No isolation change is attempted after
request middleware has already queried the database.

## Verification and measurement

Verification uses the isolated fictional `test_rokkad_ltv_exception_20261019`
database. Logs and renderer samples are ignored
under `.tmp/origination-ux-20261018/` and `outputs/form-e-compact-20261019/`.
The explicit `scripts/check_pledge_book_capacity.py` method separates fixture
construction from report time, runs report reads under a restricted SELECT-only
role, verifies each expected pledge appears once, and records SQL/projection/PDF
time, page/file counts and process peak memory. Its 10,000-loan fixture preparation
is not routine CI and does not resume the paused monitoring load programme.

The final 93-test focused run covers compact output, permission/context boundaries,
batched reads, no permanent-book allocation, source-change retry, old physical-book
batches/exact reprints, collateral correction/recovery and desktop/tablet/phone
layouts. Separate checks cover complete downloads above 100 entries, explicit
limits and temporary-file cleanup on failure. Long Tamil particulars, the last
article in an oversized row and repeated continuation references are checked;
ordinary and continuation pages are also inspected visually.

Ruff and pinned Black pass for the changed source (50 Python files including the
preserved earlier work). Documentation links (2,745), supported-app boundaries
(1,282 tracked Python files), repository hygiene, 22 preserved-document originals
and whitespace checks pass. The refreshed restricted-role loopback preview also
passes actual compact-PDF download with private/no-store attachment headers and
the existing routine-entry/amounts checks; it records no loan or book transaction.

One complete restricted-role rehearsal measured:

| Eligible loans | Total generation | SQL time | Queries | Register / all PDF pages |
| --- | --- | --- | --- | --- |
| 100 | 0.29 s | 0.08 s | 25 | 7 / 9 |
| 500 | 0.87 s | 0.12 s | 53 | 34 / 44 |
| 1,000 | 5.59 s | 4.18 s | 88 | 67 / 86 |
| 10,000 | 69.18 s | 45.00 s | 718 | 667 / 848 |

The 10,000-loan PDF is about 4.0 MB. A subsequent same-cohort controlled rerun
measured 16.28 seconds with JIT off and 17.29 seconds with the original database
setting; both used 718 queries and produced 848 pages with every loan reference
exactly once. Query plans did not show JIT. The evidence does not justify changing
runtime database settings, and no such change is included. Earlier renderer-only
observations were about 1.3 seconds for 1,000 rows and 10.5 seconds for 10,000.
Those exclude source reads and are not the download time.

The synthetic native cohort has short ordinary particulars, little transaction
history and missing original addresses. It does not represent a long-history
imported cohort or concurrent requests. Peak process RSS was roughly 322–353 MiB
for the large runs, including fixture construction and the test runner; it is not
an isolated HTTP-request memory measurement. Fixture preparation is excluded from
all generation timings. No customer records were used.

**Historical release gate (resolved 19 October):** the observed 69-second run exceeds an ordinary 30-second worker
timeout. Before exposing whole-series downloads in production, rehearse a
representative 10,000-loan report under the actual deployment's worker/proxy
timeouts, memory limits and concurrent load. If it cannot reliably fit those
limits, use background generation through the existing job/artifact patterns
before releasing that capacity; do not merely raise global timeouts. Smaller
date/series selections remain available. This local increment proves bounded,
complete output, not reliable production latency. Physical paper/font/handwriting
acceptance remains separate from browser/PDF checks.

The subsequent actual Linux HTTP rehearsal confirms that a history-rich cold
10,000-loan request can exceed the unchanged web timeout. The agreed
[background fallback](form-e-background-20261019.md) is therefore implemented and
released: compact selections through 1,000 remain immediate; larger selections
through 10,000 use private preparation and download. The exact-image resource,
interruption/recovery and complete-output gates pass, followed by backed-up
production deployment. See the [release record](counter-workflow-release-20261019.md).
