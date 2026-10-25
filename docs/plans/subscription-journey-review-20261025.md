---
status: active
owner: project
updated: 2026-10-25
tags: [billing, onboarding, usability, FW-019]
related: [monthly-billing-pilot.md, ../flows/subscription-checkout.md, ../flows/workspace-onboarding.md]
---

# Subscription and onboarding journey review

The owner requests a review because the subscription journey feels confusing for
novices. Public monthly billing is already enabled. This document records observed
gaps and an improvement sequence. The owner subsequently approves implementation
and a subscribed-Workspace walkthrough on 25 October. See the
[implementation and verification record](../implementation/subscription-journey-20261025.md).
The observations below describe the original review; they are not a claim that
the local improvements are already deployed.

## Evidence and limits

Read-only Chrome walkthrough on 25 October covered public pricing, Workspace
selection and creation form, JCL's unpaid/extended-access billing screens, JSK's
paid billing/annual/recurring screens, and the existing empty invitation-test
Workspace's business setup, trial offer and monthly handoff. No form was submitted,
trial started, account created, invitation sent or payment/cancellation initiated.

Routing, templates, consent services and checkout JavaScript were inspected.
Fresh anonymous signup/verification and actual Razorpay payment were not repeated;
their paths below are source-backed, not a new end-to-end acceptance claim.
This is an expert walkthrough, not measured novice usability testing. Mobile,
screen-reader and Hindi acceptance still need representative testing.

The current `/app/workspaces/new/` route needs only a business name; appearance
is optional, and it returns to guided business setup. The older four-step
`/onboarding/` introduction also exists but is not the default path established
by the current signup journey tests. Do not redesign around that older path or
assume every new owner is required to complete its profile/industry forms.

## Current journey

For a new owner, source and observed screens show:

1. Pricing promises a 30-day trial and links to account signup.
2. Signup leads to the first-business/Workspace entry with email-verification
   guidance. Verification is required before activating trial/paid access.
3. Create a Workspace; its business setup offers six steps, from business details
   through lending terms to Review and begin. Configuration can precede access.
4. Review and begin links to **Review free trial and access**. The Plans page
   offers trial consent, plus a separate monthly-subscription link.
5. Trial activation preserves setup navigation when its navigation fields are
   supplied. Monthly selection drops those fields and moves to Recurring payments.
6. Monthly terms create a durable agreement; another screen/state asks for
   recurring-payment authorization, followed by Razorpay's own mandate/payment flow.
7. The callback says authorization is verified and tells the owner to refresh;
   paid access and the receipt arrive through verified financial processing.
8. Billing, Recurring payments, invoices and business setup remain separate
   destinations. There is no prominent single next step after verified payment.

Existing owners take a shorter path: Workspace Settings → Billing → Available
plans → Review monthly subscription → agreement preparation → authorization.
Billing also links directly to Recurring payments, leaving users to decide which
destination they need. New history-free Workspaces may pay directly; existing
active trials must finish first. Public pricing does not clearly convey this distinction.

## Findings and priorities

