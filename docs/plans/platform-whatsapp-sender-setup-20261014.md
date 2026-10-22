---
status: owner-consented-outbound-pending
owner: project
updated: 2026-10-20
tags: [plan, whatsapp, pilot, sender]
---

# JCL platform WhatsApp sender and template setup

## 20 October template approval checkpoint

A read-only Meta API request at 05:18 IST (19 October 23:48 UTC) confirms the exact
existing rokkad_setup_help template is APPROVED, language en, category UTILITY.
The submitted body is unchanged, with Workspace name and setup URL as its two
body parameters; no header, footer or button is added. Private proof is retained
in meta-template-latest.json under the ignored onboarding directory. This approval
does not install a production mapping, enable outbound delivery or prove receipt.

The owner's deployment hold remains in effect. The 17 October derived image is
historical after later Rokkad releases; a future promotion requires a fresh build
from current integrated source and baseline/readiness verification. Dated pricing,
agreed spend cap, adopted retention/erasure policy, reviewed outbound configuration
and the real single-owner JCL send/receipt/STOP checks remain pending.

The maintained [setup pieces, ownership and purpose reference](../implementation/whatsapp-setup-reference.md)
summarizes this chronology and the recommended platform/Workspace sender split.

The observations below are dated 17 October. The 20 October local review does
not refresh provider/production state or activate the pilot. The old staged
pairing-fix image requires rebuilding from current integrated source before a
later release; retain its preparation evidence without promoting its old inputs.
See the [reconciliation record](../implementation/remaining-local-review-20261020.md).

The owner selected JCL for the first setup-guidance pilot and will monitor
support@rokkad.com. The sender is Connected; receive-only runtime configuration,
Meta callback and exact account/app subscription are verified. The app is published
for receive-only callbacks. After the refresh defect described below, a fresh owner
request is confirmed paired through server audit and a safe GET. The owner's
setup-only consent is verified against that same enrollment; the local replay
fix passes tests and awaits release. The setup template API
reports PENDING, en, UTILITY. A restricted READ ONLY
production metadata check confirms deployed JCL (Workspace 1, owner 1) matches the
privately supplied owner account and is active. The local JCL copy differs; do not
substitute local IDs or change ownership to match the pilot. The personal email is
not repeated here. At the 14 October check, production had neither the
platform_whatsapp app nor its tables. The separate 15 October combined release
has since deployed the app and four migrations, with WhatsApp still disabled;
see the [release record](../implementation/reviewed-production-release-20261015.md).
The later receive-only configuration checkpoint below records its separately
approved runtime activation; outbound creation and sending remain disabled.

## 17 October sender-number checkpoint

### Business contact details saved; sender verified and Connected

Meta error 2655102 previously required business contact information; the separate
Rokkad portfolio's legal name, address, phone and website were blank. The owner
now supplies the legal name Rokkad and actual business address. These details,
India, the designated phone and https://rokkad.com/ are saved in Meta. The UI shows
Changes saved and the saved field readback matches the supplied facts. Full
contact details and screenshots remain only in ignored private evidence. Optional
Tax ID is blank; no identity facts were copied from the older pawn-broker portfolio.

Business verification remains Unverified and admin@rokkad.com still shows Pending
confirmation. The owner explicitly authorizes accepting the displayed WhatsApp
Business and Cloud API hosting terms and retrying. After a CAPTCHA expiry, the
owner completes the security step directly; the live form advances to Phone number
before the agent's next action. The earlier contact-information error no longer
blocks this attempt; this is not broader provider or business-verification acceptance.

The designated number ending 0839 is entered with India +91 and SMS selected.
Continue returns Verify your mobile number, Code sent, and a six-digit code-entry
form naming the intended number. The owner enters the SMS code directly in Meta
and reports success; no code is handled in chat or retained. Live readback confirms
the created WhatsApp Business account is owned by Rokkad, has account status Allowed,
and lists the designated number with display name Rokkad and status Connected.
Business verification remains Unverified and no payment method is configured.

Two same-name Rokkad account rows are visible. A later read-only check confirms
the second account has no phone numbers. The selected account containing the
intended Connected number is identified by exact ID privately; the second account
is left intact. Neither account is deleted or reassigned. The selected account's
phone-number API ID is read directly from the phone Settings panel, rather than
inferred from an advertising link. The selected account and phone proof are in ignored
.tmp/whatsapp-onboarding-20261017, including rokkad-sender-connected.png.

