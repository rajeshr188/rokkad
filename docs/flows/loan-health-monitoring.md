---
status: active
owner: loans
updated: 2026-12-31
tags: [loans, monitoring, operations]
---

# Review loan health

## Compare live buying prices

In **Overdue payments**, open **Live rate impact** to compare collateral value and LTV
for active loans with accepted current balances and calculated metal valuation.
The first view uses the latest recorded buying prices. Enter a trial gold or
silver price per gram and select **Compare**. Leave either price blank to
keep the latest price for that metal. Use **Show loans** to isolate loans
that move to a higher or lower LTV band, then open a loan for details.

The comparison uses the recorded balance and the effective monitoring policy
for each licence. It includes a loan only when all collateral has eligible
custody and fresh reference prices under that policy. Appraisal-based and
lower-of valuations are counted separately. Loans without usable inputs are
counted as unavailable. Trials leave rates, balances and custody
untouched. Open the dashboard again to see actual prices.

Loans awaiting interest review stay outside compared totals and known dues.
The screen retains their known principal in excluded principal.

## Loan and borrower LTV

The loan list, LTV sort and related exports use the latest accepted balance
and current eligible metal prices. The borrower list shows the highest LTV
only when every active loan has a usable value. Historical and appraisal
loans use the current position and eligible valuation evidence. Missing evidence, interest
awaiting review and unresolved physical checks leave LTV unavailable.
The Non-performing filter and borrower count also use the accepted
position on supported loans.
Price trials never affect these lists.

Collateral metrics also uses live eligible metal values. Its loan counts
show how many active loans contribute to the displayed LTV. Open a band
to see those loans. A shortfall means exposure exceeds eligible collateral.
Unavailable values do not enter either side of the displayed ratio.

The borrower directory and account summary preview count maturity from
the contract date and term, using the accepted position for active debt.
A loan is past due from the day after maturity. A position dated in the
future or awaiting interest review leaves the summary incomplete. The
longest delay remains unavailable for incomplete summaries. Communication permissions and consent are still checked separately.

## Payment performance and the NPA distinction

The directory checks each loan when the list is opened. A live substandard
classification qualifies for the non-performing filter. A loan also qualifies
if eligible collateral is worth less than the measured exposure excluding
fees. Missing collateral evidence leaves that comparison unknown. These
operational filters do not create an accounting entry or a regulatory filing.

## Review loans

Open **Overdue payments** for collection work and **Live rate impact**
for price trials. On the dashboard open **Loan health** and select a
delay band, collateral shortfall or missing valuation. Open a loan to
review its accepted balance, custody and valuation evidence. Correct
source records through the authorized workflow, then reload the page.
The owner collateral exposure report and its exports use the same live
inputs. Unavailable amounts are excluded from calculated totals.

The valuation rules under lending setup determine eligible evidence,
price age and warning thresholds. Changing a rule does not amend a
loan agreement. A shop that does not open a screen receives no automatic
warning. There is no refresh queue or alert-based borrower messaging.

The [decision and release checklist](../adr/2026-12-31-live-loan-health.md)
cover retained records and previously queued notices.
