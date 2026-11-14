# Domain contract: pawn-prototype/1.0

Prepared 2026-11-08. These are explicit fictional prototype defaults, not existing
Rokkad behavior, a lending recommendation, or regulatory approval. Both independent
projects implement this contract and the accompanying JSON cases. Use synthetic
data. Actual business terms and operating requirements require separate acceptance.

## Scope and amounts

Staff-operated gold pawn lending, INR, one simple-interest bullet product. Principal
and earned interest are due at maturity. P1 supports full settlement; P2 adds
voluntary partial payments. No fees, penalties, tax, compounding, advance interest,
installments, renewal, top-up, partial collateral return, auction or write-off.
No general ledger, subscription, funding loan, Khata, messaging or payment initiation.
Recording payout/collection asserts an actual event; it does not move bank money.

Use exact decimal/rational arithmetic; never float, Double or Float for money,
rates or valuation. Currency quantum 0.01. Rate is an exact annual decimal fraction
up to 8 places: 0.24 means 24%. Weights have 3 places in grams; purity is a decimal
fraction. Quantity is a positive integer. Weights/appraisal are row totals, never
multiplied by quantity again. Define/enforce maximum supported amounts/lengths.

Keep these separate: original principal, remaining principal, actual payout,
recognized unpaid interest, calculated unfinalized interest, current settlement
debt, maturity exposure and actual cash received. Unknown is not zero.

## Identity, ownership and frozen agreement

UUIDs for borrowers, loans, items, commands and completed evidence. Every business
row has explicit business/workspace ownership matching its parent. A missing or
foreign scope fails closed. Global identity/setup is not business data authority.

Drafts have internal references. Allocate an official unique increasing number
within the business at confirmed payout, transactionally; never recycle it.
At payout freeze principal, payout, currency, actual disbursal date, maturity,
annual rate, calculation profile, bullet repayment structure, item identities and
facts, original appraisals and reference maximum LTV. Defaults changing tomorrow
must not reinterpret yesterday's contract. In 1.0 payout equals principal.

Principal must be positive, rate nonnegative, maturity later than disbursal,
reference LTV in (0,1]. Payout requires complete borrower/item facts, actual item
receipt acknowledgement and dated positive original appraisals. Net weight cannot
exceed gross weight; purity is in (0,1]. At least one identifiable item is required.
Drafts may preserve missing readiness facts; no fabricated zeros.

Every completed record retains actor/operator, effective business date, recorded
UTC timestamp, source command UUID, committed sequence, frozen calculation
profile/input/output, and reason/source/reversal links where applicable. Dates
use Asia/Kolkata; store ISO dates and UTC instants. Inject the clock in tests.
Device time and operator labels are not independent authenticated evidence.

## Lifecycle, money and custody

Lifecycle: DRAFT -> ACTIVE -> CLOSED. Unpaid drafts can become CANCELLED with reason.
Payout makes ACTIVE and establishes HELD custody for explicitly checked items.
Draft item proposals do not establish physical receipt. No separate mandatory
approval screen/state in the initial profile.

Financial status OPEN/SETTLED and custody HELD/RETURNED remain distinct. Paying all
debt can leave an ACTIVE, SETTLED loan with items HELD. CLOSED requires SETTLED plus
verified return of all items. Offer settlement-only, later return-only, and a
combined confirmation that retains separate financial/custody evidence atomically.
Return-only never records another receipt. Overdue, partial payment, unknown cover
and LTV breach are derived dimensions, not extra lifecycle states.

After payout do not edit/delete the agreement, completed transactions or custody
facts. Preserve originals and append supported compensation. Draft edits increment
revision and invalidate an earlier review. No unrestricted loan deletion/reopen.

## Exact interest profile: DAILY_SIMPLE_365_V1

1. For each calendar day d:
   charge(d) = ROUND_HALF_UP(principal_at_start_of_d * annual_rate / 365, 0.01).
   Round each daily charge once, then sum. Use exact division/rounding to the
   currency quantum; do not introduce a lossy intermediate decimal boundary.
2. A quote at date T covers [disbursal_date, T), excluding T. Payout and settlement
   on the same date accrue zero. Leap years count actual days with denominator 365.
3. A receipt effective on T first covers earned interest, then principal. Its
   principal reduction applies to day T onward. Simple interest continues after
   maturity at the same rate on remaining principal only. Interest earns no interest.
4. Support a forward financial timeline only: reject a new financial effective
   date earlier than the latest completed financial event, or later than today.
   Same-day commands are ordered by committed sequence/revision. General backdating,
   imported histories and recomputation around later transactions are future work.
5. Quotes/readers never post. On collection, finalize missing daily charge lines
   through its effective date, once, in the collection transaction. Each line
   records loan/day, principal basis, rate/profile and rounded amount. Unique
   loan/day identity prevents duplicate active charge recognition.
6. Allocate cash to oldest unpaid interest charge lines, then principal. Reject
   negative/zero receipts and overpayment. P1 accepts exact full settlement only;
   P2 permits partial interest/principal collections. No guessed refund/credit.