Sender onboarding is now established at the Meta UI level. App/API association,
webhook/publication readiness, approved template, credentials
and production pilot acceptance remain separate setup work. No outbound pilot
message is sent. Production flags, runtime sender settings, credentials and
application code are unchanged.

### API/app preparation and submitted setup template

The separate Rokkad portfolio currently shows No apps added. A dedicated app draft
named Rokkad Platform uses admin@rokkad.com, the Rokkad portfolio and only the
Connect with customers through WhatsApp use case. The owner explicitly approves
Create app and its displayed Meta Platform Terms/Developer Policies. Clicking it
opens Meta's password reauthentication dialog; the owner is asked to complete it
directly. App creation/association is not yet confirmed. No older restricted
portfolio's app or credentials are transferred or reused.

After the owner reports the dashboard is open, the live tab instead shows Facebook
and the developer app inventory still lists only the older app under the pawn-broker
portfolio. The approved Rokkad Platform form is restored with the same contact,
business and WhatsApp-only use case. Create app again opens password confirmation.
The owner reports that confirmation failed; no detailed error is exposed in the
dialog text, so the error text is requested without any password/code. Do not
assume the dedicated app exists or keep submitting password attempts. Successful
owner authentication remains the next gate; credentials, account grants and webhook
configuration cannot be claimed complete.

A subsequent owner report of successful login is confirmed by authenticated
access to the older app's developer dashboard. The app inventory still contains
only that older app. Resuming the same approved Rokkad Platform creation again
requires a separate password confirmation at Create app, despite the active login.
That exact popup is retained for the owner; login alone is not creation success.
A refreshed template list still shows Under review and zero sent/opened messages.
The owner then confirms that Facebook password recovery is needed. The official
recovery link from Meta's confirmation dialog is opened and shows masked email,
WhatsApp and SMS recovery choices. The owner must choose an accessible method and
complete recovery directly; no code is requested by the agent and no password
reset is performed. The recovery and app-creation tabs are retained for handoff.

The owner separately approves submission of rokkad_setup_help for utility-category
review. It is submitted under the account containing the verified sender. The
template list confirms the exact candidate body below, English and In review,
with zero sent/opened messages. The exact template ID is retained privately.
Two positional body variables preserve the adapter's Workspace-name/setup-URL
order. No header, footer, media or buttons are added; fictional samples are used.
The API locale code and final provider category/approval must be read back before
creating an approved runtime mapping. Submission is not approval or a pilot send.

A read-only HTTPS GET to the exact production callback
https://rokkad.com/app/integrations/whatsapp/webhook/ returns JSON HTTP 503 without
a redirect, consistent with the existing disabled inbound gate. This is not a
successful Meta challenge/subscription. Production configuration is unchanged;
app secret, verify token, access token, subscription, supported API version and
publication checks remain pending. No persistent credential is generated.
The private api-setup-checkpoint.json and setup-template-in-review.png record this
checkpoint in .tmp/whatsapp-onboarding-20261017.
The private staged-runtime-inputs.json records the verified account/phone IDs,
canonical origin and callback, with all three activation flags explicitly false.
It is not applied to production, contains no credentials, and leaves the approved
template mapping unset while review/API-locale confirmation remain pending.

### Replacement login accepted; developer onboarding pending

The owner requests continuing through a newly created Facebook login instead of
recovering the earlier password. The chosen route is to retain the existing
Rokkad portfolio, verified number and submitted template, add the account the owner
intends to retain, then create the dedicated app through that login. Starting a
separate portfolio would require separately establishing the number-transfer path;
no number is detached or deleted as part of this preparation.

The existing logged-in administrator still has Full access: Everything and can
open Invite people. An invitation to the supplied replacement email is prepared
through the final review, with Full access: Everything to the portfolio and all
four WhatsApp assets now displayed by Meta. This grant includes administration of
people/assets and portfolio deletion. An earlier ambiguous acknowledgement is
rejected by automatic approval review and causes no send. The owner then explicitly
replies Yes, grant full administrator access to the concrete invitation question.
After this approval, Meta confirms Invitation sent; the supplied replacement email
is listed as Invited and Full access: Everything. The invitation expires in 30 days.
The owner accepts it through a separate Incognito session after explaining that
the regular browser remains signed into the older account. A refreshed People
list now shows the replacement's profile name, supplied email and Full access:
Everything, with no Invited status. Its activity field reads No activity/Inactive;
do not interpret that as developer eligibility or API readiness.

