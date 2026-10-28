---
status: draft-not-submitted
owner: project
updated: 2026-10-28
tags: [whatsapp, meta, app-review, authorization]
related: [workspace-whatsapp-code-release-20261027.md, ../plans/workspace-whatsapp-cloud-integration-acceptance.md]
---

# Meta review preparation after JCL's permission rejection

This is a local preparation pack, not a certification or submitted application.
Do not describe the JCL connection as delivered or customer-ready. The two
separately authorized runs are consumed and held; another send needs new approval
after the authorization issue is addressed.

## Verified position on 28 October

| Item | Observed state |
| --- | --- |
| Rokkad Platform | App29073144055649491; Published. |
| Rokkad business | Portfolio1758180855292885; Business verification Verified. |
| Tech Provider access verification | In review; Meta says this process is required for other businesses' assets/information. No guaranteed completion date. |
| App Review | Draft29207549582208937; Not submitted. |
| Permission rows | whatsapp_business_management and whatsapp_business_messaging show Ready for testing. This is not approved cross-business access. |
| Draft steps | Verification100%, App settings50%, Allowed usage0%, Data handling0%, Reviewer instructions0%. |
| Messaging API prerequisite | Meta's permission form displays Completed for required API test calls; this does not prove message delivery. |
| JCL | Client-owned portfolio1304699488403826, WABA1845603269778871, phone1395719510295537 ending2536, CONNECTED/CLOUD_API/VERIFIED. |
| Template | jcl_connection_test_v1, ID2994205880924833, en, APPROVED/UTILITY, exact single static body. |
| Funding | Owner-completed INR100.00 manual payment Funded; INR99.99 available at the billing check. |
| Diagnostic attempt | One real POST, HTTP400, Meta code10: missing WhatsApp granular permission to send on behalf of JCL's WABA. No confirmed provider ID or receipt. |

The confirmed failure class is authorization. The exact missing backend grant
is not established by the dashboard alone. The existing runtime has the expected
two WhatsApp token scopes, a checked Messages grant on JCL's phone asset and
template-view access on its messaging account. No narrower unchecked send switch
is found. Do not infer that granting full control, managing phone numbers,
generating another token or completing JCL business verification will fix it.
The remaining Tech Provider/App Review gates must be resolved and effective
client authorization rechecked; escalate the UI/API discrepancy to Meta if it
persists. No Meta support communication is sent by this preparation.

## Draft permission descriptions

Review these against the final recording and actual supported scope before
entering them in Meta. No allowed-usage agreement has been checked.

### whatsapp_business_management

Rokkad is a Workspace-based business SaaS platform operated by Rajesh Rathod.
Each participating business owns its WhatsApp Business Account and dedicated
sender. An authorized Workspace administrator supplies a scoped connection;
Rokkad uses this permission to read that business account's sender identity,
phone verification state and approved template metadata, and to subscribe its
account to its own authenticated Workspace webhook. The setup checks that the
saved sender belongs to the intended business account and matches the business
number recorded in that Workspace. Credentials are encrypted separately for
each Workspace, and configuration revisions invalidate stale verification.
These checks help the administrator avoid connecting the wrong business number
or using an unapproved template. Saving/checking a connection sends no message
and does not activate customer messaging. The initial onboarding uses explicit
business partner/system-user asset grants; Embedded Signup is not implemented
or demonstrated by the current flow.

### whatsapp_business_messaging

Rokkad uses WhatsApp messaging for requested platform-to-owner setup and
subscription communications, and is preparing client-owned Workspace senders.
For the current client-connection workflow, an authorized administrator reviews
one approved static utility connection-test message from that Workspace's own
sender to their own previously paired personal WhatsApp number. Explicit
one-test consent creates a frozen request. Sending additionally requires a
dated operator policy for that exact request, recipient, sender, template and
positive application fee reservation. A durable claim limits it to one attempt
and prevents automatic resending after an uncertain result. Authenticated
webhook status evidence must match the sender, recipient, provider message ID
and current configuration before the connection is accepted. This lets the
administrator establish transport readiness without contacting customers.
JCL's attempts currently fail with Meta permission error10; we do not represent
them as delivered. General customer messaging and the customer verification
allowlist remain disabled. This release does not implement WhatsApp calling,
SIP, advertising, bulk promotions or a WhatsApp login flow. Customer purposes
require separate permitted-use and activation acceptance.

### public_profile

