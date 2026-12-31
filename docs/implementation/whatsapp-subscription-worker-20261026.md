---
status: provider-approved-not-activated
owner: project
updated: 2026-12-31
tags: [whatsapp, subscription, worker, rollout]
related: [../plans/whatsapp-existing-workspaces-rollout-20261026.md, ../adr/2026-10-14-platform-whatsapp-delivery-boundary.md]
---

# Subscription WhatsApp worker and template review

**Later deployment:** the owner approves the dated shared setup/subscription
rollout. Source `25709faf` / main `4b9f2ef5` is deployed with full host/recovery/
backup acceptance; JCL saves genuine subscription consent. See the
[actual deployment](whatsapp-subscription-release-deployment-20261026.md).
The local-only/pending-release descriptions below retain implementation history.

The owner selects this implementation after JCL's authenticated setup delivery/read
and phone receipt succeed. JSK/Lakshmi setup adoption can continue independently;
completing it is not a prerequisite for subscription development. The existing
dated setup rollout remains unchanged. This increment prepares subscription
delivery locally; no production installation or outgoing message is performed.
The initial attempt to submit only the three prepared templates is refused by
Meta with HTTP 400/code 100: the runtime credential needs
permission on the WhatsApp Business Account or its owner/shared business. Both
browser-control runtimes also fail to start (`CreateProcessWithLogonW failed: 2`
and trusted Node process exit). That attempt creates no template and broadens no
sender permissions. The owner subsequently creates all three manually; the current
read-only result and chosen wording are recorded below. Production remains unchanged.

## Owner submission, CI acceptance and greeting decision

