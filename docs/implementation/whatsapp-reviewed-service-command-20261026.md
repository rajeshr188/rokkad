---
status: deployed-code-only
owner: project
updated: 2026-12-31
tags: [whatsapp, service, command]
related: [platform-whatsapp-controls-pw04.md, whatsapp-subscription-worker-20261026.md]
---

# Exact reviewed service-notice first attempt

The owner-approved [code-only deployment](whatsapp-service-release-deployment-20261027.md) is complete. Preparation descriptions below retain their dated checkpoint; no service activation is included.


## Host packaging update on 31 December

For the current source, stage the [shared sender module and entry points](../flows/development-to-production.md#whatsapp-sender-files)
together. The service command still requires a single reviewed source.
The October records below describe the earlier installation.

## 27 October sender completion

The original exact-source command at `8c5d2e22` now passes every hosted gate in
[CI 40370919271](https://github.com/rajeshr188/rokkad/actions/runs/40370919271).
The earlier unchanged Loans-export deadlock does not recur in that fresh run.

`scripts/run_whatsapp_service_sender.py` completes the separate Linux operator
path. It requires a private exact-image/sender/template/policy binding and three
positive explicit source IDs. A foreign Workspace is rejected before Docker or
credential access. The child invokes only `dispatch_reviewed_whatsapp_service`;
it cannot create a source, scan a queue or retry an attempt. It uses the existing
restricted role, native durable source/group/consent/reservation checks and the
same complete daily policy as web. Quiet hours remain 09:00-18:00 IST, including
for this first service operator path; an urgent override is not introduced.

The host reads its existing systemd credential and passes the token on stdin to
an ephemeral read-only/capability-dropped container. Web must contain no token
and dispatch must stay false. Only sanitized structured status leaves the child;
the private temporary environment file excludes the token and is removed.

`--check` accepts no source IDs, makes only bounded authenticated Meta GETs and
never calls the dispatcher. It verifies sender health and exact provider
ID/name/language/APPROVED/UTILITY/BODY text plus the deployed template mapping.
`deploy/systemd/rokkad-whatsapp-service-check.service` is a hardened check-only
unit proposal, with no timer or automatic send unit. Do not install/enable it
until its private binding and compatible image are accepted on the host.

The subscription wrapper also accepts a separately approved complete shared
policy containing service, while still selecting subscriptions only. This code
compatibility does not edit the live setup/subscription policy. Before any
overlapping activation, every sender must pin the same complete policy, including
the setup host binding. Never reset consumed daily capacity or replace its
fingerprint mid-day to make a service send possible.

Operator shape after release/activation acceptance (replace uppercase IDs with
the exact reviewed source; never run against a fictional notice):

```text
/usr/bin/python3 /opt/rokkad/scripts/run_whatsapp_service_sender.py
  --binding /etc/rokkad/whatsapp-service-binding.json
  --workspace-id WORKSPACE_ID --announcement-id ANNOUNCEMENT_ID
  --delivery-id DELIVERY_ID
```

Run inside a reviewed oneshot systemd invocation with `LoadCredential`,
`NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict`, `ProtectHome` and
`ReadWritePaths=/run/lock`, matching the check-only unit. Do not put the token in
command arguments, environment files or shell history. A failed/unknown result
is investigated using retained evidence; do not rerun as a retry.

Twenty-two service/subscription wrapper boundary cases pass on Windows and in
an isolated no-network read-only Linux container. Foundation CI now includes
both wrapper suites. The original nine real restricted-role/RLS command tests
remain covered by the green hosted source; new wrapper source needs its fresh
hosted run before release. No schema or migration is added.

Meta's exact four-variable English utility form is filled with fictional examples
and ready for submission. Submission confirmation is pending; no provider
approval, production binding, service consent or service activation is inferred.
The existing owner rollout remains unchanged and all service choices stay false.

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
