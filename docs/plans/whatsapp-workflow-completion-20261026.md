---
status: active
owner: project
updated: 2026-10-26
tags: [whatsapp, workflows, rollout, onboarding]
---

# Complete WhatsApp workflows first

Latest: the [service code-only release is deployed](../implementation/whatsapp-service-release-deployment-20261027.md), with current owner rollout unchanged. Service sending stays disabled pending a real reviewed notice, genuine service consent and dated scope. Workspace-owned sender onboarding follows.

The owner explicitly defers SMS/MSG91 setup as
[FW-034](future-work.md#fw-034-sms-phone-verification-and-msg91-onboarding).
SMS registration, funding and codes are not prerequisites for the WhatsApp work.
Retain the separate mixed phone-verification candidate; do not install it merely
to release the existing platform-owner WhatsApp worker.

## Delivery order and actual remaining work

| Workflow | Verified foundation | Next acceptance |
| --- | --- | --- |
| Rokkad → owner: requested setup guidance | JCL delivered/read, link and STOP/re-opt-in accepted; visible review/results and receipt workers deployed | Genuine JSK setup opt-in and Lakshmi owner pairing/choice; fresh reviewed requests only in the approved 27–29 October 09:00–18:00 IST window. Preserve the three/day, two/contact, INR 10/day ceilings and existing history. Do not repeat JCL as a test. |
| Rokkad → owner: subscription messages | Native trial/payment/reminder sources; PR 27 worker/wrapper complete, with full hosted CI green | The [approved no-migration release is deployed](../implementation/whatsapp-subscription-release-deployment-20261026.md), including exact mappings, both actual sender checks and protected binding. JCL subscription consent is verified. Observe a new eligible native source during the approved window; JSK/Lakshmi choices stay separate. No historical backfill, manufactured trial or payment test. |
| Rokkad → affected owners: service notices | Reviewed source, exact first-attempt command and separate helper deployed; exact utility template approved | A real reviewed notice, genuine service consent and dated aggregate policy/binding acceptance remain. Service stays off under current owner policy. |
| Workspace → its customers | Independent encrypted Workspace integration and scoped callbacks already exist; business-number/status/challenge candidate retained in PR 28 | Finish the WhatsApp-specific onboarding/identity/acceptance slice separately from deferred SMS. Reconcile the older acceptance plan to shared-schema forced RLS; verify actual business assets, callbacks, allowed use cases, customer WhatsApp proof/choice and bounded delivery. |

Subscription messages cover exactly trial started, recorded Rokkad subscription
payment and current-trial ending. They are SaaS-owner communications. Service
notices are a different category; borrower messages cannot inherit either category
or use the Rokkad number as a shop-sender fallback. General inbox/chat and optional
WhatsApp login retain their future-work boundaries.

## Fresh subscription provider checkpoint

After the previous owner-standardized greeting submission, a fresh GET-only
inspection on 26 October confirms these exact provider records:

| Purpose | Template / Meta ID | Status |
| --- | --- | --- |
| Trial started | `rokkad_trial_started_v1` / `1715764376784445` | APPROVED |
| Payment recorded | `rokkad_payment_recorded_v1` / `1521214693146906` | APPROVED |
| Trial ending | `rokkad_trial_ending_v1` / `39428452130134093` | APPROVED |

All are English (`en`), UTILITY and BODY-only, with the exact standardized
`Jai Mataji Sa.` prefix, retained text and three positional variables. Compare
current bodies/IDs to the release artifact before binding. Earlier pending-review
observations remain historical. This check makes zero template/message POSTs and
does not enable sending or infer recipient consent.

PR 27 head `6e2753c5` passes all hosted checks in
[CI 40321425675](https://github.com/rajeshr188/rokkad/actions/runs/40321425675).
PR 28 source `88cd64a5` also passes all checks in
[CI 40335060392](https://github.com/rajeshr188/rokkad/actions/runs/40335060392),
but remains separate from the next owner-subscription release. The original main
application baseline and both candidate worktrees remain preserved.

## Accepted subscription release and owner choice

Source `25709faf` / main merge `4b9f2ef5`, exact host image `91a553785949`, is
[deployed and fully accepted](../implementation/whatsapp-subscription-release-deployment-20261026.md).
All eleven hosted gates, 2,205-file parity on each reader, ten wrapper tests,
actual installed sender checks, exact image/config recovery and pre/post backup
checks pass. Both setup/subscription timers start 27 October 09:00 IST under one
approved 27-29 October policy and the existing total/contact/spend ceilings.

At 21:04 IST, JCL's genuine product choice is verified: setup/subscription true,
service false, current pairing revision 9 and unchanged prior Read delivery.
JSK choices stay false and Lakshmi's owner is unpaired. No message is created by
deployment or consent. Observe a real new eligible source; do not repeat testing.
The service command is independently tested in draft PR 29 and not deployed;
its template/host path and Workspace sender acceptance remain next. SMS is deferred.

## Release and consent boundary

Keep the approved shared setup/subscription policy, current sender fingerprint
and consumed reservations intact. The subscription wrapper must not replace or casually widen
the approved setup policy. Its deployed image/recovery/readers, private binding, owner matching, approved
templates, restricted DB role and actual check-only sandbox are accepted. No SMS account or API key is
needed. Web retains no outbound token.

The subscription wrapper now supports setup and subscription in one exact shared
policy while processing only subscription sources. A prepared setup sender pins
that same proposed policy and still processes only requested setup sources. The
shared reservation budget is preserved. Both pass actual installed check-only acceptance, and the owner authorises the
shared dated activation. Service/customer purposes remain outside that policy.

Subscription consent must be explicitly saved for each Workspace by its owner;
setup consent is insufficient. Saving consent alone sends nothing. A routine
subscription source is a new genuine billing fact or an eligible current-trial
reminder, not a replay of an old invoice. Current continuity extensions must not
be described as trials. Keep delivery independent of billing/access truth and
process authenticated late receipts even after STOP or expiry.

See [the deployed setup acceptance](../implementation/whatsapp-owner-release-deployment-20261026.md),
[the subscription implementation](https://github.com/rajeshr188/rokkad/blob/work/whatsapp-subscription-20261026/docs/implementation/whatsapp-subscription-worker-20261026.md)
and [Workspace integration acceptance](workspace-whatsapp-cloud-integration-acceptance.md).
