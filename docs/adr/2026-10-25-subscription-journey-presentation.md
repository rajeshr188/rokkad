---
status: accepted
owner: project
updated: 2026-10-25
tags: [billing, onboarding, presentation]
related: [../plans/subscription-journey-review-20261025.md, 2026-09-27-recurring-owner-actions.md]
---

# Continuous access choice and verified payment presentation

The owner accepts the novice-journey review and requests implementation, followed
by a subscribed-Workspace walkthrough. Subscription presentation is consolidated
around one Subscription home. Existing trial, paid-cycle, ownership, consent,
cancellation, access and RLS contracts remain authoritative.

After creating a Workspace, show the access choice before lending configuration.
Trial is optional and starts only with explicit consent; Set up first returns to
business configuration without starting the clock. An active trial still cannot
be converted early. Keep the existing owner-level trial allowance and six-seat
contract. Existing invitation and account-verification routes remain supported.

Monthly terms still create one durable attempt before remote IO. The UI explains
review, Razorpay authorization and payment confirmation as three steps. Existing
validated setup step/path fields survive the global creation adapter and owner
actions. They are navigation only: derive the target Workspace from the signed
consent or resolved request, never an arbitrary posted return URL.

A new owner-authorized, Workspace-scoped GET reports only recorded local evidence
for the specified agreement. It performs no provider calls, reconciliation,
financial writes or mail dispatch. The browser checks at most twelve times per
polling window; an explicit later check can start another window. Disable caching.
Authorization/provider-active state alone produces pending confirmation. Success
requires a captured, unrefunded applied current period, matching current plan,
effective active billing and current write access. Held, refunded, expired and
restricted access have separate messages. Existing callback retry confirms the
same saved payment rather than opening another Checkout.

Subscription home uses canonical effective access and its deadline. Historical
trial/grace dates remain in history; no grant is shortened or rewritten. Annual
promotion uses actual purchase eligibility. Team display uses current entitlement
capacity and pending reservations; invoices retain frozen contact/price evidence.
The paginated invoice history is scoped to the same owner/Workspace boundary.

Do not derive a next debit date from the paid-through date. The existing explicit
status check may retain Razorpay's valid future `charge_at` and positive remaining
count after agreement identity/status verification. Bind this display evidence to
the exact persisted observation timestamp. A newer observation without a schedule,
cancellation request, non-active provider state or elapsed date suppresses it;
missing/invalid optional schedule metadata never blocks status/cancellation handling.
No new provider IO is added to GET/polling and old events are not rewritten.
Razorpay's [subscription response contract](https://github.com/razorpay/markdown-docs/blob/master/payments/payment-gateway/s2s-integration/subscriptions.md)
defines `charge_at` independently of the paid-period end.
Cancellation requested and confirmed remain different; paid access
and refund decisions stay independent. Reminder emails are not enabled by this UI
change; their new delivery scope and timing need separate review.

This decision permits local implementation. Production release, actual renewal
and settlement acceptance, and observed novice usability are separate evidence.
