---
status: proposed-existing-workspaces
owner: project
updated: 2026-10-26
tags: [whatsapp, rollout, setup, subscription]
related: [../implementation/whatsapp-owner-experience-20261026.md, ../implementation/whatsapp-setup-activation-20261026.md, platform-owner-whatsapp-phase1-20261014.md]
---

# Next WhatsApp rollout for existing Workspaces

The owner selects **Existing Workspaces in a small rollout first** on 26 October,
after approving the owner-feedback/routine-receipt increment. This records the
audience decision and a concrete next rollout proposal. It does not activate
messages, approve these proposed dates/budgets or reset the completed allowance.

## Existing business cohort and current readiness

A restricted, database-enforced read-only inventory at **11:53 IST, 26 October**
finds the following business candidates. Three additional active acceptance/test
Workspaces are outside this proposed business cohort; active status alone is not
recipient permission.

| Workspace | Binding | Current readiness | Required owner action |
| --- | --- | --- | --- |
| JCL | Workspace 1, canonical owner 1 | Verified revision 9, setup opted in; Delivery 3 delivered/read and once-per-pairing source already exists | Continue through the received link. No new request, artificial pairing revision or repeat setup message is needed. |
| JSK | Workspace 2, canonical owner 1 | The same owner's account pairing is valid; JSK setup and subscription choices are false | Save JSK setup opt-in. If guidance is wanted, review/confirm one fresh request during a newly activated window. No re-pairing is needed while the sender binding remains current. |
| Lakshmi | Workspace 3, slug `lakshmipawnbroker`, canonical owner 4 | Owner has no platform WhatsApp pairing or category consent | That owner signs in, pairs their own WhatsApp number, saves setup opt-in and confirms a fresh request during an activated window. Another Workspace owner cannot consent or receive it on their behalf. |

The excluded active test Workspaces are `rokkad-email-acceptance-test`,
`rokkad-invitation-activation-test` and `seervi-test`. Do not select accounts by a
global active-Workspace scan when dispatching. Recheck these exact canonical
Workspace/owner bindings at release preparation and every attempt.

## Proposed next setup window, not activated

| Control | Proposal for review |
| --- | --- |
| Dates | 27–29 October 2026, 09:00–18:00 IST each day; no persistent catch-up or automatic extension. |
| Purpose | Requested setup guidance only, through the existing approved English setup template and authenticated Workspace link. |
| Named audience | The three exact business bindings above, conditional on current genuine pairing/consent and an explicit fresh source. Existing JCL history does not become a new source. |
| Daily count | At most three first attempts across the cohort, and at most two per contact because one owner owns two of these Workspaces. These are pilot ceilings, not a promise to send each day. |
| Spending | INR 10 per day maximum. Re-verify the current official tariff before preparing dated controls; a conservative reservation must fit the budget even when count capacity remains. No actual provider invoice cost is inferred. |
| Source uniqueness | Preserve one setup request per Workspace/contact/enrollment revision. No replay, backfill, forced re-enrollment, source promotion or repeat confirmation to manufacture another message. |
| Failure/uncertainty | Preserve the consumed first attempt/reservation. No automatic retry of rejected, accepted, failed or uncertain sends. |
| Receipts | Enable the reviewed no-send receipt worker for the exact named Workspaces only after compatible release. Receipt processing can continue after the sending window closes. |

Today's 26 October one-attempt/INR 10 permission remains consumed and ends at
18:00 IST. The current tariff acceptance also ends on 26 October. The proposal
cannot start merely because a new day arrives or the owner saves category choices.

## Implementation and release sequence

Preparation now verifies the exact source/image, encrypted recovery, separate
candidate/rollback/future bindings, actual host unit/calendar syntax and GET-only
provider readiness. Twelve fictional wrapper checks pass. See the
[12:38 IST review packet](../implementation/whatsapp-owner-release-preparation-20261026.md).
These inputs remain staged; neither application deployment nor this proposed
window is activated by preparation.

1. Completed: [PR 23](https://github.com/rajeshr188/rokkad/pull/23) merges the
   independently tested owner-feedback/routine-receipt increment after full CI.
2. Prepare a compatible application release and verify the receipt unit on the
   actual host before enabling any instance. Preserve all source/history and
   verify existing evidence without sending a new smoke-test message.
3. Adapt the separate sender wrapper, which currently asserts JCL/one attempt and
   today's exact policy. Review the proposed three-Workspace bindings, bounded
   first-attempt loop, dates/count/spend controls and timer together. Keep the
   protected credential separate and renew encrypted configuration recovery.
4. Recheck current sender/template/provider readiness, tariff and real owner
   choices. Prepare exact candidate/rollback inputs and obtain the dated rollout
   decision before installation/activation. These proposed values are not that
   decision. Preserve the existing credential version unless an actual credential
   change requires its documented rotation process.
5. Owners create genuine fresh requests only during the activated window. Observe
   actual authenticated delivery/read and usefulness; do not force messages merely
   to consume a daily allowance. Missing consent or a missed window stays unsent.

## Separate subscription increment

Subscription communication remains disabled. Implement its bounded queue and
operational wiring separately from setup rollout, preserving these native sources:

- Trial confirmation from a newly committed `trial.started` event.
- Paid confirmation from a genuinely captured payment and paid invoice.
- One trial-ending reminder from the current accepted trial expiry.

Existing owners must separately choose subscription updates for each Workspace.
Prepare/review the exact templates, obtain actual provider approval and recheck
pricing before activation. The source/worker controls must admit only those named
purposes; retained captures and historical invoices/events never promote or
backfill. Tests use fictional trials/payments and mocked transport, without a real
charge, trial, mandate or customer message as a smoke test. Preserve independent
email receipts and canonical billing/access truth.

Service announcements, staff inboxes, general OTPs and Workspace borrower traffic
remain later work. The platform sender is not an alternative shop sender.