Initially only the regular Chrome Person 1 session is available for automation; the new
account's Incognito session is not visible in the connected tab inventory. The
owner is asked to open https://developers.facebook.com/apps/ in that same
Incognito session and identify developer registration, My Apps/Create App, or an
error. Do not resume app creation through the old account merely because it is
the controllable session. The owner subsequently signs the replacement account
into normal Chrome and asks the agent to take over. Refreshed People readback
explicitly labels the replacement email/profile as (you), Active and Full access:
Everything. Accounts Center also identifies the intended replacement account.

Developer registration opens for that account. The owner explicitly authorizes
Continue and the displayed Meta Platform Terms/Developer Policies; the Register
stage completes and Verify account requires a mobile number. The owner separately
authorizes using the designated number ending 0839 for developer verification,
saving it to the new Facebook profile and requesting SMS, including Meta's stated
login/notification/personalization use. This profile use is additional to the
previous WhatsApp-sender designation; it is not inferred from the earlier consent.

The direct developer SMS request is blocked: Meta requires adding the number in
Accounts Center first. In the intended account's Contact info, the same approved
India +91 number is submitted through Add mobile number. Meta then displays an
Authenticity Verification popup and confirms an email code has been sent to the
replacement Gmail address. The owner must enter that code directly in Meta.
No developer SMS receipt, completed profile-number addition or developer account
verification is yet established. Contact info/About you and app creation remain
pending. No auth code is handled in chat or retained. New-account developer
eligibility remains unverified.

The owner then chooses separation: use a personal mobile for the Facebook account
and developer registration, and retain 0839 for Rokkad WhatsApp. This supersedes
the earlier proposed 0839 profile addition. The owner reports adding the personal
number directly. A fresh Accounts Center readback lists that saved personal
number (masked ending only retained in private operational evidence). Refreshing
the old pending form does not complete its earlier 0839/email-code draft.
Developer registration is resumed with the saved personal number. Meta confirms
a six-digit code was sent to that number and presents Continue by entering
verification code. The owner must enter it directly in Meta and click Continue;
Contact info/About you and developer/app completion remain unconfirmed. No code
is handled or retained by the agent.

After the owner enters the personal-mobile code directly, Meta shows Verify
account and Contact info completed. About you is the remaining registration step.
Owner/founder is selected from the offered roles, consistent with the owner's
Rokkad role. The owner explicitly approves Complete Registration; the click reaches
My Apps with No apps yet and Create App, confirming developer registration.

The dedicated Rokkad Platform app is then prepared with admin@rokkad.com, the
WhatsApp-only use case and the existing Rokkad portfolio, the only offered business
for this new login. The owner explicitly approves the final Create app/terms step.
Meta creates the app and opens its Dashboard under the intended portfolio. Exact
app ID and screenshots are retained privately; the app is Unpublished. WhatsApp
production setup is opened for inspection. App creation is confirmed, while
sender-to-app association, credentials, webhook verification/subscription and
publication readiness remain separate and unconfirmed. No token is generated and
no production configuration or sending flag changes.

The created app's production page explicitly warns that unpublished apps receive
only dashboard test webhooks, with no production data even for app admins/testers.
The canonical callback URL is entered as a draft; verify token remains blank and
Verify and save is not submitted. The app's Try it out page shows No phone numbers
available for this app and a v25.0 example. Its Claim test number action would
generate a test number/token; that action is not used and no sample message is sent.
The already verified business number is not assumed associated merely because the
app and sender belong to the same portfolio.

The owner explicitly approves Meta's Non-discrimination policy acceptance and
creation of the Employee system user. Meta confirms policy acceptance, then
rejects the requested name Rokkad WhatsApp Runtime as invalid. The shorter name
Rokkad WA Runtime succeeds with the same Employee role. The system-user table and
success notice confirm creation; its ID and proof remain private in
whatsapp-runtime-system-user-created.png and api-setup-checkpoint.json.

