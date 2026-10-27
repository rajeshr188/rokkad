---
status: accepted-local-implementation
owner: project
updated: 2026-10-26
tags: [phone, verification, onboarding, whatsapp, consent]
related:
  - future-work.md
  - workspace-whatsapp-cloud-integration-acceptance.md
  - ../architecture/control-plane-contracts.md
  - ../adr/2026-08-14-whatsapp-cloud-api-only.md
---

# Business, administrator and customer phone verification

**27 October scope:** the owner defers SMS setup and chooses WhatsApp first.
Draft PR 32 now extracts business-number onboarding and customer WhatsApp
challenge/consent/STOP into a separate candidate. Mixed PR 28's account/customer
SMS workflows remain retained future work. See the
[current implementation](../implementation/workspace-whatsapp-acceptance-20261027.md).
Neither candidate is a production activation.

**26 October implementation update:** the owner accepts collecting business
numbers without blocking ordinary setup, separate personal administrator proof,
customer SMS/WhatsApp channel checks, independent consent and fresh verification
after number changes. The [local implementation](../implementation/phone-verification-20261026.md)
and [user flow](../flows/phone-verification-and-workspace-whatsapp.md) now own that
candidate. SMS provider setup, live channel acceptance and production deployment
remain pending. The investigation below is retained as the research checkpoint.

The owner requests investigation of number verification at Workspace creation and
for administrators/customers, while explicitly shelving WhatsApp login as FW-033.
This document records source/code findings and recommendations for review. It does
not adopt a new creation gate, implement a schema or authorize provider calls,
messages, customer onboarding or production changes.

## What a successful check establishes

A number challenge establishes control of that phone channel at a recorded time.
It does not establish the subscriber's legal identity, legal SIM ownership,
authority to represent a business, or permission for later messages. Existing KYC
and authorised customer-contact review remain separate. Do not label the result
"identity verified" or use a mobile-to-name lookup as equivalent evidence.

Keep these facts distinct:

| Fact | Evidence and scope |
| --- | --- |
| Number format | Normalize/validate international E.164 syntax. This does not establish reachability. |
| Phone control | A purpose-bound OTP or authenticated challenge response, matching the exact number and subject revision. |
| Business sender authorization | The authorised business representative connects the correct Meta business/WABA/phone asset; possession alone grants no app permissions. |
| Sender readiness | Registered/usable phone identity, current credentials, approved applicable template and matching authenticated delivery evidence under the Workspace integration. |
| Recipient choice | Separate recorded channel/purpose consent and withdrawal handling for that business/contact. |

SMS proves access to the SMS channel; it does not demonstrate control of an active
WhatsApp account. A WhatsApp challenge proves access to that WhatsApp account.
Neither is a permanent guarantee that a number remains with the same person.

## Existing repository foundation and gaps

| Area inspected | Present behavior | Missing for the requested experience |
| --- | --- | --- |
| `apps/orgs/models.py`, `CompanyForm` in `apps/orgs/forms.py` | Company creation collects business name, optional logo and colour. The Company has no canonical business phone field. | A clearly labelled business contact/sender-number input and evidence binding; current creation does not verify a business number. |
| `accounts.UserProfile.phone_number` | Editable account profile text without challenge evidence. | It must not be treated as a verified login or administrator identity binding. |
| `apps/platform_whatsapp/services.py` | Canonical owners can issue a 15-minute random pairing challenge, send it from the entered number and receive authenticated possession proof. Number/revision, sender, expiry, rate and guess checks are enforced. | `begin_enrollment` explicitly requires an owned Workspace. It is not a staff/admin enrollment service and is not login enrollment. |
| `party.PartyContactMethod` and form | Workspace-owned Party contacts, validated phone input and a legacy `is_verified` boolean; the ordinary form does not expose that boolean. | No method/time/purpose-bound possession-challenge workflow in this contact model. Existing true flags cannot be assumed to be new OTP evidence. |
| `notify_v2.WhatsAppCloudIntegration` | One encrypted, directly Workspace-owned integration; a scoped settings form stores phone ID and credentials. | No automatic Meta onboarding, complete live identity/acceptance workflow or binding to a creation-time business number. `is_enabled` alone is not proof. |
| Workspace webhook/readiness | HMAC/phone-ID-checked status receipt handling and local configuration/grace checks. | The current receipt processor consumes `statuses`; it does not verify customer challenges from inbound text. Current readiness does not itself make live Meta identity/delivery checks. |
| SMS | Channel exists, but the accepted Cloud-API-only decision leaves SMS without a delivery provider. | SMS OTP requires an explicitly chosen integration and operational setup; it is not an available fallback today. |

Current architecture is shared-schema with forced RLS. Historical tenant-schema
language in the 13 August integration ADR and its old acceptance plan must not be
copied into a new implementation. Reuse the existing scoped models, forms and
services rather than create a parallel messaging framework.

