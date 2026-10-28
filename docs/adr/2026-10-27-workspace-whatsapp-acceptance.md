---
status: accepted
owner: notify-v2
updated: 2026-10-27
tags: [whatsapp, workspace, acceptance, consent, rls]
---

# Workspace WhatsApp connection acceptance

**Later acceptance checkpoint, 28 October:** JCL is connected receive-only and its
static template is approved. Two separately approved tests are consumed/held,
with no delivery; the diagnostic identifies Meta sending-authorization error10.
Keep test/customer gates off and preserve both attempts. The dated implementation
scope below remains historical. Current acceptance and next steps are in the
[release/diagnostic record](../implementation/workspace-whatsapp-code-release-20261027.md).

Business number collection, Meta phone proof, authenticated callbacks, transport
acceptance and permission to message customers are separate facts. A saved
credential or an enabled callback cannot establish all of them.

Collect optional business contact and distinct sender numbers in both Workspace
creation forms. Keep ordinary setup available while connection is pending. A
database revision changes whenever these numbers change, including change-back.
The shared phone helper formats numbers only; SMS remains deferred.

Retain the existing scoped encrypted integration and explicit Workspace callback.
Track configuration revisions, including WABA identity, and clear current sender
and callback proof on configuration change. An explicit administration POST makes
bounded read-only Meta checks for the exact phone and its WABA membership. An
authenticated provider verification GET records the matching callback revision.
Ordinary browser GETs only display saved facts.

An administration POST may preview a test to that actor's own currently paired
personal WhatsApp number. It makes fresh sender and template GET checks. The first
version accepts an approved utility template with one matching static body;
variables, buttons, media and arbitrary borrowers are outside this test path.
A signed 15-minute review binds actor, Workspace, revisions, recipient and exact
provider payload. Separate explicit test consent creates one frozen run and one
ordinary Notify event/job. Repeated confirmation of that review returns the same
run. It does not send or alter owner category choices.

The explicit operator command requires an exact dated one-run policy, named
sender/recipient/template and positive fee reservation within its application
budget. The policy defaults empty. The run's one-time claim commits before
provider I/O; an exception or missing result after that claim remains held and
cannot resend. A process-local permit lets only that worker invocation enter
Notify's ordinary dispatch boundary with its frozen payload. Generic direct,
batch and retry entrypoints cannot authorize a connection test or customer send.
Ordinary customer dispatch stays closed until its separate channel-proof,
consent and permitted-use implementation is accepted.

Frozen run evidence and append-only submission results have direct Workspace
ownership, forced RLS, same-Workspace parent constraints and database immutability
guards. A claim may change only once. Authenticated delivery evidence must match
the job, provider message ID, sender, configuration revision and recipient.
Delivered is sufficient; read is additional. Conflicting failure evidence holds
acceptance. Early stored callbacks reconcile without another send. Current
readiness also requires unchanged configuration/business number and personal
pairing evidence. Historical evidence remains available after invalidation.

The customer continuation retains Party-owned, directly Workspace-scoped challenge
and append-only requested-document choices without SMS. Its exact Workspace
allowlist defaults empty and requires current sender, callback and delivered-test
evidence. A customer initiates the opaque challenge; staff cannot turn that proof
into consent. STOP works while new checks are off and covers matching shared
contacts within the business. Phone/type/subject changes invalidate proof and
choice even after change-back. Customer dispatch stays closed pending permitted-use
and activation review; neither a template approval nor a saved choice opens it.

The code is deployed through PR32; its deployment grants no Meta access, installs
no JCL credential and creates no live message. New activation gates remain empty. Meta access verification
and App Review are separate external processes. The customer proof/consent/STOP
workflows are staged; exact permitted customer purposes and the first real bounded JCL test
remain separate acceptance steps. Do not promote old owner-message approvals to
this customer sender or reuse Rokkad's platform number.

See the [acceptance plan](../plans/workspace-whatsapp-cloud-integration-acceptance.md)
and [implementation](../implementation/workspace-whatsapp-acceptance-20261027.md).
