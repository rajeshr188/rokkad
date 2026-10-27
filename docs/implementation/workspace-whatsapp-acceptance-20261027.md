---
status: local-candidate
owner: notify-v2
updated: 2026-10-27
tags: [whatsapp, onboarding, acceptance, testing]
---

# Workspace WhatsApp connection-test candidate

The isolated branch `work/workspace-whatsapp-acceptance-20261027` extracts
WhatsApp business-number/identity work from retained PR 28, keeping SMS and the
mixed PR unchanged. Source is in `.worktrees/workspace-whatsapp-acceptance-20261027`.
The [decision](../adr/2026-10-27-workspace-whatsapp-acceptance.md) defines the boundary.
Application source `4645102e` is preserved in draft
[PR 32](https://github.com/rajeshr188/rokkad/pull/32); hosted checks remain pending.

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

## Routes

Canonical routes reverse through the `workspace_notify` namespace:

- `/w/<slug>/notifications/settings/whatsapp-cloud/`
- `/w/<slug>/notifications/settings/whatsapp-cloud/test/`
- `/w/<slug>/notifications/webhooks/whatsapp/cloud/`

The earlier JCL planning note used `/w/jcl/notify-v2/...`; that path came from
the domain-scoped URL list, not the canonical Workspace namespace. It is corrected
before any JCL Meta callback is configured. Preserve Rokkad's existing app-global
platform webhook. A JCL-specific override still needs exact API authorization.

## Verification and release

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
customer channel-proof/consent/STOP extraction, genuine Meta authorization,
an approved JCL connection-test template, reviewed test window/recipient/cost
reservation, controlled delivery and honest App Review evidence.
