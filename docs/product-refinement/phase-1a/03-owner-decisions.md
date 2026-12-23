---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# F04 · Which principal earns interest?

> Earlier candidate evidence. For the current interest decision, measurements and release conditions see [final acceptance v2](11-final-acceptance.md).

**Decision requested for future tickets only.** Keep the existing reducing convention until a new agreement explicitly authorises interest on the original base. If adopted, give new simple agreements a dated contractual version printed on the ticket, quote and renewal. Specify separately whether a released article stops earning interest and whether every started month is full. Do not infer consent from a payment, import date or current settings. No calculation change in this checkpoint.

## What is charged

The [documented workflow](../../domain/pawn-mvp-workflows.md) and [simple projection](../../../apps/tenant_apps/loans/domain/current_state_interest.py) keep the opening principal through the current period, subtract interest already recognised and use the reduced amount for subsequent periods. Principal allocation uses higher rates first with stable item order for ties where that allocator applies. [Payoff](../../../apps/tenant_apps/loans/services/current_state_payoff.py) uses the accepted position and saved agreed_interest_terms. [Activation](../../../apps/tenant_apps/loans/services/current_state_activation.py) retains the agreement and advance deduction. Per-item charges use the saved currency quantum and half-up rounding. Recognition carries residuals and rounds the total to paise. Saved period method, cutoff, minimum first month and elapsed dates matter independently of the base.

Recorded balances and contractual projections answer different questions. Preserve retained original agreements, including compound terms outside the simple projection. Historical or imported balances without sufficient dated terms and payment evidence must remain recorded positions. Do not backfill a new base or reprice old documents. Renewal closes the old agreement under its own terms and starts a separately agreed successor.

## Worked comparisons

Amounts in rupees. Except where indicated, use complete charge periods from 10 January 2026, simple interest, no fees, no advance. Columns compare gross period charges before crediting receipts unless a net figure is stated. These illustrate financial consequences, without proposing a retroactive adjustment.

|Case|Existing rule|Original-base alternative|
|---|---|---|
|No principal change, 50,000 at 1%, three months|500 × 3 = 1,500|1,500|
|A · Pay 10,000 principal on 10 February, redeem 10 April|500 + 400 + 400 = 1,300. Principal left 40,000|500 × 3 = 1,500. Same principal, 200 more interest|
|B · 1,00,000 at 2%, pay 30,000 on 10 March, redeem 10 May|4,000 + 2,800 = 6,800. Principal left 70,000|8,000. Same principal, 1,200 more interest|
|B extended, pay another 20,000 on 10 May, redeem 10 June|6,800 + 1,000 = 7,800|10,000|
|Interest only, pay 500 on 10 February on 50,000 at 1%|Next full month 500, principal unchanged|Same|
|A with 500 interest paid at same time|800 interest still due in April|1,000 still due|
|A with 500 advance already applied to first month|800 additional, never deduct twice|1,000 additional|
|31 January 2024 to 9 February, 1,000 at 3%|Full 30, slab 15, started weeks 14, actual days 10, first-month minimum 30|30 if every started month is full|
|Month end, 31 January to end of February 2024 or 2025|For a full first charge at 3% on 1,000, 30 in either year. Retain calendar boundaries and saved partial method.|Same full-period amount|
|Two items 30,000 and 20,000 both 1%, settle and return second after one period|If principal is allocated to that item, next period 300|500 until whole-ticket redemption, or 300 if released items leave the base. Recommend the latter.|
|Renew A after three periods with 40,000 successor at 1%|Settle 1,300 gross on old, first successor period 400|Old terms still control. New base 40,000, first period 400|
|Historical A with recorded 40,000 and 800 unpaid|Preserve 40,800 recorded|No retrospective 200 adjustment|
|Imported 70,000 plus 900 recorded, payment chronology unknown|Show 70,900 recorded, no inferred full quote|Same|

[Regression examples](../../../apps/tenant_apps/loans/tests/test_current_state_interest.py) cover A, B and the extended payment sequence. The alternatives and selected-release illustration are owner decisions. Confirm base, applicable start date, partial-month convention, released-item treatment and wording against actual signed forms before changing future issue.
