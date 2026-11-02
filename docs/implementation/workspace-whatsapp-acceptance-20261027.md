---
status: deployed-code-only
owner: notify-v2
updated: 2026-10-27
tags: [whatsapp, onboarding, acceptance, testing]
---

# Workspace WhatsApp connection-test candidate

**Later acceptance checkpoint, 28 October:** JCL is connected receive-only and its
static template is approved. Two separately approved tests are consumed/held,
with no delivery; the diagnostic identifies Meta sending-authorization error10.
Keep test/customer gates off and preserve both attempts. The dated implementation
scope below remains historical. Current acceptance and next steps are in the
[release/diagnostic record](workspace-whatsapp-code-release-20261027.md).

The WhatsApp-only code is now deployed through PR32 with eight migrations.
Customer/test activation remains off; JCL scoped credentials/callback and a
separately approved live test remain pending. See the
[release record](workspace-whatsapp-code-release-20261027.md).
Earlier candidate checkpoints below retain their historical context.

The isolated branch `work/workspace-whatsapp-acceptance-20261027` extracts
WhatsApp business-number/identity work from retained PR 28, keeping SMS and the
mixed PR unchanged. Source is in `.worktrees/workspace-whatsapp-acceptance-20261027`.
The [decision](../adr/2026-10-27-workspace-whatsapp-acceptance.md) defines the boundary.
Application source `4645102e` is preserved in draft
[PR 32](https://github.com/rajeshr188/rokkad/pull/32). Its first CI run passes all
other suites; one boundary regression is corrected in the continuation below.

## Implemented behavior

- Optional business contact and distinct WhatsApp sender numbers in both creation
  forms and the business profile. Both normalize to E.164; saving is not proof.
  Ordinary Workspace setup shows pending status and continues.
- Database-controlled business/configuration revisions prevent change-back from
  restoring old proof. WABA ID is explicit; there is no platform credential fallback.
- An explicit sender-check POST validates phone ID, verified displayed number and
  membership in the saved WABA through bounded GETs without redirects or retries.
- The enable checkbox enables authenticated callbacks only. The exact Meta
  verification handshake records its configuration revision. Normal browser GETs
  neither call Meta nor send.
- The test page previews an approved, matching, static-body utility template to the
  initiating administrator's own current personal pairing. Separate confirmation
  records one request/event/job, bound by a signed expiring review. It sends nothing.
- `send_whatsapp_acceptance --workspace-id ... --run-id ... --send` requires an
  exact operator-installed `WORKSPACE_WHATSAPP_ACCEPTANCE_POLICY`, default `{}`.
  Its single claim/reservation commits before provider I/O, then current facts are
  rechecked under locks. Generic dispatch cannot acquire the worker's test permit.
- Submission acceptance is distinct from matching authenticated delivered/read
  evidence. Unknown attempts cannot resend. Receipt timing races reconcile from
  persisted authenticated evidence without another provider call.
- Two new Workspace-owned tables have forced RLS, registry coverage, composite
  parent guards and immutable source/result evidence. Existing receipt rows gain
  configuration revision; historical rows default to zero and cannot prove a new test.
- Readiness reports missing current sender, callback and delivered-test evidence
  independently. Transport acceptance does not enable customer traffic.

## Customer WhatsApp continuation

The same candidate now extracts only Party's WhatsApp workflow from mixed PR 28:

- Staff with existing Party edit and business-write authority can prepare a
  requested challenge for an exact current Workspace/Party/contact/revision and
  self/representative relationship. A keyed 128-bit opaque line expires after
  15 minutes. The database stores its digest, not the line. Five attempts, a
  one-minute interval, five checks/contact/hour and twenty checks/actor/hour bound
  issuance/consumption. A newer check replaces an unconsumed older check.
- `WORKSPACE_WHATSAPP_PHONE_CHALLENGE_WORKSPACE_IDS` defaults to `()`. Even an
  allowlisted Workspace needs current sender identity, callback revision and
  delivered connection-test evidence. The exact customer WhatsApp account must
  initiate the challenge to that business sender. GET/refresh makes no challenge,
  consent or provider call. No outbound acknowledgement is added.
- Staff record the customer's separate explicit `requested_documents` choice,
  text version `requested-documents-v1`, relationship and actor. It covers documents
  specifically requested by the customer, not promotions, broad loan notices or
  debt collection. It is not verification or permission to activate a use case.
- Authenticated STOP records withdrawal for the current business's matching phone
  contacts, including shared/legacy-formatted contacts and archived records. It
  continues while new checks are disabled, deduplicates provider IDs, and does not
  send a reply. Proof never clears withdrawal; a later explicit choice is required.
- The callback validates payload shape and exact phone ID before dispatch, then
  locks Company/integration before child receipts/jobs for mixed callbacks and
  rechecks the authenticated configuration snapshot. A changed configuration cannot
  consume proof or record a stale-secret opt-out in the new configuration.
- Contact number/type/Party changes increment a database revision. Current proof
  and consent are invalid after change-back or merge; history is retained. Two new
  tables have forced RLS, composite Workspace parents, source/proof/append-only
  guards and populated-downgrade protection. Registry count is 165. There are eight
  total candidate migrations. Ordinary contact deletion explains retained history.
- General customer dispatch remains closed. No SMS provider/helper, SMS delivery
  fields, account-number flow or token is copied from PR 28. This staged workflow
  cannot enable sending by setting the challenge allowlist or recording a choice.

The first hosted boundary run had one error: a business-access test's minimal job
was read for `channel` before the existing business-write guard. Restoring that
guard's precedence fixes the regression and retains the WhatsApp permit boundary.
The 43-test customer/webhook/access subset and eight-migration owner-settings
rollback/replay pass. The broader **276-test suite passes** in 380 seconds
across Party, Notify acceptance/delivery/webhooks/access/isolation, Workspace
registry and subscription access policy. Application source `2cfb048c` is pushed
to PR 32; hosted CI is running. Ruff/Black, Django checks, migration drift,
1403 tracked Python import boundaries, hygiene and all-current documentation
(3330 links / 891 files) pass. All provider calls remain mocked.

## Routes

Canonical routes reverse through the `workspace_notify` namespace:

- `/w/<slug>/notifications/settings/whatsapp-cloud/`
- `/w/<slug>/notifications/settings/whatsapp-cloud/test/`
- `/w/<slug>/notifications/webhooks/whatsapp/cloud/`
- `/w/<slug>/parties/<party-id>/contacts/<contact-id>/verification/` (customer check/choice)

The earlier JCL planning note used `/w/jcl/notify-v2/...`; that path came from
the domain-scoped URL list, not the canonical Workspace namespace. It is corrected
before any JCL Meta callback is configured. Preserve Rokkad's existing app-global
platform webhook. A JCL-specific override still needs exact API authorization.

## Verification and release

Authenticated browser recheck after the customer regression run confirms Rokkad
business **Verified**, Tech Provider access verification **In review**, and App
Review draft **29207549582208937 Not submitted**. The latter still lists both
WhatsApp permissions and public_profile. No form is resubmitted or permission
changed. Meta's current text says access review typically takes around five
business days and may request more information; this is not guaranteed approval.
Read-only screenshots are retained under `.tmp/whatsapp-jcl-customer-20261027/` as
`verification-recheck-customer-candidate.png` and
`app-review-recheck-customer-candidate.png`. The unfinished App Review tab is kept.

The next live sequence is: finish cross-business authorization and genuine App
Review preparation, review a code-only deployment with the eight owner migrations
and sending disabled, install only JCL-scoped credentials, verify the exact JCL
callback without replacing the platform callback, then prepare an approved static
test template and a new exact recipient/date/budget policy. Live test sending needs
its own approval. Match delivery evidence before separately activating attended
customer checks; permissible customer purposes and customer sending require their
own acceptance. Existing platform-owner approvals cannot authorize these steps.
After retained evidence exists, roll back the application compatibly rather than
undoing guarded evidence migrations.

Focused tests run against a separate local test database using owner-backed test
settings. Adversarial queries, immutability and the real sender transaction tests
assume a restricted NOSUPERUSER/NOBYPASSRLS role. All Meta calls are mocked.
The claim visibility test observes the committed reservation from an independent
database connection before its fake provider response. The full **70-test focused
suite passes** in 196 seconds. A subsequent new latest-unknown regression and two
affected delivery reruns also pass (**3 tests**). The new test prevents a later
unknown/failed claim from inheriting an older delivered result. Current readiness
uses the latest claimed run; history remains unchanged.

All six candidate migrations unapply/reapply successfully through
`django_project.settings.migration`, hard-pinned by the local replay wrapper to
`test_rokkad_workspace_wa_20261027`. Django checks and migration drift pass.
Ruff/Black, supported-app imports, repository hygiene and documentation links
pass. Windows Black's parallel invocation stalls and is stopped; the same quality
check passes with `BLACK_NUM_WORKERS=1`. No test role has BYPASSRLS or superuser.
The hosted boundary suite explicitly runs the Notify/acceptance modules; namespace
package tests use their fully qualified module names to avoid ambiguous discovery.

No production migration, deployment, JCL token, permission grant, callback mutation,
template submission, payment method or real test is performed. App Review cannot
claim an operational client flow from these local tests. Remaining work includes
genuine Meta authorization, permitted customer-use review,
an approved JCL connection-test template, reviewed test window/recipient/cost
reservation, controlled delivery and honest App Review evidence.
