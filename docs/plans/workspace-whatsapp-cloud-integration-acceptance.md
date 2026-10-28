---
status: deployed-code-only
owner: notify-v2
updated: 2026-10-28
tags: [notify-v2, whatsapp, tenancy, readiness, acceptance]
related:
  - ../adr/2026-08-13-workspace-owned-whatsapp-cloud-integrations.md
  - ../adr/2026-08-14-whatsapp-cloud-api-only.md
  - ../archive/implementation/whatsapp-notifications-architecture-audit.md
---

# Workspace WhatsApp Cloud integration acceptance

The WhatsApp-only code is now deployed through PR32 with eight migrations.
JCL's scoped receive-only connection, approved static test template and prepaid
billing are verified. Two separately authorized single attempts are consumed and
held without delivery; the diagnostic response confirms Meta error10, missing
effective granular permission to send for JCL's WABA. Existing scopes/UI Messages
are present, while Tech Provider access remains In review and App Review is not
submitted. No broad grant or more sending is enabled. Complete the
[truthful Meta review pack](../implementation/whatsapp-meta-review-preparation-20261028.md)
and reconcile client authorization before another separately approved test.
Customer/test activation stays off. See the
[release record](../implementation/workspace-whatsapp-code-release-20261027.md).
Earlier candidate checkpoints below retain their historical context.

## Local implementation checkpoint

Branch `work/workspace-whatsapp-acceptance-20261027` now implements the
business-number/identity and controlled-test portion below. It passes the
70-test focused suite, followed by the additional latest-unknown regression and
two affected delivery reruns. All six migrations pass owner-settings rollback /
replay on a separate test DB. See the [implementation record](../implementation/workspace-whatsapp-acceptance-20261027.md)
and [decision](../adr/2026-10-27-workspace-whatsapp-acceptance.md).
The v1 test intentionally accepts only an approved utility template with a static
matching body and the initiating administrator's own current pairing. It creates
no customer/loan notice, sends only through a separately activated one-run worker
policy and never enables general customer traffic. A newer claimed unknown or
failed test supersedes older success for current readiness. Historical proof stays.

This candidate is not merged or deployed; no JCL production credential, access
grant, callback, message or activation is added. Customer channel challenge,
purpose-specific consent and STOP are now extracted in the same PR 32 continuation
without deferred SMS dependencies. The exact Workspace challenge allowlist defaults
empty, requires delivered connection acceptance and cannot enable customer sending.
The continuation has 43 focused tests passing, eight migrations replayed and 165
registered protected models. The broader 276-test regression suite passes;
application source `2cfb048c` is pushed and refreshed hosted CI is running. Actual Meta authorization, the genuine
JCL template/delivery exercise and truthful App Review evidence remain separate.

## First Workspace: JCL

The owner selects **JCL** for the first Workspace-to-customer onboarding on
27 October and subsequently chooses a **dedicated JCL business number**. The
earlier proposed personal number ending **6981** is no longer a shop-sender
candidate. It remains on regular WhatsApp Messenger with its existing Rokkad
owner pairing. Do not move or deregister that personal account, or restart the
superseded personal-number migration/coexistence investigation.

The owner supplies the dedicated Indian JCL number ending **2536** and states it
does not yet use WhatsApp. Number choice and reported registration state are now
resolved; do not ask for them again. This is not Meta verification or control
proof. The owner initially confirms no JCL portfolio and subsequently approves
creating **J Champalal Pawn Brokers**, now portfolio **1304699488403826**.
Do not recreate it. Do not add JCL's number to
Rokkad's existing platform WABA merely because that account is open or verified.
Keep full personal numbers out of repository documentation. Rokkad's platform
sender ending 0839 remains separate. No live connection or message is created.

