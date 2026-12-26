---
status: implemented
owner: loans
updated: 2026-12-26
tags: [dashboard, metrics, loans]
---

# Business dashboard

## Choose the task

The dashboard now has three views under the existing loan-read permission.
Owners, administrators and platform overrides start at **Business overview**;
other loan viewers start at **Today**. Choose another view within your existing
permissions. Selection stays in the URL and does not grant rights or change roles.

| View | Contents |
| --- | --- |
| Today | Borrower/loan search, today's actual-date recorded activity and draft/payout/payment/schedule queues. |
| Business overview | Current portfolio, period lending and repayment/release receipts, and major known exceptions. |
| Loan health | Days-past-due bands, financial/valuation/position coverage, product exposure and paginated worklists. |

Only the selected view loads. Use its loading/retry control or **Open this view
without deferred loading** for the server-rendered fallback. Tabs keep activity
dates; pagination and loan return links preserve the task. Existing queue links
open Today, and old overview fragment URLs remain supported. Administrative
refresh, setup and communication actions retain their existing permissions.

Risk cards open matching worklists for shortfalls, freshness/recovery, valuation
gaps, represented positions or disjoint DPD bands. Review a loan before using its
permitted actions. DPD/product counts use usable current financial assessments
and disclose excluded stale/failed/unusable observations; unknown value is not
healthy coverage. Current counts are not historical migration or regulatory NPL.
Paper/direct entry is recording practice, not an acquisition channel. Margin,
targets and conversion need further reliable data. See the
[decision](../adr/2026-10-21-task-focused-workspace-dashboards.md).

The released [counter improvements](../plans/everyday-counter-improvements-20261016.md)
add today's ordinary-loan issuance/proceeds and repayment/release receipt amounts
to the existing queue section. Figures follow actual transaction dates and current
corrections, excluding reversed records. Receipt principal, interest and fees are
separate; incomplete amount evidence yields Unavailable. Paper amounts do not
certify physical cash. Renewal offsets, auctions and Khata are outside this daily
block. Scheduled payments remain separate. Dashboard shows up to five overdue
loans with a link to the complete work page. Default deferred loading is retained.
See the [17 October production release](../implementation/counter-release-20261016.md).

Open the Workspace **Dashboard** and choose the relevant view. Loan sections require the existing
`data.view` permission. These are operational lending figures, not general-ledger accounts.
Every query uses the current Workspace and its RLS context.

Navigation appears first; only the selected view's data then loads. Loading
values are not zero. Full-page mode also loads only the selected view, including
when JavaScript is disabled. Queue/worklist pagination and activity forms preserve
that mode. Each section rechecks current permissions.
See [implementation and measured limits](../implementation/dashboard-section-loading-20261012.md).

## Current portfolio

These cards always describe today's current portfolio; the activity date controls
do not turn them into historical portfolio balances.

| Card | Definition |
| --- | --- |
| Total customers | Distinct Party profiles with an ACTIVE CUSTOMER role or any loan history, including drafts and archived borrower profiles. Unrelated suppliers without either relationship are excluded. |
| Active borrowers | Distinct borrowers on ACTIVE loans. Each borrower counts once regardless of loan count. |
| Active loans | Loans whose current state is ACTIVE. Draft, approved, cancelled and closed loans are excluded. |
| Principal outstanding | Recorded principal still unpaid on active loans, including capitalized interest that has become principal. |
| Recorded interest outstanding | Finalized unpaid interest, after payments, capitalization and reversals. Estimated/unfinalized and future interest are excluded. A zero here does not mean that no interest has accumulated since the last finalization. |

