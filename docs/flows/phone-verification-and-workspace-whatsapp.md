---
status: deployed-code-only
owner: project
updated: 2026-10-28
tags: [phone, onboarding, whatsapp, consent]
---

# Phone checks and Workspace WhatsApp onboarding

The WhatsApp-only code is deployed through PR32 with eight migrations. JCL's
separately approved receive-only connection is installed, and its static test
template is approved. On 28 October two separately approved attempts are consumed
and held without delivery; the diagnostic confirms Meta permission error10.
Persistent test policy and customer activation remain off. Complete the existing
access/review process and reconcile effective sending permission before reviewing
another separately authorized test. Do not repeat sender setup or resend a held
attempt. See the [release and diagnostic record](../implementation/workspace-whatsapp-code-release-20261027.md).
Earlier candidate checkpoints retain their historical context.

PR32 installs the WhatsApp-only workflows below; live activation is separate.
SMS setup and WhatsApp login remain future work; mixed PR 28 is retained separately.

| Number | Where it belongs | Current confirmation approach | What it does not establish |
| --- | --- | --- | --- |
| Business contact / proposed sender | Workspace creation or business profile | Meta number/WABA readback, exact callback and separately consented delivery test | Personal staff verification or permission for customer sending |
| Administrator personal WhatsApp | Account WhatsApp preferences | Existing owner pairing with Rokkad | Shop sender ownership, staff authority or login |
| Customer contact | Customer > Contacts > WhatsApp checks & choices | Customer sends an opaque challenge from that exact WhatsApp to the business | Identity/KYC, general SMS control or messaging consent |

## Workspace creation and connection

Enter a business contact number and, if different, its proposed WhatsApp sender.
India is the default; international numbers use a country code. Numbers may be
supplied later. Ordinary Workspace creation, setup and customer records remain
available while WhatsApp is pending.

An authorised administrator registers the business-owned sender in Meta and saves
that Workspace's encrypted connection. Enable authenticated callbacks and choose
**Check business number with Meta**. This read-only identity check sends nothing.
Complete the exact callback handshake and a separately reviewed, one-run delivery
test to the administrator's own currently paired personal WhatsApp. Matching
authenticated delivered evidence is needed to pass the connection test. None of
these steps activates customer messages.

Rokkad's number remains reserved for platform-to-owner messages. Each Workspace
uses its own business-owned sender. Cross-business Meta authorization and genuine
App Review evidence remain separate; no self-service Embedded Signup is claimed.

## Customer WhatsApp check

Staff with customer-edit authority open the exact customer's contact and select
**WhatsApp checks & choices**. Record whether it is the customer's own number or
an authorised representative's contact, and obtain an explicit request for a check.
The Workspace must have current sender/callback/delivered-test evidence and be
explicitly activated for customer-initiated checks. Otherwise the page shows pending.

Choose **Prepare WhatsApp check** once. Ask the customer to send only the displayed
`ROKKAD-CONTACT ...` line from that exact contact's WhatsApp to the displayed business
number. The link pre-fills the message. It must be sent within 15 minutes. Reopening
or refreshing the Rokkad page preserves the same challenge. No code is sent out by
Rokkad. One successful check cannot verify other customers who share that number.

The authenticated callback checks business sender/configuration, customer number,
challenge, Party/contact/revision, expiry and one-time use. Five guesses and bounded
issuance limits apply. Stored evidence is keyed; old `is_verified` flags are not
channel proof. This confirms WhatsApp access at that time, not legal identity.

## Separate messaging choice and STOP

Explain: “This business may send documents I specifically request to this WhatsApp
number. I can reply STOP to withdraw this choice.” Record the customer's explicit
grant or withdrawal separately. The recorded purpose is `requested_documents`;
it does not allow promotions, general loan notices or debt-collection messages.
Saving a choice sends nothing. Customer sending remains closed pending review.

Authenticated STOP records withdrawal for matching current contacts within this
business, including shared/legacy-formatted contacts. It works while new checks
are disabled, sends no reply and deduplicates the provider message ID. Repeating a
phone check cannot restore a choice. A later grant requires a fresh explicit choice
for that specific customer/contact. Other Workspaces and platform-owner choices
are unchanged.

Changing a contact's number, type or customer invalidates its current proof and
choice, even after change-back. Label/primary changes preserve the revision.
History remains; ordinary deletion explains why a contact with evidence is retained.

## Remaining live prerequisites and future work

For JCL, scoped credentials, receive-only callback and approved template are
already installed. Both 28 October attempts remain held; current transport
acceptance is not delivered. Complete cross-business access/App Review and verify
effective sending permission before proposing another bounded test. Customer-
purpose policy review and explicit customer activation remain separate after
transport acceptance. Existing owner-message approvals do not cover them.

MSG91 is selected only for a future SMS pilot. Personal/general customer SMS checks,
Indian sender/template registration, credentials and paid sending are deferred.
WhatsApp login is future work FW-033.

See the [decision](../adr/2026-10-26-phone-control-and-messaging-consent.md) and
[current implementation](../implementation/workspace-whatsapp-acceptance-20261027.md).