Browser inspection initially fails on existing tabs. A fresh tab in the same
Chrome browser restores control. The owner supplies **rajeshrathodh@gmail.com**
and explicitly approves creating the portfolio and accepting Meta's Commercial
Terms (`call_8c813819ae574f27a6bfa57110c28667`). Creation and its matching summary
confirmation complete; optional social assets and extra people are skipped.
Business settings confirms J Champalal Pawn Brokers and the current Rajesh Rathod
administrator with Full access / Everything. Local proof:
`.tmp/whatsapp-jcl-customer-20261027/portfolio-created.png`.
The generic home page's missing Facebook Page/Instagram message does not prevent
direct Business settings access. Do not create a Page just to clear that notice.

Under this new portfolio, **WhatsApp accounts** shows none. The new-account
profile form is prepared with **J Champalal Pawn Brokers**, category
**Finance and Banking**. Initially Continue is disabled with a blank CAPTCHA
frame; the owner's later setup attempt reaches error **2655102**, asking for
business contact information. Fresh authenticated inspection confirms the error
and that the CAPTCHA is now visible but expired. The agent has not accepted new
WhatsApp/Cloud API terms; the owner's attempt is not evidence of final account
creation or terms state. No WABA, registered number, token, billing arrangement
or runtime connection is created. Tab `816827507` is retained for continuation.

The linked JCL Business info page initially confirms **No name / No address /
No phone / No website** and email **Pending confirmation**. The owner then
supplies exact legal name **J Champalal Pawn Broker** (singular) and the shop
address in Vellore, Tamil Nadu, India, PIN 632001. It differs from Rokkad's
address. The owner confirms **no website and no public social Page**.

The **Edit business details** form in retained tab `816827516` is filled with
that legal name, exact supplied shop address, India and the dedicated phone.
Website and tax ID remain blank. All other validation messages clear, but
**Save stays disabled with a website validation error**. No contact details are
saved. Local proof:
`.tmp/whatsapp-jcl-customer-20261027/business-details-draft.png`.

