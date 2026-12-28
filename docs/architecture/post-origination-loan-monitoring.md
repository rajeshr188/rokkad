---
status: active
owner: loans
updated: 2026-12-26
tags: [architecture, monitoring, pawn-loan, risk, evidence]
related: [../flows/loan-health-monitoring.md, ../domain/pawn-loan-financial-read-models.md]
---

# Post-origination loan risk monitoring

## Current contract and comparison

V14 is the saved assessment contract. Follow [accepted balances](../adr/2026-11-21-current-state-lending-architecture.md),
[valuation reuse](../adr/2026-12-01-reuse-calculated-monitoring-valuation.md)
and [due work](../adr/2026-10-20-monitoring-due-work-and-retries.md).
The earlier V13 discussion below records history. Do not restore V13 as current.

The [lean cloud proposal](../adr/2026-12-26-lean-cloud.md) compares V14 against
`selectors.live_risk.live_risk`. The caller supplies a bounded set of active
loan IDs under one authorized Workspace. The selector joins accepted balances
and saved terms, prefetches measured items, checks unresolved verification,
selects effective policy by licence and reads each metal through Rates at
one instant. It uses the ordinary accepted position, item evidence, currency
rounding, LTV and classification rules. It never projects additional interest
into the accepted balance. The contractual payoff estimate remains a separate
servicing read. Trial gold and silver prices change only the hypothetical
item valuation. A trial never restores missing or expired evidence.

Use `monitoring_status --workspace-id ID --compare-live` in an isolated
rehearsal. For each full live result the command independently checks
the narrow directory projection and the dashboard positions including
DPD, flags and the original LTV threshold. A mismatch in either fails the
combined coverage comparison. The `coverage_matched` and
`coverage_different` counters include loans without a current V14 row.
Compare their sum with `matched + different + no_current_snapshot`.
A match on unknown coverage confirms only that the projection withheld
amounts and warnings. Review exclusions and missing evidence separately.

The comparison command runs on the restricted role with PostgreSQL repeatable
read and read-only mode. The caller owns this consistent view. A plain series
of READ COMMITTED queries cannot guarantee the same view across concurrent
payments and rate changes. Avoid using the selector for posting or replacing
a full-portfolio query in a request. Missing IDs and historical positions have
no live result. Never interpret them as zero. Review-required interest, missing
terms, unavailable policy and appraisal-dependent loans produce exclusions.
Unusable collateral yields unknown coverage. V14 retains alerts, retries,
legacy support, communications and midnight work during comparison.

[Measurements and migration gates](../implementation/lean-cloud.md) apply
before changing any saved consumers. The existing Live rate impact screen
supports price trials independently of saved health. It excludes disputed
dues from comparisons while preserving known excluded principal.

### Active loan detail