| ID | Priority / evidence | Gap and user consequence | Recommended change |
| --- | --- | --- | --- |
| SJ-01 | P0, live JCL + source | Billing says **Self-service plan purchases are unavailable** while Plans offers monthly billing. The condition checks generic checkout/annual availability, overlooking monthly availability. Owners may abandon a working payment path. | Derive the message and primary action from the selected monthly offer and the owner's actual eligibility. Do not enable generic checkout to fix wording. |
| SJ-02 | P0, live JCL + source | The same screen shows temporary access through 29 October and **Read-only access begins: 15 October**. Historic trial end and effective access are presented as conflicting current instructions. | Lead with current usable access and its actual expiry. Put original trial dates in history. Preserve all dates and immutable grants. |
| SJ-03 | P1, live empty Workspace handoff | Setup → Plans preserves `setup_step=review&setup_path=new` and **Continue business setup**. Clicking Review monthly subscription removes them, restores the full sidebar and loses that return action. | Reuse validated setup navigation through monthly terms, authorization, pending and completion. After success, return to the exact saved setup step or the dashboard when setup is ready. |
| SJ-04 | P1, live + source | Subscription & invoices, Available plans and Recurring payments expose three destinations for one task. The Plans page is largely a link to another page. Agreement preparation and authorization introduce two Rokkad consent interactions before the provider. | Present one **Subscription** home and a guided review → Razorpay → confirmation flow. Reuse existing durable attempt/consent services. If two application steps remain necessary, show progress and explain the next action rather than expecting agreement knowledge. |
| SJ-05 | P1, callback source + live paid screen | Successful authorization says **Paid periods are checked separately. Refresh agreement status**. There is no automatic transition to a verified paid/access result or clear route back to work. This is consistent with the owner's uncertainty after paying, but this audit did not replay a payment. | Show **Confirming your payment—please don't pay again**; check a read-only server status for this existing attempt. Show **Payment received / Active until [date]** only after capture/access evidence. Handle delayed webhooks explicitly and preserve a resume link across reloads. |
| SJ-06 | P1, live JSK | Paid subscribers see **Renew or View Plans** and a prominent annual promotion. Annual then says an agreement needs reconciliation and offers no purchase action. This suggests a switch that is not currently available. | Paid state should emphasize amount, next scheduled collection when verified, paid-through date, invoice and Manage subscription. Offer annual switching only when eligible; otherwise provide an honest support-review route, without suggesting another payment. |
| SJ-07 | P1, live screenshot + source | The monthly page leads with seller details and lengthy text; its primary action is below the initial desktop viewport. Terms such as LIVE MODE, agreement, cycle, reconciliation and Paid-through advanced dominate customer screens. | Lead with Workspace, ₹1,499/month, six people, amount due now, automatic renewal and cancellation terms. Keep seller/legal details accessible and retain material disclosures before consent; put internal IDs and recovery tools in supporting details. Use customer-facing status labels. |
| SJ-08 | P1, live JSK/JCL + source | **Update Billing Details** is an `href="#"` placeholder. Customers cannot perform the action promised by the UI. | Implement the authorized billing-contact edit using existing billing records, or remove the nonfunctional control until it exists. Never rewrite already-issued invoice snapshots when contact details change. |
| SJ-09 | P2, live public pricing + service rules | Pricing labels monthly **Available after your trial**, although a new history-free Workspace can pay directly. The trial button always targets signup, including for signed-in owners. Monthly users are sent to a general Workspace chooser without preserving their intent. | Use account/Workspace-aware calls to action: start trial, continue setup, choose a Workspace, or manage current subscription. Explain that an active trial must finish; don't imply that everybody must first take a trial. |
| SJ-10 | P2, live setup + source | The initial setup message mentions choosing access, but the primary trial/paid choice appears under Review and begin and is labelled mainly as free-trial access. Users coming from Start trial may wonder why they are configuring lending first. | Show a persistent access step/status early: **Choose free trial or monthly**, with an explicit **Set up first** option. Keep the ability to configure before starting the trial clock. Team invitation remains optional and follows access eligibility. |
| SJ-11 | P2, live + source | An active-trial owner must return after its precise expiry to subscribe. Renewal/cancellation support paths emphasize refresh/reconciliation; the paid overview does not show a prominent verified next-collection summary. No trial-reminder implementation was found in the inspected billing/platform-mail/onboarding modules. | Display the exact current access deadline and next action, plus a planned expiry reminder. Review future reminders separately before sending. Present cancellation requested, renewal stopped and payment needs attention as distinct states. Do not add live scheduled starts or auto-convert a trial as a UX shortcut. |
| SJ-12 | P2, source-only secondary path | The old onboarding invite form accepts up to ten addresses, while the public offer includes five staff; partial failures are logged and the result directs users elsewhere for delivery status. The main guided setup avoids forcing invitations. | If the legacy flow remains supported, show remaining seats and per-address outcomes directly; align its guidance with current entitlements. Do not count this as a reproduced defect in the primary first-business flow. |

P0 means correct the misleading live statements first. P1 means a material
completion or confidence gap. P2 means follow-on discoverability or lifecycle work.
These priorities are product judgments, not measured abandonment rates.

## Proposed novice journey

```mermaid
flowchart LR
    A[Create account and verify email] --> B[Name your business]
    B --> C[Choose access]
    C --> D[Start 30-day trial]
    C --> E[Review monthly price and AutoPay]
    C --> F[Set up first]
    E --> G[Razorpay authorization and payment]
    G --> H[Confirm verified payment and access]
    D --> I[Continue business setup]
    F --> I
    H --> I
    I --> J[Invite team optionally]
    J --> K[Begin work when lending checks pass]
```

The diagram describes proposed presentation. Verification, owner authority,
subscription access, lending readiness and RLS remain separate backend checks.
Choosing a plan does not charge. Authorization alone does not prove capture.
The trial is optional, starts only with consent and never converts automatically.
The Set up first branch must still require access activation before business writes.

One Subscription home should answer four questions immediately:

- What can I use now, and until when?
- What will I pay, and when is the next collection expected?
- What action, if any, must I take?
- Where can I get my invoice or help?