[AWS's official embedded-signup documentation](https://docs.aws.amazon.com/social-messaging/latest/userguide/getting-started-whatsapp.html)
explicitly permits a business social-profile URL for its Meta signup flow.
This is evidence of an alternative to investigate, not proof that this separate
Business info form will accept one, and not a decision to adopt AWS messaging.
Meta search did not produce a directly accessible primary statement establishing
acceptance in the current form. Do not guarantee acceptance or enter a dummy URL.

A genuine Facebook Page draft is prepared in retained tab `816827522` with the
exact singular legal name, **Pawn Shop** category and this short bio (full phone
visible only in the reviewable draft): the business name, RN Palayam, Vellore,
Tamil Nadu and business-enquiry phone ending 2536. Create Page is enabled, not
clicked. Local proof:
`.tmp/whatsapp-jcl-customer-20261027/facebook-page-draft.png`.
The owner subsequently approves public Page creation/Pages Policies and saving
the prepared business details (`call_5d2b07a23b7c47418f23ae503c503c01`). At
resumption the draft tab already displays **Success! You've created J Champalal
Pawn Broker**. No duplicate creation is attempted. Setup finishes with the
approved street address, Vellore, PIN 632001 and Indian business phone. No hours
are invented; the no-hours option is chosen. Public email/website stay blank.
Optional artwork, WhatsApp app linking, invitations and marketing opt-in are
skipped/left off. There are no published posts or lending offers.

Actual public Page URL:
**https://www.facebook.com/profile.php?id=61595632123474**. Its visible business
asset references use **1478554681997778**; do not confuse these Page identifiers
with a WABA or WhatsApp phone ID. Facebook switches into the new Page during
its normal setup flow. Later asset assignment, if needed, must be scoped to JCL.
Local proof: `.tmp/whatsapp-jcl-customer-20261027/facebook-page-created.png`.

The actual URL clears the Business info website validation, enables Save and is
saved under the owner's approval. Meta confirms **Changes saved** and displays
the exact singular legal name, supplied shop address, India, business phone and
the real Page URL. Tax ID remains blank. Email is still Pending confirmation;
business verification still Unverified. This verifies contact-profile save only,
not full verification, WhatsApp onboarding or permission for every message use.
Local proof: `.tmp/whatsapp-jcl-customer-20261027/business-details-saved.png`.

The separate WhatsApp profile draft is aligned to the singular legal name and
actual Page URL, retaining Finance and Banking and Asia/Kolkata. The owner then
explicitly approves the separate WhatsApp Platform/Cloud API terms and retry
(`call_a41b91ba3d8a4ec39774e83725bde1c0`). At resumption the UI has already
advanced to **Choose the number you would like to use**, with Details completed;
the agent does not repeat the completed terms/detail step.

**Add a new number** is selected, India +91 and the dedicated number are entered,
with Text message selected. An attempted Continue action finds the button already
gone; the fresh state is **Verify your phone number**, explicitly confirming
that Meta sent a six-digit code to the correct number ending 2536. Do not claim
that failed locator click itself triggered SMS. The earlier contact-detail error
is no longer blocking this step. The code fields are empty at initial observation;
the owner is handed tab `816827507` to enter the code directly and click Next.
The owner subsequently reports success. Fresh UI confirms **Details completed /
Phone number completed / Phone verification completed**, with final messaging
account creation pending. No code is read/stored and no resend occurs.

The final **Create a new Messaging account** form is prepared with exact singular
account name **J Champalal Pawn Broker**, time zone **Asia/Kolkata (GMT+05:30)**.
It explains that the account manages templates/payment methods. Finish accepts
**WhatsApp Terms for WhatsApp Business Platform** plus the Cloud API Terms; the
first link is a WhatsApp legal agreement, distinct from the Meta-branded platform
terms link on the earlier Details step. The owner approves Finish and these terms
(`call_9ad53140896744b2912f2cb2cec18e1f`). At resumption account creation is already
complete; do not click Finish or create a duplicate. Do not repeat phone verification.

### Created account and sender acceptance checkpoint

Authenticated UI readback establishes these separate facts:

| Piece | Actual identity/state | Meaning |
|---|---|---|
| Owning business portfolio | J Champalal Pawn Brokers / `1304699488403826` | JCL business ownership, separate from Rokkad |
| Messaging account / WABA | J Champalal Pawn Broker / `1845603269778871`, Approved | Created account for templates/payment methods; not a per-template approval or proof of message delivery |
| WhatsApp presence asset | `1839207803762347` | Business Suite's phone-associated asset; earlier summary says Pending |
| WhatsApp Manager phone ID | `1395719510295537` | Explicit phone-number ID shown beside the dedicated Indian number ending 2536 |
| Latest Manager sender status | Connected | Newer phone-list observation; not application delivery acceptance |
| Messaging account billing | No payment method / no currency / no address on that summary | No billing profile or funded sending is established; saved portfolio contact details remain distinct |
| Business verification / profile email | Unverified / Pending confirmation at last inspection | Distinct from approved WABA and verified phone |
| Rokkad JCL integration | Not configured at the earlier read-only inventory; no setting changed here | API authorization, callback setup, current identity check and controlled acceptance remain |

The presence summary's Pending observation and later Manager Connected observation
are retained without inferring that every Meta surface has synchronized. Do not
mislabel a presence asset/Page identifier as the WABA or Cloud phone ID. No new
API token, app permission, payment, template or customer message is created.
Actual app authorization and any Workspace callback override must be checked
before configuring JCL; app publication and an owned Connected number alone do
not grant cross-business access. Controlled manual onboarding is the current path;
do not assume a separate custom app or personal Facebook login is required per
Workspace. Embedded Signup remains a separately evaluated future path.

Evidence in `.tmp/whatsapp-jcl-customer-20261027/`: `messaging-account-created.png`,
`phone-id.png` and `phone-connected.png`. Manager tab `816827528` and the account
settings tab are retained as deliverables. Customer sending stays off.
Earlier preparation proof:
`.tmp/whatsapp-jcl-customer-20261027/whatsapp-retry-ready.png`.

Do not reuse Rokkad's address/site/tax IDs or change security settings. After
actual contact-profile save, retry setup without promising full business
verification or use-case eligibility. Error 2655102 itself does not establish a
lending-policy rejection. WhatsApp preparation proof remains
`.tmp/whatsapp-jcl-customer-20261027/whatsapp-profile-prepared.png`.

A production inventory at **05:28 IST on 27 October** uses the restricted runtime
role, an explicit JCL RLS context and a read-only transaction. JCL is active,
Workspace ID 1 / slug `jcl`, with **no Workspace integration**, no active WhatsApp
templates, no WhatsApp jobs and no authenticated Workspace status receipts.
These are separate from its working platform-to-owner enrollment and history.
No credentials are decrypted or printed; no production data is changed.

The current application stores encrypted Workspace credentials and authenticates
scoped callbacks, but has no persisted sender identity/configuration-revision or
controlled acceptance-run evidence. Its existing configuration/reconciliation
readiness result is not proof of successful sender acceptance. The retained
PR 28 candidate contains identity readback and revision guards; it does not
complete the controlled send/delivered acceptance workflow described below.

Proceed with the WhatsApp-only extraction and acceptance implementation while
JCL's WhatsApp account setup is pending. Before configuring live assets,
establish the selected number's current WhatsApp registration/account ownership.
The owner's personal paired number ending 6981 is now distinct from the proposed
shop sender and may be considered for bounded acceptance after current proof and
explicit test consent are checked. Existing setup/subscription choices alone do
not grant this test consent. Before
any bounded acceptance send, prepare the exact Workspace sender, template,
initiating administrator's own paired recipient, consent and applicable
permitted-use review. Ordinary JCL setup continues in the meantime. SMS remains
deferred; neither an owner opt-in nor a platform template proves customer consent
or approves the shop's use case.

### Customer use-case review

On 27 October the [official WhatsApp Business Messaging Policy](https://business.whatsapp.com/policy)
shows an update date of 23 September 2026. Section 4 expressly restricts debt
collection and specified lending categories, and says local licences or business
registrations do not override those restrictions. It does not establish a blanket
decision about every pawn-business activity. Review the actual business and exact
proposed message purpose before customer activation; do not assume existing Loans
risk/collection/auction notices qualify because they are transactional or because
a template is approved. Do not relabel collection content to avoid the restriction.
This is a customer-scope acceptance gate, not a reason to repeat the completed
Rokkad platform-to-owner setup or legal-registration work.

### Cross-business app authorization checkpoint

Authenticated inspection of **Rokkad Platform / 29073144055649491** on 27 October
finds both `whatsapp_business_management` and `whatsapp_business_messaging` at
**Ready for testing**. This does not establish Advanced Access or cross-business
production eligibility. The direct Tech Provider onboarding panel renders blank.
The dashboard's **Become a Tech Provider** link opens a concrete confirmation:

- It is for apps providing services using data owned by other business portfolios.
- It lists business verification, access verification and App Review, including
  data usage, handling and protection questions.
- It states that Tech Provider identification **cannot be reversed**.

The owner approves the exact declaration
(`call_1021c3fa0ae64c74b080e689dfce38c7`). The final **Yes, I'm a Tech Provider**
button is clicked once. Fresh UI removes the enrollment card and exposes Review /
Verification / App Review. Declaration is COMPLETE; do not repeat it. The new
Verification page confirms owning portfolio **Rokkad / 1758180855292885 Verified**.
This does not complete the distinct access-verification or App Review processes.

Access-verification **View details** opens
`https://developers.facebook.com/1758180855292885/access-verification/` in a new
tab. Meta states completion is required by **26 December 2026** to avoid
restrictions to the app. Start verification opens an automatically saved draft:

| Field | Prepared answer |
|---|---|
| Business model | SaaS Platform only |
| Multiple business portfolios | Yes |
| Portfolio IDs | Rokkad `1758180855292885`, JCL `1304699488403826` |
| Website | https://rokkad.com/ |
| Submission status | Owner-approved submission completed 27 October; Meta confirms Submitted / In review |

Exact prepared service explanation:

> Rokkad is cloud software for pawn-lending businesses, operated by Rajesh Rathod.
> Clients use separate Workspaces to manage customers, loans and collateral. We
> are adding a WhatsApp connection using each client's own business account and
> dedicated number. With the client's authorization, Rokkad will use WhatsApp
> account and phone identifiers, message templates, incoming messages and delivery
> statuses to configure the connection, send consented messages allowed by WhatsApp
> policy, process channel verification and opt-outs, and show delivery results to
> authorized staff. Client-to-customer sending is not active yet; J Champalal Pawn
> Broker is the first onboarding pilot. Rokkad's separate platform number currently
> sends opted-in setup and subscription updates to Workspace owners.

The owner explicitly approves the prepared form
(`call_aca413cd6c754e45bb25b0ae69dbbaf7`). A fresh snapshot confirms the exact
answers above, then **Submit verification** is clicked once. Meta confirms
**Submitted / In review** and states it will reach out within 5 days if more
information is needed. This is not a guaranteed approval time or a Verified result.
Do not resubmit while this submission is in review. Local proof:
`.tmp/whatsapp-jcl-customer-20261027/access-verification-submitted.png`.

The live public home page describes pawn-lending software and its linked privacy
page identifies Rajesh Rathod as operator. This checks the genuine service URL;
it does not guarantee Meta will accept the website or proposed use. Do not imply
all lending notifications are permitted. Existing policy/use-case gates remain.

App Review opens draft **29207549582208937**, **Not submitted**, with
`whatsapp_business_messaging`, `public_profile`, `whatsapp_business_management`.
The full checklist includes verification, app settings, allowed usage, data
handling and reviewer instructions. Each WhatsApp permission requires its usage
description, end-to-end screencast, API test calls and allowed-usage agreement;
public_profile also requires an allowed-usage agreement. None of these agreements
or the final review submission is completed here. Do not remove permissions merely
to hide an incomplete demonstration. Meta states it reviews existing access/settings
as well as new requests, and submitted reviews cannot be edited/cancelled in review.
Complete implemented-flow evidence and truthful data-handling answers first.

Evidence in `.tmp/whatsapp-jcl-customer-20261027/`:
`tech-provider-confirmation.png` (earlier approval checkpoint),
`tech-provider-verification.png`, `access-verification-draft.png`,
`access-verification-submitted.png`,
`app-review-requirements.png`. Access form tab `816827534` and app review tab
`816827531` are retained for continuation. No new API secret or permissions grant.
Do not share JCL's assets with the existing runtime, mint a token, or infer a
manual partner grant bypasses the displayed review requirements. Prepare truthful
answers/evidence from implemented flows, and submit only a concrete reviewable
application after specific approval. Existing Rokkad business
verification is already established separately; do not restart it without a new
actual requirement. Embedded Signup implementation remains separately scoped.

The intended Workspace callback is
`https://rokkad.com/w/jcl/notifications/webhooks/whatsapp/cloud/`.
Meta's [official callback-override API reference](https://www.postman.com/meta/whatsapp-business-platform/request/l6a09ow/override-callback-url)
identifies a WABA-specific `POST /{Assigned-WABA-ID}/subscribed_apps` operation.
This establishes an available operation, not that JCL is subscribed, authorized,
or that the current protected callback can be enabled safely. Verify exact current
parameters and authorization before any mutation. Preserve the app-global Rokkad
platform callback; do not replace it with JCL's URL. No API write is made here.

## Implementation scope

The owner resumes WhatsApp workflows first on 26 October; SMS/MSG91 is deferred
as [FW-034](future-work.md#fw-034-sms-phone-verification-and-msg91-onboarding).
This Workspace-sender acceptance follows the platform subscription/service work
in the [current sequence](whatsapp-workflow-completion-20261026.md). This is a
reconciled implementation plan, not a completed integration or sending authority.
The historical schema-routing wording below is superseded by the current
[shared-schema control-plane contract](../architecture/control-plane-contracts.md).

Each Workspace uses its own business sender and encrypted integration. The
Rokkad sender remains exclusively for Rokkad-to-owner communication. General
phone/SMS verification is not required to build channel-specific WhatsApp proof;
retain the separate administrator personal number and explicit customer choice.
Extract the WhatsApp-specific PR 28 work rather than deploying its deferred SMS
flow as a dependency. Never infer readiness from saved credentials or number proof.

## Goal

Give each Workspace Owner/Admin a controlled way to prove that the workspace's
saved Meta integration can send and receive authenticated evidence. Saving or
enabling credentials alone must not mean operational readiness.

## Scope

Add an explicit **Test integration** workflow to the existing workspace
WhatsApp setup page:

1. Re-read and decrypt the active workspace integration.
2. Ask Meta for the configured phone-number identity using the saved token.
3. Require the returned phone-number ID to equal the saved workspace value.
4. Show the explicit Workspace HTTPS callback URL and webhook verification state.
5. Require an active Notify WhatsApp template carrying an approved Meta template
   name and language.
6. Let Owner/Admin select an explicit test recipient and preview the exact
   approved template payload.
7. Require confirmation before creating one test event/job.
8. Submit through the ordinary Notify v2 WhatsApp dispatch boundary.
9. Wait for an HMAC-authenticated, phone-ID-matched Meta callback.
10. Mark the test accepted only after the same provider message ID reaches
    authenticated `delivered` or `read` evidence.

The test must not create a PawnLoan notice, resolve a risk alert, contact a
borrower implicitly, or enable automatic communication.

## State and evidence

Keep acceptance evidence separate from mutable credentials. Add the smallest
directly Workspace-owned test-run record containing:

- workspace integration identity and non-secret configuration version;
- initiating actor and timestamps;
- selected test recipient snapshot;
- template ID, version, Meta name, language, and frozen provider payload;
- linked Notify event/job and provider message ID;
- submission result and sanitized provider diagnostic;
- matched authenticated receipt and final status;
- accepted/failed/expired outcome.

Editing the phone-number ID, access token, app secret, API version, or enabled
state invalidates prior readiness. Historical test evidence remains immutable.
Secret values and authorization headers must never enter the database evidence,
logs, messages, templates, or error pages.

## Readiness rules

The workspace is operationally ready only when all are true:

- the Workspace integration exists and is enabled;
- the deployment encryption key can decrypt every required secret;
- Meta authentication succeeds;
- Meta confirms the configured phone-number identity;
- the explicit Workspace callback has passed verification;
- a controlled template test was submitted successfully;
- an authenticated callback for that exact provider message reached
  `delivered` or `read`;
- no credential or identity change occurred after the accepted test.

The existing readiness command and UI must report each blocker individually.
Network failures remain retryable failures; they must never be treated as
successful acceptance.

## Permissions and tenant isolation

- Owner/Admin/platform admin may run the test.
- Members may see only the resulting ready/blocked status if their existing
  Notify permissions allow it.
- Every lookup begins from validated `request.workspace` and matching
  `workspace_context(workspace.id)`; forced RLS applies under the restricted role.
- Cross-workspace integration, template, job, receipt, and test-run identifiers
  fail tenant-safe.
- The callback resolves an explicit Workspace-bearing route/domain through the
  accepted resolver before decrypting its integration. It validates Meta HMAC and
  that integration's exact phone ID. No schema switching, profile fallback, global
  credential fallback or RLS bypass is permitted.
- A new acceptance table needs direct non-null Workspace ownership, forced RLS,
  registry coverage, composite parent guards and restricted-role isolation tests.

## KISS workflow

Use ordinary Django forms, server-rendered responses, and the existing Notify
dispatch and receipt services. Do not add a provider abstraction, background
workflow engine, polling framework, automatic retries, or PawnLoan-specific
test path. A normal page refresh may display callback progress in v1.

## Test plan

- Owner/Admin access succeeds; Member mutation is forbidden.
- Secrets remain encrypted and absent from responses, logs, and evidence.
- Meta authentication and phone-ID mismatch fail closed.
- Disabled, missing, undecryptable, or changed integration fails closed.
- Missing/unapproved template and invalid recipient block before job creation.
- Double confirmation creates one test event/job.
- Unsigned, wrong-secret, wrong-tenant, and wrong-phone callbacks are rejected.
- Replayed callbacks do not duplicate evidence or transitions.
- Only a matching authenticated `delivered` or `read` receipt grants acceptance.
- Credential or identity edits invalidate readiness without deleting history.
- `check_whatsapp_cloud_readiness --fail-on-blocker` reflects the accepted test.
- Owner-settings migration replay, Django checks, focused tests, restricted-role
  adversarial RLS and migration drift pass. No tenant-schema migrations are used.

## Explicitly deferred

- Automatic PawnLoan borrower communication.
- Channel fallback.
- Bulk messaging.
- Free-text WhatsApp messages.
- Automatic template creation or Meta business onboarding.
- Embedded OAuth/business-login onboarding.
- Master-key rotation tooling.

## Implementation defaults for the next slice

1. Use the initiating Owner/Admin's own explicitly paired WhatsApp number for the
   bounded acceptance message. Confirm channel control and test consent; do not
   allow arbitrary customer numbers as test recipients. Workspace sender ownership,
   administrator personal proof and customer channel proof remain separate.
2. Configuration/number/subject changes invalidate proof, including change-back.
   Keep historical evidence. Perform a fresh bounded identity GET before an
   acceptance send; do not invent an arbitrary permanent readiness promise.
3. Exact authenticated `delivered` is sufficient for transport acceptance. `read`
   is additional evidence, not a prerequisite dependent on recipient settings.
4. Begin with one explicit synchronous read-only identity-check POST using bounded
   timeouts and no retry. The GET page only displays saved status and never calls
   Meta or sends. Send confirmation uses the ordinary durable Notify boundary.
5. Owner/Admin with current target edit permission may configure and accept; a
   platform override still needs explicit Workspace resolution, RLS and audit.

These choices reuse the accepted ownership and delivery contracts and avoid a
provider framework, automatic messaging or a mandatory SMS onboarding step.
External business assets, allowed use cases and approved customer templates still
need their own actual acceptance; platform template approval does not transfer.

## Restart point and source inventory

Inspect the current shared-schema files before implementing:

- `apps/tenant_apps/notify_v2/services/whatsapp_integration.py` stores/decrypts the
  scoped write-only credentials; missing secrets fail closed.
- `services/whatsapp_readiness.py` currently assesses configuration and callback
  reconciliation only. It has no accepted identity/test-run evidence yet; refine
  status truth before presenting operational readiness.
- `views.whatsapp_cloud_integration_setup` is already Owner/Admin scoped; the
  callback is `workspace_notify:notify_v2_whatsapp_cloud_webhook` with an explicit
  Workspace slug. It validates HMAC and phone ID before processing status evidence.
- Draft PR 28 contains business-number fields/configuration revisions and customer
  WhatsApp challenge/choice/STOP work mixed with SMS. Preserve its accepted source,
  extract only the required WhatsApp slice and recheck migration dependencies.

Implement identity verification and immutable acceptance evidence before adding
the send-test button. Tests use fictional identities and mocked transport until
one separately scoped real sender/recipient/template acceptance is ready.
