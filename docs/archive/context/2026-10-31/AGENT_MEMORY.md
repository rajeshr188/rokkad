---
status: archived
owner: project
updated: 2026-10-31
tags: [agents, context, architecture]
---

> Historical snapshot before the 31 October cleanup. Old next steps and dated
> permissions are not current instructions. Use [current Status](../../../STATUS.md)
> and [current memory](../../../AGENT_MEMORY.md).


# Agent Memory

31 October owner authorizes applying only closing fix f881a6af to local main
independently of shared preparation and origination experiments. The existing
main worktree receives the isolated fix/tests/docs; its prior history remains.
The root preparation branch retains its original commit and stays checked out.
All74 main-specific policy/closing/settlement checks pass in a separate fresh
disposable local test database; static/boundary/docs checks also pass. No push
or deployment. Main-specific verification is recorded in Status.

31 October owner requests fixing full closing after the read-only diagnosis
below. Local settlement_preparation allows automatic completed-period evidence
for FULL_RELEASE of simple native policy1/2 contracts. Its authorized locked
writer uses the existing accrual primitive, including zero-net upfront coverage,
then recomputes settlement; no browser-supplied calculation is executed. Original
calculator/version/date/rounding rules remain frozen. Completed charges survive
release reversal; paired partial catch-up still reverses with release. Current
and completed-recording close share this behavior. Compound/renewal/auction and
opening/recorded-cumulative paths retain their existing boundaries. No migration,
production write/deployment or push. Final verification is recorded in Status;
decision is docs/adr/2026-10-31-full-closing-completed-interest.md.
Owner subsequently requests committing this bounded fix/tests/docs on
work/shared-loan-preparation-20261028; push and deployment remain pending.

31 October owner-requested read-only production closing diagnosis: JSK WH02151
(19186) and WH02184 (19317) are native policy-1 origins, not migration openings.
Only disbursal events exist; neither has finalized accruals. At31Oct each has a
completed first period fully covered by saved one-month advance: newly recognized
completed interest is ZERO. The settlement gate still blocks any completed
preview when started_month_charge_allowed is false. This helper admits only
policy2/simple/full-month; WH02151 is policy1/full-month, WH02184 policy1/started-
weeks. Preserve frozen period/rounding/advance semantics in any future workflow
fix; do not promote versions or interpret this error as unpaid first-month cash.
Restricted-role repeatable-read/read-only inspection reproduces both errors;
no business write or runtime change. Exact private evidence is ignored under
.tmp/loan-closing-inspection-20261031/contracts.private.json.

31 October owner authorizes preserving the experiment, reconciling local main
with GitHub main and propagating that baseline into the two active work branches.
Experiment is committed at 91dbe9e0 before integration. Three preserve branches
retain main30f6b719, preparation4725b36e and experiment91dbe9e0. Main merges
origin/main4b608384 without rewriting either history; application source matches
GitHub while the newer local WhatsApp diagnostics/operational docs remain. Main
does not receive the preparation implementation or the simplicity experiment.
No push, production deployment, business writes or message sending is authorized.
Use .worktrees/main-reconciliation-20261031 for local main. Root remains the
shared-preparation working branch; experiment has its separate worktree.

28 October diagnostic run is CONSUMED with a confirmed Meta authorization
rejection. Owner approves call_a4a72d247c9c43cbafec26476a833b9a, one fresh run before
18IST, additional INR10 reservation. UI creates run d58f15ae-b31f-486d-839e-
02d32beeceda /job2. Existing worker claims17:24:16IST, observer delegates exactly
ONE unchanged POST and safely captures HTTP400/code10: no WhatsApp granular send
permission for this WABA. No provider ID/receipt/delivery; jobFAILED attempt1,
result conservatively UNKNOWN, never mutate/reset it. First run stays held and
unchanged. Total application reservations20.00, not proof of actual Meta charges.
Both persistent send gates stay empty; probe/requests/settings restored; no site
restart, migration, new token, extra grant or customer activation.
Read-only scope recheck valid; Messages is ALREADY checked on runtime's JCL phone,
WABA has template-view only with no messaging switch in that dialog. No narrower
unchecked send switch identified. Assigned-users GET denied100; do not broaden
business scopes/full control solely for diagnosis. Root class is confirmed missing
effective authorization; exact backend resource-grant correction remains unproven.
Current Meta business verification RokkadVerified, Tech Provider accessInReview,
App Review29207549582208937NotSubmitted. Both WhatsApp rows ReadyForTesting;
messaging review form says required API test calls Completed. This is not delivery
or AdvancedAccess approval. Clear client-access/review gates and reconcile Meta's
UI/API mismatch before requesting another test. No more live probes now.
Review pack drafted at docs/implementation/whatsapp-meta-review-preparation-
20261028.md with truthful limited descriptions, missing recording/reviewer access,
processor-country verification and permanent diagnostic follow-up. No submission
or allowed-usage agreement accepted. Owner answers call_970a787...: no national-
security Meta-data disclosures in12months, none of listed request processes;
entered in unsubmitted Meta draft with prior confirmed controller RajeshRathod
sole proprietor operatingRokkad, India, and processorsYes based on hosted services.
Owner call_fa610538... confirms no other providers/people. Processor dialog requires
service category+ALL processing/remote-access countries; entries NOTsaved rather
than guessing. Verify technical roles/countries including recovery-key-only custody.
Screenshots and redacted provider trace stay in private task folder. Earlier
unknown-cause, zero-run and pending-billing entries below are historical.

28 October first JCL controlled test is CONSUMED and HELD. User approves
call_47e2fd9cada1497b8f0fbbacf1518d42, one attempt before18IST with INR10 application
reservation. Normal UI explicit consent/confirmation creates frozen run
ed4fd5b8-98b5-411c-9d13-a2e55b1d41e3 /job1. Exact process-local worker invokes
existing send_acceptance once, claims17:08:55IST, reserves10.00, then records
UNKNOWN (jobFAILED, attempt_count1), no provider message ID, no receipt. It is NOT
delivered. First run must never resend; its local invocation marker also refuses
reentry. Web policy restored empty, customer challenge allowlist empty, no restart,
migration or owner-choice change. Read-only repeat at17:14IST confirms same hold.
Meta GET diagnosis: phone CONNECTED/CLOUD_API/VERIFIED; WABA review APPROVED and
currencyINR; WABA/APP messaging AVAILABLE. Overall/business/phone LIMITED with
business not_verified141010 and pending display-name information. SIP errors
138024/138025 concern calling, not the text workflow: do not enable SIP. LIMITED
is not proof of the rejection cause; do not claim business verification is a
confirmed hard block. Existing sender discards the error response's code/details;
original numeric code cannot be reconstructed from the saved generic failure.
A process-local SingleMetaPostProbe is prepared, seven synthetic checks pass,
zero network calls. It delegates one exact frozen request unchanged, blocks
reentry/wrong destination, and captures bounded/redacted provider diagnostics.
No second request/run/message exists. Fresh normal UI diagnostic review shows
same2536->6981/body, unchecked consent, and old unknown run. Proposed next step
needs NEW explicit authority for one new diagnostic run, same approved static
body, additional INR10 reservation, before18IST28Oct. First stays held; no auto
retry, customer activation, app deployment or restart. Do not generate another
token/number or treat health limitations as a diagnosed root cause.
Evidence first authorization/send/verify results, jcl-test-health-20261028.json,
jcl_meta_response_probe.py and jcl-diagnostic-test-proposal-20261028.json in task
folder. All earlier no-run/billing-pending notes below are historical.

28 October funding check: owner reports adding JCL payment method/funds. The
exact JCL payment account2114985565786963 shows Manual payment INR100.00 Funded,
available funds INR99.99, currency INR, owner-saved billing name JChampalal and
shop address. This confirms prepaid funding, not an independently inspected
stored card/autopay mandate. Tax ID is blank and Verify tax info remains visible;
no tax claim/certification, payment, fund transfer or billing edit by agent.
Fresh existing-template/sender/callback/pairing preview passes at11:33:50UTC;
template/event already exist, jobs/runs0, pairing revision9, config1/business2,
test policy/customer allowlist empty. Normal UI timed review is refreshed, exact
static body2536->6981 displayed, consent unchecked, No test requested. Funding
prerequisite is cleared. Next request exact authority to confirm and make ONE
JCL test attempt on28Oct before18:00IST, proposed INR10 application reservation,
no automatic retry and process-local exact-run policy only. No send is authorized
yet; do not reuse prior platform-owner approvals. Evidence jcl-billing-funded-
20261028.json/png and jcl-test-funded-preview-20261028.png in existing task folder.

28 October controlled JCL test preparation is complete, not sent. User says
proceed with preparing the bounded test. Existing restricted owner/Workspace
authority and unchanged WhatsApp service hashes are checked against the subsequent
accepted UI release (sourceba2443cb, image6e68a524; original39b490 pin stops before
any write, then accepted release metadata and hashes are verified). Local JCL
event-type1 notify.whatsapp.connection_test and template1 bind the exact approved
Meta template2994205880924833, en, static UTILITY; audit SETTINGS_UPDATE records
preparation. Fresh provider preview passes, sender2536, personal recipient6981,
pairing revision9, config1/business2/current callback. Normal Rokkad UI displays
exact sender/recipient/body with consent unchecked and No test requested. Jobs/
runs0, no send policy/customer allowlist change. Do not confirm or send yet.
Final read-only billing check identifies JCL payment account2114985565786963:
no payment method, no spending, incomplete name/address/currency billing profile.
Displayed $0.00 is not proof of a saved USD currency (currency field is empty).
Do not treat earlier Rokkad funding as JCL funding or copy its legal/tax details.
JCL billing page and test preview remain open for user handoff; no billing write,
card entry, charge, restart or migration. Next owner completes JCL billing directly
in Meta; verify it, refresh signed15-minute review, request exact dated one-attempt
consent/authority with proposed INR10 application reservation, then confirm/run
only that test and authenticate delivery. Keep dates/run ID unset until approval.
Evidence jcl-test-prepared-20261028.json, jcl-test-plan-20261028.json,
jcl-test-preview-20261028.png, jcl-billing-not-ready-20261028.png in task folder.

28 October read-only progress check: Meta API confirms template2994205880924833
jcl_connection_test_v1 is APPROVED, language en, category UTILITY, with its exact
approved static body unchanged (checked11:20:48UTC /16:50IST). Existing scoped JCL
token remains valid and exact sender/WABA membership checks pass. PR33 head
cbed138e hosted substantive CI checks all pass; documentation check is skipped.
No production setting, local notification template, job/run or message is created
by this check. Template approval clears the provider-review prerequisite only.
Next prepare local test-template binding and one bounded controlled test for
explicit approval; customer/test sending remains disabled. Earlier PENDING notes
are historical.