The owner separately approves the asset-assignment draft selecting only Rokkad
Platform with Develop app
partial access (automatically including View insights and Test app) and the exact
previously verified WhatsApp account found through
its numeric ID. WhatsApp permissions are Message templates (view only) and
Messages; Meta also automatically checks the disabled Phone numbers (view only)
dependency. These allow viewing/using templates, viewing phone profiles and
sending/responding as this account. Full app/account management remains unselected.
Meta confirms two assets assigned. After refresh, the assigned-asset list verifies
both exact IDs and these partial permissions; private
whatsapp-runtime-assets-assigned.png records the result.

The token wizard selects Rokkad Platform, Meta's recommended 60-day expiry and only
whatsapp_business_management plus whatsapp_business_messaging. The available
manage_app_solution and whatsapp_business_manage_events scopes remain unselected.
After separate explicit approval for generation, app installation and encrypted
local custody, Meta confirms Token created. The credential is read directly from
the displayed field without printing it, passed through standard input to Windows
DPAPI CurrentUser encryption, and saved only as ciphertext in the ignored private
onboarding directory. Encryption/decryption equality and encrypted-file readback
pass; git confirms that custody path is ignored. No plaintext credential file,
clipboard copy or secret screenshot is created. The token display is closed.
Meta's Installed apps record confirms Rokkad Platform and exactly the two approved
scopes; whatsapp-runtime-installed-scopes.png records this non-secret proof.
The private checkpoint records custody and creation time, not the token value.
No production credential installation, configuration or sending flag changes.
The callback form remains unsaved and is blank after returning to Production setup.

Basic app settings show the existing app secret masked. Selecting Show opens
Meta's Please re-enter your password dialog for the replacement account. The
owner must complete that authentication directly; no password is requested in
chat, entered by the agent or reset. The app secret is not retrieved or saved.
Privacy policy, terms, deletion instructions, app domains and category are blank
in this initial app configuration; publication readiness remains unproven.
Private app-secret-password-confirmation-required.png records the handoff with
the secret masked. The live tab is retained for direct owner authentication.

The owner subsequently completes Meta password confirmation directly. The existing
new-app secret is revealed, read into memory without output and saved with the same
verified DPAPI CurrentUser encryption and ciphertext readback as the token. The
page is reloaded to hide the secret. No credential reset or plaintext local file
is created. A random webhook verify token is prepared only in an encrypted local
receive-only configuration draft; it is not installed or transmitted to Meta.

Read-only SSH inventory confirms the currently released image on both web and
monitoring, the restricted runtime database role, all four platform_whatsapp
migrations, no configured WhatsApp environment keys and all three effective flags
false. Runtime/compose hashes bind the proposed change to this inspected baseline.
No credentials are transferred by that inventory and no production data changes.

Private apply-inbound.py defaults to offline validation: it decrypts the proposal,
checks exact keys/account/phone/flags and compiles its remote runner without
contacting production. That check passes. Its separate, unexecuted apply mode
would stream only the new-app secret/verify token and receive-only settings over
verified SSH to the protected production runtime environment. It requires unchanged
runtime/compose hashes and images, preserves unrelated environment and service
configuration, makes a protected server rollback copy, and recreates existing web
and monitoring containers with the same image. Failure restores the previous
environment and restarts the prior configuration. No code, migration or tenant
data repair is included. The outbound access token stays encrypted locally.

The review proposes enabling only PLATFORM_WHATSAPP_INBOUND_ENABLED, with
INTENTS_ENABLED and DISPATCH_ENABLED explicitly false, exact selected account/
phone, canonical origin and a new configuration revision. After runtime acceptance,
the proposed Meta step verifies/saves the canonical HTTPS callback and subscribes
to messages for this platform sender. App publication remains separate. This
receive-only change can accept authenticated pairing/opt-out/status evidence; it
cannot create live outbound intents or dispatch messages. The owner is asked to
approve this concrete runtime change, brief container restart and Meta subscription
before any application. The canonical callback URL is re-entered as a draft for
review; its verify-token field stays blank and Verify and save is not clicked.
Private inbound-runtime-preflight.json, encrypted proposal
and callback-review-before-activation.png retain the review.

The owner explicitly approves the receive-only runtime change, brief restart and
Meta callback/messages subscription. An initial elevated process cannot decrypt
the current-user DPAPI file and stops before contacting production. A one-use
RSA-OAEP/AES-GCM handoff bridges the owning Windows identity to the approved
deployment process; its temporary private key exists only in memory. No plaintext
local file is created and the original DPAPI protection is preserved.

