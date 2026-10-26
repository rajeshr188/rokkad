---
status: planned
owner: notify-v2
updated: 2026-10-26
tags: [notify-v2, whatsapp, tenancy, readiness, acceptance]
related:
  - ../adr/2026-08-13-workspace-owned-whatsapp-cloud-integrations.md
  - ../adr/2026-08-14-whatsapp-cloud-api-only.md
  - ../archive/implementation/whatsapp-notifications-architecture-audit.md
---

# Workspace WhatsApp Cloud integration acceptance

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