27 October accepted JCL receive-only connection: owner explicitly approves both
installation/subscription and utility-template submission in
call_5fa49650715640faaf146a4590802bf1. Business contact/sender ending2536 is saved
through CompanyForm/control-plane audit (phone revision2); encrypted scoped JCL
credentials use the existing Workspace key (configuration revision1). The existing
Platform app secret is copied only within restricted production memory/settings;
the old local secret copy could not unlock and is not used. The new JCL verify
token has owner/SYSTEM-only CurrentUser-encrypted local custody. Exact Meta sender
and WABA membership verification pass. WABA1845603269778871 subscription readback
identifies app29073144055649491 with the exact /w/jcl/notifications/webhooks/whatsapp/cloud/
override. Actual Meta handshake records callback revision1 at11:21:44.467636UTC.
No app-global callback mutation, restart, migration, billing or platform-owner
choice change. Test policy and customer challenge allowlist stay empty; jobs/runs0.
Readiness correctly blocks pending controlled delivered/read test evidence.
Meta template2994205880924833, jcl_connection_test_v1, en, UTILITY is submitted;
API confirms PENDING with exact static body. No message is sent. Next is Meta
template approval, then separately authorized bounded test; App Review evidence
must remain genuine. Encrypted remote backup after the save passes; production-20261027T112235Z.dump
contains all3 exact JCL credential ciphertexts, existing key recovery preserved.
Readers do not restart; only existing low-disk warning remains. Earlier
preparation/approval-pending entries are historical.

Receive-only preparation after token acceptance: fresh preflight confirms
phone code VERIFIED, no JCL subscriptions/integration/jobs, and existing Workspace
encryption key roundtrip. No new key/migration/restart needed. Exact callback
override JSON verified against Meta's rendered official Postman reference:
POST1845603269778871/subscribed_apps with override_callback_uri + verify_token;
preserve app-global platform callback and disabled send gates. Public-only Rokkad
draft has v26.0/WABA/phone IDs, secrets blank/callbacks off. One checkbox interaction
shows empty-secret validation; server recheck proves no save or job. Clean draft
retained, do not blindly repeat that input. JCL Meta English utility template
jcl_connection_test_v1 is fully drafted (one static BODY, no header/footer/buttons/
variables); Submit for review enabled but NOT clicked. Plan+template public JSON
and proof hashes saved as jcl-receive-preparation.json in task folder. Both actual
production receive-only install/subscription and template submission await new
concrete approval. Last token approval explicitly preserves production unchanged.

27 October JCL token checkpoint: owner approves call_3ef195fdf46c45ffb8d955b0f655cc77.
The token IS GENERATED once and saved/roundtrip-verified under Windows CurrentUser
DPAPI in AppData Local Rokkad/workspace-whatsapp/jcl-runtime-token-20261027.dpapi,
with owner/SYSTEM ACL only. Do not generate again or reuse the platform token.
Meta Installed apps confirms Rokkad Platform for JCL WA Runtime61596147831487 and
the two selected WhatsApp scopes. Introspection confirms valid SYSTEM_USER,
app29073144055649491, exactly60days, expiry 2026-12-26T16:17:05+05:30. API additionally
reports public_profile despite only two UI-selected permissions; record that fact.
Business Settings ID61596147831487 and /me API ID122093613279538261 differ; both
resolve to JCL WA Runtime, and introspection agrees with /me. Do not require these
different identifiers to be equal. Exact WABA1845603269778871 and phone1395719510295537
(ending2536) pass authenticated v26.0 GET checks. Template list is empty, no truncation.
Encrypted browser handoff writes no plaintext; one-use private key/envelope removed.
No production JCL credential, callback, subscription, template or message is created.
Next prepare receive-only scoped config and genuine neutral utility template review;
production installation/subscription and template submission need concrete approval.
Evidence: jcl-token-custody.json, jcl-meta-readonly.json, jcl-installed-app-scopes.png
under the workspace-whatsapp-release-20261027 task folder. Earlier entries historical.

27 October accepted code-only production release: PR32 merged cdae10fc, exact
source4d104935, image39b4905fca1b. All8 migrations applied, no pending schema;
2229 hashes/readers, 89 original-data tables,15 financial samples,52 screens pass.
Pre/post backups and exact encrypted actual configuration (104 members) verify;
HTTPS200. Existing owner rollout/choices preserved, no new test/customer activation.
Original missing REFERENCES on bootstrap Contact is fixed narrowly for migration
owner. Ownership-preserving schema rehearsal succeeds; previous-image compatibility
is only startup/read-only: old Company inserts lack new required fields, so future
rollback must not reopen affected creation workflows without a tested correction.
Three older scratch DBs archived/retired; latest privileges2 retained. JCL setup
GET confirms empty integration/callbacks off. Two limited partner grants are owner-approved in call_b018bbcbb4084e49bfefee5d17b4e58d
and confirmed in Meta: Rokkad phoneMessages+automaticphoneview and WABAtemplateview,
JCL ownership retained. Existing platform runtime still has its original3 assets.
Owner approves separate runtime+limited assets in call_6b3946b5ef424533958dad45eac91005.
Meta creates JCL WA Runtime Employee61596147831487 and readback confirms exactly
app29073144055649491 Develop(autoTest/Insights), phone1839207803762347 Messages/
autoPhoneView, WABA1845603269778871 TemplateView. No platform sender assets. Long
name JCL WhatsApp Runtime was rejected; shorter name succeeds, no duplicate created.
Token wizard staged with60days and only whatsapp_business_management/messaging;
no token generated. One-use encrypted handoff/CurrentUserDPAPI synthetic test passes
under Windowsrajes. Ask action-time token+app-install/local-custody approval before
Generate token. Do not repeat partner grants/system-user creation/asset assignment.
Then read-only exactJCLMeta checks, callback and separately approved live test remain. Existing platform token must not be expanded/reused.
Root remains23db with pre-existing work preserved; docs recorded in isolated
workspace-whatsapp-records worktree based on cdae. See release record before
another rollout action. Earlier checkpoints below are historical.

27 October cutover checkpoint: the first maintenance attempt rolls back safely to
f3889dc1714f (HTTPS200, original schedules). Four additive migrations remain applied:
Orgs0012/0013 and Notify0004/0005. Notify0006 fails atomically because bootstrap-owned
platform_whatsapp_contact lacks REFERENCES for rokkad_prod_owner. Only that REFERENCES
grant is added; no table ownership/runtime privilege change, DB restore or schema
reversal. All failed-attempt evidence is retained in task/host attempt-1-preserved.
The original scratch rehearsal stripped ownership/ACLs and missed this; use the
fresh ownership-preserving rehearsal before retrying. switch-proof is refreshed
for recreated baseline containers. PR32 is already merged; do not merge again.
Same explicit deployment authorization remains valid; no customer/test activation.

27 October deployment approval: user answers call_560628dce2c0401387a3b71f33e09b62
with "Approve encrypted backups and code-only deployment". This explicitly covers
the encrypted image and encrypted release/rollback configuration (existing runtime
credentials/platform token), existing R2 bucket/prefix and unchanged recipient, PR32
merge and eight-migration maintenance release. It excludes new JCL credentials,
customer-check activation and any new sending. The earlier publication block is
resolved: image download verification passes and all 105 prepared members decrypt
and match with the established key. PR32 merges as cdae10fc98684a3a89bc6cfe8014a1b5c55e71e6.
Exact source remains 4d104935, image39b4905fca1b. Authorization is recorded in the
task's authorization.json. First cutover stops before maintenance because its
non-secret prepared-inputs-verified.json receipt was only local; that receipt is
copied to the private host directory. The same approved cutover resumes at the
pre-release backup. Production acceptance is IN PROGRESS; consult task phase/logs
before taking another deployment action. No repeated approval is needed for this
same scope. Do not rerun publication or create another key.

27 October ordered release preparation: user requests proceeding after green CI.
PR 32 exact head 4d104935 has all eleven substantive gates green and is mergeable;
it remains draft/unmerged. Host candidate image 39b4905fca1b matches all 2229 files.
Eight pending migrations pass a production-schema-only scratch rehearsal with
fictional legacy rows, runtime grants/forced RLS and previous-app/new-schema startup.
The successful scratch DB is rokkad_wa_schema_20261027_4d104935b; the first scratch
DB without the b suffix retains a live-wrapper target-mismatch diagnostic. No real
business rows are copied. No production wrapper/protection is relaxed.
Current source/rollback inputs and migration-aware cutover, page/financial probes,
recovery/finalization helpers are prepared under .tmp/workspace-whatsapp-release-20261027.
Private host directory is /home/rokkad/deploy/cutover-20260924/workspace-whatsapp-20261027-4d104935eb5e.
Exact candidate-image recovery verifies 31 OCI blobs with the existing key; no new
key/custody task. An initial recovery command is auto-review rejected, then permitted
after proving the image contains no runtime credentials, DB or media. Actual R2
publication is separately REJECTED because trusted user content does not explicitly
authorize these artifacts/destination. Do not bypass. The prepared approval covers
encrypted image and encrypted release/rollback config (existing runtime settings/
platform sender credential), existing bucket rokkad-production-backups/releases/v1/,
unchanged recipient, upload/download/decryption verification, then code-only release.
No migration-owner/new JCL credentials, DB or media enter that configuration archive.
Neither publish_candidate.py nor preserve_prepared.py has been executed. R2 publication,
PR merge, production migration/deploy and all new sending remain unperformed.
Preserve owner policy/current choices. New Meta grants/tokens and a live JCL test
need separate concrete authorization; do not reuse older owner pilot approvals.
See docs/implementation/workspace-whatsapp-release-preparation-20261027.md.

27 October appearance release accepted: PR34 merges fc02ee77; production image
6e68a524941f matches source ba2443cb, with 2,238 hashes per reader and no migrations.
Light/Dark/System uses the browser's constrained theme key and stays independent
of account-owned Guided/Compact density. Use semantic --rk/Bootstrap colors and
locally pinned Bootstrap Icons 1.13.2 beside labelled actions. Print/invoice paper
colors remain light; Django admin retains its native control. Exact image/config
recovery, pre/post backups, canonical/financial parity and public browser/assets
acceptance pass. WhatsApp configuration, choices and activation gates are unchanged;
the dirty root stays preserved. See [release evidence](../../../implementation/icons-color-mode-release-20261027.md).

