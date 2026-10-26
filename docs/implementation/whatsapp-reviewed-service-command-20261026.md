---
status: locally-implemented
owner: project
updated: 2026-10-26
tags: [whatsapp, service, command]
related: [platform-whatsapp-controls-pw04.md, whatsapp-subscription-worker-20261026.md]
---

# Exact reviewed service-notice first attempt

A saved administrator-reviewed service notice had no narrowly scoped operator
command that guaranteed a first attempt only. The generic dispatcher can serve
reviewed retries, which is too broad for the initial no-retry service rollout.
`dispatch_reviewed_whatsapp_service` now requires positive explicit Workspace,
announcement and delivery IDs. It selects an existing non-capture service source
under the restricted role and target Workspace RLS, exits that scope, and delegates
to `dispatch_one(first_attempt_only=True)`. No source, notice, consent or recipient
is created by this command. No transaction spans provider IO.

The ordinary dispatcher still rechecks current owner, grouped targets, source,
service consent, sender, template, dated cohort, expiry, quiet hours and shared
reservation capacity. A matching current announcement ID alone does not bypass
those checks. Repeating the command cannot retry a rejected/accepted/uncertain
attempt; history/reservations are preserved. Setup and subscription source IDs,
other Workspaces, wrong announcements and capture history fail closed.

The template proposal is `deploy/whatsapp/service-template.json`, English UTILITY,
with exactly the native four parameters: reviewed text, impact start, impact end
and support link. It preserves `Jai Mataji Sa.`. A read-only Meta GET finds no
record under the proposed exact name; approval stays false and no template POST
is made. Fictional maintenance examples are not actual announced events.

The implementation stays on a separate branch based on the staged subscription
candidate. It does not rebuild, deploy or activate that release. There is no new
schema, automatic queue/timer, web token or outgoing message. Actual template
review/approval, dated service scope, current per-Workspace service consent and
the bounded token-fed host/operator path remain release prerequisites. Never
create a fictional outage, replay a capture or message a customer to prove this.

## Local checks

Nine focused cases exercise exact typed source/parameter order, accepted-repeat
and transient-rejection first-attempt preservation, foreign Workspace/wrong notice,
non-service/captured sources, current consent/purpose withdrawal, standalone IO
boundary, invalid IDs and the unapproved four-variable draft. They use task-created
PostgreSQL 16, actual restricted roles/RLS and fictional data with mocked Cloud IO.
All nine pass (34.441 seconds); Django system checks report no issues. Ruff and
changed-file Black pass. No database schema is changed. No real provider request
or message occurs in these tests.
