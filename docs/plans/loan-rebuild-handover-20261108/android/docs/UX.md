# User journeys and UI/UX acceptance

Profile pawn-prototype/1.0. Implement real persisted screens. Adapt layout to the
platform while retaining amount meanings, action labels and confirmation boundaries.

## Navigation and screens

Primary destinations: Today, Loans, Borrowers, More. New loan is prominent on Today
and Loans. More holds setup, appraisal entry, reports, backup and prototype/about.
Risk and follow-up begin as Today queues and filtered lists, not another empty app.
Always identify the business and demo environment.

| Screen | Required information/action |
|---|---|
| First run | Demo purpose, business, account/local operator, setup readiness |
| Today | Actual daily payouts/receipts, active book, due/overdue/pending-return queues |
| Borrowers/detail | Search, identity/contact, loan history and known exposure |
| Loans | Number/borrower search, lifecycle/maturity filters, concise amounts |
| Loan editor | Borrower, terms, items, save incomplete draft, resume safely |
| Review | Borrower, payout, rate/profile, maturity, estimated payoff, exact items |
| Loan detail | Position, permitted next action, contract, activity, collateral, risk |
| Collection | Actual date/amount, payer/reference, allocation and resulting position |
| Settlement | Debt components, actual cash, explicit return-now/defer choice |
| Return | Exact held items, recipient and physical checking acknowledgement |
| Receipt/ticket | Stable reference, frozen facts, actual event date/actor, copy action |
| Risk | Exposure basis, appraisal dates, blockers, LTV/headroom, next action |
| Follow-up | Owner/operator, notes, next date, status/outcome; no inferred payment |
| Setup/backup | Defaults/profile, safe export and empty-target restore |

Do not present unimplemented future controls as working.

## First run and demo

Offer a clearly synthetic book and a separate empty synthetic business. Use a
controlled demonstration date only in labelled fixture/demo mode; do not change
the device/server clock. Outside that mode use today's business date. One click
must not mix fixed historical examples into an apparently current live book.

Ask only for necessary business/operator details and rate/term/reference-LTV
defaults. Explain annual rate and resulting maturity date. Avoid a policy wizard.

## Origination

Find/add borrower without losing the draft. Enter principal, dates, annual rate
and identifiable item facts. Save incomplete parseable facts without substituting
zeros; missing readiness blocks confirmation, not safe draft preservation.

Review all terms, actual payout, interest rule, maturity payoff estimate and item
custody acknowledgement. Confirm payout exactly once, then show committed detail/
ticket. Edits invalidate the old review. Validation retains input and focuses the
first actionable error. Draft/review has no debt or cash effect.

## Collection, settlement and return

Show remaining principal, recognized/unfinalized interest and total as of a visible
date. Review actual receipt and allocations before confirmation. P1 supports exact
full settlement; P2 adds partial collection after tests prove it.

Return-now/defer is an explicit unselected choice. For actual return require exact
item list, recipient and physical check. Settlement without return stays visible
as pending return. Return-only produces no additional receipt. Print/share failure
retries the saved copy, not the financial action.

## Errors and corrections

Differentiate invalid field, stale review, unavailable action, authority denial
and storage failure. Unknown confirmation outcome says "Checking whether this
was recorded" and recovers by command UUID. Never silently submit a new payment.

A correction shows source facts, proposed effect, reason and required real-world
assertion. Preserve originals in activity. Unsupported corrections explain the
dependency and stop; do not expose raw paid-loan edit fields.

## Risk

Answer what is owed, what supports it, when evidence was checked, what is missing
and what staff can do next. Unknown coverage is distinct from safe or measured loss.
Show dates/source of appraisal. Contacted or promised-to-pay does not mean paid.

## Visual and accessibility system

Use neutral surfaces, one accent, consistent 4/8/12/16/24/32 spacing and native/
existing design-system components. One primary action per section. Short labels,
help beside the relevant field, readable hierarchy and restrained attention colors.
Dates display DD/MM/YYYY; money shows INR with two decimals and consistent grouping.
Rates include an annual label. Avoid decorative charts before useful queues.

Loan detail groups Overview, Activity, Collateral, Risk with shallow navigation.
Lists show number, borrower, state, principal and maturity/attention; detail owns
full evidence. Long names/large amounts must wrap rather than cover actions.

Every applicable screen specifies loading, empty, content, validation/storage error,
unavailable action and success. Risk adds stale/incomplete/unknown/error. Preserve
old evidence with its age when refreshing fails. No fake network spinner for a local
screen. No red/green-only meanings: include text/icons, labels, focus and accessible
semantics. Android touch targets >=48dp; web supports keyboard and touch.

Review at a 360-wide phone layout, a wider layout and enlarged text; check keyboard,
back navigation and screen reader labels. Capture synthetic screenshots of entry,
review, detail, collection, receipt, pending return, empty/error and risk states.
Record build/device/scenario. Screenshots alone do not prove transaction correctness.
