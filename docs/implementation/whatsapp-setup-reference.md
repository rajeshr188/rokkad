---
status: active
owner: project
updated: 2026-10-27
tags: [whatsapp, meta, ownership, setup, reference]
related:
  - ../plans/platform-whatsapp-sender-setup-20261014.md
  - ../adr/2026-10-14-platform-whatsapp-delivery-boundary.md
  - ../adr/2026-08-13-workspace-owned-whatsapp-cloud-integrations.md
---

# Rokkad WhatsApp setup: pieces, ownership and purpose

## JCL customer sender established in Meta, 27 October

The [connection-test implementation](workspace-whatsapp-acceptance-20261027.md)
now adds the business-number/identity and separately consented acceptance workflow
through PR32 as a code-only release. It is deployed but not configured for JCL yet.
Customer proof/consent/STOP is now staged in that candidate with an empty
Workspace challenge allowlist. General customer sending stays off; genuine Meta
authorization, permitted-use review and delivery acceptance remain.

JCL's dedicated business number ending **2536** has completed Meta phone
verification. The final messaging-account creation is owner-approved and, at
resumption, already complete. The newer WhatsApp Manager readback shows
**Connected**. This completes Meta account/number setup, not the Rokkad Workspace
integration or a customer-message acceptance test.

| Piece | Identity/current fact | Purpose |
|---|---|---|
| JCL business portfolio | J Champalal Pawn Brokers, `1304699488403826` | Owns JCL's assets; separate from the Rokkad portfolio |
| JCL legal business | J Champalal Pawn Broker (singular) | Exact owner-supplied legal name stored with the real Vellore shop contact details |
| JCL Facebook Page | [Public business contact Page](https://www.facebook.com/profile.php?id=61595632123474) | Accurate public business presence; this real URL is accepted and saved in Meta Business info |
| JCL messaging account / WABA | `1845603269778871`, Approved | Holds messaging templates/payment methods; no payment method or currency is configured |
| JCL WhatsApp presence asset | `1839207803762347` | Separate Business Suite asset; initial summary shows Pending |
| JCL Cloud phone-number ID | `1395719510295537`, latest Manager status Connected | Identifies the dedicated sender ending 2536 |
| JCL administrator | Rajesh Rathod; business contact rajeshrathodh@gmail.com | Current creator has full control; email confirmation remains pending at last inspection |
| JCL Rokkad connection | Not yet configured | Still needs scoped app authorization, encrypted credentials, explicit Workspace callback and identity/delivery acceptance |

JCL's business verification remains Unverified at last inspection; WABA Approved
and phone Connected do not replace that status or approve every customer use case.
No customer message, token, permission grant, payment or Rokkad runtime change is
made by this completion. Personal WhatsApp ending 6981 and Rokkad's platform
sender ending 0839 retain their existing separate purposes. Follow the
[current JCL acceptance checkpoint](../plans/workspace-whatsapp-cloud-integration-acceptance.md#created-account-and-sender-acceptance-checkpoint)
for the next work; do not restart completed portfolio/Page/phone creation.

### Rokkad app access to JCL's separately owned account

On 27 October Rokkad Platform's dashboard still offers **Become a Tech Provider**.
The opened dialog expressly covers serving other business portfolios, lists
business/access verification and App Review, and warns the identification cannot
be reversed. The owner approves and the final declaration is completed. Review
pages appear and confirm Rokkad business **Verified**. Separate access verification
is submitted with the owner's explicit approval on 27 October. Meta confirms
**Submitted / In review**, saying it will reach out within 5 days if more
information is needed. That is not a guaranteed approval time. The displayed
completion deadline is **26 December 2026**. Do not resubmit the accepted form.
App Review draft `29207549582208937` is **Not submitted**, with permission usage,
screen recordings/API tests, data handling and reviewer access still to complete.
Both WhatsApp permissions previously showed Ready for testing; production
cross-business approval is not established by the declaration.
This is the next authorization checkpoint for the existing shared app, not a
reason to move JCL into Rokkad's WABA or create a custom app per Workspace.
No token or partner permission is granted. Rokkad's platform callback remains
unchanged; the intended JCL callback is
`https://rokkad.com/w/jcl/notifications/webhooks/whatsapp/cloud/`, not yet configured
in Meta. See the [checkpoint](../plans/workspace-whatsapp-cloud-integration-acceptance.md#cross-business-app-authorization-checkpoint).

## Current production and next rollout, verified 26 October at 16:54 IST

The owner screens and scoped receipt workers are deployed on image `7719ee8ea815`.
Fresh read-only checks confirm exact source across all three readers, no pending
migrations and successful receipt services. The already approved and installed
setup window is **27-29 October, 09:00-18:00 IST**, JCL/JSK/Lakshmi only, at most
three cohort first attempts/day, two/contact and INR 10 reserved/day. The actual
timer first runs 27 October at 09:00 IST. Web has no outbound token; the separate
sender is installed. The 25 October staging hold is superseded by the separately
recorded 26 October approval and deployment.

JCL's genuine revision-9 pairing/setup choice remains current and Delivery 3 is
Read. JSK shares the valid owner pairing but needs its own setup opt-in; Lakshmi's
canonical owner still needs pairing and consent. No repeat JCL send is needed.
Subscription messaging is a separate draft PR, with no production activation.
See the [fresh status review](repository-rollout-status-20261026.md) and
[actual deployment](whatsapp-owner-release-deployment-20261026.md). Dated earlier
checkpoints below describe those earlier states, not current activation.

## Business verification versus Meta Verified, checked 26 October

Fresh authenticated Security Center inspection for portfolio 1758180855292885,
with **Setting up a WhatsApp Business account** selected, shows **Verified** and
**Originally verified on Oct 24, 2026**. Business verification remains accepted.

The separate Meta Verified page (`/latest/settings/mv4b`) is the badge/subscription
offering. It currently says this portfolio has no profiles and needs at least one
eligible profile to continue. This is not a rejection or pending status for the
completed business verification. No profile is added, subscription purchased or
verification application submitted by this read-only check. Asking about
verification changes no deployment or sending authority; the separate approved
rollout above remains current. Local evidence is in
`.tmp/whatsapp-meta-status-20261026/business-verification.png`.

## Accepted pilot checkpoint, 25 October

**The JCL setup-help pilot passed.** One fresh owner-approved native attempt at
11:09 IST is delivered at 11:09:49 and read at 11:09:52, with authenticated Meta
receipts. The owner confirms phone receipt and the JCL setup link. STOP at
11:11:42 pauses the contact and creates suppression while preserving Read history.
One INR 2.497100 reservation remains consumed under INR 10; the observed Utility
list-rate evidence is INR 0.115 before applicable invoice taxes, not settlement.
The old 22 October failure and its reservation remain unchanged.

Meta business verification, sender display name and the exact account are
approved; sender ending 0839 is Connected, the limit is 2,000 per rolling 24 hours,
and exact API health/template checks pass. The approved English Utility template
matches the reviewed body. The earlier 131042 error does not recur on this message;
its original cause is not inferred. No new registration, funding, token, permission,
app release or migration is performed by the successful test.

The retained administrator login remains rajeshrathodh@gmail.com, portfolio
ownership remains Rokkad and Rokkad WA Runtime retains its existing limited role.
After STOP pauses revision 7, the owner explicitly requests opt-in again and sends
a fresh supported pairing message. At 11:19:31 IST revision 8 is genuinely Verified;
suppression is removed and only JCL setup assistance is selected/current. General
dispatch remains off and the outbound token absent from permanent readers.
Opt-out recovery publication and independent owner-only Drive receipt custody are
current at journal sequence 4. No automatic/public rollout is activated. The
[completed pilot and next scope](../plans/whatsapp-launch-completion-20261024.md)
owns the exact acceptance, attended review dates and future bounded activation.

## Historical staging checkpoint, 25 October

The pairing usability improvement and a setup-only first-attempt queue are
implemented and tested. An isolated five-file candidate and separate static
volume are staged from the actual current production web image. Running services,
pairing/choices and sending flags remain unchanged. The proposed JCL-only
26 October window, one attempt/INR 10, awaits a dated decision and secure worker
activation. The owner subsequently chooses **Keep everything staged**; deployment
and all activation remain on hold, with no automatic start on 26 October. See the
[rollout record](whatsapp-setup-rollout-20261025.md).

## Historical launch checkpoint, 24 October

The integration and separate operator custody are now deployed; one real JCL setup
attempt on 22 October was API-accepted and then failed with authenticated error
131042 (billing/payment eligibility). It was not delivered. The exact account
still shows INR 999.99 funds on 24 October. Business info remains Unverified and
the developer account requires security confirmation. Verification and the last
pending display-name observation are separate from the proven delivery-error
classification; their causal relationship is unestablished. No extra payment or
retry is made. Follow the [focused completion plan](../plans/whatsapp-launch-completion-20261024.md)
and [actual pilot outcome](whatsapp-jcl-live-pilot-20261022.md).

The dated 17–21 October observations below are historical preparation checkpoints;
their undeployed/zero-attempt/operator-custody-pending statements are superseded by
the 22 October execution. Do not restart that completed setup or promote the old
image. General outbound sending remains off pending provider resolution and a
newly dated, explicitly authorized fresh-source pilot. Udyam may supply genuine
business-registration evidence, but Meta acceptance and payment eligibility must
be established separately.

Later in the same continuation, a fresh developer tab opens the existing live
Rokkad Platform dashboard successfully, with no required actions displayed. The
earlier security-confirmation screen is no longer reproduced in this session;
no password/code or security-setting change is performed. The owner confirms
Rajesh Rathod's sole proprietorship and an existing Udyam registration. The owner
identifies it as Rokkad and supplies the local certificate; read-only inspection
confirms that name, expected Vellore address terms and software service activity
62011. No identifiers, raw PDF or new copy are uploaded. A later fresh WhatsApp
verification view now shows In review, with about two business days estimated by
Meta. The agent did not submit that application and does not duplicate it. Billing
eligibility still needs resolution; no message is sent. The developer bug form
opens, but Next remains disabled for WhatsApp Business API > Messages, so no case
is claimed. See the focused plan for the current evidence and next acceptance gate.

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
| Platform sender | +91 7010870839, approved display name Rokkad | Rokkad-to-Workspace-owner communication. Verified Connected; exact account Approved and business Verified on 25 October. |
| Technical system user | Rokkad WA Runtime, Employee | Assigned Develop app and limited permissions on the exact sender's WABA. It is not a human administrator or a Workspace customer account. |
| Runtime API token | Existing 60-day system-user token, encrypted private local custody | Used transiently for the explicitly approved pilot through an encrypted handoff; absent from permanent production readers. Approved scopes unchanged; expiry/renewal still requires management before ongoing outbound operation. |
| Meta billing | Approved INR profile and INR 1,000 funded payment; INR 999.99 available in 25 October pre-pilot readback | Owner is not GST-registered; GST/TAN remain blank. The successful Utility message has INR 0.115 pre-tax rate evidence and one INR 2.497100 reservation under the INR 10 cap; no extra top-up or invoice/settlement assertion. |
| Privacy maintenance and recovery | Separate restricted production operator, protected key/config, encrypted R2 journal and owner-only independent Drive receipt | Initial key-copy custody remains accepted. Latest decision publication/readback and independent receipt hash/MAC/register custody pass at sequence 4 on 25 October. No key value is displayed/uploaded; full replacement-host bootstrap is a separate acceptance scope. |
| App secret and webhook verify token | Protected receive-only runtime configuration | Authenticate webhook signatures and Meta verification. Values must never enter source control, chat or screenshots. |
| Platform webhook | https://rokkad.com/app/integrations/whatsapp/webhook/ | Verified callback with only messages subscribed; processes authenticated pairing, opt-out and provider status evidence. |
| Owner's WhatsApp number | Masked in account preferences; currently Account paired | Revision 6 paired for the pilot, STOP paused revision 7, then owner-requested supported re-enrollment verifies revision 8 and removes suppression. Only JCL setup assistance is opted in; subscription/service remain off. |
| Support contact | support@rokkad.com, monitored by the owner | Human support handoff. Ordinary WhatsApp chats are not mirrored into this mailbox or a shared inbox. |
| First successful pilot | Deployed JCL and its canonical owner, 25 October | One message Delivered/Read, owner-opened setup link and real STOP verified. The first 22 October failed attempt remains in history. General sending and subscription/service categories remain off. |
| Setup template | rokkad_setup_help, en, UTILITY | Exact API read on 25 October confirms APPROVED and unchanged body/two parameters. Used only by the isolated approved pilot process; no permanent mapping/dispatch activation is claimed. |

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