| Current situation | Primary message | Primary action |
| --- | --- | --- |
| No access selected | Choose how to start this Workspace | Start free trial / Choose monthly, plus Set up first |
| Email unverified | Verify your email to activate access; setup is saved | Verify email |
| Trial active | Free trial: [days/date]; no automatic charge | Continue setup/work; show future monthly option and its eligibility date |
| Trial ended, plain extension active | Access continues until [actual extension end] | Subscribe for ₹1,499/month |
| Agreement prepared, authorization unfinished | Finish setting up your monthly payment | Continue existing checkout |
| Authorization received, capture pending | Confirming payment; don't pay again | Check status / return safely later |
| Captured, access review required | Payment received; access needs review | Contact support for this payment |
| Paid and active | ₹1,499/month; paid until [date]; verified renewal summary | Continue setup/work; secondary Manage subscription |
| Cancellation requested | Request sent; awaiting provider confirmation | Check request status |
| Renewals stopped, paid time remaining | No further renewals scheduled; access until [date] | Continue using Workspace |
| Failed or halted collection | Payment needs attention; current access until [date] | Review this existing subscription, without making a duplicate |

A next-payment date must come from verified provider schedule evidence, not an
assumption that the local paid end always equals the next debit. Past/ended/held
states must not show promises of future collections. Annual availability must
remain governed by its separate publication and eligibility rules.

## Smallest useful delivery sequence

1. **Truthful billing screen:** SJ-01/02/08 and state-appropriate primary actions.
   Reuse the current access policy, monthly-offer eligibility and existing views.
   Hide unusable annual promotion and replace generic renewal labels for paid users.
2. **Continuous activation journey:** preserve setup context; put trial/monthly
   choices and essential terms together; make preparation/authorization/resume clear.
   Add a safe completion view driven by verified payment/access evidence, with
   bounded status checks and an explicit timeout/recovery state.
3. **Lifecycle polish:** verified renewal summary, cancellation/failed-payment
   messaging, reminders, billing-contact editing if deferred, mobile/Hindi checks.
   Keep legacy introduction cleanup separate from the canonical first-business path.

No new billing engine, generic wizard framework or financial model is needed for
the first phase. Presentation must not weaken consent, idempotency, ownership,
trial allowance, seat accounting, historical invoices or lifecycle restrictions.

## Acceptance before release

- In a verified eligible Workspace, Billing never says purchases are unavailable
  while the monthly offer is actionable.
- Trial history and extension history do not conflict with the displayed current
  access deadline; paid and explicit read-only restrictions retain correct precedence.
- Trial-used, unverified-owner, invited-member, no-subscription, active-trial,
  expired-trial, extension, prepared-agreement and paid states each give an honest
  next action. Non-owners cannot acquire billing authority through the UI.
- Monthly entry, cancellation of the provider popup, retry, reload and later resume
  preserve the existing attempt and validated setup return destination.
- Delayed or duplicate callbacks cannot create another payment or show paid access
  before verified capture/application. A held paid period gets its own clear message.
- Paid customers can find renewal/cancellation and invoice information without
  seeing a call to purchase an overlapping subscription.
- Five staff plus owner is explained consistently, including pending invitations.
- A 360–390 px phone view has readable terms, a reachable primary action and no
  confusing competing sidebar; keyboard and Hindi flows retain essential guidance.
- Observe at least one first-time owner finding the trial, explaining AutoPay,
  resuming an interrupted checkout and identifying paid status without coaching.
  Record observed failures/timing; don't invent a conversion-rate improvement.

## Source map

- `templates/subscriptions/dashboard.html`: availability notice, trial deadline,
  generic renewal link, annual promotion and placeholder billing-contact action.
- `apps/subscriptions/views.py`: Plans, trial continuation and Billing context.
- `templates/subscriptions/plan_list.html` and `_public_trial.html`: trial/monthly
  choice and setup-context handoff.
- `templates/subscriptions/recurring.html`, `static/js/recurring-checkout.js`,
  `apps/subscriptions/recurring_views.py` and `recurring_owner.py`: consent,
  prepared mandate, authorization, confirmation and recovery presentation.
- `apps/subscriptions/public_recurring.py`: actual owner/trial/history eligibility.
- `templates/pages/pricing.html`: public calls to action and post-trial wording.
- `apps/orgs/web/workspace_settings.py`, `templates/company/workspace_setup.html`,
  `apps/onboarding/navigation.py` and `apps/onboarding/test_account_journey.py`:
  canonical business creation and setup/verification continuity.
- `apps/onboarding/views.py` and `forms.py`: separate older introduction path.
