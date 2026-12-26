---
status: implemented-locally
owner: project
updated: 2026-12-26
tags: [loans, reports, cash, owner, evidence]
related: [../adr/2026-10-20-owner-operational-reports.md, ../domain/pawn-loan-financial-read-models.md]
---

# Owner operational reports

The owner selected the seven decision reports after the Portfolio summary and
monitoring changes were committed. See the
[lean cloud decision](../adr/2026-12-26-lean-cloud.md) for current collateral
exposure in the release candidate. No new model, migration, financial writer, permission or worker is added.

## Screens and source boundaries

Reports now includes:

1. Monthly business statement: selected calendar month, capped at today, versus
   the full previous month; opening/closing principal, net principal openings and
   settlements, checkpoint/capitalization movements, actual cash, separate upfront
   deductions, concessions and activity counts. Endpoints have independent
   completeness. Movement/concession totals need both endpoints.
2. Interest collection and ageing: existing collection amounts, separate loan-age
   and unpaid-charge-month columns, last recorded later interest receipt and
   evidence bases. The screen calculates 50 loans per page; its amounts and band
   counts explicitly cover those rows. Monthly attribution can remain unknown.
3. Loan cash daybook: date-range source events, actual money in/out, receipt
   components, withheld deductions, unresolved amounts and known subtotals.
4. Collateral coverage and exposure uses live accepted debt, calculated
   metal value and monitoring flags on supported loans. Known debt remains
   visible without a price. Historical and appraisal rows use eligible
   saved assessments. The screen and downloads identify the source. Reading
   the report never refreshes saved evidence.
5. Borrower concentration: current active Party identities, canonical recorded
   principal/interest and principal shares. Incomplete denominators withhold shares.
6. Upcoming maturities: canonical due dates within 7/30/60 days and recorded debt,
   with loan links for collection quotes and customer details.
7. Exceptions: recording-date lifecycle corrections/reversals/reason-bearing
   changes, frozen LTV approvals and retained interest concessions, with actors,
   reasons and source references. It is a review aid rather than an authorization
   audit or an assertion that every retained concession remains effective.

The existing Reports and export URLs retain their access decorators. Screens need
data.view; downloads additionally need report.export. All queries carry Workspace
ownership/context and use existing forced RLS. GET-only and private/no-store
responses protect financial downloads. Licence/series/search filters are validated
before calculation; a series must belong to the selected licence. Downloaded
context includes the Workspace, selected filters, dates and missing-evidence notes.

## Cash meanings

The loan_cash selector interprets existing immutable event evidence. Net original
payout is distinct from interest/fees withheld. Ordinary receipts reconcile their
amount and allocations. Paper proceeds and unconfirmed physical settlements stay
unavailable. Imported openings carry no inferred earlier money. Historical
restatement retains original/compensation links without counting another cash
movement; replacements express current corrected facts on original dates.
Ordinary financial reversal alone leaves physical cash resolution unknown.

Recorded renewals use their saved CARRY/REPAY_REDRAW/NET_SETTLEMENT contract and
the existing reconciliation helper. Native renewals use the confirmed net handoff.
Net cash does not invent principal/interest receipt allocations. Existing supported
full-debt auction recovery is a receipt; unsupported auction sources stay unknown.
Unrecorded business expenses and future surplus/shortfall workflows remain outside
this report. These distinctions also apply to monthly totals.
Concessions and principal carry/capitalization are not cash income or profit.

## Execution and downloads

Recorded balances are folded in batches of 100. A lightweight opening-date query
counts positions known to be unavailable before cutover without fetching retained
source JSON. This only establishes unavailable coverage; every available balance
still passes the canonical reader. Monthly cash selects actual cash-bearing event
kinds and counts opening checkpoints separately. Reversals are prefetched in
bounded batches rather than a wide reverse-event join.

Ageing downloads explicitly refuse more than 1,000 matching active loans. Detailed
downloads are bounded at 10,000 rows; cash/exception source gathering also refuses
more than 10,000 sources before materializing a full list. Wider synchronous
exports must be narrowed. Large ageing work needs separate measured background
execution; these limits are bounds, not throughput guarantees for arbitrary history.

All formats share selector results. CSV/Excel preserve numeric amounts and literal
staff text with spreadsheet-formula protection. Scope and warnings travel in the
file. PDF formats amounts for reading and discloses display rounding; supporting
band/subtotal context appears outside the loan rows. Operational PDFs reuse the
shipped Tamil/Latin font. Issued official document bytes/layouts are unchanged.

## Verification checkpoint

The final functional report suite passes **59 cases**, including canonical
movement/cash parity, previous-month carry, renewal netting, unavailable import
history, actual approval evidence, recording-date semantics, page/export limits,
separate export permission, forced-RLS reads, Workspace boundaries and no financial
writes. A genuine receipt-correction/replay graph is counted once, supported
full-debt auction cash is retained, unknown correction profiles stay unavailable,
and download links preserve the displayed date. Tamil text survives PDF
extraction. Existing report/export and summary regressions are included.

The fictional localhost workspace has three additional source-backed example
loans; its original entry drafts remain unchanged. All seven pages and 21
CSV/Excel/PDF downloads return 200. Small-fixture page responses measured
0.089–0.181 seconds in the final three-loan check. All seven PDF pages were rendered
and visually reviewed; the exception table's inferred widths were corrected to
fixed printable widths. Final checks include the current code, seven successful
page requests and all 21 downloads; each three-loan example PDF occupies one page.

The first 10,000-import monthly probe took 99.774 seconds/205 queries and failed
the local 30-second request gate. It exposed unnecessary unavailable-history JSON
reads and a wide cash-event/reversal read. The final candidate narrows these reads
as described above. The baseline summary in that run itself took 29.978 seconds,
showing substantial local timing variability. No timeout increase, validation
bypass or production statistics/configuration change is used to make a test pass.
The revised 10,000-import statement passes in **15.245 seconds/110 queries** with
the same 18 measures, source graphs and unavailable-history disclosures. It checks
the current closing principal against the canonical fixture position. The shared
performance helper only extracts its existing fixture preparation; the original
Portfolio summary measurement and acceptance gate remain intact. Larger/different
histories and production hardware remain unmeasured. Wider exports are recorded
under [FW-029](../plans/future-work.md#fw-029-larger-owner-report-exports).

Final Python quality checks pass for all maintained Ruff source and 11 changed
Black files. App boundaries, repository hygiene, whitespace and 2,829 local links
across 808 current documentation files pass. Browser review confirms the monthly
statement, filtered controls, correct current principal and contextual date scope.

The change is committed locally at the owner's request on 21 October; it has not
been pushed or deployed. Production release, representative production
capacity acceptance and a review of any larger background-export requirements
remain separate work.
