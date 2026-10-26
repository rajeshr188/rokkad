---
status: local-candidate
owner: project
updated: 2026-10-26
tags: [phone, onboarding, whatsapp, consent]
---

# Phone checks and Workspace WhatsApp onboarding

These flows implement the owner's accepted three-number direction. They are a
local candidate, not a production deployment or a live SMS service.

| Number | Where to enter it | What confirms it | What confirmation does not do |
| --- | --- | --- | --- |
| Shop/business contact and proposed sender | Create Workspace or Edit business profile | Meta verifies/registers the business number; the connection page reads back its exact verified number | Enable customer messaging, approve a lending use case or confirm staff personal numbers |
| Administrator's personal contact | Personal profile / Account settings → Verify my personal phone | Requested SMS code on the signed-in account; existing owner WhatsApp pairing remains a separate available channel | Change login, recovery, roles, membership or messaging choices |
| Customer contact | Customer → Contacts → Phone checks & choices | Requested SMS code for SMS control; customer-initiated WhatsApp challenge for WhatsApp control | Prove legal identity/SIM ownership, establish KYC or consent to later messages |

## Workspace creation and connection

Enter the business contact number and, if different, its proposed WhatsApp sender.
India is the default country; international input uses a country code. Numbers
may be supplied later. Ordinary Workspace creation, business setup, customer
recordkeeping and lending readiness retain their existing rules while WhatsApp
is pending. No new universal phone-verification gate is added.

Business setup displays the intended number and connection state. The authorised
administrator follows the existing Workspace WhatsApp connection page. Register
the actual business sender in Meta, entering provider codes directly there. Save
that Workspace's connection, enable its authenticated callbacks, then choose
**Check business number with Meta**. This performs a read-only identity check;
it sends no WhatsApp message. A different number, unverified Meta result, changed
business number or changed connection cannot produce a current verified state.

The Rokkad platform number is reserved for Rokkad-to-owner messages. It is not a
fallback for customer messaging. Self-service external-business Embedded Signup
is not implemented here; its current Meta eligibility/permissions and coexistence
requirements remain a later onboarding increment.

## Personal administrator number

Open Account settings → Verify my personal phone. Request a check for your own
personal number and enter the six-digit Rokkad code on that account's page.
Changing the personal profile number invalidates previous current proof, even
if changed back. Other users and platform administrators cannot consume another
account's proof through self-service routes.

Existing canonical owners can continue using WhatsApp from Rokkad preferences
for their personal WhatsApp pairing. This work neither broadens owner-message
recipients to staff nor implements the deferred WhatsApp login feature.

## Customer phone and consent

Authorised staff open the specific Party contact's **Phone checks & choices**.
Explain the intended check and record whether the contact is the customer's own
or an authorised family/representative contact. Obtain their explicit request.
The SMS check sends only a phone-confirmation code; the attended customer enters
or supplies this Rokkad code for the selected contact. Never request codes for
Meta, government services or another account.

For WhatsApp, the business sender must first be checked and the channel accepted.
The customer opens WhatsApp on the stated number and sends the single opaque
challenge line to that business. Refreshing/reopening the status page does not
generate another code. The authenticated Workspace callback matches its exact
sender, recipient phone, challenge, contact and number/connection revisions.

SMS checks expire after five minutes; WhatsApp challenges after fifteen. Checks
are one-use, have bounded guesses and issuance limits, and retain minimal proof.
Neither a delivery receipt nor the old `is_verified` checkbox is channel proof.
One shared phone's successful check does not verify every Party with that phone.

Record the messaging choice separately for the named business, number, channel
and **documents the customer specifically requests**. This narrow choice is not
permission for promotions, general loan notices or debt collection. Verification
does not choose a category or remove a withdrawal. Authenticated WhatsApp STOP
records withdrawal for the business's known matching contacts without sending a
reply. Duplicate callbacks do not create duplicate withdrawal events. A later
grant must be an explicit customer choice.

Number/type/Party changes invalidate the contact's current proof and choice.
History remains; contacts with this evidence cannot be deleted through ordinary
contact deletion. Editing a number preserves the old evidence without authorising
messages to the new one. Routine label/primary changes retain the number revision.

## What is still required for live use

SMS has no account or registered sender yet. The
[implementation guide](../implementation/phone-verification-20261026.md) lists the
candidate provider, disabled settings, registration work and bounded worker.
Customer WhatsApp also remains disabled pending sender/callback/template and
permitted-use acceptance. Rokkad's existing approved owner rollout is separate.

See the [decision](../adr/2026-10-26-phone-control-and-messaging-consent.md) and
[original investigation](../plans/phone-number-verification-20261026.md).