The guarded apply succeeds. Both services retain the same released image, command,
mounts, resources and unrelated environment. Inbound readiness passes under the
restricted runtime role with all four migrations. Intent creation and dispatch
are explicitly false and no outbound access token is installed. A protected
pre-change runtime copy stays on the server for rollback. Public HTTPS returns
200; unauthenticated callback GET and unsigned empty POST return 403 without any
recipient/message payload or database mutation. Private inbound-runtime-applied.json
records acceptance. No application image, schema or business data is changed.

The approved verification token is entered directly into Meta without output and
Verify and save is clicked. Meta navigates through an auto_subscribe permissions
page; the production configuration readback is still loading. Do not infer callback
verification or account subscription success from navigation alone. No production
publication, outgoing message or extra permission is selected.

Subsequent readback confirms the canonical callback persisted with a masked verify
token and webhook fields. Meta automatically subscribes ten fields on save,
including messages. The nine unrequested fields are unsubscribed; success notices
and actual DOM aria-checked values confirm messages is the only selected field,
at webhook version v26.0. Snapshot row text temporarily retains stale Subscribed
labels after toggles, so the current checked state and screenshot are the evidence.
Private meta-callback-verified.png, meta-messages-only-subscribed.png and
webhook-field-readback.json retain the non-secret result.

Meta's [official subscription request](https://www.postman.com/meta/whatsapp-business-platform/request/ju40fld/subscribe-app-to-waba-s-webhooks)
also requires account-specific subscribed_apps configuration. Using the approved
system-user token through the same encrypted local handoff, Graph v26.0 verifies
the exact phone/account binding, observes no subscribed apps, subscribes only the
new dedicated Rokkad Platform app and reads its exact ID back. No other account or
app is changed. The token is used only in memory with Meta, never installed in
production or included in a URL/log. No messaging API endpoint is called.
Private meta-account-subscription.json records API acceptance and readback.

The same read-only API check confirms rokkad_setup_help has locale en, category
UTILITY and status PENDING. Its sole BODY matches the submitted wording and exact
Workspace-name/setup-URL positional order; no header/footer/button is added. Do
not create an approved runtime mapping until status is actually APPROVED.

Read-only publication inspection initially identifies the missing privacy-policy
URL as its displayed blocker. The existing live Rokkad privacy policy at
https://rokkad.com/privacy-policy/ is verified and saved as the app's privacy link;
Meta confirms Changes saved. No policy content is changed, legal acceptance
recorded or final Publish clicked. Other optional app metadata is left unchanged.
Publication remains a separate gate before Meta delivers production callbacks.
The refreshed publication review states All required app settings are complete
and enables Publish. The app remains Unpublished. The owner is asked to approve
that final publication separately because it permits production callback delivery;
intent creation and dispatch remain disabled and the local token is not installed.
Private rokkad-platform-publication-review.png records this exact final review.

The owner separately approves publishing for receive-only callbacks. The final
Publish action completes with Meta's Your app was successfully published dialog,
Published status and an Unpublish control. Private rokkad-platform-published.png
records the actual result. A post-publication read-only production inventory
confirms both services running the same image, inbound enabled, intents/dispatch
disabled, no access token installed, no inbound blockers, all four migrations and
the restricted database role. inbound-runtime-post-publication.json preserves
these checks without overwriting the original preflight baseline.

The canonical account WhatsApp preferences page is opened in a separate tab under
the signed-in Rokkad account. It lists JCL among that owner's Workspaces and still
shows Preview only. No phone is entered and no pairing request, category consent
or setup source is created by the agent. The owner is asked to enter a personally
controlled WhatsApp number directly, create the pairing request and send the exact
displayed code from that same number to the configured Rokkad sender within its
15-minute lifetime. Keep the code out of chat and evidence screenshots. A real
authenticated inbound callback and paired state must be read back before claiming
end-to-end reception. Publication alone is not live receipt or outbound acceptance.

### Real inbound acceptance and enrollment refresh defect

The owner sends a real pairing message from their personally controlled number.
Read-only production audit confirms provider_paired for contact revision 2, followed
26 seconds later by a new enrollment_requested revision 3. The latter leaves the
same masked number pending with a fresh challenge and no matching failures. This
proves that live authenticated inbound delivery and pairing worked, while browser
resubmission of the enrollment POST created a replacement request and cleared the
paired state. No callback or database state is fabricated to repair it. The owner's
live code is not repeated or stored in project files or screenshots.

