---
status: deployed-bounded-activation
owner: project
updated: 2026-10-26
tags: [whatsapp, setup, rollout]
related:
  - ../plans/whatsapp-launch-completion-20261024.md
  - whatsapp-setup-reference.md
---

# Requested setup assistance after the JCL pilot

**26 October, 07:07 IST:** the approved full-source application release is
[deployed](integrated-release-deployment-20261026.md), with compatible sender
rebinding and renewed exact recovery. The original dated JCL-only permission,
pairing and cap are preserved; this does not create a setup request or message.

**26 October update:** the owner approves resumption/deployment. The qualified
five-file web overlay is deployed and full pre/post backups pass after exact-image
recovery acceptance is repaired. A replacement token, separate restricted sender
and dated timer are installed; genuine owner pairing and JCL setup-only consent
are verified at revision 9. Intake and the sender are enabled only for the bounded
26 October 09:00–18:00 IST window, one first attempt / INR 10. No message is sent
by activation; a fresh owner-confirmed request is required. The earlier held
checkpoints below are historical; the
[current activation record](whatsapp-setup-activation-20261026.md) owns the dated
scope, deployed evidence and credential status.

The owner authorizes proceeding with pairing usability and preparation of a
controlled setup-assistance rollout after the successful delivery/link/STOP pilot.
JCL remains genuinely paired at revision 8 with setup-only consent. This work
does not create another request, send a test or activate production dispatch.

The owner's subsequent decision is **Keep everything staged**. Deployment, secure
sender-token installation, timer/intake activation and sending are on hold. The
26 October proposal below is not approved and must not start automatically.
Preserve the tested candidate and rollback inputs; a later resumption requires
fresh live-baseline, date, consent and tariff checks rather than assuming that
this proposed window or any earlier consumed allowance remains available.

## Owner journey

1. Connect a personal WhatsApp number. Copy pairing message copies only the
   single `ROKKAD …` line; the recipient is labelled separately. Clipboard failure
   leaves manual selection available, with an accessible result message.
2. Send that line from the entered number and choose Check connection status.
   Pending, paired and paused states explain the next action. The raw code is
   still shown once, expires after fifteen minutes and is never added to a URL,
   browser storage or diagnostic log.
3. Select Requested setup assistance for the chosen Workspace and save choices.
   Connecting alone does not select categories.
4. Prepare, review and confirm setup guidance. The page distinguishes new requests
   within the named source rollout from immutable unsent previews. It uses source
   controls for that display; the web process need not hold the sending token.
5. The scheduled setup command processes eligible fresh requests. The owner uses
   delivery history to distinguish provider acceptance, delivery/read and failure.

One request per Workspace/contact/enrollment revision is unchanged. Reconfirming
an existing request never creates another source or resends it. Captured previews
remain unsent after later activation; do not ask owners to create them as advance
reservations for a future sending window.

## Queue boundary

`dispatch_requested_whatsapp_setup --workspace-id ID --limit 1` is an ordinary
Django command intended for a restricted runtime process. It needs existing
dated pilot controls, exact Workspace/current-owner cohort, approved setup mapping,
support/retention configuration and transport credentials. It creates no source.

Selection is explicitly Workspace-scoped, oldest first and bounded to 1–100
requests per invocation. Only unredacted, unexpired, non-capture setup sources
recorded within the current window, owned by the current owner, and without any
attempt are selected. Other purposes and Workspaces are excluded. Native dispatch
rechecks current consent, owner, sender, source, template, window and immutable
count/spend reservation before provider IO.

The new first-attempt-only option also checks attempt existence under the existing
Company/Contact/Delivery locks. Overlapping queue runs cannot retry even a definite
transient rejection. Accepted, unknown, cancelled and rejected attempts all leave
this automatic queue permanently. Existing explicitly reviewed operator retry and
read-only reconciliation remain separate and unchanged. A blocked request stops
the invocation with a sanitized error; a later run may reconsider an unattempted
request only if its current checks pass. Quiet-hour/capacity deferral creates no
attempt. No transaction or Workspace context spans provider IO.

No schema, migration, permission expansion or business/accounting change is needed.
Existing source uniqueness, RLS, immutable evidence and privacy recovery remain.

## Proposed first activation, awaiting a dated decision