On the Overview tab use the full live assessment for a single accepted
calculated-metal loan. Recalculate on each visit. Payments, Collateral
and Documents render their own sections without building a hidden risk
panel. Keep custody alerts, release holds, action checks and navigation
on every tab. Follow [the counter trials](../implementation/lean-cloud.md#selected-loan-detail-tabs)
for measurements and remaining acceptance work.
Compare the page balance revision and amount, date and policy with the
returned position. Withhold a mismatched or disputed reading. Mark missing
valuation explicitly and preserve known DPD. Display the last saved time
separately. Do not turn this GET into a refresh, event or reminder. Keep
manual refresh and use the saved financial and coverage checks under
appraisal methods. A physical hold prevents reliance on a saved assessment.

### Owner collateral exposure

Page or cap the selection before reading positions. Label the source as
live or show the saved assessment time. Derive policy shortfall through
the same LTV rule and frozen agreement limit. Show monitoring flags using
the applicable monitoring policy. Missing value alone cannot erase a known
debt. A disputed debt cannot support valuation, LTV or shortfall in this
report. Historical and appraisal rows require supported V14 evidence.
The CSV, Excel and PDF renderers consume the same cells.

### Dashboard health

The dashboard groups historical evidence in PostgreSQL while selecting
accepted IDs from the same statement. Skip saved amount parsing on those
IDs, then load the live facts once and return appraisal-dependent IDs to
the saved aggregate. Exclude paid, undisputed records awaiting closure.
A known accepted position contributes its recorded debt, no projected
interest, and its DPD even when coverage is unknown. Disputed positions
go to assessment review. Shortfalls sum per loan. Group exposure by
register before displaying the page. Preserve the current, stale, failed
and unassessed categories for saved results. Show live counts distinctly.

The same projected rows feed worklist membership and days past due.
Do not infer transaction completeness from a current balance. This matches
the absence of a transaction coverage claim on accepted V14 positions.
A dashboard result cannot clear an outstanding alert or certify a worker
refresh. The administrator portfolio retains these independent saved
evidence checks. As before, ordinary concurrent page reads use PostgreSQL
read committed isolation. A payment after selection may require reloading.
Use the independent repeatable-read command for formal parity checks.

### Pending assessments in Loan health

The administration page selects its saved work queue and paginates
before calling `live_risk` once for pending rows on the visible page.
Show supported calculated-metal positions alongside the dated worker
status. Preserve failure messages and distinguish unavailable coverage
from a missing or disputed position. If evidence changes during the read,
request a reload. Preserve saved totals, filters, transaction evidence,
refresh actions, alert and delivery checks. This page cannot certify
a refresh or count live readings as saved assessments.

Readiness groups active loans separately from held items to avoid
counting a loan twice. Resolve the effective monitoring method using
the shared accepted-balance fallback and licence policy. Keep historic
registers in scope. Only the page needs licence and price disclosures.
The status command uses the [same queue counts](../implementation/lean-cloud.md#pending-assessments-in-loan-health)
without building those disclosures.

### Live loan and borrower LTV

In the Lean cloud branch, the loan cards, both LTV sort directions,
borrower maximum and their exports share a narrower projection with Live
rate impact. One ordered SQL statement returns accepted debt, maturity
inputs, saved precision, every pledged item and unresolved verification
holds. Apply the selection as a loan ID subquery so a metal filter never
changes which items contribute to valuation. The Rates facade and immutable
effective monitoring policies bracket this statement. Retry once on a change
of quote, day or policy. Repeated churn makes ratios unavailable. Ranking
queries omit borrower names and round ratios to the saved eight places,
retaining the existing stable tie order and unknown-last behavior.

An active current loan with missing evidence cannot fall back to an older
saved number. A historical or appraisal-dependent loan can only use a current,
eligible V14 assessment with validated coverage and no verification hold.
A borrower's maximum is incomplete if any active loan lacks usable coverage.
The Non-performing filter and borrower count use the accepted position's
calendar maturity and policy thresholds on the same projected rows.
A known Substandard position still qualifies when valuation is blocked.
Otherwise compare usable collateral strictly below accepted principal
plus interest, excluding fees. Keep the V14 predicate for historical and
appraisal-dependent IDs only. The comparison command also checks days past
due and performance class. Proactive communications still use V14.
These reads cannot authorize a payment, release or notification.

The collateral metrics page uses the same projected `LoanCoverage` rows.
Calculate portfolio LTV from the sum of exposures divided by the sum of
eligible collateral for the same known population. Keep the ratio unrounded
for classification. Shortfall takes display precedence over a threshold
warning, and warning exposure still includes every threshold breach.
Unavailable loans form a separate band. The oldest saved timestamp refers
only to included compatibility assessments. A band page hydrates at most
25 loan references and displays the ratios used to classify them.

## Historical implementation notes

The [16 October hardening candidate](../implementation/loans-architecture-hardening-20261016.md)
completes policy lifecycle/review, readiness, staff work views and optional cohort
assurance without changing the canonical financial calculator or posting boundary.
Combined source uses snapshot V13 and package/setup profile 4. Its Loans 0089 and
both independent 0090 guard migrations join at 0091; data_portability 0030 carries
the compatible profile. Compatible web, worker and scheduled readers must be
released together. These local acceptance results are not production deployment
evidence. Worker assignment visibility and bounded measurements are delivered;
indexed scheduling, reuse and pool changes remain gated by representative evidence.

Developer reference for implemented ordinary PawnLoan monitoring, including
MR-02–07. The owner reference is the in-app **Loan monitoring guide**, linked from
Loan health, Operations console and dashboard Financial health after its release.
Its content is [risk_guide.html](../../templates/loans/setup/risk_guide.html).
Operational instructions remain in [Loan health](../flows/loan-health-monitoring.md).
For worker timing, failure/restart behaviour, daily expiry and proposed scaling,
see the [worker lifecycle reference](monitoring-worker-lifecycle-and-scaling.md).
The [16 October JCL coverage review](../implementation/jcl-monitoring-coverage-review-20261016.md)
distinguishes completed refresh from missing valuation and book evidence.

## Purpose and boundaries

LS-05 uses a shared evidence disclosure for live loan calculations and saved
portfolio results. Saved freshness is separate from live financial support;
advisory cause separates measured conditions from missing evidence without changing
severity. Recording practice comes from ordinary capture assumptions or existing
reviewed choices, independently of origination label. Dashboard and Loan health
share [aggregate usability checks](../../apps/tenant_apps/loans/selectors/assessment_evidence.py).
Current loan detail uses the per-loan checks from that same module before
showing saved risk and coverage. A saved assessment can be fresh while its
financial evidence is unavailable. An explicit null calculation status
makes the saved evidence unavailable in both reads. Earlier snapshots
that omit the status can still qualify through their reconciled amounts
and integrity evidence.
Loan Health reads collateral and recognized interest evidence in batches
for page rows whose latest book review declares Rokkad-only capture. The
selector still verifies the reviewed agreement and the activity after the
checkpoint. The local test read that evidence in two queries and matched
the disclosure from individual reads.
Missing recording basis is unknown; partial totals disclose their exclusions.
See the [decision](../adr/2026-10-16-consistent-monitoring-disclosures.md).

Origination establishes an actual agreement and supported starting position.
Monitoring repeatedly checks debt, contractual repayment performance, eligible
collateral cover and the evidence supporting those conclusions. Direct, recorded
paper and imported active loans share this pipeline; continuation adapters supply
different starting evidence, not separate paper risk engines. Earlier unavailable
history remains unavailable. Accepted closed positions remain browsable outside
the ACTIVE portfolio. Khata uses its own cover/overdue rules, not this worker.

Monitoring writes derivative snapshots, immutable risk transitions and internal
alerts. It does not originate debt, finalize interest, rewrite frozen terms,
fabricate quotes/appraisals, initiate recovery or send borrower messages.
Servicing/communication keep their independent authority and posting boundaries.

## Agreement, monitoring policy and source evidence

- Frozen agreement/product determines repayment structure, interest, actual terms
  and saved maximum LTV. Later setup changes do not rewrite existing debt.
- Effective-dated monitoring policy determines current valuation, maturity/DPD/LTV
  attention thresholds, freshness and eligible custody. Resolution prefers a
  complete licence override, otherwise the Workspace default; it is not a
  field-by-field merge. Amendments retain predecessor, author and reason.
- Actual events/allocations, schedules, collateral/custody, Rates quotes, approved
  appraisals and book review supply evidence. Configuration cannot replace facts.

Preserving a saved valuation method does not freeze its original rupee value.
For paper/imported loans, an admitted monitoring method need not prove original
lending valuation. Changing current monitoring must not rewrite original economics.

LS-04's [monitoring input reader](../../apps/tenant_apps/loans/selectors/monitoring_inputs.py)
separates current choices from saved compatibility references. Independent current
collateral observation requires no original approval or saved disbursal policy.
The combined LTV/risk read still needs supported financial exposure. Existing
precision is preserved from the saved agreement; observation without one uses an
explicit paise default, not invented borrower terms. Saved reference maximum LTV
determines reference headroom, while current policy thresholds classify risk.
Unknown reference limits supply no headroom or limit-status claim; they do not
erase a known exposure/value ratio or full shortfall. Preserving an unknown saved
method leaves valuation unavailable until an explicit current method is chosen.
See the [decision](../adr/2026-10-16-independent-monitoring-inputs.md).

## Pipeline and source map

```mermaid
flowchart TD
    A[Active scoped loan and reporting date] --> P[Current position reader]
    P --> B[Retained continuation and obligations]
    P --> J[Accepted balance and contractual maturity]
    B --> C[Exposure and delinquency]
    J --> C
    A --> D[Independent current collateral observation]
    C --> L[LTV from supported debt and current value]
    D --> L
    L --> E[Risk classification and book coverage]
    E --> F[Source-checked current snapshot]
    F --> G[Immutable transitions and staff alerts]
    F --> H[Loan health and Financial health summaries]
    J --> R[Live Rate Impact for calculated metal]
    Q[Batch Rates quotes] --> R
```

| Responsibility | Source / entry point |
|---|---|
| Accepted balance, exposure, maturity and delinquency | [current_position.py](../../apps/tenant_apps/loans/selectors/current_position.py) |
| Read-only current and trial LTV comparison for the calculated-metal cohort | [rate_impact.py](../../apps/tenant_apps/loans/selectors/rate_impact.py) |
| Supported per-calculation financial inputs and normalized opening obligations/grace | [financial_inputs.py](../../apps/tenant_apps/loans/selectors/financial_inputs.py), `get_pawn_loan_financial_inputs` |
| Resolve contract, recorded position and recognition preview | [continuation.py](../../apps/tenant_apps/loans/selectors/continuation.py), `resolve_loan_continuation` |
| Fold schedule/dated allocations | [obligation_state.py](../../apps/tenant_apps/loans/selectors/obligation_state.py), `calculate_obligation_state_as_of` |
| Financial exposure and integrity findings | [exposure.py](../../apps/tenant_apps/loans/selectors/exposure.py), `get_pawn_loan_exposure` |
| Contractual DPD/grace | [delinquency selector](../../apps/tenant_apps/loans/selectors/delinquency.py), [calculator](../../apps/tenant_apps/loans/domain/delinquency.py) |
| Effective monitoring policy | [monitoring_policy.py](../../apps/tenant_apps/loans/selectors/monitoring_policy.py) |
| Current method, compatibility precision and saved reference limit | [monitoring_inputs.py](../../apps/tenant_apps/loans/selectors/monitoring_inputs.py) |
| Per-item value and evidence | [collateral_valuation.py](../../apps/tenant_apps/loans/selectors/collateral_valuation.py) |
| LTV/headroom/shortfall | [ltv.py](../../apps/tenant_apps/loans/domain/ltv.py) |
| Classification/action hint | [risk selector](../../apps/tenant_apps/loans/selectors/risk.py), [domain](../../apps/tenant_apps/loans/domain/risk.py) |
| Represented-position coverage and optional book assurance | [transaction_coverage.py](../../apps/tenant_apps/loans/selectors/transaction_coverage.py), [transaction_completeness.py](../../apps/tenant_apps/loans/selectors/transaction_completeness.py) |
| Today-only persistence | [risk_snapshots.py](../../apps/tenant_apps/loans/services/risk_snapshots.py) |
| Transitions and incidents | [risk_transitions.py](../../apps/tenant_apps/loans/domain/risk_transitions.py), [risk_alerts.py](../../apps/tenant_apps/loans/services/risk_alerts.py) |
| Bounded worker | [risk_jobs.py](../../apps/tenant_apps/loans/services/risk_jobs.py) |
| Source invalidation and due work selection | [risk_signals.py](../../apps/tenant_apps/loans/risk_signals.py), [risk_scheduling.py](../../apps/tenant_apps/loans/services/risk_scheduling.py) |
| Projection summaries | [risk_portfolio.py](../../apps/tenant_apps/loans/selectors/risk_portfolio.py), [dashboard_health.py](../../apps/tenant_apps/loans/selectors/dashboard_health.py) |

Live Rate Impact counts appraisal-dependent and unavailable loans separately.
Saved assessments support Monitoring queues, dashboard aggregates, alert
transitions, and freshness status. Quantitative portfolio filters require a
current assessment. Stale or errored loans remain visible in assessment work.
Expanding live portfolio reads requires evidence for appraisal-backed and
incomplete positions, freshness parity and query cost at portfolio scale.

MR-07 introduced per-calculation financial reuse; LS-03 promotes it into the
supported loan/date/Workspace-checked interface within a composed refresh.
Represented-position coverage reuses those financial inputs after financial/valuation
reads, retaining optional book assurance separately without another financial read.
Appraisals use one per-loan query; each metal quote is read once per call.
Standalone selectors still work independently. There is no cross-request cache
or financial-result change. See [MR-07](../implementation/monitoring-efficiency-mr07.md).

## Amounts, due dates and performance

With recorded outstanding principal P, interest I, fees F and additional eligible
unrecorded interest through the reporting date U:

| Metric | Implemented meaning |
|---|---|
| Recorded total due | P + I + F; a recorded balance, not schedule-derived due-now |
| Economic exposure | P + I + F + U |
| Estimated unfinalized interest | U, distinct from I and from collected cash/realized profit |
| Due now | Unpaid contractual obligations due on/before the reporting date |
| Overdue | Unpaid contractual obligations due before that date |
| Maturity payoff | Remaining scheduled principal/interest plus recorded outstanding fees |
| Coverage exposure | Maturity payoff for single-payment bullet, periodic-interest bullet and flexible partial-payment; economic exposure for amortizing structures |
| DPD | Days since the oldest unpaid overdue due date; zero if none |
| Days to maturity | Contractual maturity minus reporting date |

Dated receipts/reversals and allocations determine remaining obligations. A
partial payment does not reset DPD while the oldest obligation remains unpaid.
Interest eligibility, recognition and payment due dates are separate. The shared
anniversary contract (5 April/upfront first month → next charge on 6 May) does not
by itself create monthly instalment obligations on flexible loans.

Integrity checks reject negative debt/projections, unsettled positions without
supported schedules, principal mismatch and inconsistent recorded component totals.
ERROR clears unsafe current money/DPD/LTV and retains diagnostics. Book failure
after supported exposure must not mislabel the financial calculation unsupported.

**Grace integration limit:** frozen product/opening terms supply grace.
`calculate_delinquency` returns `escalation_eligible` when the date is after oldest
due date plus grace, without shifting DPD. Current classification/alert code does
not consume it as a suppression gate. Do not promise grace-delayed alerts.

## Valuation, freshness and custody

The selector reads the latest APPROVED appraisal effective on/before the captured
assessment instant, ordered by effective time then version. Rates comes through
its existing facade using the same instant. Today's live valuation excludes
later-today evidence; dated read-only reports default to local day-end restatement.
Evidence age still uses inclusive local calendar days. V10 also retains the next
required quote/appraisal effective time so saved results expire when scheduled
evidence becomes applicable. See the [decision](../adr/2026-10-16-monitoring-evidence-instant.md).
This implementation awaits coordinated release; the prior production contract
remains unchanged until that release.

Calculated value supports GOLD, SILVER and BRONZE. The buying quote is INR per
gram at a 100% reference grade: pure gold/silver or the bronze material itself.
No copper/alloy conversion is inferred. The existing `24k` quote key remains
compatible. Normalize the saved currency quantum before quantizing: stored
0.0100 means paise, not four decimal places. V9 corrects that current valuation
precision and adds bronze price invalidation/source checks without rewriting
original lending or financial evidence. See the
[bronze decision](../adr/2026-10-14-bronze-reference-price-valuation.md).

| Method | Required evidence and value |
|---|---|
| CALCULATED_METAL_VALUE | Buying rate × net weight × purity / 100, quantized using saved currency quantum and ROUND_DOWN; usable fresh rate |
| LATEST_APPRAISAL | Latest applicable approved value, with usable fresh appraisal |
| LOWER_OF_CALCULATED_AND_APPRAISAL | Per-item minimum; both sources must be usable |
| ORIGINAL_AGREEMENT policy choice | Resolve the saved method, then apply current evidence/age/custody checks |

Age limits are inclusive local calendar days. Missing, invalid, future,
unconfigured and stale evidence remain distinguishable. Model defaults are seven
days for quotes and 90 for appraisals, not a claim about every live policy.
Appraisal-only does not require an unused metal quote; metal-only does not require
an unused appraisal; lower-of requires both.

Custody must be IN_VAULT or WITH_FUNDING_LENDER and policy-permitted. A required
item blocker makes full loan valuation unknown. Do not sum known items and present
that subset as complete collateral coverage. Refresh does not inspect jewellery
or renew evidence dates. Selected value is not guaranteed net sale proceeds.

With exposure E, eligible value V and the loan's saved maximum LTV A:

```text
LTV = E / V
policy headroom = V × A − E
full shortfall = max(E − V, 0)
```

Missing/nonpositive V or blockers leave metrics unknown. LTV-domain status compares
with saved A; classifier thresholds are independent current monitoring settings.
Negative headroom can precede full shortfall and a configured monitoring breach.

Fictional E=₹10,000/A=80% example (not recommended limits):

| V | LTV | Headroom | Full shortfall |
|---:|---:|---:|---:|
| ₹14,000 | 71.4% | ₹1,200 | ₹0 |
| ₹12,000 | 83.3% | −₹400 | ₹0 |
| ₹11,000 | 90.9% | −₹1,200 | ₹0 |
| ₹9,000 | 111.1% | −₹2,800 | ₹1,000 |

## Classification, transition evidence and staff alerts

Performance uses configured Watch/Substandard thresholds (model defaults 1/90
DPD). Maturity warning defaults to 30 days. LTV warning uses `>= warning`, breach
uses `> breach`, critical uses `>= critical`. Required blockers/missing LTV produce
VALUATION_UNKNOWN. A recorded-balance versus contractual-overdue interpretation
difference produces OVERDUE_INTERPRETATION_VARIANCE; investigate, do not invent
payments or automatically call it inconsistent debt.

| Overall severity | Conditions |
|---|---|
| CRITICAL | LTV_CRITICAL or DPD_SUBSTANDARD |
| HIGH | LTV_BREACH, VALUATION_UNKNOWN, OVERDUE_INTERPRETATION_VARIANCE or PAST_MATURITY |
| MEDIUM | LTV_WARNING, PAYMENT_OVERDUE or MATURITY_APPROACHING |
| LOW | None of those flags |

Action hints are IMMEDIATE_REVIEW, PRIORITY_REVIEW, MONITOR or NONE. Explicitly
incomplete books can supply RECONCILE_PAPER_RECORDS without pretending debt or
valuation failed. Performance, severity, freshness and book completeness must not
be collapsed into one healthy boolean. Internal alert severity is kind-specific
and can differ from overall severity. Not every flag creates a separate alert:
current kinds are DPD worsening, LTV breach, maturity and assessment failure.

Snapshots are mutable current projections. Immutable `LoanRiskEvent` records
material transitions, not a full assessment on every refresh. Alerts retain the
original source, update continuing severity and resolve with confirming evidence.
Worsening is not cure; unknown/failed evidence cannot clear a known financial or
coverage risk. Later identical incidents remain distinct without duplicating
unchanged refreshes. Database guards protect anchors, matching Workspace/loan
references and append-only events. See [recovery](../implementation/risk-integrity-recovery-mr03.md)
and [evidence protection](../implementation/risk-evidence-guards-mr04.md).

Borrower notices are separate authorized commands with readiness, source binding
and preview/confirmation. Monitoring itself performs no borrower communication.

## Four evidence dimensions and summaries

| Dimension | Meaning |
|---|---|
| Freshness | CURRENT status, today's local date, current snapshot contract (V13) and no reached scheduled-evidence deadline |
| Financial support | Consistent continuation/obligation evidence supports amounts |
| Transaction coverage | Accepted origination/checkpoint and consistent recorded activity support the represented position, without explicitly unresolved activity |
| Valuation coverage | Required per-item evidence and custody support value/LTV |

The owner's later treatment decision supersedes compulsory paper/opening book
reviews. Direct, paper and imported origins use the same represented-position
coverage contract. Missing, aged or changed positive book assurance is informational;
an explicit unresolved-activity report remains provisional and unsupported financial
evidence remains unavailable. A supported opening does not fabricate earlier receipts.
Optional ROKKAD_ONLY declarations and book checks retain their original exact
meanings and immutable rows. Published portable profiles still carry their original
book-coverage claims, not a newly asserted lifetime cash history. See the
[decision](../adr/2026-10-16-represented-position-transaction-coverage.md).

Loan health sums the usable current financial subset and discloses provisional
and unavailable counts. Its monetary `totals_complete` does not require every
collateral valuation known. Dashboard health separates financial and coverage
subsets. Financial completeness requires all loans financially usable and no
known unresolved activity; coverage completeness also requires every loan's cover usable.
Unknown is not zero. Subset sums/counts must not claim whole-portfolio certainty.
Sum per-loan shortfalls: surplus on another loan must never offset them.

New supported-position borrower intents use an explicit versioned position claim
without inventing a review. The compatibility JSON key is `transaction_review`;
`contract=recorded-position-coverage/1`, `review_id=null` identifies the new meaning.
Genuinely current review-bound intents and already issued intents retain their old
contract. New intents freeze exact financial source/date/amount; dispatch remains
loan-locked and checks consent, current risk, contact, provider and confirmed content.
Migration 0090 preserves prior uniqueness while adding position-specific identity
and immutable new content; downgrade refuses retained position intents. Auction
readiness uses supported positions but retains statutory/custody/settlement gates.
Neither monitoring nor an auction without book assurance manufactures a book review.

## Refresh, concurrency and isolation

Live persistence accepts today's local date only, including final success/error
checks. The service validates Workspace/access/ACTIVE state, fingerprints sources,
calculates, locks/rechecks loan and snapshot, and verifies sources again before
saving. Changed evidence is rejected for retry. Standalone calculation is followed
by atomic persistence; the worker wraps it in its per-loan Workspace transaction.

Source-save invalidation runs inside the source transaction under active RLS.
Loan/schedule/allocation/item/appraisal changes invalidate the loan; applicable
rate/policy changes invalidate their scope. New-day and scheduled-evidence
staleness are derived even without an update. Raw SQL/QuerySet.update does not emit post_save; supported
mutation paths must preserve explicit invalidation.

LS-06 measures these guards locally before changing them. A separate-lock,
CURRENT-only scope update does not demonstrate a useful improvement at 2,500
synthetic rows and is removed; simply skipping stale rows would miss a worker
about to publish CURRENT. Keep existing transactional updates and worker claims.
The measured policy/worker deadlock is addressed by FOR NO KEY UPDATE on the
policy setup Workspace lock, in both service and database guard (migration 0086).
This retains writer serialization while allowing KEY SHARE checks for appended
risk evidence. Joining 0087 changes no data. No financial contract, V11 or source
scope changes. See the [decision](../adr/2026-10-16-measured-monitoring-invalidation.md)
and [bounded measurements](../implementation/loan-boundary-ls06-20261016.md).

The worker requires explicit positive Workspace IDs and restricted runtime. Each
candidate is claimed/rechecked with skip-locked row locking in a separate committed
Workspace transaction. Closure, a competing worker or a lock can cause a skip.
One failure does not roll back earlier loans or stop other explicit Workspaces.
Current pilot uses ten candidates/Workspace turn, five-second busy/300-second idle
pauses and 0.35 CPU/512 MiB. These are not launch-scale acceptance or immediate
refresh guarantees. Already-current loans are not all recalculated every five
minutes. SIGTERM unwinds the current transaction and stops cleanly.

Dashboard GET reads projections and does not refresh/post charges. App guide GET
is static owner/admin documentation and must not call calculation/refresh/posting
services. Existing Loans setup permission and explicit Workspace routing apply.
Dated selectors restate available knowledge; they do not certify what staff knew
or saw in a historical assessment.

## Verification and limitations

Affected changes need checks for entry-origin parity; anniversary/advance/rounding;
oldest-obligation partial payments; valuation methods/date/custody/multi-item
blockers; threshold equality; inconsistent refusal; unknown non-cure, severity and
real recovery; repeated incidents; today-only writes; source changes/concurrent
closure; restricted RLS/unset/foreign context; immutable events and completeness.
Use [test settings](../implementation/testing-and-migrations.md) and release gates
in [MR-06](../implementation/monitoring-release-mr06.md), [MR-07](../implementation/monitoring-efficiency-mr07.md)
and the [dashboard release](../implementation/dashboard-performance-release-20261012.md).

Current monitoring cannot detect unentered paper transactions, inspect jewellery,
independently verify purity, predict defaults or guarantee proceeds. It is not a
full collections case-management, regulatory NPA/provisioning or automatic recovery
system. Grace suppression is not integrated. Full captured assessment history
requires a demonstrated need; transitions do not provide that history.
Launch-scale acceptance remains [FW-004](../plans/future-work.md#fw-004-launch-scale-loan-monitoring-capacity).
Explicit monitoring choices are now retained by the locally implemented
setup/business-package version 3, with older profiles unchanged. Production
portability delivery and destination acceptance remain separate; see the
[14 October follow-up](../implementation/monitoring-portability-followup-20261014.md).

Maintain this reference together with the owner guide, operator flow and code.
Documentation adds no architecture decision, schema, policy or financial behavior.
