---
status: active
owner: project
updated: 2026-10-21
tags: [whatsapp, meta, ownership, setup, reference]
related:
  - ../plans/platform-whatsapp-sender-setup-20261014.md
  - ../adr/2026-10-14-platform-whatsapp-delivery-boundary.md
  - ../adr/2026-08-13-workspace-owned-whatsapp-cloud-integrations.md
---

# Rokkad WhatsApp setup: pieces, ownership and purpose

This is the maintained reference for the 17 October setup. The
[sender checkpoint](../plans/platform-whatsapp-sender-setup-20261014.md) retains
the chronological evidence. Exact Meta asset IDs, screenshots and encrypted
credentials remain in ignored private operational custody, rather than this file.

The 20 October local review initially retained these dated observations without a
fresh Meta or production readback. A subsequent read-only Meta check at 05:18 IST
on 20 October confirms setup-template approval, as recorded below; production
configuration is not rechecked or changed by that request. A further read-only
Meta billing inspection at 19:16 IST finds no payment method and an incomplete
billing profile; its unsaved form presents INR, while the saved summary has no
currency value. See the [billing readback](../plans/platform-whatsapp-jcl-pilot-controls-20261020.md#account-billing-readback-20-october-1916-ist).
After explicit owner approval, the profile is saved at 20:10 IST; the summary
now verifies the name/address and persisted INR currency. No payment method is
present. See the [approved save](../plans/platform-whatsapp-jcl-pilot-controls-20261020.md#approved-billing-profile-saved-20-october-2010-ist).
The 17 October derived pairing-fix image is now a
historical artifact; a later release must rebuild the integrated source and
revalidate its live baseline. See the
[review record](remaining-local-review-20261020.md).

## Current pieces

| Piece | Current choice | Purpose and boundary |
| --- | --- | --- |
| Human Facebook login | rajeshrathodh@gmail.com | Retained administrator login; completed developer registration and created Rokkad Platform. Its personal verification mobile is separate from the business sender. |
| Meta business portfolio | Rokkad | Owns the Rokkad Platform app and designated WhatsApp business account. Portfolio ownership is distinct from a human administrator's access. |
| Developer app | Rokkad Platform | WhatsApp-only Cloud API connection between Rokkad software and Meta; published for real callbacks. |
| App contact email | admin@rokkad.com | Operational contact for the app; the email alone does not identify a Facebook login or confer asset ownership. |
| WhatsApp business account (WABA) | Exact privately recorded Rokkad account containing sender ending 0839 | Holds the sender and submitted template. Several same-name accounts exist; select by verified IDs. |
| Platform sender | +91 7010870839, display name Rokkad | Rokkad-to-Workspace-owner communication. Last verified Connected; account Allowed. |
| Technical system user | Rokkad WA Runtime, Employee | Assigned Develop app and limited permissions on the exact sender's WABA. It is not a human administrator or a Workspace customer account. |
| Runtime API token | 60-day system-user token, encrypted private local custody | Approved WhatsApp management/messaging scopes. Not installed in production at this checkpoint; expiry/renewal must be managed before ongoing outbound operation. |
| Meta billing | Approved INR profile and INR 1,000 funded payment; INR 999.99 available rechecked 21 October | Owner declares not GST-registered. GST/TAN remain blank; Meta labels them optional, with no separate unregistered option. Reminder remains visible; no exemption or live-message acceptance is inferred. Funding does not raise the INR 10 planning budget or authorise sending. |
| Privacy maintenance and recovery | Protected workstation key, verified encrypted Drive copy and verified offline paper card with owner-confirmed sealed storage | Key-copy custody accepted on 20 October after owner-run recovery and separate ACL/hash verification. No key value displayed in chat/uploaded. Production role, decision-journal/latest-checkpoint custody and new-host recovery remain pending. |
| App secret and webhook verify token | Protected receive-only runtime configuration | Authenticate webhook signatures and Meta verification. Values must never enter source control, chat or screenshots. |
| Platform webhook | https://rokkad.com/app/integrations/whatsapp/webhook/ | Verified callback with only messages subscribed; processes authenticated pairing, opt-out and provider status evidence. |
| Owner's paired WhatsApp number | Masked in account preferences | Recipient of optional Rokkad messages; pairing proves control of that number, not legal identity or consent to every category. |
| Support contact | support@rokkad.com, monitored by the owner | Human support handoff. Ordinary WhatsApp chats are not mirrored into this mailbox or a shared inbox. |
| First pilot | Deployed JCL and its canonical owner | Paired contact and setup-only consent verified. Subscription/service choices remain off. |
| Setup template | rokkad_setup_help, en, UTILITY | Owner-requested setup guidance with Workspace name and authenticated setup URL. API read at 05:18 IST on 20 October confirms APPROVED with the unchanged submitted body and two parameters. No production template mapping is installed by this check. |

## How ownership was established

The original Facebook login, rajeshtheroadie@gmail.com, was used during initial
Rokkad portfolio/sender setup. App creation through that login could not finish
because password reauthentication was unavailable. The existing portfolio, sender
and submitted template were retained. The owner accepted a full-administrator
invitation through rajeshrathodh@gmail.com, then completed developer registration
and created Rokkad Platform through that newer login. The app is owned by Rokkad.

The 17 October live People view confirms the retained Gmail login as (you), Active,
Full access: Everything. A second original administrator appears as Rajesh Rathod,
with business email admin@rokkad.com, also Full access: Everything. The app view
likewise shows two full-access people and the limited system user. A business
contact email is not proof of the underlying Facebook login email.

The owner initially requested removal of the older login, then explicitly chose
to **keep the administrator entry for now** when shown the exact Meta record.
Removal is cancelled; no person, business, app, WABA, number, template or system
user was removed. The mapping from the retained admin@rokkad.com business entry
to the older Facebook login is unverified. Do not claim that
rajeshtheroadie@gmail.com has no association or access simply because the app was
created through the newer Gmail login. The verified facts are Rokkad portfolio
ownership, newer-login full access and the second full-access entry remaining.
Any later removal requires exact identity confirmation and fresh authorization.

## Communication purposes

| Sender and recipient | Purposes | Availability |
| --- | --- | --- |
| Rokkad number to Workspace owner | Requested setup guidance | First live outbound pilot still pending. |
| Rokkad number to Workspace owner | Trial confirmation, paid Rokkad subscription confirmation and trial-ending reminder | Implemented source paths; separate category consent, approved mappings and activation required. These are SaaS subscription messages. |
| Rokkad number to affected Workspace owners | Reviewed maintenance or incident notice | Separate service consent, affected-Workspace review, template and activation required. |
| Workspace business number to its own customers | Only individually permitted, approved business/customer use cases | Separate Workspace integration and real acceptance required. Not enabled by the platform-owner pilot. |
| Customer reply to a business number | Business-specific conversation/support | Shared inbox and general two-way chat are future work; callback authentication is not an inbox implementation. |

Receive-only production is active. Intent creation and dispatch are disabled; no
pilot message has been queued or sent. Pricing and a positive application budget
are recorded for planning. A dated activation window, billing readiness, adopted
retention/erasure policy and reviewed outbound setup remain required.
Template approval is now verified; exact approved mapping still needs reviewed
production configuration. The enrollment-refresh defect fix is committed locally;
the [old release candidate](whatsapp-pairing-refresh-release-20261017.md) remains
undeployed and must be rebuilt from current integrated source before any promotion.
The owner's decision to keep deployment on hold remains in effect.

## Recommended sender model

The [JCL pilot-controls proposal](../plans/platform-whatsapp-jcl-pilot-controls-20261020.md)
records verified INR list rates and the owner's 20 October approval of planning
limits: one attempt on one chosen day, 09:00–18:00 IST, with an INR 10 application
reservation budget. The owner agreed with the draft retention direction, including
backup exceptions; local removal/recovery implementation now has isolated verification.
No date is selected. Deployment and sending stay on hold, and retention policy
adoption awaits a verified erasure process.

The [removal and recovery design](../plans/platform-whatsapp-privacy-recovery-20261020.md)
now describes scoped personal-field minimisation, preserved source/capacity evidence
and independent decision replay with restored enrollment invalidated. The
[implementation record](platform-whatsapp-privacy-recovery-20261020.md) tracks local
checks and the accepted local ADR. Production custody/release remain pending and
no retention policy is adopted.

Keep Rokkad's number for platform-to-owner communication and configure each
independent Workspace business's own number for its customer communication. This
continues the existing accepted ownership boundary; this review does not activate
customer messaging or change application architecture.

| Consideration | One Rokkad number for every business | Rokkad number plus Workspace business numbers |
| --- | --- | --- |
| Initial onboarding | Fewer numbers to provision | Each business must connect/verify its sender and complete provider setup |
| Recipient trust | Customers see Rokkad even when dealing with a shop | Customers recognize the shop's identity |
| Replies | Must determine the intended shop; ambiguous when a customer uses several | Destination business number provides a clear routing key |
| Consent and STOP | Shared sender makes business-specific expectations and opt-out handling harder | Separate business consent and opt-out boundaries; platform consent remains separate |
| Operations at scale | Shared queue, support routing and cost allocation grow more complex | More integrations to maintain, but clear tenant routing, accountability and offboarding |
| Restrictions and outages | Sender problems affect all traffic sharing it | Reduces shared-sender exposure; app, portfolio, WABA and provider-wide problems can still affect multiple businesses |
| Cost | Fewer numbers does not establish lower total message charges | Business-level usage is easier to attribute; onboarding/support costs are higher |
| Fit with current code | Requires changing accepted platform/Workspace boundaries | Matches separate platform_whatsapp and Workspace Notify v2 responsibilities |

This is an engineering assessment, not a claim that each number receives fully
independent Meta quotas or that separate numbers guarantee account eligibility.
No platform-sender fallback is allowed when a Workspace integration is missing.
Historical ADR references to tenant schemas/hostnames must be interpreted through
the current [shared-schema control-plane contracts](../architecture/control-plane-contracts.md),
not copied into a new schema-based implementation.

For example, Rokkad sends a JCL owner a setup link; an eligible JCL customer
communication would come from JCL's own business number. Another shop uses its
own number even when the customer also deals with JCL.

Separate senders do not require creating a separate personal Facebook account or
custom app for every Workspace. A future provider onboarding flow can centralize
the software while retaining business-owned WABAs/numbers and scoped authorization.
Meta's [official Embedded Signup collection](https://www.postman.com/meta/whatsapp-business-platform/documentation/du6gzjv/embedded-signup)
describes onboarding business customers. App review, access and provider eligibility
must be verified before selecting that product path; current app publication alone
does not establish that access. Begin with controlled manual onboarding, then
evaluate Embedded Signup when repeated customer onboarding warrants it.

## Provider policy constraint

Current recovery/release readiness: Drive/paper key-copy custody is accepted.
An attended encrypted journal publisher and frozen local image are tested and
staged on 21 October; production storage/latest-receipt custody, migration 0005,
release approval and sending remain pending. The tool cannot infer the latest
decision from an older valid receipt. See the
[operator and candidate record](platform-whatsapp-privacy-recovery-20261020.md#attended-off-server-publication-prepared-on-21-october).

Meta's [Business Messaging Policy](https://whatsappbusiness.com/policy/), last
updated 23 September 2026 and checked 17 October, requires accurate business
identity, opt-in, respected opt-outs and approved initiated templates. It also
restricts specified financial uses, including debt collection. Separate phone
numbers do not make a prohibited use permissible. Borrower reminders, recovery
notices or other lending-related customer traffic need an exact permitted-use
assessment before implementation or provider submission; neither this recommendation
nor a Connected sender establishes approval. Rokkad's SaaS-owner setup/subscription
communication remains distinct from a shop's borrower communication.
