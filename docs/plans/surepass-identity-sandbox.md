---
status: active
owner: project
updated: 2026-10-25
tags: [plans, party, identity, surepass]
related: [borrower-identity-feasibility.md, future-work.md, ../domain/party.md]
---

# Surepass sandbox integration

## 25 October: accepted charging policy and uncharged retrieval history

The owner accepts completed-retrieval charging, independent of address saving,
with failures absorbed by Rokkad. The first local implementation records one
immutable sandbox observation per successful server retrieval and shows the
tester's recent history, explicitly uncharged. Migration `0006_sandbox_kyc_usage`
adds forced RLS, same-Workspace parent and immutable-source guards. It is not
applied to the attended database here and existing tests are not backfilled.
The current outer-transaction crash gap remains; observations are not billing
or complete provider-cost evidence. See the [staged delivery plan](workspace-identity-usage.md).

## 25 October, 12:48 IST: approved provider follow-up sent

Following explicit owner approval, sent the production-pilot clarification from
admin@rokkad.com to techsupport@surepass.io, cc gaurav.kalra@surepass.io, with a
request for replies to support@rokkad.com. Gmail Sent confirms the message;
delivery/read status is not established. See the
[sent text and evidence](surepass-production-readiness.md#follow-up-sent-25-october-1248-ist).
Provider answers remain pending; no commercial terms were accepted and production
remains disabled. This supersedes earlier awaiting-send notes below.

## 25 October: production readiness and interruption controls

Read Surepass's 24 October 17:12 reply to ticket 16971 in the Rokkad mailbox.
Initialize and Download Aadhaar are mandatory; Status and List Documents are
optional. Their statement assigns our retention decisions to us; it does not
describe provider-held retention or settle eligibility, billing and retry terms.
The [readiness plan](surepass-production-readiness.md) records the evidence,
customer consent/retention requirements and an exact follow-up awaiting send approval.

The sandbox now offers explicit local stopping of pending/previewed/uncertain
tests. It blocks subsequent retrieval and save, records minimal audit metadata,
and makes no provider request. An uncertain result remains blocked after expiry
and after stopping; do not clear it just to try again. These guards do not solve
the outer-request transaction crash gap. The proposed
[durable dispatch boundary](../adr/2026-10-25-kyc-interrupted-call-boundary.md)
records that separate work without claiming it is implemented. No production
enablement, real-data test, server restart or follow-up email was performed here.
Validation: all 37 focused KYC/service tests pass in a separate disposable
database; Ruff and local documentation links pass. No migration is required.

## 25 October: attended review/save accepted by owner

The first retry still used the 10:56 preview-only process, predating the 11:08
review/save code. After the restart instructions, the owner confirms the save
option appears, then confirms saving behaves as expected: separate KYC address,
existing HOME/default unchanged. The retrieval and explicit review/save journey
is now accepted by participant report. The agent did not inspect or capture real
identity values or make an additional provider call to document acceptance.

Next: production customer consent and retention lifecycle, Surepass's lender/
platform operating and commercial terms, and durable interrupted-call handling.
Production remains disabled. Earlier pending attended-test notes below are dated
history, superseded by this acceptance.

## 25 October: explicit address review/save rehearsal

After successful retrieval the owner requests proceeding. The connected self-test
now offers editable address fields and a separate retention-consent checkbox.
Saving creates a new KYC address, never changes existing addresses/defaults, never
sets is_verified, and makes no further provider request. It saves no credential
name, Aadhaar image, XML or number. A signed short-lived browser-held proposal
binds the save to the original actor/Workspace/Party/session; the session lock and
address_saved state prevent duplicate saves. Audit contains minimal IDs, consent
version, source/saved keyed digests and an edited flag, not identity text.

The checkbox explains that address deletion leaves audit and existing backups.
The initial preview-only consent does not authorize this save. Old preview pages
cannot acquire a review token after the fact: use a fresh attended test only when
the participant chooses to test address retention. No migration is required, but
the local --noreload server needs restarting to load the new Python code. No real
address was saved, new provider call made or production setting enabled by the
agent. See the [decision](../adr/2026-10-25-sandbox-reviewed-address-save.md).
Validation: 32 focused KYC/service tests pass in a separate disposable database;
Ruff passes. Fictional rendered-template inspection covers preview, editable fields,
separate storage consent and leave-without-saving. Production and the running
attended server were not activated or restarted by this change.

## 25 October: owner confirms successful end-to-end self-test

After the CSRF corrections and stale-process cleanup, the owner states: "it worked
i went through a complete verification and fetched my aadhar card details in the
test". This resolves the attended retrieval acceptance item below. Evidence is
the participant's report; the agent did not inspect, copy or capture the returned
identity data, and made no additional provider call to verify the report.

Production is still disabled. Next work is the production consent/evidence and
retention contract, staff review with explicit address-save semantics, provider
eligibility and durable call reconciliation. Preserve the distinction between
credential address and current HOME residence, and keep guidance optional.

### Local 403 correction, 25 October

Follow-up: Windows allowed both the old 10:33 server and the new 10:56 server to
listen on port 8086. The browser remained connected to the old process. Stopped
only that stale process and verified one listener remains, then reloaded the
authenticated consent form. The launcher now refuses occupied ports before
password/token prompts; its parser and occupied-port check pass. A fresh attended
submission remains pending; no provider call was made during this diagnosis.

The initial page's `no-referrer` response policy made Chrome native form POSTs
send `Origin: null`. This was a page configuration defect, not a login failure.
Use `same-origin` on this response and retain `noreferrer` on the external link;
do not add null to trusted origins or exempt the view from CSRF. A local Chrome
fixture reproduced both the failing and corrected Origin headers without provider
calls. Restart the attended launcher (it uses `--noreload`) and load the Party
sandbox URL afresh before resubmitting consent. The launcher prompts for the local
password and sandbox bearer again. Never run test suites in the reserved attended
self-test database.
Validation: 26 focused KYC/service tests pass in a separate disposable database;
the new regression checks same-origin acceptance and continued null-origin
rejection. Ruff passes. Real DigiLocker retrieval still awaits the attended retry.

## 25 October: attended real-account self-test authorized

The owner reports successfully using mobile prefill with their own number and
authorizes the proposed attended DigiLocker self-test. Government sign-in is the
expected account-holder journey, not an integration failure. Remove the earlier
requirement to wait for fictional credentials; this does not claim a successful
DigiLocker download or production eligibility.

The Party screen now requires explicit account-holder consent to retrieve real
document data through Surepass for a temporary name/address preview. A dedicated
tester allowlist supplements the Workspace allowlist; DEBUG must be false. The
session records consent version `self-test-2026-10-25`, actor and time. The previous
fictional-data checkbox and sessions lacking current consent cannot authorize
retrieval. Returned identity data is not saved, logged or captured in screenshots.
Provider-side retention is not controlled by this preview.

Current settings are `SUREPASS_SANDBOX_ENABLED`,
`SUREPASS_SANDBOX_SELF_TEST_ENABLED`, `SUREPASS_SANDBOX_WORKSPACE_IDS`,
`SUREPASS_SANDBOX_TESTER_IDS`, and the server-only `SUREPASS_SANDBOX_TOKEN`.
`SUREPASS_SANDBOX_FIXTURES_CONFIRMED` is retired. Automated tests remain entirely
fictional and provider-mocked. Migration 0005 adds the consent version.

The dedicated `surepass_self_test` settings module requires a local Surepass
rehearsal database and keeps other provider integrations off. The attended
`scripts/start_surepass_self_test.ps1` launcher sets a local account password and
prompts for the sandbox bearer with hidden input. It does not save either secret
in the checkout; closing the process ends the runtime bearer configuration.
The operator then opens the self-test Party, submits consent, personally completes
DigiLocker sign-in/sharing, and explicitly checks the result. No real customer
record or production environment should be used for this self-test.

Prepared on 25 October: database `rokkad_baseline_rehearsal_surepass_20261025`,
Workspace ID 57 / slug `surepass-self-test`, tester ID 57 / username
`surepass-self-test`, placeholder Party ID 33. It contains no copied customer data.
The 30 focused tests passed before these fixtures were created; reserve this database
for attended self-testing now, not further test-suite runs. Restricted runtime role
and rendered-page readiness passed without external calls. The local account has
an unusable password until the launcher asks the participant to choose one.

From PowerShell in the repository folder:

```powershell
.\scripts\start_surepass_self_test.ps1 -DatabaseName rokkad_baseline_rehearsal_surepass_20261025 -WorkspaceId 57 -TesterId 57
```

Choose the local login password when prompted, then paste the Surepass sandbox
bearer into the hidden prompt. Open
`http://127.0.0.1:8086/w/surepass-self-test/parties/33/kyc/sandbox/`, sign in as
`surepass-self-test`, review and submit the self-test consent, then personally
complete the government flow. Return and press **Check test result**. Do not copy
the real preview into screenshots or fixtures. Close the launcher with Ctrl+C
when finished. No bearer has been installed and no live session has yet been
created by this local workflow. Production consent/evidence remains separate work.

Earlier fictional-only instructions below are historical and superseded by this
checkpoint and the [amended decision](../adr/2026-10-24-surepass-sandbox-party-preview.md).

## Connected Party sandbox preview (24 October)

The owner accepts the recommendations and requests reading the API documents and
continuing integration. Signed-in console documentation now confirms
[Download Aadhaar](https://app.surepass.app/docs/kyc/%E2%AD%90%EF%B8%8F-download-aadhaar-19048952e0?view_mode=console):
`GET /api/v1/digilocker/download-aadhaar/{client_id}` returns `data.client_id`,
`aadhaar_xml_data.full_name`, `full_address`, `zip` and structured `address`.
It also returns photo, DOB, masked identifier, mobile metadata and an XML URL;
these are discarded, not fetched separately or retained. The narrative `.io`
host differs from its curl `.app`; use the approval email's sandbox `.app`.

Implemented an optional Party Documents / KYC sandbox entry and preview page,
Workspace/actor/customer-bound session tracking, server status/download validation,
explicit POST checks, expiry and duplicate/replay guards, and fixed safe errors.
The new migration enables forced RLS and a same-Workspace Party parent trigger.
The [decision](../adr/2026-10-24-surepass-sandbox-party-preview.md) records the
non-production boundary and remote/DB transaction limitation.

Configuration defaults off: `SUREPASS_SANDBOX_ENABLED`,
`SUREPASS_SANDBOX_FIXTURES_CONFIRMED`, `SUREPASS_SANDBOX_WORKSPACE_IDS` (comma-separated
test Workspace IDs), and `SUREPASS_SANDBOX_TOKEN` (server secret). No credential or
enablement is installed in the checkout. Tests override these with fictional values.
Do not configure JCL's customer Workspace as a test Workspace. Once fixtures are
documented, use a separate local test database/Workspace and securely inject the
bearer at runtime, not in tracked files or this OneDrive checkout. Apply migration
0004 using owner migration settings only on that intended database.

The screen starts a ten-minute hosted session and shows the link once. Complete
only the provider-approved fictional journey, return to Party, then explicitly
check the result. Previewed name/address are shown once and never saved. Known
ambiguous failures prevent retries until expiry; browser refresh cannot replay a
completed download. No customer verification, current-residence assertion, phone
verification, automatic prefill or loan gate is introduced. A process crash/outer
rollback can still lose remote-call progress: production exactly-once billing is
not claimed. Status checking is manual because per-endpoint billing is unresolved.

Pending live validation: fictional journey, response-size/field behavior on actual
download, signup-flow clarification, minimal provider scope and billing allocation.
Pending production: reviewed field evidence and consent lifecycle, durable dispatch,
retention/deletion terms, lender/platform eligibility and smaller pilot commercial
agreement. The approved support enquiry is already sent; no new email or commercial
acceptance is made in this increment.

Validation: 27 tests pass across `party.tests.test_sandbox_kyc`,
`party.tests.test_surepass_sandbox` and `apps.tenancy.test_registry` using test
settings and a freshly created/destroyed `test_rokkad_fw009_validation_20261024`
database. Provider calls are mocked. Tests include restricted-role cross-Workspace
reads/inserts/updates and parent guards, identity-field preservation, actor/session
binding, expiry, uncertain outcomes, no repeated completed retrieval, CSRF and HTML
escaping. Ruff passes. The actual child template's start and preview states are
visually inspected in an isolated fictional fixture shell, not a live customer
deployment. Screenshot: `outputs/fw009/party-sandbox-preview.png`.

## Commercial proposal reviewed (24 October)

The owner supplied `C:/Users/rajes/Downloads/Surepass-Rokkad-KYC-proposal.pdf`.
All four pages were extracted and visually inspected. It is dated 22 October
2026, prepared for Rokkad, with admin@rokkad.com as primary contact. This resolves
the earlier unread-attachment/pricing uncertainty; it does not accept the offer.

Page 2 lists wallet recharge slabs, not monthly subscriptions:

| Wallet recharge (INR) | Aadhaar Verification via DigiLocker | Prefill by Mobile |
| --- | --- | --- |
| 50,000 | 3.50 | 8.00 |
| 1,00,000 | 3.00 | 7.00 |
| 3,00,000 | 2.50 | 6.00 |
| 5,00,000 | 2.00 | 5.00 |

Prices exclude applicable government levies/taxes. Each API KYC-validation request
with response status 200 **or 422** is chargeable, including invalid documents or
absent database records. Source downtime/internal server errors are not charged.
The proposal does not allocate charges among initialize, status polls, document
retrieval, retries or abandoned sessions. Therefore these rates cannot yet be
advertised as an all-in cost per completed borrower verification.

Page 4 says approval of scope/wallet slab is followed by an invoice and rollout/
production enablement planning. The smallest listed recharge is INR 50,000; the
largest is INR 5,00,000. Wallet expiry, refunds, minimum recurring commitments,
additional setup/per-lender charges, precise field scope, lender/platform
processing eligibility and retention/deletion terms are not specified.

Recommendation: continue DigiLocker-only sandbox development, leave mobile
prefill out of the first pilot, and negotiate a smaller pilot wallet before
commercial acceptance. Conditional illustration at Plan 1: 1,000 chargeable
DigiLocker requests cost INR 3,500 before tax; adding 1,000 mobile-prefill requests
adds INR 8,000. These are API-request calculations, not guaranteed customer costs.
The already-sent support enquiry remains relevant; its request for rates in the
email body is now redundant but no corrective follow-up has been sent.

## Signed-in continuation and implementation (24 October)

Owner console login is complete. The account displays admin@rokkad.com with
Sandbox selected. One Via Link console initialization succeeds with no customer
data: notification/phone/email verification flags false, signup_flow and
skip_main_screen false, ten-minute expiry. Returned expiry is 600 seconds;
the hosted domain is `digilocker-sdk.notbot.in`. Its introduction opens, but
Start Verification reaches government DigiLocker/MeriPehchaan sign-in, not a
fictional fixture. No phone, OTP, PIN or identity consent was submitted. Session
initialization is proven; identity/address retrieval is not.

The console's [Web SDK initialization documentation](https://app.surepass.app/docs/kyc/%E2%AD%90%EF%B8%8F-initialize-via-web-sdk-19437823e0?view_mode=console)
also documents returned hosted URL, redirect, expiry and notification parameters
matching Via Link. Endpoint: `POST /api/v1/digilocker/initialize`.
The [status contract](https://app.surepass.app/docs/kyc/get-status-16301915e0?view_mode=console)
uses `GET /api/v1/digilocker/status/{client_id}` with completed/failed/
aadhaar_linked flags. Narrative status examples use `.io`; initialization and
the approval email use `.app`, retained here. Signup wording is inconsistent:
the SDK overview says true, while its parameter table distinguishes existing-user
login (false); the console accepted false. Confirm the intended borrower setup.

Implemented `party/services/surepass_sandbox.py` and attended Django command
`probe_surepass_sandbox`. This bounded developer probe creates a session and reads
status, with no production switch, Party writes, document retrieval or messaging.
It bounds responses/timeouts, refuses redirects and unexpected hosted destinations,
validates references and rejects malformed/contradictory states. It does not
automatically retry initialization or print credentials/session links. Token input
is hidden and refused if the terminal cannot hide it; no credential is installed.

```powershell
.\.venv314\Scripts\python.exe manage.py probe_surepass_sandbox --settings django_project.settings.test
```

Use only an attended local terminal and the sandbox credential from the approval
email. The command does not open the customer journey. Nine database-free Django
tests pass, covering HTTP policy, redaction, size/shape/destination validation,
status handling and command output. Ruff passes. The Python transport is tested
with mocks; actual successful initialization was through the provider console.
No schema or production changes. Customer UI/evidence persistence remains pending.

The separate commercial email body has now been read but contains no rates. PDF
download stalled and no Surepass file was found in Downloads; pricing is still
unverified. This continuation supersedes the initial login/no-API-test statements
below. Do not treat this sandbox probe as completion of FW-009.

### Approved support enquiry — sent 24 October, 16:15 IST

Following explicit owner approval, the exact enquiry below was sent from
admin@rokkad.com to techsupport@surepass.io, copying gaurav.kalra@surepass.io.
Gmail confirmed Message sent; the sent-message readback verified subject, body
and both recipients. Replies are requested at support@rokkad.com. Provider
delivery/response is not yet established. Proof: `outputs/fw009/surepass-support-enquiry-sent.png`.

To: techsupport@surepass.io; cc: gaurav.kalra@surepass.io.
Subject: Rokkad DigiLocker sandbox: test fixtures and integration contract

Hello,

We successfully created a ten-minute DigiLocker Via Link session in the Rokkad
sandbox without customer data or SMS/email sending. The hosted link opens the
government DigiLocker/MeriPehchaan login. Please provide the documented fictional
test account/journey and expected identity/address response, or explicitly confirm
whether this sandbox uses real accounts and data.

Please confirm the current Via Link initialization/status/Aadhaar retrieval
contract, necessary-only name/address scope, expiry/cancellation behavior and
signup_flow setting for existing accounts. We will retrieve results server-side.
Please provide request-idempotency and retention/deletion documentation and confirm
the permitted arrangement for Rokkad as software provider and J Champalal Pawn
Brokers as pilot lender. Please also resend the commercial rates in the email
body so we can review them alongside the proposal.

Please reply to support@rokkad.com. No commercial acceptance or real borrower
collection has started.

Regards, Rajesh Rathod

## Verified access and current boundary

The owner requests reading the new Surepass approval and proceeding with address
verification/KYC integration on 24 October. This resumes technical integration
work under FW-009. Optional guidance, staff review and no loan-approval gate remain
the selected pilot policy. J Champalal Pawn Brokers remains the proposed lender.

Read in the admin@rokkad.com mailbox on 24 October:

- `API Access Granted - Sandbox Environment`, techsupport@surepass.io,
  22 October 17:19 IST: **Digilocker Via Link** and **Prefill by Mobile** approved;
  sandbox base `https://sandbox.surepass.app`; bearer credential supplied in mail.
  Access is explicitly for testing/development; production requires an application.
- Original enquiry thread: Gaurav Kalra's 22 October 17:25 reply confirms the
  discussion, proposal attachment and separately supplied documentation/access.
  It requests proposal approval. It does not itself confirm the permitted
  Rokkad/lender contracting arrangement or retention/deletion requirements.
- A separate `Surepass Proposal` email is present. Its body and the attached
  `Surepass-Rokkad-KYC-proposal.pdf` have not yet been read successfully. Gmail's
  generated summary is not accepted as pricing evidence.

The supplied documentation URL `https://app.surepass.app/docs/kyc` redirects to
the console login. Its notice says proceeding accepts Terms of Service. The owner
has been asked to sign in; no terms or commercial proposal have been accepted by
the agent. Chrome subsequently reports an open extension UI blocking automation.
Dismiss that UI before resuming the browser review.

No credentials are installed in application settings or saved in this checkout.
No sandbox API request, real identity collection, schema change or deployment has
occurred. Sandbox access is not production approval or a compliance conclusion.

## Selected next technical investigation

Start with **DigiLocker Via Link**, which matches the consented credential-address
journey. Leave Prefill by Mobile out of the first implementation: access to that
product does not establish identity authenticity, phone possession or current
residence. Its provenance, consent, freshness and necessary fields require a
separate assessment if there is a later concrete need.

Surepass's [public SDK guide](https://github.com/surepassio/surepass-digiboost-web-sdk)
documents initialization and an authenticated Aadhaar-details retrieval endpoint.
It also illustrates a webhook without an authentication specification. This is
useful supporting evidence, but the SDK initialization contract must not be
assumed identical to the account's approved **Via Link** product. Confirm the
account-specific request/response, URL expiry, permitted document scope and
synthetic test journey in the console before implementing the adapter.

## Smallest connected Party increment

1. Start from an existing Party's KYC tab. Saving a minimal customer first avoids
   adding a separate draft-identity registry. Require the existing Party edit
   action, matching Workspace context and business-write availability at initiation
   and acceptance. Keep staff review available if the customer declines or the
   provider fails.
2. Create a Party-owned attempt with direct Workspace ownership, initiating actor,
   provider/environment, bound provider request ID, consent notice/version and
   timestamps, expiry and explicit state. Add forced RLS, registry coverage and
   same-Workspace constraints with the model. Record exact accepted field evidence
   separately from mutable general verification flags.
3. Initialize the hosted link from the server using its sandbox-only credential.
   Do not collect OTP, PIN or full Aadhaar in Rokkad. Do not send links through
   email/WhatsApp automatically; show the link for the fictional sandbox journey.
   Do not hold a row lock across the provider network call. An ambiguous timeout
   needs reconciliation rather than an automatic potentially billable retry.
4. Prefer an authorized staff **Check result** action for the first increment,
   using the attempt's server-bound request ID and authenticated provider retrieval.
   Browser completion is only a hint. Do not add a public webhook exception until
   its authentication/replay contract is established. Reject expired, mismatched,
   incomplete or malformed results; do not trust a browser-supplied client ID.
5. Show a review of returned name and credential address beside existing facts.
   Validate against `PartyAddressForm`; never truncate or invent missing required
   address components. Staff explicitly accepts selected fields. Keep credential
   address as `KYC`; do not overwrite `HOME` or default/primary choices. Current
   residence and presenter matching need their own accurately labelled review.
6. Apply changes through Party services in one authorized, audited transaction,
   with a current-record revision check and idempotent attempt acceptance. Evidence
   identifies the checked field values/version, method, time and actual actor.
   Later edits must stop displaying the old verification for changed values.
   Address deletion and Party merge must have explicit evidence behavior.

This is an implementation proposal, not a migrated schema or accepted final ADR.
Finalize the ADR after the Via Link contract is read. Avoid a provider framework
or changes to Loans; issued documents remain immutable snapshots.

## Existing integration points checked

| Existing code | Planned use |
| --- | --- |
| `party/access.py`, `services/action_access.py` | Reuse Party action checks, explicit Workspace context and business-write checks. |
| `party/views.py`, `urls.py`, `workspace_urls.py` | Add bounded KYC start/check/review actions under the existing Workspace route. |
| `models/address.py`, `forms.py`, `services/contact_details.py` | Existing KYC/HOME distinction, validation and default handling. |
| `models/document.py` | Existing flags are not sufficient attempt/field evidence; do not store raw provider responses in metadata. |
| `document_selectors.py` and Party domain contract | Preserve current address selection and immutable already-issued loan documents. |
| Party isolation/access/audit tests | Extend to the new request, result and acceptance boundaries. |

## Acceptance before customer use

- Confirm sandbox fixtures cannot access real identity records; run only the
  provider's documented fictional journey. Prove initialization, cancellation,
  expiry, successful retrieval and denial with the actual approved product.
- Keep bearer credentials server-side, outside Git/OneDrive and outputs. Use
  bounded HTTP timeouts, no credential forwarding on redirects, safe errors and
  no provider-response/PII logging. Keep sandbox evidence visibly marked and
  incapable of becoming a real customer's verified status.
- Test cross-Workspace read/write denial under the restricted database role,
  permission revocation, duplicate acceptance, concurrent customer edits,
  provider-ID mismatch, unknown outcomes and changed-field verification labels.
- Establish a necessary-field allowlist and retention/deletion behavior before
  persistence. Do not retain raw XML, document URLs, full Aadhaar, DOB or government
  photo by default. Ordinary media removal retains bytes and cannot serve as an
  identity-consent erasure implementation.
- Read the actual quote and obtain the permitted JCL/Rokkad processing and
  contracting arrangement, hosting and deletion terms before real-data use.
  Production access, commercial acceptance and deployment remain separate steps.

## Resume order

After console sign-in and dismissal of the extension popup: read the Via Link
contract and proposal; verify synthetic fixtures; finalize the bounded ADR and
implement the connected sandbox Party journey with the tests above. Do not replace
missing provider contracts with guessed endpoints, callback signatures or rates.
