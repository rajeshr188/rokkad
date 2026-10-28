---
status: deployed-code-only
owner: project
updated: 2026-10-28
tags: [whatsapp, workspace, deployment, migration, acceptance]
related: [workspace-whatsapp-release-preparation-20261027.md, workspace-whatsapp-acceptance-20261027.md, ../plans/workspace-whatsapp-cloud-integration-acceptance.md]
---

# Workspace WhatsApp workflows deployed; JCL receive-only connected

The owner approves encrypted image/configuration publication and the eight-migration
code-only release in `call_560628dce2c0401387a3b71f33e09b62`.
[PR 32](https://github.com/rajeshr188/rokkad/pull/32) merges as
`cdae10fc98684a3a89bc6cfe8014a1b5c55e71e6` after all eleven required hosted checks pass
at approved source `4d104935eb5eed17dfd4a94324708740152103d6`. The merge tree equals that exact
reviewed source. Production runs `sha256:39b4905fca1b781951f04b1870017a040f2bf3fe1f4165cd1d04efe3147f58bf`. Application acceptance completes
at 2026-10-27T08:30:59.881715+00:00; this record includes the post-release backup acceptance.

Optional business contact and distinct WhatsApp sender collection, pending setup
status, sender/callback checks, controlled connection-test workflow and customer
challenge/consent/STOP code are installed. Ordinary setup can continue while
WhatsApp is pending. These capabilities have separate activation gates: the
connection-test policy and customer challenge allowlist remain empty, and general
customer sending stays disabled. JCL's subsequent approved receive-only connection
is recorded below; the controlled delivery test remains pending. No SMS provider
or login workflow is activated.

## 28 October diagnostic attempt identifies permission error10

Owner approval `call_a4a72d247c9c43cbafec26476a833b9a` authorizes one new diagnostic
run, not a retry of the consumed first run. Normal UI consent/confirmation creates
`d58f15ae-b31f-486d-839e-02d32beeceda`, job2. Restricted preflight checks its exact
facts and verifies the first run remains unchanged. Existing send_acceptance
claims at2026-10-28T11:54:16.751869+00:00 (17:24:16IST), reserves10.00, and the
process-local observer delegates exactly one unchanged frozen request.

The safely retained provider response is HTTP400, code10, OAuthException,
reporting missing WhatsApp granular sending permission for this business account.
The Meta trace identifier remains in private evidence. No message ID/receipt is
confirmed. The immutable result remains conservatively unknown, job FAILED with
attempt_count1; both consumed claims are held without retry. Total application
reservations are20.00, not a statement of actual Meta charges. The requests
observer and settings override are restored; persistent send gates remain off.

Fresh read-only checks confirm the token's two WhatsApp scopes, exact JCL account/
sender and approved template. Meta UI still shows Messages checked on JCL's phone
and template-view on its messaging account. That latter dialog offers only
template-view/manage switches; no additional narrow send switch is found. A
read-only assigned-users query is denied100, so no business-management permission
is added for diagnostics. No token regeneration or full-control grant is made.
Effective sending authorization is conclusively missing, but the exact backend
grant correction is not established merely by the UI. Meta's Rokkad business is
Verified; Tech Provider access is In review; App Review draft29207549582208937 is
Not submitted. Both WhatsApp permission rows say Ready for testing. The messaging
review form's API-call prerequisite says Completed; this is not delivery proof.

The [review pack](whatsapp-meta-review-preparation-20261028.md) is prepared locally.
No genuine recording/reviewer access is falsely claimed, no allowed-usage
agreement accepted and no final submission made. Owner answers in
call_970a787addda49bdb893afd7120e236e confirm No national-security Meta-data
disclosures in12months and None of the listed request processes. Those are
entered in the unsubmitted Meta draft, with the prior confirmed controller
Rajesh Rathod/sole proprietorship Rokkad, India, and processorsYes for the hosted
services. Owner call_fa6105385f594a3d877f64fee0321d56 confirms no additional outside
providers/people. Each processor requires service category and all processing/
remote-access countries; no provider entry is saved without verified coverage.
No new policy is adopted through this form preparation.

Next complete accurate review evidence and the existing external access process,
then reconcile effective JCL permissions before considering another explicitly
approved test. Do not send more messages merely to repeat a known permission
failure. Preserve both held attempts and keep customer workflows gated off.

Evidence: jcl-diagnostic-send-authorization-20261028.json,
jcl-diagnostic-single-worker-invoked-20261028.json,
jcl-diagnostic-send-result-20261028.json, jcl-meta-readonly.json,
jcl-assigned-tasks-20261028.json, jcl-meta-access-review-checkpoint-20261028.json
and the two held-test/review screenshots in the private task folder.

## 28 October first controlled attempt: unknown and held

The owner explicitly approves the exact JCL test in
`call_47e2fd9cada1497b8f0fbbacf1518d42`: one attempt before18:00IST, sender2536,
personal recipient6981, unchanged approved static body and INR10 application
reservation. Normal signed UI consent/confirmation creates frozen run
`ed4fd5b8-98b5-411c-9d13-a2e55b1d41e3`, job1. Restricted preflight verifies the
exact actor/Workspace/revisions/template/payload and zero prior attempts. The
existing send_acceptance worker uses only a process-local policy; no deployment,
restart, migration or permanent activation is made.

Claim commits at2026-10-28T11:38:55.490314+00:00 (17:08:55IST), reserving10.00.
The single provider attempt returns no confirmed acceptance. The existing service
records submission outcome unknown, job FAILED/attempt_count1, no provider message
ID and no receipt. The old run is held and cannot resend, enforced by its durable
claim and the local one-invocation marker. Read-only recheck confirms the hold.
Readiness stays false. INR10 is an application reservation, not evidence of an
actual Meta charge. Persistent send policy/customer allowlist stay empty.

Read-only JCL phone health shows CONNECTED/CLOUD_API/VERIFIED. Account review is
APPROVED, currency INR; WABA and app messaging availability are AVAILABLE. Overall
health is LIMITED: business not_verified (141010) and display-name information.
These limitations are not proof of the specific failure cause. SIP warnings
138024/138025 concern calling and require no action for this text-message test.
The current sender deliberately discards the Meta error body/code and retains a
generic safe failure. The original detailed response is therefore unavailable;
do not claim legal verification, funding or App Review caused this rejection.

A diagnostic observer is staged locally for a separately approved fresh run.
It returns the original response unchanged, delegates exactly one allowlisted
frozen payload, rejects reentry/destination changes and retains only bounded,
redacted error metadata. Seven synthetic checks pass with zero network calls,
including token/phone/email/URL redaction and malformed/error field handling.
It cannot send by itself and makes no application/deployment change. A fresh
normal signed UI review is prepared with consent unchecked; the old unknown run
stays visible. No new run, confirmation, retry or message is created.

The proposed next action needs new exact approval: one fresh diagnostic test of
the same body2536->6981 before18:00IST28October, additional INR10 application
reservation, no automatic retry and process-local policy/observer only. Preserve
the consumed first run and all customer/platform-owner boundaries.

Evidence: jcl-test-send-authorization-20261028.json,
jcl-test-single-worker-invoked-20261028.json, jcl-test-send-result-20261028.json,
jcl-test-verify-result-20261028.json, jcl-test-health-20261028.json,
jcl_meta_response_probe.py and jcl-diagnostic-test-proposal-20261028.json in the
existing private task folder. Earlier prepared/no-send checkpoints are historical.

## 28 October controlled-test preview prepared; JCL billing pending

Following the user's request to proceed, the existing restricted runtime validates
owner/settings/business-write authority, exact JCL connection revisions and the
personal recipient's current pairing. The initial pin to the prior image stops
before any production write because a later UI-only release is already deployed.
Its accepted release evidence (sourceba2443cb/image6e68a524) and unchanged critical
WhatsApp service hashes are checked before proceeding. No deployment is made.

JCL-only event type1 (`notify.whatsapp.connection_test`, GENERAL) and template1
bind the exact Meta-approved template2994205880924833, `jcl_connection_test_v1`,
language en, category UTILITY, single static body. Existing model validation,
matching Workspace/RLS context and SETTINGS_UPDATE audit apply. Existing
preview_acceptance makes fresh sender/template GETs and succeeds. Normal deployed
UI displays sender ending2536, initiating owner's personal recipient ending6981,
the unchanged exact body, unchecked one-test consent and No test requested.
Pairing revision9, configuration1 and business revision2 remain current. There
are zero WhatsApp jobs/acceptance runs; web send policy and customer allowlist
remain empty. No confirm_acceptance or send_acceptance call occurs.

Read-only Meta inspection finds JCL payment account2114985565786963 owned under
portfolio1304699488403826, with no payment method and incomplete billing business
name/address/currency. The page displays $0.00 but has an empty currency field;
do not infer a saved USD selection or treat earlier Rokkad funds as JCL funding.
No card/billing/tax input, agreement, payment, charge or account change is made.
The exact JCL billing page and test review remain open for user completion.

Next: the owner completes JCL's own billing directly in Meta; verify readiness,
refresh the signed15-minute preview and request exact dated single-attempt
authority with proposed INR10 application reservation. Dates/run ID stay unset,
consent remains unrecorded and the operator worker remains unactivated. On a later
explicit approval, create one frozen run through the existing workflow and allow
only its exact process-local worker policy. Any failure/unknown claim is held,
never automatically retried. Delivery proof must authenticate before acceptance;
customer sending and owner-message choices stay separate.

Private evidence: `jcl-test-prepared-20261028.json`,
`jcl-test-plan-20261028.json`, `jcl-test-preview-20261028.png` and
`jcl-billing-not-ready-20261028.png` in the existing task folder.

## Verification

| Check | Observed result |
| --- | --- |
| Source/readers | 2,229 source hashes match each of web, monitoring and reports; four scheduled mail readers align with the same image. |
| Migrations/runtime | All eight additive owner migrations applied; no pending migration. Runtime remains NOSUPERUSER/NOBYPASSRLS and has no migration credentials. |
| Tenant isolation | Four new evidence tables retain forced RLS; 165 protected models are registered. |
| Existing data | 89 paused canonical tables preserve original columns/rows; 15 financial samples match. No database restore or schema reversal. |
| Screens | 30 loan, 10 billing and 12 WhatsApp screens plus six collection comparisons pass under restricted read-only access. |
| Installed senders | Existing setup/subscription workers pass check-only validation; no new source, test run or outgoing attempt is created by this release. |
| Recovery | Exact image recovery checks 31 OCI blobs. Refreshed prepared configuration verifies 105 members; actual deployed configuration verifies 104 members after decryption with the established key. |
| Backups | Pre/post operational backups, remote download and retention acceptance pass. Existing low-disk warning remains. |
| Public site | HTTPS 200 after a 377.048-second successful maintenance cutover. |

Encrypted artifacts use the existing private `rokkad-production-backups` bucket,
`releases/v1/` prefix and established recipient. No private key reaches the server;
no new key/custody task. Configuration recovery excludes migration-owner and new
JCL credentials, database contents and media. Operational database/media backups
remain the separate established backup workflow.

## Deployment prerequisite and rollback limits

The first maintenance attempt applies Orgs0012/0013 and Notify0004/0005, then
Notify0006 fails atomically because bootstrap-owned `platform_whatsapp_contact`
lacks REFERENCES for `rokkad_prod_owner`. Previous code/configuration and schedules
are restored with HTTPS200, preserving the additive schema and business data.
Only REFERENCES on that exact table is granted to the migration owner. Table
ownership and runtime privileges do not change. Check this prerequisite before
reproducing the migration in another environment; never widen runtime permissions.

The original schema-only rehearsal stripped ownership/ACLs and concealed that
prerequisite. The fresh successful rehearsal preserves production owners and
ACLs, copies no business rows, uses fictional fixtures, applies the remaining
migrations and validates candidate restricted startup, forced RLS and phone
revision behavior. Previous-image compatibility checks cover startup/read-only
behavior only. The old ORM cannot create a Workspace against the new required
Company columns without values; the scratch fixture exposed this limitation.
Do not treat the prior image as fully write-compatible. A future rollback must
keep affected creation workflows unavailable until a tested forward correction
or independently validated insert compatibility is installed.

Three superseded fictional rehearsal databases are archived, verified and retired
to meet the unchanged release free-space threshold. The latest successful
ownership-preserving rehearsal remains `rokkad_wa_schema_20261027_privileges2`.
Failed-attempt logs/proofs remain under `attempt-1-preserved`. No production
database, recovery backup or rollback image is deleted.

## Preserved owner rollout and next connection

Policy `owner-updates-20261027-v1` remains 27–29 October, 09:00–18:00 IST,
three total first attempts/day, two/contact and INR10/day reserved across the
existing setup/subscription senders. JCL retains pairing revision9, setup and
subscription choices true, service false and its earlier Read delivery history.
Other owner choices are untouched. Web dispatch remains false with no outbound
token. Service has no sending binding/timer. No backfill or automatic retry is added.

Fresh authenticated JCL setup GET confirms an empty credential form, callbacks off,
sender number not yet saved and the canonical callback
`https://rokkad.com/w/jcl/notifications/webhooks/whatsapp/cloud/`.
JCL's Meta phone asset ending2536 is Connected and initially has zero partners; its separate
messaging account `1845603269778871` is Approved, business Unverified and has no
payment method. Account approval is distinct from business verification/billing.

The owner then approves both limited partner grants in
`call_b018bbcbb4084e49bfefee5d17b4e58d`. Meta confirms Partner assigned for each,
and both Partners tabs show Rokkad with the exact partial permissions: phone asset
`1839207803762347` has Messages plus automatic Phone numbers (view only); messaging
account `1845603269778871` has Message templates (view only). JCL retains ownership.
Full access/manage remain off. No token or message is created. The existing Rokkad
WA Runtime still has only its original three platform assets; no JCL access is
assigned to it. The owner next approves the separate runtime and three limited
asset assignments in `call_6b3946b5ef424533958dad45eac91005`. Meta rejects the long
name, then creates **JCL WA Runtime**, ID `61596147831487`, Employee, owned by Rokkad.
Reloaded Assigned assets confirms exactly Rokkad Platform Develop app (automatic
View insights/Test app), JCL phone Messages/automatic read-only phone, and JCL
messaging-account read-only templates. No platform sender asset is selected.
The first tab detaches during picker loading; a fresh tab reopens the same created
identity without duplication, then the approved three-asset assignment succeeds.

Before the subsequent approval below, a token wizard is staged for Rokkad Platform, 60 days, only
`whatsapp_business_management` and `whatsapp_business_messaging`. Generate token
has not been clicked. It also installs the app for this system user. A one-use
encrypted browser handoff and CurrentUser DPAPI custody pass synthetic encryption
roundtrips under the intended Windows login; no secret/plaintext file or new
recovery-key custody is involved. Proposed token storage is a private Windows-local
file outside the repository. Generation/app installation/custody require separate
action-time approval. Subsequent JCL-specific credentials, current API-version validation,
sender/callback acceptance, genuine template approval and a separately authorised
one-run live test remain. Never reuse the platform sender's credential for JCL.
Tech Provider access verification and App Review remain separate external gates;
no App Review submission is made by this release.

## JCL token generated and read-only API acceptance

Owner approval `call_3ef195fdf46c45ffb8d955b0f655cc77` covers generation, installation
of Rokkad Platform for JCL WA Runtime, private Windows CurrentUser-encrypted custody
and exact read-only Meta account/sender/template checks. The token is generated
once. No plaintext token file, clipboard copy or chat exposure occurs. A one-use
RSA/AES encrypted browser handoff is imported into DPAPI; local decryption verifies,
file ACL is owner/SYSTEM only, and the transfer private key/envelope are removed.
No new recovery key or user custody task is created. Production is unchanged.

Meta's Installed apps details confirms the two requested WhatsApp permissions.
`debug_token` confirms Rokkad Platform, valid SYSTEM_USER, 60-day actual duration
and expiry **2026-12-26T16:17:05+05:30**. Its effective scope list also includes `public_profile`,
although that permission was not selected in the wizard. Preserve this explicit
difference between requested UI scopes and provider-reported scopes; do not claim
the introspected token has only two entries. No additional permission is selected.

Business Settings returns system-user ID `61596147831487`; authenticated `/me`
returns API subject `122093613279538261`. Both names resolve to JCL WA Runtime,
and introspection agrees with the API subject. The first operator check incorrectly
requires ID equality and stops before business checks. Correct validation keeps
both identifiers, requires expected app/type/validity/scopes, and verifies the exact
JCL account and sender instead of equating the identifiers. Earlier masked diagnostics
are retained. The capture helper also removes its obsolete EAA-prefix assumption;
the value is accepted only from Meta's generated-token field and validated with Meta.

Authenticated **GET-only v26.0** checks pass: JCL WABA `1845603269778871`, phone ID
`1395719510295537`, exact dedicated number ending2536 and its membership in that
account. The template list is empty with no next page. No app subscription/callback
override, template submission, production credential installation or message occurs.
Next prepare the receive-only Workspace connection and a genuine neutral utility
test-template review; both remain separately approved external changes before a
separately authorised one-run delivery test. Do not recreate sender/business assets.

Private receipts: `jcl-token-authorization.json`, `jcl-token-custody.json`,
`jcl-meta-readonly.json` and `jcl-installed-app-scopes.png` in the task evidence folder.
No credential or token fingerprint is copied into repository documentation.

## JCL receive-only connection and utility submission accepted

The owner's two explicit approvals in `call_5fa49650715640faaf146a4590802bf1`
authorize the prepared receive-only production connection and exact utility
template submission, including existing private-R2 encrypted recovery coverage.
They do not authorize a test/customer send or activation, restart, migration,
billing/payment change or platform callback modification.

Existing CompanyForm/control-plane audit saves only JCL's business contact and
WhatsApp sender to its supplied dedicated number ending2536 (phone revision2).
Existing integration services validate/encrypt the three credentials with the
already configured Workspace key, using v26.0, WABA1845603269778871 and
phone1395719510295537. The older local app-secret ciphertext cannot unlock in
this process; no production mutation occurs on that failed attempt. The existing
working Rokkad Platform secret is instead reused entirely inside restricted
production memory/settings, without exposure or rotation. The JCL-only verify
token is retained in Windows CurrentUser-encrypted owner/SYSTEM-only custody.
The existing scoped JCL token is not regenerated or broadened.

All writes use the restricted runtime, owner/settings authority, current business
write policy, matching Workspace/RLS context and existing forms/services. Exact
sender, verified phone status and WABA membership pass. Secret readback matches
and database values are ciphertext. Configuration revision is1.

The single WABA-specific subscribed_apps override succeeds. Provider readback
identifies Rokkad Platform29073144055649491 and the exact JCL callback URL.
The actual Meta verification GET records current callback revision1 at
2026-10-27T11:21:44.467636+00:00; no synthetic verification proof is created.
Rokkad's app-global platform callback is not written. The normal deployed setup
page shows stored-secret placeholders, callbacks checked and sender verified.

Meta accepts submission of `jcl_connection_test_v1`, ID2994205880924833,
language `en`, category UTILITY. API readback reports PENDING with the exact
approved single static body; no header/footer/buttons/variables are submitted.
Submission is not approval and no local notification template/job is created.

Post-connection checks confirm zero WhatsApp jobs and acceptance runs, empty
acceptance policy/customer challenge allowlist, and unchanged disabled web
platform dispatch. Readiness has exactly one blocker: current controlled test
has no authenticated delivered/read evidence. Test/customer activation stays off.
Next: await template approval, then prepare the explicit bounded test for review;
do not infer sending authority from connection verification.

Encrypted recovery coverage after the save is verified: operational dump
`production-20261027T112235Z.dump` is remotely download-verified in the existing
private R2 backup workflow. In-memory archive inspection confirms all three exact
saved JCL credential ciphertexts are present; no plaintext credential is exposed.
The established Workspace key recovery is preserved. The backup finishes at
11:26:49 UTC, with web/monitoring/reports container identities/start times unchanged.
Existing disk-below-warning-threshold is the only health issue (~6.46 GB free).
No new key, bucket, restart, migration or sending activation is introduced.

Local evidence: jcl-receive-install-result.json, jcl-receive-subscribe-result.json,
jcl-receive-verify.json, jcl-meta-readonly.json, jcl-receive-authorization.json,
jcl-receive-connected.png and jcl-template-submitted.png in the existing task
folder. Earlier preparation sections describe historical state.

## Historical receive-only connection and test template preparation

Fresh read-only preflight confirms JCL's phone code status VERIFIED, zero app
subscriptions, no saved integration or WhatsApp jobs, active owner settings/write
authority and an existing valid Workspace encryption key. A synthetic encrypt/
decrypt check succeeds. No new deployment key, migration or restart is required.
The acceptance policy and customer challenge allowlist remain empty.

The concrete receive-only plan saves the supplied business number ending2536 as
JCL's business contact/sender, uses existing CompanyForm/control-plane audit and
Workspace integration services, installs the scoped token plus existing Rokkad
Platform app secret and a new JCL-only verify token with existing encrypted storage,
then verifies the exact sender. It enables authenticated callbacks only.

Meta's [official per-WABA override reference](https://www.postman.com/meta/whatsapp-business-platform/request/l6a09ow/override-callback-url)
is inspected in its rendered Docs and Body tabs. The planned single WABA-specific
POST is `/v26.0/1845603269778871/subscribed_apps`, with JSON `override_callback_uri`
set to `https://rokkad.com/w/jcl/notifications/webhooks/whatsapp/cloud/` and
`verify_token` set to the same new private value. Readback must retain existing
subscriptions, identify Rokkad Platform and return that exact override. Actual
Meta verification must record the current callback revision; do not self-create
verification evidence. The app-global platform callback is preserved. Existing
encrypted recovery coverage must include the saved scoped configuration.

The public-only Rokkad form is prepared with v26.0 and exact WABA/phone IDs; all
secret fields remain blank and callbacks remain off. An earlier checkbox action
lands on empty-secret validation; a restricted server recheck confirms nothing
is saved and zero WhatsApp jobs/receipts/templates exist. A clean GET draft is
retained; do not repeat the failed interaction blindly or claim it enabled callbacks.

JCL's Meta template form is also prepared as English, Utility/Default,
`jcl_connection_test_v1`, with one static body only:

> You requested a WhatsApp connection test for J Champalal Pawn Broker on Rokkad. This is the test message. Reply STOP to stop WhatsApp messages from this business.

Header/footer/buttons/variables are absent. The live preview matches and Submit
for review is enabled, but is NOT clicked. Meta can reject/reclassify this proposed
category; approval is not guaranteed and a changed category must not pass the
utility-only application gate. This is a requested technical check for the acting
administrator, not a loan/customer notice or sending authority.

Both next changes await concrete owner approval: production receive-only
installation/subscription, and template submission to Meta. No billing/payment,
test/customer activation, job/run creation or message is included. Real delivery
still requires a separately reviewed, dated one-run test after connection and
template acceptance. Private staged inputs are `jcl-receive-only-plan.json`,
`jcl-test-template-draft.json`, `jcl-connection-prerequisites.json`,
`jcl-receive-preparation.json` and the two draft screenshots in the task folder.

The root checkout retains pre-existing work at `23db5061`; no reset/clean is run.
Merged application source is in the pinned acceptance worktree; this release
record uses the isolated documentation branch based on `cdae10fc`.

Private local evidence is `.tmp/workspace-whatsapp-release-20261027/`:
`deployment-complete.json`, `live-status.json`, `schema-rehearsal.json`,
`retry-permission.json`, `scratch-retirement.json`, `jcl-partner-grants.json`, `jcl-runtime-assets.json`, recovery receipts and the
JCL deployed-screen/partner-draft captures. No credentials or full personal
numbers enter repository documentation.
