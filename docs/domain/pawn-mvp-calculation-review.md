---
status: ready-for-owner-review
owner: project
updated: 2026-11-27
tags: [pawn, loans, calculation, acceptance]
related: [pawn-mvp-workflows.md, pawn-mvp-statutory-traceability.md, ../rokkad-mvp-unified-goal.md]
---

# Pawn servicing calculation review

These fictional examples check what an operator sees in Check payoff, what
goes into the accepted balance, and what is recorded as cash. Review them
against the agreements and register practices you use at the counter. A
payoff estimate does not record a payment or hand over collateral.

## Interest within a month

A ₹1,000 loan at 3% per month issued 31 January 2024 has a ₹30 full-month
charge. The first interest month includes both 31 January and 29 February,
for 30 days. A payoff dated 9 February includes 10 elapsed days.

| Saved convention | Calculation on 9 February | Interest |
| --- | --- | ---: |
| Full month | One month | ₹30.00 |
| Slab with half-month through day 15 | 10 days is within the half-month slab | ₹15.00 |
| Started weeks | Two started weeks, 14 of 30 days | ₹14.00 |
| Actual days | 10 of 30 days | ₹10.00 |

With the minimum first month selected, all four charge ₹30.00 in this example.
Without it, the slab still charges ₹15.00 on 14 February, the 15th day, and
₹30.00 from 15 February. The second interest month starts 1 March.

Calculate and round each item before adding the results. For ₹123 at 1.5%
and ₹84 at 2.5%, a full month gives charges of ₹1.85 and ₹2.10 with paise
rounding. The combined charge is ₹3.95. With whole-rupee rounding the two
charges are ₹2 and ₹2, giving ₹4.00.

## Part-payment and advance

A loan has ₹300 allocated to gold at 2% and ₹200 to silver at 4%. Full-month
interest is ₹6 for gold and ₹8 for silver. Under the half-month slab, the
first ₹7 of interest is recognized on day 15. A ₹100 principal payment
goes to silver, the higher-rate item. Quoting the same date again adds zero.
The rest of the first month still adds ₹7. The second month's full charge
is ₹10, based on ₹300 gold and ₹100 silver.

If the original agreement instead prepaid two full months, gold has ₹12
and silver ₹16 in advance at issue. Paying all silver principal after the
first month leaves ₹8 of its advance unused. The second month's gold charge
uses the remaining ₹6 gold advance. The third month's gold charge is ₹6.
The unused silver advance stays assigned to silver.

## Recorded cash and accepted debt

| Counter action | Expected calculation or result |
| --- | --- |
| Record ₹50 principal and ₹0.23 interest on the fictional ₹500 mixed-metal loan used in the counter test | Actual cash of ₹50.23. Remaining principal ₹450 and accepted unpaid interest ₹1.00. The same-day payoff is ₹451.00. |
| Estimate payoff in the next period | Additional interest ₹0.62. After the owner confirms that interest, individual release and dated bulk review both use ₹451.62. The recorded settlement keeps the original ticket number. |
| Record an earlier paper loan with an accepted balance | ₹375 principal and ₹12.35 outstanding interest give an accepted balance of ₹387.35. With confirmed item balances, a later payoff adds ₹3.40 and comes to ₹390.75. No earlier payments are created. |
| Renew after a ₹10 principal payment | The old accepted debt is ₹515.00. A ₹100 top-up makes a ₹590.00 successor principal. The reviewed net cash handed out is ₹75.00 in this fixture. A stale settlement review is rejected and a successful retry creates one successor. |

Voiding a tracked principal receipt within the recognized month preserves
later receipts and restores that receipt's principal per item. When interest
has reached a later month, or the receipt lacks item allocations, the owner
confirms interest before another payment, release, or renewal.

## Candidate counter sample for owner review

The fictional desktop journey uses a ₹500 gold loan at 2% per month.
The original payout is ₹490, with ₹10 advance interest and zero deducted
fees. The original and corrected tickets keep the same loan number. The
corrected copy reflects the change from chain to bracelet, and the issued
original remains available in Documents & history.

| Step | What the review should show |
| --- | --- |
| Mistyped payment | The original receipt recorded ₹110 principal. The correction adds a voided copy and restores that principal to the balance. |
| Replacement payment | The correct receipt records ₹100 principal. The accepted principal falls from ₹500 to ₹400. |
| Same-day release | The release memo and its payment receipt both show ₹400. Interest and fees collected at release are zero in this fixture. |
| Form E working preview | The book lists the voided ₹110 separately from the two recorded payments. The evidence page shows the original net payout and advance. It flags the missing borrower and redeemer address particulars in this fixture. |

Compare the rendered ticket, receipts, release memo and Form E with the
operator's paper flow. Check who signs each copy, what is handed to the
borrower and what is kept in the licence register. Verify printer fit on
the actual stock at the selected scale. Review the saved interest
conventions above separately from this same-day settlement. Newly issued
release memos display the return in local time. Earlier date-only evidence
still shows that the time is unknown. Previously issued PDFs preserve
their original formatting on reprint.
The settlement receipt shows the payer as unrecorded because the operator
left the optional payer field blank. The release memo separately identifies
the person who collected the pledge.

## Policy comparison on the rehearsal copy

The isolated 24 November backup copy had 6,235 active loans across three
Workspaces. A restricted, read-only inventory found 5,997 active loans with
a frozen simple-interest full-month policy and 238 with a frozen
simple-interest started-weeks policy. Seven of the eight active registers
under valid licences resolved to full-month defaults and one to started
weeks on the 27 November rehearsal date. This inventory checks frozen
policy metadata and effective defaults. The separate conversion rehearsal
verified which original calculation terms were supported by sufficient
evidence to carry forward. The copy establishes the sample for this review.

All four simple partial-month methods are covered by the current calculator
tests. Saved compound agreements remain readable. On a current-state
compound record without a compatible legacy quote, use Confirm interest
with the reviewed agreement amount. Legacy capitalization is a separately
recorded action. Review whether any current register needs automated
compound servicing before selecting it for new loans.