[PR 27](https://github.com/rajeshr188/rokkad/pull/27) remains a draft. Exact source
`58cb52117eeeb5165d5207953b0d853060cc0291` passes all eleven required full-CI checks
in [run 40313601708](https://github.com/rajeshr188/rokkad/actions/runs/40313601708).
The documentation-only job is correctly skipped for this application diff. The
latest submitted-wording head `6e2753c5` also passes every hosted check in
[run 40321425675](https://github.com/rajeshr188/rokkad/actions/runs/40321425675).
The approval refresh below changes provider evidence only; no application source
or provider template changes.

After the owner reports all three submitted on 26 October, authenticated Meta GETs
verify English (`en`), utility category, BODY-only structure and unchanged example/
parameter order. The observed provider state is:

| Name | Meta ID | Observed review status | Observed beginning |
| --- | --- | --- | --- |
| `rokkad_trial_started_v1` | `1715764376784445` | APPROVED | `Jai Mataji Sa.Your` |
| `rokkad_payment_recorded_v1` | `1521214693146906` | APPROVED | `Jai Mataji Sa.Rokkad` |
| `rokkad_trial_ending_v1` | `39428452130134093` | APPROVED | `Jai Mataji Sa.Your` |

The initial readback finds trial-ending pending; a subsequent GET observes all
three approved with differing greetings. An attempted API greeting edit is refused
with HTTP 400/code 100 for the same business-account permission, without changing
any template or sending a message. After briefly asking to preserve the active
templates when Edit is unavailable, the owner subsequently reports standardizing
all greetings and resubmitting them. This latest owner action supersedes that
intermediate preservation instruction and the local draft's added space.

A later fresh authenticated GET confirms the table above: all three exact revised
bodies are now APPROVED. They begin exactly `Jai Mataji Sa.`, immediately followed
by the existing body. This supersedes the earlier two PENDING observations. The remaining text,
IDs, names, English language, utility category, BODY-only structure, examples and
three variables are unchanged. Preserve these submitted bodies; no further edit
or resubmission is requested. Earlier approvals cannot approve a changed body.

The repository review artifact records the exact submitted provider bodies/IDs
and per-template `provider_status` / `approved` facts under **provider-approved-not-activated**.
These are dated provider observations, not runtime settings or sending authority.
Application settings and the private release binding are not generated or installed
by this file. The live setup template, pairing revision, consent and sender policy
remain unchanged; subscription sending is a separate release/rollout decision after
current readiness, the exact release and genuine category consent are verified.

## Coexistence with the installed setup policy

Read-only release preparation finds that the installed setup sender pins the
setup-only web policy. The subscription wrapper now permits that same reviewed
policy to include setup alongside at least one subscription purpose, requiring
exact equality with the web environment. Its approved template binding contains
only subscription purposes, and its child invokes only the subscription command.
One shared policy therefore preserves the single aggregate daily budget and
contact reservations; no per-worker policy override is introduced.

The existing live setup policy remains unchanged. A combined activation still
requires one reviewed dated policy, a setup wrapper pinned to that exact policy,
current category consent and both actual unit checks. Deployment can install the
code inactive first. Do not replace the current setup policy casually or split
reservation fingerprints with private overrides. One added wrapper test accepts
the shared policy, rejects differing web/binding policies and confirms that only
the bounded subscription command is invoked.

## Reused source and delivery contracts

| Purpose | Native source | Eligibility and meaning |
| --- | --- | --- |
| Trial confirmation (`trial`) | Newly committed `trial.started` event | Current genuine trial and unchanged end; subscription consent must precede the source. |
| Payment confirmation (`paid`) | Newly captured payment and matching paid invoice, including native recurring captures | Live-classified, exact amount/order/payment evidence; no refund or test payment. Confirms recorded money, not immediate access activation. Email retains its independent queue. |
| Trial-ending reminder (`ending`) | Existing current-trial scheduler | At most one reminder per trial event, on one of the three IST calendar dates before the accepted expiry; canonical full trial access with no overriding grant. Conversion, expiry/end changes and owner/consent changes block it. |

`process_subscription_whatsapp --workspace-id ID --limit 10` requires a standalone
restricted runtime role, explicit Workspace, enabled intake/transport, a current
dated named-owner cohort and approved mappings for the admitted subscription
purposes. It creates no reminder outside 09:00-18:00 IST, and never scans historical
trials or invoices to rebuild confirmations. An older trial can support a newly
due current reminder under its native policy; it cannot gain a retrospective
trial-start confirmation.

Each turn reviews at most 100 (default ten) fresh, unexpired, unredacted,
non-capture deliveries without attempts, in chronological order. Setup and service
purposes are excluded even when another worker admits them. Dispatch rechecks
source, owner, pairing, category consent, template, pricing and immutable daily
count/contact/spend capacity. Its existing under-lock `first_attempt_only` guard
prevents overlapping runs from retrying even a definite transient rejection.
Validation-blocked or racing already-attempted rows retain history; another
selected current source may proceed. After at most one new attempt (or a capacity/
quiet-hour deferral), the turn stops. Captured previews, failed/accepted/uncertain attempts and consumed
reservations never reset. No claim recovery or automatic retry is introduced.

One contact owning multiple Workspaces still has separate per-Workspace consent
and sources, with the shared contact/day reservation ceiling. Reading delivery or
invoice status remains read-only. Existing receipt workers accept matching late
evidence independently of sending permission. Delivery cannot change billing,
trial dates, access, mandates, money or borrower records.

## Exact submitted templates

The review artifact is
[subscription-templates.json](../../deploy/whatsapp/subscription-templates.json).
The records are **provider-approved-not-activated**, with all three `approved`
values true after exact fresh readback and actual provider IDs/statuses. Each is an English BODY-only utility template,
retaining the existing transport's
three positional parameters:

| Submitted name | Parameters in order |
| --- | --- |
| `rokkad_trial_started_v1` | Workspace name, accepted trial-end display, authenticated Workspace billing URL |
| `rokkad_payment_recorded_v1` | INR amount, invoice number, authenticated invoice URL |
| `rokkad_trial_ending_v1` | Workspace name, accepted trial-end display, authenticated Workspace billing URL |

The examples are fictional. Links do not grant access. Bodies include support and
STOP wording and make no promotional offer or claim that payment alone changes
access. The existing `rokkad-owner-source-preview-1` revision binds parameter
shape; exact provider name/ID/language/body are additionally pinned at release.
Meta's [template guidance](https://whatsappbusiness.com/blog/manage-message-templates-whatsapp-business-api/)
and [BODY parameter reference](https://whatsapp.github.io/WhatsApp-Nodejs-SDK/api-reference/types/component_object/)
inform the parameter shape; actual provider GETs establish the recorded status/
category/body. This record does not establish current pricing, sender health or
production activation. Recheck the exact IDs, bodies and approvals at release preparation.
Preserve the submitted subscription templates and existing setup template; do not
grant broader runtime permissions to work around creation/edit access. Approval
does not authorize a send or replace per-Workspace subscription consent.

## Host packaging update on 31 December

Follow the [shared sender installation and rollback instructions](../flows/development-to-production.md#whatsapp-sender-files)
for the current source. Only the subscription worker processes the
subscription queue. The original installation notes follow.

## Inactive operational wiring

[run_whatsapp_subscription_worker.py](../../scripts/run_whatsapp_subscription_worker.py)
reuses the deployed separate-sender pattern. Its private release binding requires
an exact image digest, running web container, Docker network, unchanged sender
fingerprint, full reviewed pilot policy and exact approved template IDs/names/
language/revision/body. This initial wrapper accepts subscription purposes, optionally sharing setup in
the same exact policy, and at most three named Workspaces. It must not replace the approved setup policy
or change an existing day's fingerprint/consumed capacity casually.

The wrapper verifies the running image and token-free, dispatch-disabled web
environment against that binding. A systemd credential supplies the sender token
over stdin to an ephemeral image-pinned container, never in argv, the temporary
environment file or web settings. The container has read-only filesystem/volumes,
a bounded tmpfs, dropped capabilities and CPU/memory limits. It verifies restricted
database role, current canonical owners and application mapping, then uses GET-only
Meta health/template checks. A non-approved/non-utility template, changed body,
provider ID or language stops the entire run before any command invocation.

Normal runs review at most ten selected rows and make at most one new attempt per
Workspace per minute, skipping a bounded stale prefix. Native shared budget gates still determine actual attempt capacity; an
empty queue does not manufacture a source. Host dates/quiet hours close before
credential/provider access. `--check` performs only role/configuration/owner reads
and provider GETs, including a future-policy check at its declared start; it never
queues, reserves or dispatches.

The checked-in [service](../../deploy/systemd/rokkad-whatsapp-subscription.service)
and [timer](../../deploy/systemd/rokkad-whatsapp-subscription.timer) are **uninstalled**.
They use `/opt/rokkad/scripts/run_whatsapp_subscription_worker.py`, private
`/etc/rokkad/whatsapp-subscription-binding.json`, the existing protected credential
and a writable `/run/lock` only. Installation must put the reviewed script at that
exact path and prove the actual unit's credential/sandbox/Docker permissions with
`--check` before enabling its ordinary ExecStart. The timer is 09:00-18:00 IST,
non-persistent, with no catch-up; the binding supplies the separately approved end.
No usable private production binding is created in this implementation.

## Verification and next release boundary

The complete WhatsApp suite passes **270 tests** against task-created PostgreSQL 16,
actual restricted roles, fictional billing events and mocked providers (255.088
seconds). After the final bounded-stale-prefix/one-attempt refinement, all **20 new
queue tests** pass again (22.725 seconds). Nine original wrapper tests pass on Windows and
in an isolated Linux container with networking disabled. The shared-policy
refinement adds a tenth wrapper test; its results are recorded at release preparation. They cover token-only
stdin transport/private envfile removal, pinned image/policy, exact provider
templates, read-only readiness and closed dates/hours. CI includes those wrapper
checks and discovers the queue tests in the existing full WhatsApp suite.

Migration drift reports no changes. Ruff, changed-file Black, supported-app
boundaries, documentation links, preserved document archives and repository
hygiene pass; twelve import/CI-selection/hygiene helper tests also pass.
Initial fixture runs exposed an inconsistent mocked clock across model defaults;
the fixture now retains real source/enrollment timestamps and controls quiet hours
separately. Source/queue tests are not production delivery evidence.

Before activation, recheck the accepted exact template bodies/APPROVED utility IDs,
sender health and current pricing. Then prepare a compatible
source/image release, encrypted runtime/configuration recovery, exact cohort and
owner choices, dated policy/count/spend ceilings, and actual hardened-unit GET-only
readiness. Obtain the separate production release/rollout approval before installing
or enabling. Subscription category consent must be genuine for each Workspace;
setup consent cannot substitute. Fresh billing facts create messages without a
manual per-message confirmation; saving consent alone creates none.

Do not charge, start a trial, create a mandate or message a customer merely to
prove the integration. Existing paid invoices and consumed/captured sources stay
historical. An administrative continuity extension is not a trial and must not
produce a misleading trial-ending notice. Paid renewal reminders, service notices,
staff inboxes and borrower traffic remain later increments.
