---
status: accepted
owner: project
updated: 2026-10-20
tags: [loans, reports, cash, evidence]
related: [2026-08-09-loans-pilot-report-and-document-boundary.md, ../domain/pawn-loan-financial-read-models.md]
---

# Owner operational reports

The [21 October delivery extension](2026-10-21-background-owner-summaries.md)
supersedes synchronous delivery for large monthly statements and portfolio
summaries after measured production timeouts. It adds temporary report state,
without changing the financial semantics below.

The owner accepts monthly business statements, interest ageing, ordinary-loan
cash daybooks, collateral exposure, borrower concentration, upcoming maturities
and an exception-review report, in that implementation order.

## Decision

Extend existing Reports and download routes. Reuse ordinary Django selectors,
canonical recorded balances, the existing collection/month-coverage reader and
guarded saved monitoring assessments. No financial writes, new persisted balance,
general ledger, task queue, schema or monitoring refresh is introduced.

Monthly statements compare a selected calendar month (through today for the
current month) with the full previous month. Principal opens/settlements include
renewals and net reversals; checkpoint/capitalization changes are non-cash.
Unavailable paired histories withhold complete principal movement totals.
Cash receipts, payout deductions and concessions remain distinct and are not
presented as profit. Cash reports use current corrected knowledge on actual
business dates, not a reconstruction of what staff knew on those dates.

Superseded historical sources remain visible with no duplicate cash. Their
historical compensation does not assert a refund; the replacement represents
corrected original cash facts. Ordinary financial reversals leave physical cash
resolution unavailable. Imported checkpoints cannot supply earlier cash.
Unconfirmed proceeds, paper settlement and unsupported auction sources stay
unavailable. Existing full-debt auction recovery is a recorded receipt; business
expenses and future surplus/shortfall workflows are outside this report.
Recorded renewal cash follows its saved funding contract;
native renewal uses its confirmed net handoff. Netting does not establish a
principal/interest cash allocation. Unknown totals are withheld, with explicitly
labelled known subtotals in the daybook.

Ageing reuses oldest-monthly-charge-first coverage; it is not instalment DPD.
Screens calculate up to 50 loans per page and label page-only amounts/bands.
Downloads calculate all matching loans up to 1,000 and refuse larger selections
explicitly; other detailed downloads support up to 10,000 sources/rows. Narrow
licence/series/search/date filters before paging or calculating. Wider ageing
exports require measured background work, not an unbounded synchronous request.

Concentration uses current active Party identities and canonical recorded debt;
shares require complete balances. Maturity uses canonical dated due dates and
does not promise future collections. Neither current active-loan report claims
to reconstruct historical lifecycle membership. Collateral exposure is today-only
and withholds stale, failed or unsupported assessment amounts, preserving
financial, valuation and represented-position evidence distinctions.

Screens require `data.view` and the [Workspace financial totals grant](2026-11-18-business-dashboard-access-and-charts.md).
Downloads additionally require `report.export`.
Workspace ownership/RLS and ordinary lifecycle/subscription guards remain.
Private read-only downloads retain scope, missing-evidence warnings, numeric
amounts and literal spreadsheet text. They share selector results across formats.

## Consequences

The owner gains decision reports without another financial authority. They cover
ordinary loans, with Khata remaining in its existing reports. These reports do
not claim complete unrecorded paper activity, till/bank reconciliation or profit.
Large request limits, partial-history behavior and actual rendering need local
verification before a separate production release.