## 1. Workspace business number: collect early, verify during connection

Recommended initial flow:

1. During Create Workspace, collect the business contact number and ask whether
   it is also the proposed WhatsApp sender. Keep the owner/admin's personal
   number separate. A public landline and a dedicated WhatsApp number may differ.
2. Save a normalized pending number. Let ordinary Workspace setup continue;
   require verified sender setup before enabling customer WhatsApp. Making phone
   verification a universal Workspace-creation prerequisite is a separate product
   decision, not implied by this investigation.
3. The canonical owner or explicitly delegated authorised connector chooses
   Connect WhatsApp and completes the appropriate Meta business/number flow.
   Meta verifies the business phone using its supported SMS/voice procedure.
   The representative enters provider verification codes directly in Meta.
4. Read back and match the actual business/WABA/phone-number asset and displayed
   number to the intended Workspace. Bind the result to a configuration revision;
   a copied phone ID or a Rokkad-only OTP is insufficient to enable the sender.
5. Complete the existing acceptance plan: authenticated callback and an explicit,
   consented, bounded approved-template test with matching delivery evidence.
   Saving credentials, passing the Meta OTP or setting `is_enabled` is only one
   step in that acceptance.

Meta's official onboarding guide confirms SMS/voice-capable number verification.
Its document is dated October 2024, so use that narrow supported fact only; do not
reuse its historical account-migration or message-limit advice as current rules.
[Meta onboarding guide, page 8](https://whatsappbusiness.com/wp-content/uploads/2026/04/Onboarding-to-the-WhatsApp-Business-Platform.pdf).

For the first controlled Workspace pilot, improve the existing guided manual
Meta connection and verify its identity/readiness. For self-service scale,
evaluate Embedded Signup as the supported onboarding direction, including current
Tech Provider/App Review/access requirements for other businesses' assets. A live
Rokkad app and verified Rokkad portfolio do not prove that external-business
onboarding permissions are accepted. Account-specific eligibility and current
Business App coexistence/migration behavior must be checked before promising an
existing shop can retain its app/number unchanged. Do not ask owners to delete
their WhatsApp account as a generic prerequisite.

Preserve Workspace-owned sender credentials and exact callback routing. Do not
use the Rokkad platform sender as a fallback for customer traffic. Default to one
Workspace business sender; a shared sender across locations under one legal
business needs an explicit ownership/routing design, not number-based inference.

## 2. Personal owner/admin number: bind to the signed-in account

An owner can already prove access to their personal WhatsApp number through the
existing pairing service. Preserve that evidence and its exact purpose rather
than sending redundant verification codes. Pairing or selected notification
categories must not automatically enroll the number for FW-033 login.

For non-owner Workspace administrators and staff, propose a separate signed-in
account verification action. Verify the same normalized personal number through
an explicit challenge, then bind it to that user/revision. Reuse small normalization,
expiry and rate-limit helpers where appropriate; do not remove the existing
canonical-owner restriction merely to make the owner-messaging service usable
by staff. Membership/role and personal phone control remain separate authorities.

Channel choices are SMS OTP after provider setup, or a distinct user-initiated
WhatsApp verification flow to the Rokkad platform sender. A proactive WhatsApp OTP
requires the appropriate approved authentication template and sending controls.
Do not silently add another public inbound command to the deployed setup webhook.
[Meta authentication guidance](https://whatsappbusiness.com/products/conversation-categories/authentication/).

The business sender must not automatically become every administrator's personal
number. If a shared shop handset is used, record that fact and do not let it grant
another person's login, role or recovery authority. Number changes require current
account authority plus a fresh proof; prior challenges and choices cannot migrate
silently. Future login needs an explicit unique account-number policy and reviewed
recovery path, while preserving current email/username/password access.

## 3. Customer numbers: confirm the contact on the specific Party

Recommended general-purpose verification is an explicit customer-requested **SMS
OTP**, because phone confirmation can then work before the shop has a WhatsApp
sender or when the customer does not use WhatsApp. This is a proposed new delivery
capability, not existing production functionality. A simple attended flow is:

1. Authorised staff select the actual Party contact, enter/confirm the number and
   ask the customer to request verification. Record self versus explicitly
   authorised family/representative contact; never describe a shared number as
   exclusive ownership merely because a code is supplied.
2. Send a short-lived Rokkad-generated verification code with the intended purpose
   stated clearly. The customer enters it on a limited verification page or
   completes an explicitly attended counter verification for this Rokkad code.
3. Match the exact Workspace, Party/contact, normalized number, purpose and
   revision. Consume the challenge once and record the method/time/proof outcome.
   A staff checkbox or successful SMS delivery is insufficient.
4. Obtain the customer's separate messaging choice for the named business and
   supported purpose. SMS proof does not set WhatsApp consent or WhatsApp proof.

Once an eligible Workspace WhatsApp sender is ready, an alternative WhatsApp-specific
proof can be a **customer-initiated verification QR**. The customer scans it and
sends a short-lived opaque challenge from their own WhatsApp to that Workspace's
business number. An authenticated inbound handler must match the actual sender
and challenge to the exact scoped Party/contact. This reduces proactive OTP
messages, but needs new inbound-text verification handling. QR URLs/messages must
contain no loan balance, identity document or unnecessary customer details.

An outbound WhatsApp OTP through the Workspace sender is another option only
after the appropriate authentication-template/channel readiness is established.
Meta's business-phone registration code API is for registering **business sender
assets**; do not apply that registration workflow to ordinary customer phones.

An inbound message, verification code, read receipt or old contact entry does not
choose future messaging categories. A verification action must not clear a prior
withdrawal automatically; later consent is an explicit new customer action.
Shared numbers may appear on different Parties or in unrelated Workspaces.
One proof must not verify every matching row or disclose another Workspace's
customer records. Specific contact/relationship authority still determines the
intended recipient for confidential documents.

## Proposed evidence and execution boundary

Specify each challenge's subject and purpose before implementing tables. The
business record, account record and customer contact must not share one loosely
scoped `phone_verified` flag or a nullable generic identity shortcut.

Minimum evidence includes subject/Workspace where applicable, normalized phone
snapshot/revision, selected channel, method, challenge expiry, one-time consumed
state, bounded attempts, issuer and successful verification time. Protect numeric
codes with an appropriate keyed digest; never persist plaintext codes or put them
in ordinary logs/analytics. Store consent text/version/purpose independently.
Current status is invalidated by a relevant phone, subject or sender-binding
change; retain minimal prior evidence without treating it as current authority.
Do not add fixed retention/deletion promises without an implemented process.

Use ordinary Django services and the accepted authorization boundary. New
Workspace-owned verification/evidence tables need direct ownership, forced RLS,
registry coverage and restricted-role isolation tests. Account proofs remain
global, without inferring Workspace identity from a profile preference. A delayed
or duplicate provider result must not verify a changed contact or resurrect an
expired/withdrawn choice. Provider IO must not grant access or mutate loan facts.

The delivery implementation must durably record the attempt before external IO,
reconcile uncertain outcomes and keep claim/consume checks atomic. A timeout is
not success and must not cause an unbounded resend. Verification cannot change
Party KYC flags, legal identity, principal, custody, payment or Workspace roles.

## Current external prerequisites and research limits

For an India SMS OTP implementation, select a provider and confirm the applicable
principal-entity, sender-header and content-template setup before pilot delivery.
TRAI's sender guidance includes OTP in these bulk-messaging requirements.
[TRAI advice to senders](https://www.trai.gov.in/advice-to-senders).

Customer WhatsApp also requires actual use-case eligibility. Meta's current
policy requires recipient permission, appropriate approved templates for initiated
messages and respect for withdrawal, and restricts debt collection and certain
lending products irrespective of business registration. Obtain a concrete
assessment of the proposed pawn-lending/customer messages; possession proof,
Udyam, Rokkad business verification and a template approval are not blanket
authorization. General phone verification can be designed independently while
borrower messaging stays gated.
[WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/).

The public developer-documentation fetches returned inaccessible/rate-limited
responses in this research; moved Meta Postman links also did not expose usable
current detail. That is not evidence that the user's Meta account is blocked.
The official onboarding guide, authentication overview and current policy support
the narrow findings cited above. Public self-service app approvals, coexistence,
actual sender/account permissions, new templates and any commercial provider
terms still require their own current acceptance. No exact new OTP price is claimed.

## Recommended order and decisions to select

1. Keep FW-033 login deferred as requested. Preserve the current dated platform
   setup rollout and separate subscription-worker work.
2. Review this three-number flow: collect the business number at Workspace
   creation, permit pending ordinary setup, and gate customer WhatsApp activation
   on the actual Workspace sender connection and recipient readiness.
3. Choose a general phone-verification channel/provider and its own small dated
   pilot/budget. Build customer contact evidence plus explicit consent; keep
   unverified records usable for ordinary authorised recordkeeping.
4. Implement controlled Workspace sender identity/readiness acceptance through
   the existing integration; evaluate public Embedded Signup only with current
   access/coexistence requirements confirmed.
5. Select a separately consented non-owner administrator/account-phone extension
   if needed. Prove possession without granting login or role changes.

Open product decisions: whether business phone proof must block Workspace
creation rather than just messaging; permitted shared/family contacts; optional
customer verification versus a universal creation gate; chosen SMS provider and
cost allocation; coexistence versus a separate sender; who may authorise and
finally accept a business connection; and the actual allowed customer-message
purposes. These are proposals for selection, not new runtime requirements.