7. Settlement debt = remaining principal + recognized unpaid interest + unfinalized
   interest through T. Recorded balance excludes unfinalized interest and must be
   labelled accordingly. Portfolio/report/risk readers reuse this interpretation.
8. Dashboard GET, app launch, quote preview and risk refresh create no charges,
   financial events or changed contract terms.

When compensating charges, retain the originals and reversal links. A later valid
recognition of that day must have explicit source lineage; uniqueness must prevent
two effective charges, rather than prohibit a legitimate replacement after reversal.

## Due date and delinquency

The one maturity obligation retains original projected principal/interest and due
date. Projection is not an extra posted charge. Actual voluntary payments change
the calculated remaining maturity amount; preserve the original schedule evidence.

Before maturity, contractual overdue = 0 and DPD = 0. On maturity, the unpaid amount
is due today and DPD = 0. Afterwards, overdue comprises unpaid principal and unpaid
interest attributable to days before maturity; disclose post-maturity interest
separately although it remains part of settlement debt. Allocate interest oldest
first. DPD is elapsed calendar days since maturity while its obligation remains
unpaid, otherwise 0. No monthly due or grace is inferred.

## Reviewed commands and retry contract

Commands: confirm_payout, record_payment, settle_loan, return_collateral,
cancel_draft and supported reverse_mistaken_record. A financial/custody command
carries actor, explicit business, command UUID, expected loan revision, effective
date and reviewed facts. Validate scope, authority, state, dates, latest inputs and
amounts in the same transaction as all writes and revision advancement.

Persist canonical input fingerprint + command UUID + outcome. Same UUID/same
input returns the original result. Same UUID/changed input is a conflict. Recheck
a new command's review revision under the transaction lock. An exact completed
retry can recover despite the now-advanced revision. A changed result needs a new
review and deliberate new command; never silently confirm new amounts.

Disable repeat taps for feedback, but rely on persistent uniqueness/transactions.
If outcome is uncertain, recover the original command before offering another
financial submission. Never show success before commit.

## Corrections through P2

Cancel unpaid drafts with reason. Reverse the latest mistaken receipt only when
no cash was actually received, no subsequent dependent financial action or actual
return exists, and the operator records source/reason/assertion. Compensate original
allocations and charges finalized solely by that receipt; preserve legitimate
earlier charges. An eligible settlement with all items still held follows this
rule and restores OPEN. Actual refunds are different and unsupported.

Reverse mistaken payout only if no cash actually left, collateral is continuously
held/checked and financial dependencies are resolved. Append compensation, retain
number/history, and restore editable preparation; do not assert a second actual
item receipt on eventual correct payout. Preserve continuous-custody lineage.

Do not reverse an actual handover, alter a paid agreement, change borrower identity
or reconcile a whole returned closure in this profile. Refuse with the specific
unsupported dependency/reconciliation explanation. P3 may append reasoned contact/
description typo corrections preserving original snapshots and unchanged economics.

## Risk and follow-up: P4

Use dated manually approved INR appraisals per item, with operator, observation
date and source/reason. No live market feed or independent purity proof. New
appraisal appends evidence; original lending appraisal remains frozen.

All required held items need positive appraisal. Evidence is valid through
observation_date + 7 calendar days inclusive; future observation dates are invalid.
Missing/stale item or uncertain custody makes complete collateral value unknown.
Known subsets may be displayed explicitly as incomplete; never as complete cover.
Returned items are ineligible.

Bullet exposure E = remaining principal + unpaid earned interest + projected
interest through maturity if still ahead, assuming no future voluntary receipts.
On/after maturity E = current settlement debt. Show calculation date and basis.
Eligible value V is the sum of usable appraisals of held items.
LTV=E/V; full_shortfall=max(E-V,0).
With known saved reference A: headroom=V*A-E; reference breach means E>V*A.
Equality is within limit. Unknown A leaves headroom/breach unknown but permits E/V.
Compare exact unrounded values; display percentage to 2 places HALF_UP. Sum each
loan's shortfall; another loan's surplus never offsets it.

Keep separate flags: maturity approaching (0..7 days), overdue, reference breach,
full shortfall, unknown valuation and stale assessment. No unexplained risk score.
Snapshots retain assessed_at/as_of, source revision, profile/policy and evidence
dates; changed input or business-date rollover makes them stale. They are rebuildable
projections, never financial truth. Failed/missing evidence cannot cure a known risk.
Portfolio shows usable/unavailable/stale counts and financial/coverage completeness.

Follow-up: source issue, assignee/operator, status, notes, next-action date, outcome.
A promise/contact/task resolution never changes due dates, payments or custody.

## Recovery and boundaries

Versioned backup/export includes identity, contract, events/compensations,
allocations, charge evidence, custody, appraisals, deduplication outcomes and any
attachments; manifest/checksums establish completeness. Restore only into an empty
isolated destination, validate all references/ownership/counts, and admit atomically.
No merge, production import or invented history. Derived assessments may rebuild.

The Android local trust model is weaker than server authorization. Neither this
contract nor local persistence alone establishes legal compliance, tamper resistance
or suitability for real customer records. P5 documents concrete remaining gates.