27 October customer continuation: PR 32 now includes WhatsApp-only Party contact
challenge/consent/STOP from retained PR 28, without SMS helpers/transports/account
models. Two new Party tables bring the registry to 165 and candidate migrations to
eight. The exact Workspace allowlist defaults empty; challenge issuance/consumption
requires current sender, callback revision and delivered connection acceptance.
Choices are independent append-only requested-document evidence. STOP is processed
even when challenges are off, covers matching shared/legacy-formatted contacts and
deduplicates provider IDs. Current contact/source revision is mandatory; changing
back cannot restore proof/choice. No customer dispatch path is opened. Mixed inbound
callbacks lock Company/integration before receipt/job locks. Current configuration
is rechecked after HMAC snapshot. Malformed callback shapes return 400. The original
CI boundary error is corrected by keeping business-write checks before the private
WhatsApp permit guard; all other original hosted suites passed. 43 focused tests
and eight-migration isolated rollback/replay pass. The broader 276-test suite
passes in 380 seconds; source `2cfb048c` is pushed to draft PR 32 and hosted CI
is running. Ruff/Black, Django/migration drift, imports, hygiene and 3330 links
in 891 current docs pass.
No deployment, live access grant, token, callback or message is authorised by this
coding increment. Continue genuine Meta authorisation and controlled JCL acceptance
after review; do not duplicate the submitted access-verification form.
The browser recheck after the customer suite still confirms business Verified,
access In review and App Review Not submitted. Screenshots are in the existing
task folder with `*-recheck-customer-candidate.png` names; the App Review tab is
kept for continuation. No new Meta permissions or forms are changed.

