---
status: deployed
owner: project
updated: 2026-10-26
tags: [billing, onboarding, usability, FW-019]
related: [../plans/subscription-journey-review-20261025.md, ../adr/2026-10-25-subscription-journey-presentation.md]
---

# Subscription journey improvements

The owner approves the review recommendations and the simpler journey. It is now
deployed in the [26 October integrated release](integrated-release-deployment-20261026.md),
with restricted read-only production page acceptance. The local walkthroughs below
remain fictional browser acceptance; deployment initiates no real payment.

## Delivery order

1. Truthful Subscription home: monthly availability is independent of generic
   checkout; current effective access replaces conflicting deadlines. Old trial
   dates remain in history. An unavailable annual switch is not promoted. The
   dead billing-contact action is replaced by a working support contact, displaying
   the saved billing account rather than the viewing administrator's email.
2. Continuous activation: Workspace creation leads to optional trial/monthly/access
   choice and Set up first. Validated setup context survives terms, durable monthly
   preparation, refresh, cancellation and invoice recovery. Owner consent and
   provider authorization remain explicit, with a three-step explanation.
3. Confirmation/lifecycle: a local, read-only status endpoint and bounded browser
   polling distinguish authorization, captured/applied access, held payments,
   refunds and unresolved attempts. Subscription management distinguishes a pending
   cancellation, confirmed stop and collection trouble without changing paid time.

Pricing recognizes signed-in users and preserves trial/monthly intent through the
Workspace chooser. Canonical owners get direct subscription links. The supported
older introduction also explains seat reservations and reports failed invitations
to the owner rather than only logging them.

## Subscribed-Workspace walkthrough

The local fictional walkthrough follows Subscription → Manage subscription →
Subscription → all invoices → invoice detail. It opens the cancellation disclosure
without selecting or submitting cancellation. No real customer/contact/payment is
used and every browser network request is intercepted.

Additional gaps found and corrected:

- The previous dashboard's five-invoice limit had no complete history destination.
  There is now a paginated owner-scoped list, with refund status and PDF links.
- A fully paid, unrefunded invoice exposed an empty final-review decision form.
  Show that form only for a supported issued/refunded review state.
- Paid plan summaries used a mutable catalog price and member limit. Monthly price
  now comes from the frozen agreement; capacity uses current entitlements and
  pending invitations. Unknown/inactive capacity is not an invented allowance.
- On phones, table columns hid invoice amounts/PDF actions behind horizontal
  scrolling. Invoice history now uses wrapping rows with visible amounts/actions.
- Management contained a link back to itself; that duplicate action is removed.

## Verification

Final acceptance passes: 83 Django checks on a fresh disposable database, plus
one saved-annual-resume regression on the separate disposable fixture database.
Coverage includes verified capture versus authorization, held/future and refunded
payments, restricted/expired access, canonical ownership and cross-Workspace reads,
frozen price/seat display, current extensions, safe setup returns, explicit consent,
trial allowance, cancellation, annual eligibility and valid/stale next-debit dates.
The new-owner and subscribed walkthroughs render 24 page/width combinations at
1365, 390 and 360 pixels with no overflow, duplicate IDs or JavaScript errors.
Subscribed navigation and the unselected cancellation disclosure are exercised.
The three isolated browser JavaScript checks pass: failed confirmation retries the
same callback without another Checkout; automatic checks stop after twelve reads;
network failure is explicit and does not start payment. See
`scripts/test_recurring_checkout.py` and `scripts/check_subscription_journey.py`.

The earlier broad 133-check run found four presentation failures (wording and
eligible annual navigation); these are corrected and covered by the final run.
Ruff and Black/AST checks pass for the twenty touched Python files. Import-boundary
checks and all 885 maintained documentation links pass. Black's parallel CLI hung
at process shutdown; only this task's formatter trees were stopped after independent
single-process Black/AST verification. No application process was stopped.

Fictional screenshots/HTML/metrics are under ignored
`outputs/subscription-journey-20261025/`. Test logs are under
`.tmp/subscription-journey-final.log`; no private/live data is included in these
fixture captures. No schema migration or new dependency is required.

The initial reused database lost migration-seeded roles after transaction-test
flushes, so account-journey acceptance uses a fresh disposable database. This is a
fixture-state issue, not a reason to alter production roles or onboarding services.

## Remaining boundaries

- No new reminder emails or schedules are activated. Existing in-app expiry
  guidance continues; a reminder delivery increment needs reviewed timing/scope.
- Next payment dates appear only from a valid schedule saved by the existing
  explicit provider-status check. Older observations without it show guidance to
  check status; newer observations, cancellation or expired dates cannot reuse a
  stale date. Paid-through dates remain separate from debit scheduling.
- Billing-contact self-edit and a supported paid monthly-to-annual switch remain
  support-assisted; neither is presented as a working self-service control.
- Real novice observation, complete Hindi translation, actual renewal/failure
  recovery and settlement remain separate checks; read-only production release
  acceptance passes on 26 October.
- No live payment, mandate, cancellation, trial, extension or receipt is initiated by
  this implementation/review. Production activation remains as recorded in Status.
