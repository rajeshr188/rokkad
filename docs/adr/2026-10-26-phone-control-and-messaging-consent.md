---
status: accepted-for-local-implementation
owner: project
updated: 2026-10-26
tags: [phone, verification, onboarding, consent]
---

# Separate business senders, account phones and customer channel proof

The owner accepts the three-number investigation on 26 October and requests
implementation. Ordinary Workspace setup must continue while WhatsApp is pending.

Collect a business contact number and optional distinct proposed WhatsApp sender
on Workspace creation/profile. Meta sender identity readback must match that
Workspace's proposed number. Stored credentials and enabled callbacks alone are
not sender acceptance. Customer messaging remains separately gated; the platform
number is never a fallback for customer traffic.

Personal numbers belong to the signed-in account, independently of a shop number,
membership or role. Existing canonical-owner WhatsApp pairing remains unchanged.
New account SMS confirmation grants no login, recovery or Workspace authority.
WhatsApp login stays deferred as FW-033.

Customer phone confirmation belongs to one Workspace/Party/contact/revision.
Use requested SMS OTP for general phone confirmation, and a customer-initiated
opaque WhatsApp challenge to the Workspace sender for that channel. Store only
keyed challenge evidence, short expiry, bounded guesses and one-time consumption.
Changing a number or subject invalidates current evidence even if changed back.
Legacy is_verified flags are not new channel proof or KYC.

Messaging consent has separate append-only evidence for a named business,
contact/revision, channel and purpose. Verification never grants consent or clears
withdrawal. Shared/representative contacts require explicit relationship recording;
one proof never verifies all matching numbers. No loan, identity or access facts
change. Customer messaging must check current channel proof, current consent,
sender acceptance and the applicable permitted-use review.

New customer evidence has direct non-null Workspace ownership, forced RLS and
same-Workspace parent guards. Account evidence is global and self-only. Commit
one durable SMS claim before IO, make at most one provider call per challenge,
and never automatically resend a claimed/unknown attempt. Use a separate bounded
worker; request/GET pages never dispatch.

Prepare one concrete MSG91 Flow adapter behind disabled-by-default settings,
using server-generated OTPs and a registered template. This is a local technical
candidate, not a commercial agreement or live provider selection. The owner has
no SMS account yet. Provider acceptance, PE/header/template/chain registration,
credentials, budget and an attended pilot remain prerequisites. General Notify
SMS delivery remains unavailable; do not reintroduce Twilio or a fake Sent stub.

The owner subsequently selects MSG91 for the first pilot on 26 October. This
selects the provider without accepting its terms, fees or live sending. The
[onboarding plan](../plans/msg91-phone-verification-pilot.md) tracks those steps.

No new external account, paid service, live message, migration or production
activation is authorised merely by this local implementation decision.

See [the investigation](../plans/phone-number-verification-20261026.md) and
[control-plane contracts](../architecture/control-plane-contracts.md).