27 October implementation continuation: new isolated branch/worktree
`work/workspace-whatsapp-acceptance-20261027` /
`.worktrees/workspace-whatsapp-acceptance-20261027` implements a WhatsApp-only
business-number/identity and controlled connection-test candidate. Main app source
is unchanged. Draft PR 32 is open (https://github.com/rajeshr188/rokkad/pull/32),
initial application source 4645102e; current customer continuation and CI outcome are above. The boundary CI suite now
explicitly runs Notify regression/acceptance modules. Do not merge the retained
mixed SMS PR 28. Two new Workspace evidence
tables, six owner migrations, forced RLS/composite/immutability guards, a signed
separately consented own-number review, committed single claim, default-empty
operator policy and exact recipient/configuration delivery matching are in place.
Only the worker's process-local test permit can enter Notify WhatsApp dispatch;
ordinary customer sending stays closed pending its own proof/consent/use-case slice.
Callback enablement is separate from sending. Canonical namespace reversal uses
`/w/jcl/notifications/webhooks/whatsapp/cloud/`; earlier notes saying `/notify-v2/`
under `/w/jcl/` are corrected before any JCL registration. Preserve the existing
platform callback and platform owner policies/choices.
70 focused tests pass; the latest-unknown regression plus two affected delivery
reruns also pass. Actual owner-settings test-DB rollback/replay, migration drift,
Django checks, Ruff/Black, import boundaries, repository hygiene and docs pass.
Local wrappers/evidence are under `.tmp/whatsapp-jcl-customer-20261027/`; the
separate test database is `test_rokkad_workspace_wa_20261027`. No secret is copied
into the worktree. The customer WhatsApp-only extraction is staged above. Next: actual Meta
authorization and honest review evidence. No deployment,
live migration, token, access grant, callback write, message or activation occurs.
See [implementation](../../../implementation/workspace-whatsapp-acceptance-20261027.md).

27 October app-authorization inspection: Rokkad Platform's authenticated dashboard
still offers Become a Tech Provider. Its confirmation explicitly describes access
to data owned by other business portfolios and requires business verification,
access verification and App Review. It warns the Tech Provider identification
cannot be reversed. The owner subsequently approves the declaration
(`call_1021c3fa0ae64c74b080e689dfce38c7`); the agent clicks it and fresh UI removes
the enrollment card and exposes Review / Verification / App Review. Declaration
is COMPLETE, not provider approval; do not repeat it. Verification confirms
Rokkad portfolio 1758180855292885 is Verified. Access verification is separate:
its form is prepared with SaaS Platform, managed portfolios Rokkad
and JCL, https://rokkad.com/ and a truthful explanation distinguishing planned
client messaging from current platform-to-owner sending. The owner explicitly
approves submission (`call_aca413cd6c754e45bb25b0ae69dbbaf7`); Submit verification
is clicked once and Meta confirms Submitted / In review on 27 October. Meta says
it will reach out within 5 days if more information is needed; this is not an
approval deadline or Verified result. Do not submit again. Meta sets deadline
26 December 2026 to avoid app restrictions. App Review draft 29207549582208937
is Not submitted and requests both WhatsApp permissions plus public_profile;
it needs allowed-use descriptions, screencasts/API tests, data handling and reviewer
instructions. Do not certify missing workflows or submit invented evidence.
Both WhatsApp permissions previously showed Ready for testing,
not evidence of approved cross-business production access. The direct Tech Provider
onboarding panel renders blank; the dashboard entry exposes the actual dialog.
Retain the existing app and separate JCL ownership. No new app, token, partner grant,
callback or production setting is created. The subsequent local acceptance
candidate is recorded above; genuine App Review evidence and customer proof
remain while access verification is in review. Evidence in
`.tmp/whatsapp-jcl-customer-20261027/`: `tech-provider-verification.png`,
`access-verification-draft.png`, `access-verification-submitted.png`,
`app-review-requirements.png`.

The owner selects JCL as the first Workspace-to-customer WhatsApp Workspace on
27 October and then chooses a dedicated JCL business number. The earlier proposed
personal number ending 6981 is withdrawn as a shop-sender candidate; it stays on
regular WhatsApp Messenger with the existing Rokkad owner pairing. No personal
account migration/coexistence investigation is needed. The owner supplies the
dedicated Indian JCL number ending 2536, initially reporting no WhatsApp account.
Its subsequent Meta phone verification and Connected status are recorded below.
The owner confirms JCL has no Meta business portfolio. Browser access recovers
through a fresh tab in the same Chrome browser; only Rokkad is listed in its
portfolio selector. With the owner's explicit creation/Commercial Terms approval,
J Champalal Pawn Brokers is CREATED as portfolio 1304699488403826, administrator
Rajesh Rathod / rajeshrathodh@gmail.com with Full access Everything. Optional
social assets and invitations are skipped. Its generic home page requires a
Page/Instagram profile, but direct Business settings works.
Tab 816827507 prepares a new WhatsApp profile with the same display name and
Finance and Banking category. The owner's subsequent setup attempt shows error
2655102 requesting business contact information. Fresh inspection confirms legal
name, address, business phone and website are blank; email is Pending confirmation.
The CAPTCHA is now visible but expired. The owner supplies exact legal name
J Champalal Pawn Broker (singular), Vellore shop address/PIN 632001, and confirms
no website or public social Page. The owner approves public Page creation,
Pages Policies and contact-profile save. On resumption tab 816827522 already
shows Page creation success; do not create a duplicate. Page setup is completed
with approved address/phone, exact singular legal name, Pawn Shop category and
contact bio; optional artwork, WhatsApp-app linking and invitations are skipped.
Actual URL https://www.facebook.com/profile.php?id=61595632123474 is accepted
in JCL Business info and Changes saved is confirmed. Tax ID stays blank; email
remains Pending confirmation and business Unverified. This is contact-profile
acceptance, not proven WhatsApp eligibility. Tab 816827507 now has singular
WhatsApp display name and actual Page URL. The owner explicitly approves the
separate WhatsApp/Cloud API terms and retry. On resumption the UI is already past
Details and at number entry; do not repeat that completed step. Add a new number
is selected and the dedicated Indian number is entered. Meta then confirms a
verification SMS sent to the correct number ending 2536; tab 816827507 is handed
off at Verify your phone number. The owner completes the code directly and Meta
now confirms Phone verification completed. No code is requested/read/stored by
the agent and no resend is made. The final Create a new Messaging account form
is prepared as J Champalal Pawn Broker, Asia/Kolkata. The owner approves Finish
and its WhatsApp/Cloud API terms. On resumption account creation is already
complete; do not click/recreate. Messaging account/WABA 1845603269778871 is Approved,
owned by JCL portfolio 1304699488403826. Presence asset 1839207803762347 initially
shows Pending, but the later WhatsApp Manager phone list shows Connected and
explicit phone-number ID 1395719510295537. Do not confuse these IDs. No payment
method/currency exists on the messaging-account summary; business Unverified and
profile email Pending confirmation remain the last inspected state. Rokkad's JCL
Workspace still has no integration; API authorization/webhook/identity and
controlled delivery acceptance remain next. The earlier contact
error no longer blocks reaching number verification; full eligibility is unproven.
Do not copy Rokkad's address/site or infer a lending-policy rejection from this
contact-detail error. No customer message, token, app permission or Rokkad runtime
setting is created by this account completion. Do not recreate the portfolio
or re-request its creation approval.
Preserve personal pairing/consent and Rokkad's assets.
Never substitute Rokkad's platform sender ending 0839. A 05:28 IST read-only audit
finds JCL active but no Workspace integration, active WhatsApp templates, jobs or
status receipts. Existing platform-to-owner pairing/consent/history are separate.
Continue the [Workspace acceptance plan](../../../plans/workspace-whatsapp-cloud-integration-acceptance.md)
without restarting SMS. Current credential/configuration readiness is not a
delivered acceptance test; PR 28 identity work also needs the controlled test flow.

The owner-approved PR 29 code-only deployment is COMPLETE: main merge
`c2f193dd`, source `15ee6874`, exact image `f3889dc1714f`.
All eleven hosted gates, 2209-file reader parity,
89-table paused parity, installed owner sender checks,
actual configuration recovery and pre/post remote backups pass. Site is open.
JCL setup/subscription true, service false and pairing revision 9 are preserved;
all current policy/mappings/limits and delivery history stay unchanged. No test
or notice is generated. The service helper/check-only unit are installed inactive
without a sending binding; approved service template is not sending authority.
An outdated read-only consent assertion caused the first cutover to restore the
prior release; corrected probe and same image then pass. No app source fix,
database restore or migration occurred. Do not ask for deployment approval again.
Continue Workspace-owned sender/customer onboarding; SMS stays deferred.

The exact service template is now approved: UI Active - Quality pending and API
APPROVED, English UTILITY, exact four-variable body for `1588586743041966`.
All three sender children pass actual hardened GET-only checks with read-only DB
connections. Prospective service policy/mapping remain check-only; do not enable
service under the current setup/subscription approval. Code-only switch/rollback
inputs preserve the accepted rollout; 101 encrypted prepared members verify with
the established key. Exact staged-image recovery and off-server ciphertext verification pass
(30 OCI blobs); the code-only release awaits the final deployment decision. No new key
or owner consent task exists for code-only preparation.

The exact owner-approved service template is submitted on 27 October as
`rokkad_service_update_v1` / `1588586743041966`, In review, English Utility,
zero sends. Do not resubmit or infer approval/activation. Source `15ee6874`
passes all hosted gates (CI 40397226966); staged host image `f3889dc1714f`
passes 2,209-file parity, 22 wrapper cases, unit syntax and restricted read-only
startup. Actual credential-fed readiness and real service scope remain next.

27 October continuation: original service source `8c5d2e22` passes every hosted
gate in CI 40370919271. The isolated PR 29 worktree now adds an exact-source,
credential-fed Linux service sender and check-only unit; 22 service/subscription
boundary tests pass on Windows and offline Linux. New source requires fresh
hosted/actual-host acceptance. Meta's exact four-variable English utility form
is filled, awaiting submission confirmation; never treat it as approved or active.
The 02:01 IST restricted read-only production audit preserves the accepted image,
JCL choices and all existing rollout limits. Service/customer sending stays off.

Latest execution is complete: the owner-approved setup + subscription rollout
is deployed as source `25709faf`, main merge `4b9f2ef5`, host image `91a553785949`.
All eleven hosted checks, actual installed sender checks, image/config recovery,
89-table paused parity and pre/post remote backup checks pass. The site is open.
Scope remains the exact JCL/JSK/Lakshmi owner bindings, 27-29 October 09:00-18:00
IST, three total first attempts/day, two/contact and INR 10/day reserved across
both workers. Web has no outbound token. No test/backfill/automatic retry or
service/customer activation is approved. Do not ask for the same rollout approval.

JCL's owner saves genuine subscription consent after deployment. At 21:04 IST the
server verifies setup/subscription true, service false, current pairing revision
9 and unchanged Delivery 3 Read / three historical attempts. Saving choices sends
nothing. JSK choices stay false; Lakshmi's owner remains unpaired. No artificial
trial/payment/setup repeat is needed. See the [actual deployment](../../../implementation/whatsapp-subscription-release-deployment-20261026.md).

The independent service-notice command passes nine restricted-role/RLS tests and
is published as draft PR 29 (`5eda2cf4`), not part of the approved image. It admits
only an exact Workspace/announcement/delivery first attempt. Its four-variable
utility template stays unsubmitted/unapproved; the ephemeral test DB is stopped.
Continue [service acceptance](../../../plans/whatsapp-service-notices-20261026.md), then the
reconciled Workspace-owned sender/customer flow. Do not restart SMS or key custody.

Latest 26 October direction: defer SMS setup/MSG91 onboarding as
[FW-034](../../../plans/future-work.md#fw-034-sms-phone-verification-and-msg91-onboarding)
and complete WhatsApp workflows first. Withdraw the outstanding MSG91 signup
handoff. Keep provider choice and draft PR 28 as retained disabled work; do not
restart signup, DLT, funding or SMS activation. Existing WhatsApp pairing, owner
setup, subscription and reviewed service workflows have no SMS prerequisite.
Follow the [WhatsApp completion sequence](../../../plans/whatsapp-workflow-completion-20261026.md).

The deployed subscription wrapper accepts one exact shared setup/subscription
policy while selecting subscriptions only. Both workers use the same daily budget
fingerprint; never override policy privately per worker. The English subscription
bodies retain the exact standardized `Jai Mataji Sa.` prefix without an added
space, and all three exact bodies are APPROVED. Preserve that wording and the
existing setup template; provider approval does not substitute for owner consent.
Existing recovery key/custody remains accepted; do not repeat that task.

Earlier, the owner selected MSG91 for the first phone-verification pilot on
26 October. This resolves provider choice, not terms/funding/sending approval.
Email/mobile signup verification was blocked by reCAPTCHA connectivity; that
handoff is now withdrawn by the later deferral. See the [onboarding plan](../../../plans/msg91-phone-verification-pilot.md)
for actual cost observations and the remaining registration/acceptance order.

On 26 October the owner accepts three-number onboarding: collect business contact
and optional distinct WhatsApp sender without blocking ordinary setup; verify
personal account numbers separately; use requested SMS for general customer phone
confirmation and a Workspace-sender challenge for WhatsApp specifically. Consent
is independent and number/subject/configuration changes invalidate prior proof,
including change-back. Existing owner pairing and deferred WhatsApp login stay
separate. The [local implementation](../../../implementation/phone-verification-20261026.md)
prepares MSG91 Flow with committed bounded claims; no verified SMS account/registration is
ready and all new live flags default off. Production release, external-business
Meta acceptance and a new dated SMS pilot remain separate. Never use a shared
generic verified flag or route customer traffic through the platform sender.

Surepass's 26 October 13:19 IST reply from Gaurav states DigiLocker charges apply
only to successful responses and asks for our expected price/wallet amount.
This does not establish one charge per completed retrieval or reconcile earlier
HTTP 422 charging. Production eligibility, endpoint pricing, repeat-call recovery,
fields/revocation, retention documents and reduced-wallet terms remain open. See
the [reply assessment](../../../plans/surepass-production-readiness.md). Following explicit
owner approval, a non-binding counterproposal was sent at 15:30 IST on 26 October:
INR 3 per completed address retrieval covering required calls, and INR 5,000 pilot
wallet. These are negotiating targets, not agreed prices or payment authority.
The message requests written billing/wallet terms and a technical discussion;
no commercial acceptance or recharge was made.

The owner accepts workspace identity pricing on 25 October: one charge for a
completed retrieval even if staff declines saving; failures/abandonment are
Rokkad's cost. Price and paid activation remain unset. Keep provider cost,
execution/delivery outcome and customer charge separate; unknown delivery is
reconciliation, never automatic billing/retry. Sandbox observations cannot be
retrospectively billed. See the
[charging decision](../../../adr/2026-10-25-workspace-identity-usage-charging.md) and
[delivery plan](../../../plans/workspace-identity-usage.md). The first local slice records
uncharged immutable retrieval observations; it does not fix the outer-transaction
crash gap or prove browser delivery. Paid usage requires both prerequisites.

FW-009 is resumed for Surepass sandbox integration on 24 October. The approved
products are DigiLocker Via Link and Prefill by Mobile; begin with consented
DigiLocker credential-address retrieval. Sandbox approval is not production or
lender eligibility. Keep optional staff guidance, credential KYC address versus
current HOME residence, presenter review and phone possession distinct. Do not
turn mobile-prefill results into verified identity. See the
[sandbox plan](../../../plans/surepass-identity-sandbox.md) for confirmed access and pending
contract review; do not persist tokens or real identity fixtures in this checkout.
The first no-PII console session succeeds, but the sandbox hosted link reaches
government DigiLocker login; sandbox does not establish that identity data is
fictional. The attended probe still only initializes/checks progress. The connected
Party sandbox preview now has a separate Workspace-owned session table, server
status/download checks and a transient name/address display; preview alone never
persists identity fields or changes verification flags. It defaults off behind test-Workspace
and explicit self-test/tester settings. On 25 October the owner reports a successful
real-account mobile-prefill lookup and authorizes an attended test with their own
DigiLocker account. Fictional credentials are no longer a prerequisite. Require
the account holder's explicit versioned self-test consent and DEBUG=False; the
participant handles government sign-in and consent. Later on 25 October the owner
confirms completing the full verification journey and fetching their Aadhaar
details in the test. Record this as owner-reported end-to-end sandbox acceptance,
not independent inspection of identity data or production approval. Never capture
real preview data in screenshots.
See the [sandbox boundary](../../../adr/2026-10-24-surepass-sandbox-party-preview.md); production
consent/evidence and durable remote-call reconciliation remain separate work.
The sandbox page uses `Referrer-Policy: same-origin`, with `noreferrer` on the
external hosted link. Do not restore `no-referrer` on the form page: Chrome then
sends `Origin: null` for native POSTs and Django correctly rejects them. Keep CSRF
validation enabled and do not trust null origins.
After successful retrieval the owner requests proceeding. Optional self-test
address review/save now requires separate retention consent and creates only an
unverified, non-default KYC address. Signed proposals expire and bind to the
Workspace/Party/actor/session; a locked one-time save records minimal audit
metadata and keyed revision digests. Initial retrieval consent never implies
retention. No raw Aadhaar document or name is retained by this action; production
consent, retention and durable remote-call handling remain separate. See the
[review/save decision](../../../adr/2026-10-25-sandbox-reviewed-address-save.md).
The owner subsequently confirms the attended save works as expected: the KYC
address is added and existing HOME/default remains unchanged. Local retrieval
and review/save acceptance is complete by owner report; do not repeat real-data
retrieval merely to establish that checkpoint or treat it as production approval.
Surepass's 24 October 17:12 response (read 25 October) confirms Initialize and
Download Aadhaar are required; Status/List Documents are optional. It assigns our
storage policy to us but does not answer provider-held retention, lender eligibility,
billing allocation or retry guarantees. The sandbox now supports explicit local
stop and blocks recorded uncertain outcomes after expiry, including after stop.
These are not remote cancellation or crash-safe dispatch. See the
[production readiness plan](../../../plans/surepass-production-readiness.md). With explicit
owner approval, its provider follow-up was sent on 25 October at 12:48 IST from
admin@rokkad.com to techsupport@surepass.io, cc gaurav.kalra@surepass.io, requesting
replies to support@rokkad.com. Await their answers; no commercial terms were
accepted. The transaction-boundary redesign remains proposed.

Monthly report reads may reuse validated balance inputs only within one source
read, bound to the original loan and Workspace. New requests validate fresh
evidence; financial writers keep the independent canonical reader. Dashboard
aggregates must preserve existing eligibility predicates, SQL missing-value
semantics and a single source snapshot. A persistent balance/queue projection
needs measured justification plus explicit invalidation/rebuild contracts. See
the [read-reuse decision](../../../adr/2026-10-21-bounded-financial-read-reuse.md).

The backup health operator reads small local completion/acceptance metadata,
service state and file sizes, without reading dumps or credentials. Its health
result is recorded evidence, not a new remote download, restore or deletion
authority. Preserve the existing 8 GiB warning, 5 GiB stop, staging reserve,
runtime acceptance and retention gates. See the
[operator check](../../../implementation/backup-health-20261021.md). Future-work review must
distinguish deployed, PR/local and owner-deferred work; dated checkpoints are not
new implementation or production authority.

An isolated database restore must reproduce actual database/schema ownership,
not only table owners or a configured migrator name. Production's database owner
is `rokkad_prod_owner`, with public schema owned by `pg_database_owner`; restoring
into a pre-created bootstrap-owned database does not reproduce that CREATE
authority. Read non-secret ownership/role metadata and establish the correct
isolated target before testing owner-only migrations. The
[26 October release](../../../implementation/integrated-release-deployment-20261026.md)
proves this through an actual encrypted-backup restore and six-migration rehearsal.

The owner requests number-only search in the closing loan picker, displaying the
saved principal alongside the borrower. New completed-settlement reviews default
to confirmed collection/return; this is an editable proposal, never authority to
post without confirmation or to reinterpret existing records. Retain explicit
unspecified cash/handover and old bound submissions. Historical handover correction
uses the existing append-only confirmation service, preserving financial evidence
and explicitly unrecorded recipients. See the
[implementation record](../../../implementation/closing-picker-handover-20261021.md).

Owner decision reports extend existing Reports and downloads, not the financial
model. Monthly principal movements include non-cash renewals/checkpoints;
cash, upfront deductions, interest concessions and profit are distinct. Historical
restatements do not create new cash and ordinary reversals do not prove refunds.
Ageing reuses the existing monthly-coverage reader with page-only screen totals;
current collateral reports use guarded saved assessments without refreshing risk.
See the [report contract](../../../adr/2026-10-20-owner-operational-reports.md).

Large monthly statements and portfolio summaries use the existing report worker,
with private expiring LoanReportJob results, explicit preparation, frozen monthly
cutoffs and a repeatable-read/read-only source snapshot. Prepared values are
temporary output, never balance authority; view and export grants remain separate.
See the [delivery boundary](../../../adr/2026-10-21-background-owner-summaries.md).

Portfolio summary uses the canonical recorded-balance fold in batches, preserving
all ordinary loans, selected dates and unavailable-history warnings. Keep its
separate paged integrity audit; do not restore a full evidence-quality/report
bundle merely to populate summary cards. See the
[timeout correction](../../../implementation/portfolio-summary-timeout-20261020.md).

Large compact current Form E selections require the measured background fallback:
one temporary Loans-owned/RLS-isolated report request, an independent restricted
report command and a private actor-bound download. This is separate from saved
physical books and risk monitoring. The report worker's claim requires a direct
PostgreSQL connection; no transaction-pooling proxy. Keep export/lifecycle/activity
rechecks, exact scoped cleanup and retained-report rollback safeguards. See the
[decision](../../../adr/2026-10-19-background-current-form-e-reports.md).

This is durable project guidance. [Status](STATUS.md) owns current delivery and
blockers. All earlier decisions, owner clarifications and execution notes remain
in the [17 October snapshot](../2026-10-17/INDEX.md), with exact
original bytes and checksums. Read the relevant historical section before acting
on an old source/import/customer-specific instruction; a summary is not a new
financial authorization.

## Product and tenant foundation

Rokkad is shared-schema pawn-lending SaaS. Supported business apps are Party,
Loans, Rates and Notify v2. Retired DEA/accounting, Girvi, Contact, Product and
legacy Notify must not return as dependencies. Historical migrations, explicit
compatibility routes and Party contact permission aliases are intentional.

Adding Workspace-owned models also requires updating the exact registry test
inventory. Broad journey checks need migration-seeded role templates; after
transaction-test flushes, use a fresh test database when retained seeds are absent
instead of treating a reused database as equivalent to fresh CI.

Workspace-owned rows require direct non-null ownership, forced PostgreSQL RLS,
registry coverage and restricted-role isolation tests. Workspace resolution,
membership, ownership, lifecycle, billing, authorization and entitlements remain
separate checks. Read [control-plane contracts](../../../architecture/control-plane-contracts.md)
before changing them. Never infer authority from the selected Workspace alone.

Use ordinary Django and existing services/selectors/commands. Keep posting and
lifecycle mutation out of views, calculations out of templates, and cross-app
reads at existing facades/selectors. KISS never overrides evidence, tenant or
accounting safeguards. See [constitution](../../../constitution.md), [ADRs](../../../adr),
[domain guides](../../../domain) and [dependency policy](../../../implementation/dependency-policy.md).

## Origination, corrections and source evidence

The owner reverts the local tabs-only loan-detail change on 24 October. Retain
the existing Page layout choice between Tabs and Classic and its browser-saved
preference. Guided/Compact density and PDF layouts remain separate. See the
[layout decision](../../../adr/2026-09-25-loan-detail-layout-trial.md).

The owner requires lifecycle analysis, agreed findings/scope and before/after
review before the next consolidation implementation. The
[23 October review](../../../implementation/loan-lifecycle-consistency-review-20261023.md)
is analysis, not an accepted new correction contract. RA00692 is owner-confirmed
active/resolved. D00062's owner confirms no settlement money and no physical
return; its later handover assertion was associated with a default-change
adjustment and is not proof of an actual return. Do not infer automatic historic
rewrites or authorize a live correction from that explanation. Retained-native
earlier-payout recovery already exists; investigate its routing before proposing
another mechanism. The analysis found reversal preflight could omit final custody checks;
positive presentation is not proof the locked writer will accept the graph.
The owner's subsequent proceed advances to the
[proposed scope and comparison](../../../plans/loan-lifecycle-consolidation-20261023.md).
The before/after review requirement remains; prepared simulations are not a
released correction capability or authorization to alter D00062. Do not replace
unknown current interest with zero or the original mistaken settlement amount.

The owner requests explanatory Guided and routine Compact presentation, initially
limited to New loan entry and then recorded more broadly as FW-031. After reviewing
and accepting the local implementation, the owner explicitly resumes FW-031 and
requests one combined commit with the lifecycle work. Guided / Compact now spans
the authenticated application, including origination/final review, corrections,
servicing, release and handover. The existing UserProfile stores the constrained
personal enum, default Guided; a self-only CSRF-protected POST saves it across
Workspaces/devices. The shared switch preserves current input/files. My account
provides the ordinary form without JavaScript. Only optional guidance collapses;
required facts, amounts, warnings, custody evidence and confirmations stay visible.
Never use account age or density to infer experience or financial authority.
See the [density decision](../../../adr/2026-10-23-personal-application-density.md).

The [local lifecycle implementation](../../../implementation/loan-lifecycle-recovery-20261023.md)
adds bounded mistaken whole-closure correction through existing immutable reversal,
obligation, custody and audit evidence. It requires explicit non-receipt, continuous
custody, checked items and source/reason; no actual money or return is inferred.
Compensation uses the erroneous effective date and current recording time. Current
dated custody excludes the specifically corrected false assertions; originals and
issued copies remain. Native/opening/recorded interest keeps its saved calculator.
Independent completed batches need bound writer evidence; shared/ambiguous receipts
remain reconciled together. Loans 0101/data_portability 0034 and servicing bundle 10
are the local schema/transfer boundary; production and D00062 are untouched.
D00062's read-only source check confirms aggregate opening review 2 and a three-loan
independent completed batch. Broader density delivery is
[FW-031](../../../plans/future-work.md#fw-031-broader-guided--compact-experience).
The earlier browser-local New loan preference is retired without silently
promoting it to the global account choice. Density is personal display state,
excluded from Workspace financial settings, servicing bundles and print profiles.

Routine entry exposes customer/loan, collateral, agreement and amounts. Keep
payout status explicit and compact; a date is never evidence of payment. Current
monitoring and compatibility reference disclosures belong in details/setup.
Existing transactions remain available contextually; optional book checks use
the existing post-entry reconciliation, preserving retained claims/cutoffs.
See the [presentation record](../../../implementation/unified-loan-entry-ui-20261020.md).

The owner accepted one ordinary preparation with an explicit payout boundary.
Completed-payout drafts keep unconfirmed actual facts in PawnLoan's versioned
recording_preparation input and ordinary collateral/photo rows. Save and review
must not claim numbers, freeze prospective terms or post money. Confirmation uses
the existing recorded admission and clears pending input only with recorded
disbursal evidence. Servicing purpose is independent of New loan defaults. Keep
old signed/profile contracts and genuine retained approvals. See the
[decision](../../../adr/2026-10-20-loan-preparation-and-payout-timing.md).

The accepted preparation refinement keeps common editable facts in ordinary rows;
`loan-rows/1` metadata stores additional original-record input, while retained full
payloads remain readable. Browser edit revisions include items/photos. Saving may
defer valuation readiness or preserve a disclosed original-cash discrepancy;
confirmation stays strict. Preparers may review an agreement without posting or
running historical admission simulation. Full completed-history preview and all
confirmation commands retain their operation grants. Combined completion now uses
the operation grants described below. See the
[refinement decision](../../../adr/2026-10-20-canonical-loan-preparation-and-review.md).

Closing mode must be explicit and independent of loan entry defaults. Current and
completed full release use the ordinary saved-contract/date-aware settlement
calculator; the monthly-only completed receipt/renewal gate must not restrict full
release. Preserve combined-current versus independent-completed payment meanings,
unknown handover custody and existing evidence/retry contracts. See the
[closing refinement](../../../adr/2026-10-17-explicit-closing-mode-and-shared-contract-checks.md).
The owner explicitly left JSK WH02306 unchanged after the diagnostic review;
workflow work is not authorization to correct its recorded release.

The release navigation has one Releases destination: complete per-loan history,
secondary grouped submissions and contextual closing help. Groups are retained
submission evidence, not complete release history. Closing selection searches
active loans with outstanding collateral; relationship selection searches Parties
under its own edit permission and source/Workspace-bound token. Reuse the existing
Select2/Party search patterns rather than introducing another selector framework.

The Loans directory can hand selected IDs to the ordinary closing flow or combine
existing audited collateral labels. Selection is a convenience, not authority:
recheck Workspace, permissions and current eligibility; retain explicit closing
mode and final quote confirmation. The 20-loan directory cap and page selector
must not silently become an all-filtered-results action. See the
[list-action record](../../../implementation/loan-directory-actions-20261019.md).

The loan directory defaults to Active when status is absent; explicit `state=`
means All statuses and must survive paging, export and return navigation. Source-only
bookmarks retain their source scope. Clearing all filters returns to Active.
The performance follow-up uses validated admission anti-joins, blocking-only setup
facts for the banner and existing batch accrual evidence for optional balances.
Invalid source bindings remain visible; an archive FK alone is not admission.
Detailed setup guidance and canonical servicing checks remain independent.
Prepared evidence stays request-local and loan/Workspace-bound. Failed preparation
falls back to ordinary per-row results, never an invented zero. Current delivery
and acceptance are recorded in Status.
The approved list-UI refinement shares coarse selection eligibility with the
server action, highlights the current status view and uses a contextual sticky
selection bar. Browser storage keeps selected-ID subsets only, never lending
authority; command-time permission, state and collateral checks remain mandatory.
Balance loading remains page-scoped and optional. Removing a licence filter also
removes its dependent series; Excel still exports every matching page.

The 23 October local loan-list change defaults missing status to Active. Explicit
`state=` means All statuses and must survive generated/export/return links;
dropping that empty parameter changes the selected view. Source-only bookmarks
without status keep their retained-record scope. This avoids historical admission
checks on ordinary entry but does not optimize All statuses or per-loan balances.

The separate 23 October performance follow-up uses validated admission anti-joins,
blocking-only setup requirements for the banner, and existing batch accrual evidence
for optional page balances. Invalid source bindings remain visible; an archive FK
alone is never admission. Detailed setup guidance and canonical per-row servicing
validation remain independent. Prepared source evidence stays request-local and
loan/Workspace-bound; failed preparation falls back to explicit per-row results,
never an invented zero. See the local performance implementation record in Status.

Direct, earlier-paper and supported imported/opening loans share PawnLoan
servicing capabilities. Entry method describes source evidence; it must not
invent a separate later lifecycle. Number reservations and historical ranges
must coexist without reassigning original numbers or consuming new-loan counters.
Frozen original agreements, completed money/custody actions and source documents
remain immutable. Supported corrections append evidence/compensation, validate
predecessors and dependent history, and preserve real cash and history limits.

Use the [unified recording flow](../../../flows/unified-loan-recording.md),
[shared correction flow](../../../flows/correct-a-disbursed-loan.md),
[origination consolidation](../../../implementation/loan-origination-consolidation-20261014.md)
and [financial read models](../../../domain/pawn-loan-financial-read-models.md).
Borrower/collateral fact correction and principal/agreement correction have
different evidence/dependency gates. Never substitute a raw model update.

Origination borrower debt uses the existing current collection-position reader,
including eligible pending interest without posting; unknown balances cannot
be represented as complete totals. New loan and Edit draft share presentation,
not submission identity or approval authority. Original paper date/number/source
need explicit source checking. Earlier draft dates do not establish actual payout.
Direct New loan/Edit draft amount summaries are advisory server calculations,
without submission tokens, photos or financial writes. Relevant edits remove old
amounts immediately; late replies must not restore them. Recalculate is beside
the breakdown. Approval retains authoritative policy/price/evidence checks.
Appraisal-only lending hides the price status and explains the staff-appraisal
basis; required-price problems remain visible near collateral valuation. Paper
entry retains original agreement review, independently of current prices.
See the [routine UX record](../../../implementation/origination-ux-20261018.md).

On 23 October the owner resumes FW-026 for implementation using existing role
grants. SIMPLE combined completion requires data view, approval and disbursal,
plus LTV-exception authority when applicable; ownership is not a financial action
grant. The shared action list applies to UI, POST and locked service, including
retry and revocation. Create/edit retain their separate permissions. EXTENDED
allows handoffs or the same authorized person across stages. Workflow selection
and role management remain owner-controlled. Existing grants are not rewritten;
staff already holding both grants become eligible in SIMPLE on release.
See the [decision](../../../adr/2026-10-23-authorized-staff-loan-completion.md).
Named staff roles [FW-025](../../../plans/future-work.md#fw-025-owner-managed-named-workspace-staff-roles)
and optional mandatory independent approval remain deferred. The broader proposed
Workspace choice can prevent self-approval; requiring a third payout actor needs
its own decision. No production role/workflow changes or deployment are authorized.

The owner separately defers same-screen single-click New loan completion as
[FW-032](../../../plans/future-work.md#fw-032-single-click-new-loan-completion). Keep the
current Review loan / Confirm payout journey until explicitly resumed. The future
proposal combines creation/approval/payout after visible same-screen agreement
review and explicit actual-payment confirmation within SIMPLE, retaining Save
draft, current permissions, atomic numbering/posting and exactly-once retries.
It is not a third workflow mode or current implementation authority.

The [origination review/recovery decision](../../../adr/2026-10-17-origination-review-and-safe-recovery.md)
keeps standing setup, frozen agreements and monitoring separate. Unposted mistaken
register/product recovery for an issued draft explicitly cancels/links the old
identity to an unnumbered replacement, preserving item/photo identity. New
unnumbered preparations correct scope normally; no posted agreement can move.
Portable preparation references remain source-local evidence. The owner confirms
all current paper agreements use full monthly interest; do not invent a weekly
paper agreement or silently replace a different saved rule. See the
[capability matrix](../../../implementation/origination-simplification-20261017.md).

Retained aggregate opening-review/2 corrections preserve their original-principal,
inclusive-anniversary, first-month-paid and cumulative HALF_EVEN rules; do not
upgrade them to monthly checkpoint shapes. Their corrected portable graph requires
[servicing bundle 8](../../../contracts/loan-servicing-bundle-v8.md), also required for
unserviced native policy-1 corrections retaining their legacy calendar and explicit
original proceeds. Later legacy servicing still requires connected reconciliation.
A pure rate proposal
cannot establish unrecorded payments or authorize production application.

Represented positions and actual source transactions are distinct evidence.
Optional paper-book assurance cannot disable otherwise supported servicing.
Required missing transaction evidence remains a blocker for the affected action;
monitoring/balances must not fabricate unavailable payout or receipt histories.
See [represented-position coverage](../../../implementation/represented-position-coverage-20261016.md).

Portability owns versioned wire contracts independently of model metadata.
Published schemas/row definitions, source aliases, hashes, identity bindings and
immutable provenance are not generated debris. Generic model import cannot admit
Loans graphs; supported admission/restore services enforce their own gates.
Historical evidence-only archives do not imply an operational loan. Restored
closed positions must not invent opening grace or financial events. See
[portability constraints](../../../domain/loans-portability-constraints.md).

The approved [business lending terms change](../../../implementation/business-lending-terms-20261017.md)
uses the existing policy resolvers and narrow rate/tenure/upfront-interest actions.
Independent New loan screen defaults use LoanEntryPreference with scoped legacy
fallback; they do not append financial policies or select repayment/closing mode.
The retained policy-default reader preserves existing repayment form behaviour.
New preferences need setup/package profile 5 and the Loans 0093/data_portability
0032 boundary; old published profiles remain unchanged. The owner approved
[approval numbering](../../../adr/2026-10-17-loan-number-at-approval.md) after confirming
numbers are used externally only after payout. The released Loans 0094 implementation
keeps new drafts unnumbered (`Draft #<id>`); first approval issues the permanent
number, retained on reopen/cancel. SIMPLE combines this with payout. EXTENDED
numbers at approval. Original-number claims and existing numbered drafts retain
their identity. Completed-payout admission can review/claim a number for an
unnumbered preparation without inventing a prospective approval. Drafts cannot print
loan tickets or draft PDF previews; approval enables tickets with the permanent
number, even before payout. Exact recovery must match the schema/guard boundary.
Loans 0093/0094 and data_portability 0032 are live; see the verified
[origination/numbering release](../../../implementation/origination-numbering-release-20261017.md).

Paper entry now prefers a known dated setup reference; it need not recreate
economic setup today merely to retain that reference. Current setup remains an
explicit compatibility fallback, and missing references remain unknown/explicit.
Current monitoring resolves independently; do not manufacture a historical
appraisal or reference limit from monitoring thresholds.

The owner approved [one-loan LTV exceptions](../../../adr/2026-10-19-loan-ltv-exceptions.md):
separate `loan.ltv.override` authority, reason-required proposal, final approval
rechecking both grants, immutable normal/effective limits and authorizer evidence.
The accepted effective limit governs saved headroom and partial releases; current
monitoring thresholds remain independent. Do not inherit exceptions into renewal,
split or replacement loans, or invent retrospective approval for paper history.
This is local implementation, not authorization to change existing live loans.

## Monitoring and valuation

The owner approves task-focused dashboard presentation: Today, Business overview
and Loan health. Existing roles choose a default; URL switching does not grant
authority or resume deferred role work. Reuse canonical balances/receipts and saved
assessments, loading only the selected view. DPD/shortfall worklists must match
their current usable evidence populations and disclose unknowns; do not infer
profit, regulatory NPL, acquisition channels or unavailable historical trends.
See the [dashboard decision](../../../adr/2026-10-21-task-focused-workspace-dashboards.md).

Use native owner-page partials for page/fragment parity while retaining substantial
shared includes. Partial rendering requires explicit context and independent
Workspace/action checks; it does not execute surrounding template blocks or reduce
SQL by itself. Follow the [fragment convention](../../../implementation/htmx-template-fragments.md).

Monitoring is a derivative assessment of current debt, DPD, maturity, collateral
coverage and evidence completeness. It does not post charges, choose recovery or
send communication automatically. Saved origination valuation and current
monitoring policy are separate; preservation of a saved method is not proof of
historical business practice.

The owner's preferred new-policy default is CALCULATED_METAL_VALUE across
Workspaces; lower-of current metal and approved appraisal remains an explicit
choice. Existing loan evidence, snapshots and published portable meanings stay
unchanged. Amend the effective policy using its predecessor; do not create an
overlapping unlinked period. Omitted amendment fields retain predecessor values.
Missing/old prices, appraisals, physical custody and paper-book checks remain
independent evidence dimensions. Never turn unknown evidence into healthy coverage.
See [monitoring architecture](../../../architecture/post-origination-loan-monitoring.md)
and [calculated default](../../../implementation/calculated-monitoring-default-20261016.md).

Workers require explicit Workspace context, bounded transactions and preserved
refresh/recovery contracts. The 20 October bounded efficiency slice scopes both
sides of explicit-ID currentness selection and removes duplicate source-fingerprint
loan loads without changing scheduling or saved results. See its
[verification record](../../../implementation/monitoring-worker-efficiency-20261020.md).
The subsequent accepted due/retry slice adds only derivative snapshot hints:
refresh by local midnight/relevant evidence, capped 5/15/60-minute error retries,
atomic source reset and bounded reconciliation. Use the shared invalidation helper
for every new source writer; setting STALE alone can leave a future scheduling
hint. ERROR diagnostics and canonical daily currentness remain authoritative.
See the [decision](../../../adr/2026-10-20-monitoring-due-work-and-retries.md).
Wider pooling/cross-day reuse optimizations require measurement; the one-hour
large-scale freshness target remains unproven. The
owner paused large local load runs until better hardware; do not resume them
without resumption. See [FW-004](../../../plans/future-work.md#fw-004-launch-scale-loan-monitoring-capacity)
and [worker architecture](../../../architecture/monitoring-worker-lifecycle-and-scaling.md).

## Khata and physical evidence

Ready-made samples retain both Classic A4 (the original fixed built-in renderer)
and Compact A5 (the local editable starter). Classic selection never replaces
custom assignments or creates a fake editable revision. The [sample decision](../../../adr/2026-10-20-ticket-setup-samples-and-paper-presets.md)
records their distinct output and setup contracts.

Unused layout/paper drafts may be deleted only through reviewed, audited setup
actions; any publication, assignment history or issued reference blocks deletion.
Publication and current assignment are distinct. Retirement reviews exact active
scopes and preserves issued PDFs. See the [revision-management decision](../../../adr/2026-10-21-document-revision-cleanup-and-usage.md).

Ticket setup samples are explicitly fictional and setup-administration-only;
they never create a real loan, approval or official issue. Fictional photo media
works only as preview placeholders, never authorized official image evidence.
Real-source previews independently require data-view authority. Samples do not
enable printing of real draft loans. Reviewed paper presets reuse the atomic paired
publication/assignment service and preserve issued PDF bytes. Physical printer
acceptance stays separate. See the [setup-sample decision](../../../adr/2026-10-20-ticket-setup-samples-and-paper-presets.md).
Complete workflow packs carry layout/assets and paper definitions into inactive
destination-owned drafts, with distinct local names on collision. They transfer
no active assignments or evidence of physical stationery acceptance. See the
[workflow-pack decision](../../../adr/2026-10-20-ticket-workflow-packs-and-alignment.md).

The owner retained both Form E workflows on 19 October and authorized
[compact current reports](../../../adr/2026-10-19-compact-current-form-e-reports.md).
Current downloads use variable row heights, all existing columns and bounded
evidence reads; permanent books/layouts and stored exact reprints remain intact.
Form E reports the recorded loan release rather than replaying collateral
movements. Keep expressly unconfirmed handover, partial/reversed events and
missing recipients explicit; do not post or fabricate custody from a PDF.
Compact generation does not resume deferred staff-role or monitoring-load work.

Khata has its own account/limit/custody and interest contract; it is not ordinary
PawnLoan assessment or a revolving repay-and-redraw facility. Preserve agreed
monthly rate units, anniversary calculations, actual principal versus limit,
formal revisions and physical handovers. Same-metal exchange and reduction-return
coverage rules differ. Refer to [Khata workflow](../../../flows/khata-account-workflow.md)
and [confirmed requirements](../../../plans/khata-agreements.md) before changing behavior.
Physical print, source-book and hardware acceptance are separate from unit tests.
Individual collateral identity is not established by a description/photo alone.

## Billing, notifications and private data

The owner explicitly shelves optional WhatsApp login as FW-033 on 26 October and
requests investigation of business/admin/customer number verification. The
[proposal](../../../plans/phone-number-verification-20261026.md) distinguishes channel
control, business sender authority/readiness, recipient consent and legal identity.
Existing owner pairing is not staff/customer verification or login enrollment;
SMS has no delivery provider. New sender onboarding and customer challenges remain
unimplemented proposals; do not change the approved setup rollout or auto-verify
other contacts from a matching number. Phone possession cannot set KYC/roles or
override borrower-message eligibility.

The owner explicitly approves both the reviewed WhatsApp application release and
27-29 October existing-Workspace setup rollout on 26 October. Image `7719ee8ea815`
is live, with no migrations and receipt workers for Workspaces 1/2/3. The installed
policy `existing-setup-first-attempt-20261027-v1` names JCL/owner 1, JSK/owner 1 and
Lakshmi/owner 4; allow only setup, 09:00-18:00 IST, three cohort first attempts/day,
two/contact and INR 10/day, ending 29 October 18:00 IST. First sender check is
27 October 09:00 IST. Native current consent/fresh signed owner confirmation and
source uniqueness still apply; JCL's delivered/read source is not repeated.
No automatic extension/retry or history promotion is authorized. The 26 October
reservation/history remain immutable. Token/configuration version and revision-9
pairing are preserved. The actual service's writable directory is the new dated
sender directory; its check mode passes under the real service restrictions, and
active configuration/authorization/credential recovery is independently verified.
See the [actual deployment](../../../implementation/whatsapp-owner-release-deployment-20261026.md).
This supersedes the unapproved/proposed checkpoints immediately below.

On 26 October the owner selects existing Workspaces for a small next WhatsApp
rollout. The business cohort proposal is JCL, JSK and Lakshmi, excluding acceptance/
test Workspaces. Pairing belongs to the owner account, but each Workspace needs
its own category consent and genuine source: JSK shares the JCL owner's current
pairing; Lakshmi's canonical owner must pair independently. Cohort/date changes
alone do not change the pairing fingerprint. JCL's delivered/read setup source
must not be repeated by artificial re-pairing. Proposed future dates/count/budget
are not activation approval; today's allowance stays consumed. See the
[existing-Workspace proposal](../../../plans/whatsapp-existing-workspaces-rollout-20261026.md).
PR 23 integrates visible setup feedback and a bounded no-send receipt command;
compatible release and host-verified scheduler installation remain separate.

The owner accepts the novice subscription review on 25 October. The local candidate
puts optional access choice immediately after Workspace creation and preserves
validated setup context through monthly billing. Subscription presentation must use
canonical current access, frozen payment terms and actual invoice/contact evidence.
The owner-scoped polling GET reads local evidence only: authorization/provider-active
status is not paid access, and no poll performs reconciliation or sends mail.
Keep exact debit scheduling separate from paid-through dates. See the
[presentation decision](../../../adr/2026-10-25-subscription-journey-presentation.md) and
[local acceptance](../../../implementation/subscription-journey-20261025.md); production
release and new reminder-email scope are not inferred from this implementation.

The next local WhatsApp setup rollout adds copy-only pairing UX and a bounded
explicit-Workspace queue for fresh owner-confirmed setup sources. The under-lock
first-attempt-only option prevents scheduled retries even after a racing definite
rejection; reviewed operator retry remains separate. Owner-page intake display
uses source controls so the web process need not hold outbound credentials. A
five-file candidate is staged from the current paid-access web image, with separate
static collection and unchanged running readers. No timer, permanent sending or
new dated allowance is activated. The owner subsequently explicitly chooses
**Keep everything staged**: do not deploy, install the token, enable a timer/intake
or send. The proposed 26 October window is unapproved and must not auto-start;
resumption requires a new instruction and fresh baseline/date checks. See the
[25 October implementation](../../../implementation/whatsapp-setup-rollout-20261025.md).

On 26 October the owner explicitly approves resumption/deployment. The five-file
web overlay and separate sender are live; the old staging hold is superseded.
The unavailable Windows-bound token is replaced through the existing Rokkad WA
Runtime Employee system user / Rokkad Platform assets and reviewed limited scopes.
Exact sender/template checks, encrypted custody/recovery and guarded installation
pass. Configuration version `setup-20261026-token-rotation-1` requires genuine
pairing; the owner completes it and saves JCL setup-only consent at revision 9.
Web has no sending token and web dispatch stays off; dated intake and the separate
timer are enabled. The allowance is only JCL setup, 26 October 09:00–18:00 IST,
one first attempt and INR 10, with a fresh owner-confirmed request. No message is
sent by activation and both old attempts/allowances remain immutable. Do not widen
purposes, dates or cohort or replay captures. Exact image recovery and full
pre/post backups pass after repairing stale image acceptance; the disk warning
remains. See the
[26 October checkpoint](../../../implementation/whatsapp-setup-activation-20261026.md).

The fresh 25 October JCL setup pilot passes actual phone delivery/read, owner-opened
setup link and authenticated STOP/suppression. The original 22 October failure is
preserved. The new one-attempt allowance is consumed. STOP pauses the contact;
the owner's subsequent genuine re-enrollment restores only JCL setup opt-in.
Permanent sending stays off. Encrypted opt-out publication and independent
owner-only receipt custody are current at sequence 4. This supersedes historical
non-delivery/sequence-1 checkpoints below; it is not general sending authority or
blanket Workspace-customer/provider-policy approval. See the
[completed pilot](../../../plans/whatsapp-launch-completion-20261024.md).

The first real JCL setup pilot runs on 22 October at 15:04 IST after explicit
operator-setup/procedure approval. The production restricted privacy role, accepted
key/bucket custody, real lineage sequence 1 and independent owner-only Drive
receipt/hash/MAC/latest-register verification are installed/accepted. Journal
operations use existing platform operator ID 9; JCL owner ID 1 is not a platform
operator and remains the message source/recipient. No account grants are changed.
The one-time database-owner connection for role provisioning is removed and is
not future credential authority. Operator base settings select the separate DB
role; production settings continue pinning web/workers to their runtime role.

One fresh setup source and one restricted native dispatch receive HTTP 200/a real
Meta ID, then an authenticated failed receipt with **131042**. The owner history
shows Delivery failed. Meta billing remains funded but the account summary says
No payment method found; LIMITED verification/display-name health is a separate
observation, not proof of this error's root cause. Do not attribute it to blank
optional GST fields or treat funded/AVAILABLE as delivery acceptance. The one
attempt and INR 2.497100 reservation remain consumed under the INR 10 cap. No retry,
counter/source reset, silent date extension or general sending is authorized.
Permanent outbound flags/token remain off/absent and readers unchanged. The
closing export has no new decisions; sequence 1 is remotely reverified. Actual
phone delivery/read/STOP acceptance remains unmet. Resolve Meta billing eligibility
before a new dated, supported fresh-source pilot. See the
[actual result and adopted procedure](../../../implementation/whatsapp-jcl-live-pilot-20261022.md).
Earlier held/absent-role/zero-attempt paragraphs below are historical checkpoints.

Setup guidance is once per Workspace/contact/enrollment revision. A new signed
review returns the existing source under that same pairing, including after a
provider failure; it does not create another request. A fresh-source pilot must
use a genuinely reverified supported enrollment and current category consent, or
a separately reviewed product-contract change. Never manufacture a contact
revision, mutate the old attempt or reset its reservation. Pin each actual live
reader independently and inspect durable state after process interruption before
continuing an approved but unsent operation. See the
[current completion plan](../../../plans/whatsapp-launch-completion-20261024.md).

The owner subsequently directs proceeding to the first real JCL setup message.
Exact live pairing/consent, template approval, funded billing and today's tariff
are rechecked, and a JCL-only/setup-only one-attempt/INR 10 dated control object
passes deployed-code read-only validation. No source or attempt is created.
The [live-pilot procedure](../../../implementation/whatsapp-jcl-live-pilot-20261022.md)
prepares the remaining manual policy and operator provisioning for specific
approval. The earlier database-owner credential authorization ended with migration
0005; do not reuse it for a new privacy role without the new approval. Keep
accepted storage/key copies and the production lineage distinct from fictional
drill artifacts. Permanent web/worker sending can remain off while a separately
approved short-lived restricted process performs one exact pilot. Never silently
extend the dated window or retry a failed/unknown one-attempt result.

PR 12 is merged and the receive-only release is live on 22 October at `b043c27c`,
including migration 0005. CI, live reader/tenant/owner-page checks and pre/post
backups pass. Existing pairing revision 4 and setup-only consent are preserved,
with zero setup requests/deliveries/attempts. Intent creation/dispatch remain
false, the outbound token is absent and no privacy-maintenance role is installed.
Outbound activation/sending remain held. See the
[release record](../../../implementation/whatsapp-receive-only-release-20261022.md).

The first attempt safely rolls back because configured migration login
`rokkad_prod_owner` does not own the legacy WhatsApp delivery table. The owner
subsequently explicitly approves one-time use of its actual schema owner's
existing container secret file for migration 0005/runtime-grant alignment. That
connection stays server-side; its temporary file is removed after use. Runtime
and persistent migration credentials, legacy table ownership and user role
memberships are unchanged. Future migrations must check actual affected-table
ownership; a configured migration login alone does not prove authority. This
completed one-time approval is not general credential access. Preserve failed
attempt evidence and never run the stale stopped-writer resume helper.

On 22 October the owner directs work back to the JCL setup-message integration;
additional recovery drills are out of this preparation. The isolated pilot branch
uses current-main-integrated WhatsApp source, retaining existing pairing and
setup-only consent, and prepares a receive-only code release followed by a
separately dated one-attempt/INR 10 pilot. A saved capture cannot later become a
live setup request. Source publication, operational policy adoption, deployment
and sending retain their explicit approval boundaries; do not turn staging into
activation.

Billing is control-plane data. Browser actions use canonical owner/Membership or
existing platform override; verified captured-payment evidence precedes access.
Public INR 1,499/month billing and routine live receipts are owner-approved and
activated on 25 October after JSK's verified first payment/access/receipt. The
monthly cohort is empty; annual prepaid remains JSK-only and generic checkout off.
Every new owner agreement still requires verified identity and explicit consent;
active 30-day trials never auto-convert. Renewal/failure, settlement and shorter
held-period acceptance remain unfinished; first payment is not renewal evidence.
Payment replay cannot renew twice or reactivate expired terms. Frozen checkout,
refund/review and recurring-cycle evidence stay immutable. Recurring provider
acceptance and live checkout gates must not be inferred from local Test Mode
checks. Use [billing flow](../../../flows/subscription-checkout.md) and
[rollout plan](../../../plans/subscription-monetization-rollout.md).

An effectively active paid subscription takes precedence over a plain full-access
continuity extension for access reason/expiry. Preserve the latest extension as
fallback until its original expiry; do not rewrite it or revive older grants.
Explicit read-only/lifecycle restrictions and separately provisioned grants remain
stronger. See the [25 October decision](../../../adr/2026-10-25-paid-access-over-plain-extension.md).

Notify v2 delivers authorized intent; it is not the source of loan state.
Delivery failure does not undo a completed loan action. Platform-owner WhatsApp
live provider/sender acceptance remains separate and sending remains disabled at
the last verified release. Never dispatch fictional test contacts or expose the
full local app through a callback tunnel. See [PW-05](../../../implementation/platform-whatsapp-pilot-pw05.md).

The [20 October WhatsApp privacy/recovery design](../../../plans/platform-whatsapp-privacy-recovery-20261020.md)
is implemented locally under the owner's continuation instruction; its ADR is
accepted for local implementation. Isolated synthetic restore/replay passes, with
verification details in the [implementation record](../../../implementation/platform-whatsapp-privacy-recovery-20261020.md).
Draft retention direction and pilot planning limits are agreed; production privacy
custody, policy adoption and outbound activation remain pending. The receive-only
code/schema release is separately completed on 22 October.
Disconnect is not historical erasure. Preserve original-source uniqueness and
consumed capacity; do not disable immutable guards or trust restored pairing as
fresh permission to send. Independent production key/checkpoint custody and
publication monitoring still need acceptance; local rehearsals do not establish them.
The implementation record prepares the custody handover: a distinct raw 32-byte
journal key with owner-checked password-manager/offline copies, private publication
and an independently recovered latest-checkpoint witness. Existing backup-key
custody does not establish these new copies or authorize reuse of backup access.
The owner selects Google Drive for a passphrase-encrypted online key copy. Verified
upload/download of that encrypted file is not offline-copy acceptance or proof of
the latest privacy-decision checkpoint. Keep the passphrase separately; never
upload the plaintext journal key or its passphrase beside the encrypted copy.
The owner subsequently selects and completes a handwritten HEX-32-v1 recovery
card. Reconstruction/authenticated recovery and owner-confirmed sealed storage
pass, with separate ACL/hash binding to the protected original. Drive plus paper
key-copy custody is accepted; production decision-journal/latest-checkpoint custody
and new-host recovery acceptance remain separate. Do not request or expose the
  card's contents in chat, logs, screenshots or cloud printing.
  Attended immutable journal publication/recovery tooling is now locally tested.
  An independently held latest authenticated receipt is required: a matching older
  receipt and journal cannot prove freshness. Apply has a manual publication gate;
  no remote enforcement/scheduler or production storage is claimed. A frozen local
  image is historical; the current receive-only code and migration 0005 are
  separately released on 22 October. See the implementation record before privacy
  activation; production custody, operational-policy and outbound limits persist.

The 22 October storage continuation verifies the dedicated private APAC R2 bucket
and creates an owner-approved, bucket-only Object Read & Write account token,
expiring 21 November 2026. Its S3 config is owner/SYSTEM-only CurrentUser DPAPI
ciphertext outside OneDrive/Git. Real-cloud fictional conditional publication,
negative checks and recovery pass, including a separately downloaded receipt in
the owner-only Rokkad Recovery Drive folder. Four identified test objects remain;
one pair is deliberately corrupted negative evidence. These are fictional lineages,
never production journal state. The owner subsequently explicitly authorises an
isolated fictional drill on the existing server. Separate-host Linux recovery
passes with direct R2 reads, the independent Drive receipt and disposable key;
production container states remain unchanged. This does not establish fresh
replacement-host bootstrap, actual production key recovery without the workstation
or production latest-receipt freshness.
Keep the independent case-register/witness acknowledgement, production lineage,
key/maintenance provisioning, migration, monitoring and release gates separate;
that storage/drill scope grants no deployment, sending, schedule or automatic
token renewal. The later receive-only code release has its own explicit approval.

Privacy cancellation and application serialize on the same Workspace, Contact
and Delivery locks. Recheck the authenticated journal after acquiring those
locks; a prior read cannot authorize removal after cancellation. Committed
removal cannot be cancelled or repopulated. See the
[verified review](../../../implementation/whatsapp-privacy-review-20261022.md).

Media/source exports can contain private customer data. Access uses existing
Workspace/object authorization; preserve private-media and backup/key custody.
Ignored outputs, snapshots, DB archives and encrypted application images are not
necessarily disposable. Do not print secrets, commit dumps or bulk-delete artifacts.
Prior transfer approvals have specific destinations/scopes and are not universal.
See [private media](../../../implementation/private-media-access.md) and
[cleanup preservation record](../../../implementation/repository-hygiene-20261017.md).

## Development and repository conventions

First-party printing examples are neutral, versioned recipes, not customer
Workspace exports. Reuse the complete workflow-pack importer for destination-owned
inactive design/paper drafts and the ordinary reviewed paired activation. Never
infer preprinted business/signature declarations or physical printer acceptance
from a starter. Classic A4 remains the unchanged built-in renderer; Compact A5
remains its separate editable sample. See the
[printing guide](../../../flows/document-printing-workflows.md).

Printing Workspace serialization uses `select_for_update(no_key=True)` so audit
foreign-key checks do not deadlock with a concurrent revision writer. Retain
the revision/parent locks and final hash/state checks; see the
[workflow decision](../../../adr/2026-10-20-ticket-workflow-packs-and-alignment.md).

Loan CI uses complete classes from actual Django discovery across independent
PostgreSQL jobs. Preserve exact test-ID occurrence coverage; timing data only
balances work and cannot select omissions. Manual workflow dispatch always runs
full checks; only the narrow safe prose diff gets lightweight documentation
checks. Keep unknown/history-unavailable paths on full checks. See the
[CI improvement record](../../../implementation/ci-speedup-20261020.md).

The [development workflow proposal](../../../implementation/development-workflow.md) connects
task isolation, verification, PR integration, dependency maintenance and releases.
It remains proposed pending owner adoption; do not claim its remote checks/protection
or new merge/release policy are active merely because the guide exists.

Python 3.14 and PostgreSQL 16 development/CI baseline; use pinned direct
runtime requirements plus the uv-generated universal `requirements.lock`.
The 17 October verified release uses Django 6.1.2. Development tools have separate pinned
requirements/constraints and must not enter application images. Use project-local
uv/Black/Ruff, `scripts/check_dependencies.py --installed` and
`scripts/check_python_quality.py` (Ruff correctness plus changed-file Black).
Never freeze accumulated environment extras into runtime requirements. See the
[17 October dependency audit](../../../implementation/python-dependency-audit-20261017.md).
Owner-only migrations use
`python manage.py migrate --settings django_project.settings.migration`.
Web/workers always use restricted runtime credentials. Tests use
`--settings django_project.settings.test`; adversarial DML must run restricted.
Never test against normal business databases or run competing suites on one DB.
Migration regression tests must restore the original full graph of leaf targets:
downgrading one app can reverse dependent apps, and restoring only that app leaves
later tests without their tables. Keep historical-model assertions inside the
disposable test database; never repair that fixture state in a business database.
See [testing](../../../implementation/testing-and-migrations.md) and
[container/CI](../../../implementation/container-and-ci.md).

Maintained integration and the remote default are `main`, following the owner's
reviewed [fast-forward transition](../../../implementation/canonical-main-20261017.md).
`work/loan-servicing-contract-ld01` retains the verified application checkpoint
through handover. CI includes main/integration pushes, PRs and manual dispatch.
The main pointer does not deploy production or change existing feature branches,
upstreams, protection or production/data authority. Preserve checkpoints and dirty trees.
Full-source releases must account for all pending migrations and separately
deployed overlays. The dated WhatsApp sender pins the web image in both its live
check and worker invocation; coordinate image rebinding, retained policy and
encrypted sender recovery when changing web images. An app release never extends
its cohort, cap or date. See the
[integrated release preparation](../../../implementation/integrated-release-preparation-20261026.md).
Routine platform WhatsApp receipt processing is independent of sending permission.
Its worker selects exact pending provider/sender/recipient/time matches within one
explicit Workspace and reuses native durable reconciliation. It needs no outbound
token or live pilot and must never create sources/attempts, recover claims or retry.
Late receipts remain evidence after STOP or window expiry; GET remains read-only.
The [receipt decision](../../../adr/2026-10-26-platform-whatsapp-routine-receipts.md) defines
the boundary. Disabled scheduler templates do not prove production activation.
Local pruning uses a self-contained, restore-verified recovery bundle; keep
unmerged history and dirty worktrees. See [retention decisions](../../../implementation/repository-retention-20261017.md).
Static source lives in `static/`/app static folders; `staticfiles/` is collected
output. Browser fixtures are versioned under `scripts/fixtures/`; old outputs are
not prerequisites. Logs belong in `.tmp/<dated-task>/`; synthetic visual output
in `outputs/<dated-task>/`. Original binary references live in
[reference archive](../../reference/README.md). See [contributing](../../../../CONTRIBUTING.md).