The local fix requires a nonnegative current contact revision on enrollment forms
(zero before the first contact). The service checks it under the existing account/
contact locks before reissuing a code, so replay cannot replace a pending challenge,
reset verified evidence or change a phone number. Missing/stale forms fail closed;
a fresh GET form remains available for an explicit replacement request. The code
still appears only in its original response and is not stored in a session or URL.
Existing rate limits, ownership, HMAC, sender checks and consent boundaries remain.
GET Check connection status links provide the supported status check after sending.

Four regressions cover missing revision, pending-code preservation beyond the
reissue interval, verified pairing/consent preservation on refresh, and explicit
fresh-form replacement. All 37 enrollment/security tests pass in 28.818 seconds
with test settings in a separately named disposable local database; adversarial
cases use its restricted role. Django destroys that test database after the run.
Python quality and supported-app boundary checks pass (1,262 tracked Python files).
Changed Python files follow the current formatter gate. No migration is added.
The local code fix is not deployed and production sending remains disabled.

A fresh canonical GET tab is prepared without submitting enrollment. The owner is
asked to create one fresh request and send its new message, then leave the browser
untouched. Read-only server diagnostics will verify the result rather than asking
the owner to refresh a POST response. No old paired state is restored manually.

The owner confirms sending the new message. Read-only production evidence now
shows contact revision 4 verified, provider_paired at that same revision, a cleared
challenge and a recorded sender fingerprint. A newly opened canonical GET tab
shows the masked number as Account paired and Preview only, without resubmitting
the enrollment form. owner-account-paired.png and owner-pairing-diagnostic.json
retain proof; the earlier diagnostic is separately preserved. No code or full
personal number is captured. The JCL setup checkbox remains unchecked; the owner
must record that category choice themselves. No consent, setup source, outgoing
message, production patch deployment or activation flag change occurs here.

### JCL setup consent verified

The owner subsequently saves only Requested setup assistance for JCL. A read-only
production check at 07:01 UTC on 17 October uses the restricted runtime role and
explicit Workspace context. Workspace 1's preference and latest immutable consent
both bind contact revision 4 and the current owner, with setup true, subscription
false and service false. The contact remains verified, its sender fingerprint
matches current configuration, suppression is absent, and the existing setup
eligibility selector returns a target. There are zero setup requests and deliveries
for this enrollment and zero JCL attempts. Private masked evidence is retained as
jcl-setup-consent-verified.json; no contact/consent row is edited by the check.

A separate GET-only Meta API read at 07:02 UTC confirms the exact existing template
still has status PENDING, language en, category UTILITY and the unchanged reviewed
body. No template is resubmitted, app subscription changed or message sent. Private
evidence is meta-template-latest.json. The runtime's remaining blockers include
dated pilot controls, dispatch disabled, absent outbound token/API version and
retention/support references. Intent creation also remains disabled; no fresh
setup request should be confirmed until the full pilot configuration is ready.