Meta automatically includes this permission in the current use case and token
introspection, although the system-user token wizard selected only the two
WhatsApp permissions. The current diagnostic identity check reads the runtime
system user's identity; Rokkad has not implemented Facebook social login or
customer Facebook-profile functionality. Do not invent a profile feature to
justify a review answer. Confirm how Meta expects this automatic entry to be
handled before agreeing to or modifying its review request.

## Genuine recording and reviewer-access preparation

1. Use actual Rokkad pages and clearly identify the app/version, owner role and
   explicit Workspace. Avoid borrower/loan/financial records and other tenants.
2. Show the business number and separate personal pairing, secret placeholders,
   exact sender verification and Workspace callback configuration. Never record
   access tokens, verification codes, passwords, app secrets or recovery keys.
3. Show the exact approved static template, preview, separate one-test consent
   and the operator-window requirement. Do not confirm another request merely
   to create footage.
4. Show the retained failed/unknown JCL outcome truthfully. Historical delivered
   Rokkad platform messages establish only that separate owner's flow; they do
   not prove JCL delivery. Synthetic checks cannot serve as live evidence.
5. Prepare an isolated reviewer Workspace/environment with fictional data and
   a reviewed minimal access scope. A working login and instructions must exist
   before submission. Do not grant a reviewer access to real JCL borrower data
   or create security-sensitive access without explicit approval. Keep reviewer
   credentials out of repository files and chat.
6. Prepare a genuine screen recording and inspect it for sensitive information
   before any Meta upload. This pack does not contain a recording or uploaded
   artifact and must not be marked submission-ready.

## Remaining form work

- Owner answers received in `call_970a787addda49bdb893afd7120e236e`:
  no Meta-derived personal-data disclosures for national-security requests in
  the past12months; none of the listed public-authority-request processes are
  currently in place. These two answers are entered in the unsubmitted draft.
  They do not adopt a policy or certify a process that does not exist.
- The previously confirmed controller is drafted as Rajesh Rathod, sole
  proprietor operating as Rokkad, country India. The processor question is Yes
  based on the actual hosted service/storage. No processor entries have been
  saved: each requires a service category and **all processing/remote-access
  countries**, which must be verified rather than inferred from headquarters.
- The owner confirms no additional outside providers/people in
  `call_fa6105385f594a3d877f64fee0321d56`. Technical inventory for review:
  Akamai/Linode (hosting), Cloudflare (storage/backups), Microsoft OneDrive/GitHub
  (project files/records), OpenAI/Codex (coding/debugging metadata), and Google
  Drive (owner-held encrypted recovery material). Distinguish key-only recovery
  custody from actual Meta-data processing before declaring each role. This
  inventory is not a claim that every vendor receives plaintext credentials or
  customer messages. No new access or data flow is authorized by this answer.
- Inspect and complete the actual missing App settings fields. Validate the
  published icon, contact, privacy and deletion destinations; do not invent a
  callback, feature or public promise just to satisfy a form.
- Complete the two descriptions with genuine recordings and verify their
  current API-test status. The messaging form currently says Completed.
- The actual data-handling form asks about processors, the controller and
  country, national-security requests (excluding ordinary criminal-investigation
  warrants/court orders), and existing processes for public-authority requests.
  It is inspected; remaining processor categories/country declarations need
  verified coverage. Do not assume an answer merely from this inventory. The previously
  discussed 30-day diagnostic direction and 12-month evidence review target
  are not verified fixed deletion promises; backup exceptions and an erasure
  process still need accurate treatment.
- Supply tested reviewer instructions/access and address the automatic
  public_profile entry accurately.
- Review the complete, concrete submission with the owner before accepting
  allowed-usage attestations or submitting App Review. Prior access-verification,
  template-review and test-send approvals do not authorize that final action.
- Monitor the already submitted Tech Provider verification; do not duplicate it.
- Once client authorization is demonstrably available, obtain a new dated
  single-test approval if another live acceptance attempt is necessary.

## Engineering follow-up

The production sender retains only a generic safe rejection. Add bounded Meta
HTTP/code/subcode diagnostics to the existing failure path, with redaction tests
and unchanged durable-claim/no-retry behavior. The process-local observer used
for this approved diagnosis is not a permanent application observability change.
No schema migration or broad permissions are justified by this diagnosis.

Current private evidence is in the existing workspace-whatsapp-release-20261027
task folder: diagnostic approval/send/verify receipts, redacted provider response,
read-only token/health/task checks and screenshots. The Meta trace identifier
stays in that private evidence, outside this repository record.