| Item | Proposed boundary |
| --- | --- |
| Purpose and recipient | Requested setup assistance only; JCL Workspace 1/current owner 1, already setup opted in. |
| Window | 26 October 2026, 09:00–18:00 IST. This is a proposal, not an extension of the consumed 25 October allowance. |
| Capacity | One first attempt total that day, one per contact, INR 10 conservative reservation budget. |
| Source | Owner reviews/confirms a fresh request during that window; activation creates no request and sends no automatic test. |
| Template | Existing approved `rokkad_setup_help`, English/Utility, unchanged body and JCL setup link. |
| Reader | One-minute systemd timer, explicit Workspace 1 and limit 1; restricted runtime role. Timer enabled only after separate activation approval. |
| Credential | Existing limited system-user token installed securely for the separate sender process; keep the web process without an outbound token and its dispatch flag off. |
| Web configuration | Named dated setup source controls only; subscription/service remain off. |
| Stop | Window expiry fails closed; STOP/withdrawal blocks before IO; disable timer/source flag to halt intake and sending. Preserve all attempts/reservations. |
| Recovery/support | Existing sequence-4 custody and owner-monitored support@rokkad.com; no new recovery drill or account setup. |

Before activation, verify the current production baseline and tariff, qualify an
overlay containing only these runtime changes and collect its static asset into a
separate release volume. Preserve current paid-access/Surepass/other unrelated
changes. Back up and retain exact rollback configuration; a web restart can briefly
interrupt requests. Revalidate JCL pairing/consent and actual readers after release.
The timer and secure token installation are not performed by this implementation.
No permission for another message, standing spend or general rollout is inferred.

## Verification

The initial 75 enrollment/queue/dispatch tests pass in 417.117 seconds in
`test_rokkad_whatsapp_setup_20261025`, with no real provider calls. Both follow-up
owner-page checks pass in 9.766 seconds in the separate
`test_rokkad_whatsapp_intake_20261025` database, covering the later intake wording
change. Ruff passes for all five
changed Python files; Black's Python API formatting and independent AST equivalence
checks pass. No dependency or migration change is included.

Focused enrollment, restricted-role dispatch and queue checks use a dedicated
disposable test database with all provider calls mocked. Queue cases cover source
preservation, captured/expired/prior-window exclusions, exact scope, disabled
controls, withdrawal before dispatch, unknown acceptance, rejected-attempt locking
and concurrent runs. The owner-page check covers intake display without worker
credentials. Actual browser inspection renders the real child template with
fictional data in a small offline fixture shell, including paired/paused guidance
and copy-success display. An isolated JavaScript check verifies the exact copy-only
payload and denied-clipboard fallback. Browser-session clipboard readback is not
proof of physical desktop clipboard contents; no real pairing or send is repeated.

This is local implementation acceptance, not a deployed rollout or renewed Meta
delivery acceptance. The accepted live pilot remains recorded independently.

## Server candidate staged, services unchanged

The five-file runtime overlay is built from the actual current paid-access web
image `sha256:da861f15d22592a4e4d8dbaa88fe6db64524b40e6fd092fd9adabb250b7a249e`.
The candidate is `rokkad:wa-setup-20261025-d34ca5bd15a7`, image
`sha256:c89aebcb7f3be7992991c74199af3eee23fec0f4fc5b13d012c2a8ce795c1f72`.
Its manifest/component digest is
`d34ca5bd15a70f55620af1c1c8e145d53f2da2b6292d3f04ca6ec1eeb824f590`.

Existing platform-WhatsApp source parity is checked before building. The first
strict byte comparison stops because 37 deployed files use CRLF while Git blobs
use LF. Every difference is independently proved to be exactly that conversion;
the exact deployed bytes are then pinned. No source behavior is substituted or
unrelated current-main code included. Candidate source parity and dependency
checks pass in isolated containers without network access.

Static collection runs without network into the new separate volume
`rokkad-wa-setup-static-20261025-d34ca5bd15a7`; the pairing JavaScript's original
hash and manifest-selected asset are verified. Existing production static mounts
are untouched. Temporary current-runtime environment inputs are private and
removed after collection; no new credential is generated or retained.

Web, monitoring and reports keep their exact prior container IDs, images and start
times after staging. Permanent intents/dispatch remain off, outbound token absent,
and no timer is installed. Source manifests, private build/static logs and the
candidate report are in the dated local/server staging folder. Rollback retains
the existing web image/static configuration; monitoring and reports need no image
change for this setup-only overlay. Activation must not deploy unrelated main.

The exact prior Compose file and a candidate changing only web image/static
selection are retained privately. Compose validation passes without installation;
protected runtime/settings/release/backup-acceptance hashes remain unchanged.
Future dated intake controls and the separate credentialed timer still need the
owner's activation decision and guarded installation. Restricted live readback at
11:41:31 IST confirms verified revision 8, setup-only consent, no suppression,
two historical sources/attempts, no new message and permanent outbound flags off.