The [official pricing page](https://whatsappbusiness.com/products/platform-pricing/)
is reachable, but its linked developer rate-card page returns HTTP 429 during this
check. No current dated INR category tariff is adopted from secondary summaries.
Verified tariff evidence, an agreed positive daily cap, an adopted retention/erasure
policy, exact approved template mapping and separately reviewed outbound activation
remain required. The tested enrollment replay fix also remains local and undeployed.

The subsequent owner-authorized preparation rechecks Meta at 07:53 UTC: the
template remains PENDING, en, UTILITY, with the same reviewed body. The
[refresh-fix candidate review](../implementation/whatsapp-pairing-refresh-release-20261017.md)
records isolated commit fa91a471, the built derived image, all-file runtime parity,
read-only restricted-role preservation of JCL pairing/consent and staged image-only
promotion/rollback inputs. No production configuration is installed, service
restarted, migration applied, administrator removed or WhatsApp message sent.

The extra same-name assets are not deleted or assumed to hold the designated
number. Use the previously verified exact sender/account IDs when configuring API.

The owner is advised to use the personal account they intend to retain, following
[Meta's duplicate-account guidance](https://www.facebook.com/help/203498356357867?locale=es_LA).
Account replacement does not establish business/provider verification or clear
restrictions. The private replacement-login-checkpoint.json and
replacement-login-invite-review.png retain the review; replacement-login-invitation-sent.png
records the successful send; replacement-login-access-confirmed.png records the
accepted portfolio access. new-login-developer-registration-complete.png and
rokkad-platform-app-created.png record the completed new developer and app setup.
At that invitation checkpoint, credential/provider integration was unconfirmed
and no runtime change occurred. The later separately approved receive-only
configuration and subscription results above are the current integration state;
outbound readiness and live pilot acceptance remain unconfirmed.

### Earlier security-step observation

The owner supplies a new Indian mobile number for the platform sender, ending
0839. The full number is retained only in the ignored private checkpoint, not
project documentation or runtime configuration. It is designated, not paired or
registered; supplying it does not establish provider ownership/verification.

The existing live tab still selects the separate Rokkad portfolio and retains its
software/support profile draft. Meta now visibly presents an unchecked reCAPTCHA
security check, explaining the disabled Continue control previously observed.
Continue also accepts the separate WhatsApp Business and Cloud API hosting terms.
The user is asked to complete that security/terms step directly in Meta before
phone entry and verification continue. No CAPTCHA was solved, terms accepted,
phone submitted, verification requested, account created or message sent here.
No production flags, sender settings, credentials or application code change.

Current private evidence and the intended phone are in ignored
.tmp/whatsapp-onboarding-20261017; the live tab is retained for handoff. Earlier
15 October notes below are historical checkpoints, including the then-missing
number. The planned registration flow must verify this actual number and retain
Meta acceptance facts before changing runtime readiness or activating a pilot.

## 15 October Meta onboarding checkpoint

Authenticated portal inspection found an existing developer app named rokkad,
linked to a pre-existing pawn-broker portfolio. Its WhatsApp use case is present,
but the app is unpublished and its webhook fields are empty. The production setup
page explicitly warns that production callbacks require a published app.

The existing portfolio has a WhatsApp restriction stating that its listed website
could not be found, and business verification is Rejected. Its configured website
is https://www.rokkad.com/. A direct live HTTPS check on 15 October confirms that
this redirects to https://rokkad.com/ and returns HTTP 200; current reachability
does not prove that Meta has cleared its restriction or accepted the business.
The overview also lists an existing pawn-broker WhatsApp connection; it must not
silently become Rokkad's platform sender. No existing account, number, ownership,
website, restriction or verification evidence was changed.

The owner explicitly chooses a separate Rokkad portfolio and supplies administrator
details privately, with admin@rokkad.com as its business contact. A new dedicated
mobile number is still to be obtained. The owner then reports creating the portfolio
and accepting Meta's Commercial Terms personally. The live page confirms the new
Rokkad portfolio. Remaining asset/people onboarding is completed with no Facebook/
Instagram assets and only the supplied administrator. The selected Rokkad settings
show that administrator with full access and no WhatsApp accounts added.

The WhatsApp Business account draft has display name Rokkad, category Professional
services, Asia/Calcutta time zone, https://rokkad.com/ and a truthful description of
the pawn-lending management software, owner setup/subscription/service messages
and support@rokkad.com. It is not submitted. Its subsequent stages require a phone
number and phone verification; the dedicated number remains pending. The Continue
control is currently disabled without a visible validation reason. The form also
has separate WhatsApp Business and Cloud API hosting terms, which have not been
accepted here; accepting portfolio terms does not record acceptance of those terms.

A separate portfolio is for the platform's distinct business/sender scope; it is
not evidence of eligibility or a way to clear the existing restriction. Follow
Meta's review requirements for the actual business. No existing app/account or
pawn-broker number is reassigned to the new portfolio.

Private portal IDs, administrator details and review screenshots remain in ignored
.tmp/whatsapp-onboarding-20261015. The portfolio is created; no WhatsApp account,
app or number was created, template submitted, persistent credential generated
or message sent. Verify real identity, permissible use and account status before
choosing or connecting an app, registering the new number or configuring callbacks.

## Sender setup handoff

Use a platform-owned Meta WhatsApp Business Platform Cloud API sender for Rokkad
owner messages. The [official developer entry point](https://whatsappbusiness.com/developers/)
and [Meta Cloud API collection](https://www.postman.com/meta/whatsapp-business-platform/documentation/wlk6lh4/whatsapp-cloud-api)
are references. Meta's portal determines applicable account, business, number,
verification and billing requirements; this checklist does not establish approval.

1. Establish the Rokkad business portfolio, developer app, WhatsApp Business Account
   and sender number. Confirm platform SaaS support use is accepted for this account.
   Record account/phone IDs privately.
2. Give the sender profile the correct Rokkad identity, website/privacy information
   and support@rokkad.com. Confirm mailbox monitoring and escalation. Ordinary
   WhatsApp chat is not mirrored into that mailbox by this implementation; users
   follow the explicit email/support route. The callback handles pairing/opt-out
   and status evidence, not a shared support inbox.
3. Configure the exact HTTPS callback
   `https://<canonical-origin>/app/integrations/whatsapp/webhook/`, private verify
   token/app secret and sender message/status subscription. Record a supported API
   version and appropriately scoped runtime access token. Keep secrets in private
   deployment configuration, never chat, screenshots or git.
4. Submit the candidate English setup template below. Save its actual approved name,
   locale, category and final body. Reject a mapping whose approved parameter order
   differs from the adapter; a dynamic URL button needs separate implementation.
5. Obtain the dated applicable INR/India category tariff and agree a positive daily
   monetary cap. Retain its source/effective dates privately. This pilot currently
   prices Indian mobile recipients only.
6. Adopt a real retention/erasure policy reference with an owner, retention periods,
   privacy notice and lawful deletion process covering immutable consent/source/
   attempt/receipt evidence, hashes and backups. The configuration reference is a
   gate, not a deletion implementation or proof that a policy was adopted.

The [current Meta messaging policy](https://whatsappbusiness.com/policy/) requires
recipient permission, opt-out handling, approved initiated templates and a human
support path. Sender/template eligibility remains subject to provider review.
Borrower lending, collections and customer messages stay in a separately gated phase.

## Candidate template for review

Proposed name: `rokkad_setup_help`. Proposed locale: `en`; use the exact approved
locale. Request utility classification for owner-requested assistance only if Meta
accepts it; do not relabel an approved marketing category.

> Hello! You requested setup guidance for {{1}} in Rokkad. Open your Workspace setup: {{2}}. For help, email support@rokkad.com. Reply STOP to stop Rokkad WhatsApp messages.

Body text parameters, in order: Workspace display name; authenticated canonical
HTTPS setup URL. Fictional samples: `Example Workspace` and
`https://example.invalid/app/example-workspace/settings/setup/`. The real URL is
generated through Django reverse and preserves normal login/ownership checks.
Use no dynamic buttons, media or additional parameters with the current adapter.
Other purpose mappings may remain absent for the setup-only pilot.

After actual approval, the private mapping is structurally:

```json
{"setup":{"name":"rokkad_setup_help","language":"en","revision":"rokkad-owner-source-preview-1","approved":true}}
```

This is an illustrative shape, not evidence of approval or a ready-to-use setting.

## Release and single-recipient pilot

Prepare a reviewed compatible deployment, backup/restore and owner-only migrations
before activating flags. Web/worker use the restricted role. Keep inbound, intent
creation and dispatch activation separate. Configuration cannot prove acceptance.

Private pilot configuration binds deployed JCL's verified owner/Workspace only,
`purposes: ["setup"]`, a short timezone-aware interval, version, count caps and the
agreed monetary cap. Start with one request/platform/day and one request/phone/day.
Tariff requires revision, effective_from/effective_until, official source_url,
currency INR, market IN and rates for utility, marketing, authentication,
authentication_international and service. Capacity reserves the largest configured
category; do not invent missing rates. Creation/sending remain off until valid.

The owner signs in, pairs their own number through the authenticated code flow and
explicitly chooses setup assistance. Email does not supply a WhatsApp recipient or
permission. Run `check_platform_whatsapp_pilot` with the authorized platform actor,
deployed slug and privately supplied owner email under runtime settings. It reports
masked readiness. Resolve schema blockers through release, never a preflight migration.

Once ready, the owner reviews/confirms a fresh request during 09:00–18:00
Asia/Kolkata. Dispatch only that recorded Workspace/delivery ID. A previous capture
remains unsendable; never rewrite it or re-enroll to manufacture a replacement.
An existing enrollment capture needs a separately reviewed source decision.

Record the real accepted ID, authenticated delivery/read callbacks when supplied,
owner receipt confirmation, working setup/login link, support handoff and STOP
suppression. Reading is optional evidence, never inferred. Unknown acceptance blocks
resend. Stop dispatch independently of source/email and preserve evidence before
expansion. Full PW-05 live acceptance remains pending until these checks occur.
