---
status: draft-pr-deployment-and-sending-held
owner: project
updated: 2026-10-22
tags: [whatsapp, jcl, pilot, release]
---

# JCL setup-message release candidate

The next product milestone is one owner-requested JCL setup message through Meta,
with one attempt and an INR 10 reservation limit. This preparation returns work
to that integration. Further recovery drills are not part of this release task.
Deployment, production activation and sending remain held.

The owner subsequently approved private source publication and CI. The three
commits through `2ec35f8a` are published as [draft PR #12](https://github.com/rajeshr188/rokkad/pull/12).
Its first full CI run exposes one concurrent cancellation error among 974
WhatsApp/portability cases. Apply commits removal before publishing completion;
cancellation must reject that committed database evidence before reading the
two-file journal/checkpoint update. The correction retains all scope locks and
journal verification for cancellable cases. A deterministic regression attempts
cancellation between the two real file writes. This correction supersedes the
initial image below for release; that image and its earlier validation are
retained as historical evidence. Fresh source CI is required on the corrected PR.

## Verified live inputs

Read-only checks on 22 October use the restricted production database role in an
explicit read-only transaction, then roll it back. JCL and its canonical owner
are active. The existing owner contact is verified at revision 4, matches the
configured sender and is not suppressed. Setup consent is on; subscription and
service choices are off. JCL has zero setup requests, deliveries and attempts.
Inbound is on; intent creation and dispatch are off. No outbound access token,
API version, approved setup mapping, retention reference or support-monitor
reference is installed. WhatsApp schema is through migration 0004.

A fresh exact-template Meta GET at 11:52 IST confirms `rokkad_setup_help`, language
`en`, category `UTILITY`, status `APPROVED`, with the unchanged body and two text
parameters. The approved body is:

> Hello! You requested setup guidance for {{1}} in Rokkad. Open your Workspace setup: {{2}}. For help, email support@rokkad.com. Reply STOP to stop Rokkad WhatsApp messages.

Parameter 1 is the recorded Workspace name. Parameter 2 is its authenticated
`workspace_slug_settings_setup` URL under `https://rokkad.com`. The recipient is
the current paired owner; no customer/borrower list or arbitrary phone input is
admitted. No template submission, message request, consent or production setting
changes during these checks. Provider billing acceptance remains a live-pilot
observation, not a conclusion from template approval.

## Candidate and validation

The isolated branch `work/whatsapp-jcl-pilot-20261022` starts from reviewed
`6ee656a4`, already based on maintained main `2339cc9a`. It retains the deployed
dashboard, closing and printing releases. The reviewed pairing/replay fix,
privacy cancellation correction, migration 0005 and registry coverage remain
intact. This task adds focused pilot tests, not another messaging framework or
new source/financial workflow.

Frozen local image:
`rokkad:whatsapp-jcl-pilot-staged-20261022-6c872fbef096`, ID
`sha256:65c636c8949cdf6be641a6c40c3647891a23e2b4d0b59ec69e11115b63022f88`.
Its 2,067 packaged files match source manifest
`6c872fbef09645f707b84389b86cda5a6dcb644a1437a780f861b9840b73a36c`.
The complete allowlisted `/code` tree is replaced using the cached current
dashboard runtime; no dependency download occurs. The image is an explicitly
manifest-bound working-tree build, not a claimed clean multi-stage/remote-CI
artifact. No credentials, task evidence or `.env` enter the image.

The seven new fictional cases exercise native reviewed source creation and the
actual release gates, with only provider IO mocked. They cover exact two-parameter
mapping, one reservation of INR 2.4971 under INR 10, STOP before dispatch,
unknown acceptance, rejection retry exhausting the one-attempt capacity,
non-cohort Workspace capture, immutable captured history, disabled dispatch,
unapproved mapping and the exclusive 18:00 window end. Fixture dates are fictional
and select no real pilot day. The first test run had inconsistent fixture clocks
between policy time and model defaults; correcting that test clock requires no
application change.
The STOP assertion also explicitly expects the supported ValidationError rejection
before any attempt/reservation, rather than expecting a status return.

All seven final native-pilot cases pass in 49.597 seconds. Another 110 existing
pairing/transport/control/diagnostic cases pass in the preceding 117-case run
(528.085 seconds), whose sole error was the corrected new STOP test assertion.
Frozen-manifest comparison proves every application source byte is unchanged;
only that test assertion differs. Across the targeted runs, all 117 distinct
selected cases pass. The failed intermediate logs are retained, not reported as
a green full-suite run.
Exact-image source/compilation checks, disabled intent/dispatch/token readback,
`pip check`, Django checks and model/migration-drift checks pass. The test schema
includes migration 0005 and has no pending migration. The preceding exact reviewed
application source already passed all 220 WhatsApp tests and all five registry/
forced-RLS metadata checks; that historical run is not claimed rerun in full here.
All present test execution uses separate fictional database clones and the actual
candidate image without source mounts. No production source or financial rows
are changed. Evidence is under `.tmp/whatsapp-jcl-pilot-20261022` in the original
workspace; key/credential material is excluded from the source branch.

## Smallest deployment step: receive-only

After source publication/CI and explicit deployment approval, release the reviewed
application plus owner-only migration `platform_whatsapp.0005_privacy_recovery`.
Apply through `django_project.settings.migration` and align the existing restricted
runtime grants for the new tables using the established owner-only provisioning
script; web/workers retain their restricted role. No maintenance login is installed
by this code step.
Preserve existing inbound credentials, sender binding and VERSION; changing the
sender fingerprint would require fresh pairing. Align all application readers and
check the existing revision-4 pairing/choices after rollout. Keep both outbound
switches false and leave the outbound token absent. This is code/schema rollout,
not permission to send or operate privacy maintenance.

The following nonsecret inactive overrides are prepared for review only:

```dotenv
PLATFORM_WHATSAPP_INTENTS_ENABLED=false
PLATFORM_WHATSAPP_DISPATCH_ENABLED=false
PLATFORM_WHATSAPP_API_VERSION=v26.0
PLATFORM_WHATSAPP_TEMPLATES={"setup":{"name":"rokkad_setup_help","language":"en","revision":"rokkad-owner-source-preview-1","approved":true}}
PLATFORM_WHATSAPP_SUPPORT_MONITOR=support@rokkad.com
```

These are not installed by preparation. Do not set a made-up retention reference
or select a pilot date merely to turn readiness green. Review/status GETs are safe.
Do not confirm a setup request during the receive-only stage: that would save an
immutable capture and consume this enrollment's setup source. Recheck zero setup
requests immediately before the later pilot. Never delete/promote a capture to
make it sendable; use only the supported fresh enrollment/consent path if needed.

## Three remaining release/activation gates

1. **Source review and code deployment approval.** Private source publication and
   draft PR creation are approved and complete. Obtain passing exact-source
   CI/review, including the cancellation correction, then separately approve the
   receive-only deployment. Earlier automatic review rejected source export before
   the owner supplied this explicit approval. No merge or deployment follows from
   publication approval.
2. **Adopt the small operational policy before live activation.** Approve the
   truthful existing retention/support procedure and production decision-journal/
   latest-receipt responsibilities, then provision the necessary operator custody
   under its own scope. Private R2/Drive storage and fictional cross-host recovery
   already pass; repeat disaster drills are not a prerequisite to this code
   candidate. Actual privacy maintenance and public deletion promises remain off.
3. **Approve one dated setup pilot and its one send.** After code acceptance,
   select one day, 09:00 inclusive-18:00 exclusive Asia/Kolkata, JCL/current owner
   only, setup only, platform/contact attempt caps 1 and daily INR 10. Recheck the
   current official tariff and exact Meta/billing readiness for that day. Install
   the approved outbound credential/mapping/control object only under explicit
   activation scope. No date is selected now and prior funding changes no limit.

The supported execution is a fresh owner review and confirmation, followed by
one explicit `dispatch_platform_whatsapp --workspace-id ... --delivery-id ...`
under the restricted standalone runtime. Do not enable reminder/service schedulers
or promote historical captures. Inspect real provider ID, authenticated receipt,
setup link and owner STOP result; then disable intent creation and dispatch again.
A failure or unknown acceptance consumes the attempt; no replacement/retry send
is permitted. Callback list-rate estimates are not actual provider invoices.

## Rollback boundary

Keep sending off throughout code rollout. Retain the prior image and configuration
without restoring an older customer database. Migration 0005/privacy evidence is
not disposable: after any withdrawal/removal decision, rollback must preserve its
schema and use privacy-aware code. Do not deploy an older reader that ignores a
redacted marker or loses journal/outbox obligations. If safe rollback cannot be
established, hold callbacks/sending and repair forward. No schema reversal,
production removal, retention cleanup or recovery drill is authorised here.