Amounts are INR. Current-state cards read the two recorded fields directly
from accepted positions through today. Interest under review, missing dates
or unsupported terms withhold both totals. Historical loans retain the
[recorded-event balance calculation](../domain/pawn-loan-financial-read-models.md#recorded-balance).
Viewing the dashboard never finalizes interest or changes a loan.
Closed-loan balances stay outside current totals.

If an active loan lacks opening evidence or its recorded balance cannot be
calculated, both portfolio money cards show **Unavailable**, with the affected
count. A partial sum is never labelled a complete portfolio total. An empty
portfolio shows zero. Counts remain available when financial evidence needs review.

## Financial health

The detailed section is now in **Loan health**. Business overview keeps a concise
exception summary linking to the same risk worklists.

For today's active loans, calculated-metal positions with accepted balances
use live financial and valuation evidence. Paid, undisputed positions appear
under awaiting closure. A missing price leaves the known balance and overdue
days visible. Interest under review, missing dates or an unavailable policy
require assessment. Historical and appraisal-dependent positions still use
eligible saved V14 evidence. The page shows how many assessments were live
and the oldest current saved assessment time. An accepted balance does not
prove the transaction history. The separate administration screen continues
to show worker and saved evidence status, including failures.

The activity period does not change these cards. Viewing them never writes
an assessment, finalizes interest or sends a communication.

| Card | Definition |
| --- | --- |
| Estimated unfinalized interest | Zero additional interest on accepted current balances. Historical positions use the eligible assessment's interest preview. |
| Total economic exposure | Recorded principal, interest and fees plus any eligible historical preview. |
| Eligible collateral value | Value accepted by each loan's valuation method, custody eligibility and monitoring evidence-age limits; may differ from raw market value. |
| Loans with collateral shortfall | Count with collateral worth less than their coverage exposure; combined shortfall sums each loan's shortfall without offsetting another loan's surplus. |

Coverage retains the existing basis: maturity payoff for bullet/flexible loans,
economic exposure for amortizing loans. It is not a formal regulatory NPA label.
Amounts sum the usable current assessments and show their covered-loan count;
unavailable assessments are excluded. If none are usable, amounts show
**Unavailable**. Whole-portfolio completeness requires usable evidence on every
active loan and no provisional transaction verification. Coverage has its own
usable count and completeness requirement. A partial affected-loan count is
labelled **known**; zero across zero evaluated loans does not prove full coverage.
A successful assessment can still have unknown coverage because quotes or
appraisals are missing or outdated. Valid financial totals remain available then.

Owners/settings administrators can follow **Review Loan health** to review and
refresh saved assessments. Other viewers are directed to their administrator.
Correct stale prices, appraisals and financial findings through their existing
workflows. Automatic refresh needs
the optional worker to be configured and running. See
[Loan health](loan-health-monitoring.md).

## Lending activity

Choose **This month** (default), **Today**, **Last 30 days**, or **Custom dates**,
then Apply. Custom periods include both endpoints, accept up to 366 calendar days,
and cannot include future dates. Invalid input stays visible with errors; it does
not silently select another period. Queue selection and pagination retain the
activity filter. Portfolio cards continue to show today.

- **New loans issued:** valid ordinary disbursal events effective in the period.
  Saving a draft or approving it does not count as issuing a loan.
- **Average new loans / day:** new loans issued divided by all calendar days in
  the selected period, including days with no loans and today. This is not an
  average over working days or only days with activity.
- **New-loan cash disbursed:** frozen net cash after advance-interest and fee
  deductions. Legacy principal-only disbursals use their original no-deduction
  contract. This card excludes renewal top-ups and carried-forward principal.
- **Renewals completed:** valid renewal opening events in the period, counted
  separately. A renewal never counts as a fresh ordinary loan or repeats the
  carried principal in the new-loan cash card.
- **Repayment / release receipts:** recorded principal, interest and fees received
  in the selected actual-date period, with effective reversals excluded using
  today's corrected evidence. Includes entered paper receipts; excludes upfront
  interest deductions, renewal offsets, auction recoveries and Khata. The interest
  component is not total income or profit. Unknown components make the whole
  receipt total unavailable. Accepted opening balances never count as receipts.

Loans subsequently closed still count as historical issues. Issues reversed by
today are excluded even if their reversal occurred outside the selected period;
future-effective reversals do not remove them yet. This is a report using today's
corrected evidence, not a frozen report of what was known on the historical date.
Missing/invalid cash evidence makes the entire cash card unavailable and shows the
affected count; activity counts remain available.

## Implementation and remaining scope

`loans/selectors/business_overview.py` owns calculations. Counts use database
aggregates. One unordered projection returns recorded balances
and identifies historical loans. Only these require loan and policy models
and event prefetch in batches of 250 for the existing pure balance fold. Cash evidence streams in
batches of 1,000 events. There are no per-loan database lookups, persistent caches,
new tables or migrations. The recorded-balance and activity cards need no worker.
`selectors/dashboard_health.py` groups historical assessments in PostgreSQL
and selects accepted loan IDs in the same statement. The [live projection](../architecture/post-origination-loan-monitoring.md)
supplies amounts, days past due, measured signals and eligibility for the
dashboard worklists. V14 retains the saved evidence and transaction checks
for compatible cohorts. The [original financial evidence decision](../adr/2026-09-12-dashboard-assessment-financial-evidence.md)
documents why amounts from different effective dates cannot be combined.

Database reads are batched, but calculation time still grows with active loans and
their event history. This does not establish launch-scale latency; the existing
[large-capacity testing deferral](../plans/future-work.md#fw-004-launch-scale-loan-monitoring-capacity)
remains in place. Ordinary read-committed request semantics apply; this is not a
transaction-frozen export across concurrent staff operations.

Renewal cash-flow reporting remains a separate follow-up. Automatic refresh
operator acceptance remains separate from the bounded regression checks and
does not establish launch capacity.
