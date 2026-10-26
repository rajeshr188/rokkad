---
status: deployed
owner: project
updated: 2026-10-26
tags: [whatsapp, owner, usability, receipts, worktree]
related: [whatsapp-setup-activation-20261026.md, ../adr/2026-10-26-platform-whatsapp-routine-receipts.md, ../plans/whatsapp-launch-completion-20261024.md]
---

# Owner setup feedback and routine receipt reconciliation

The owner requests proceeding with the recommended focused increment after
verifying clean main at `709bac33`. Work is isolated on
`work/whatsapp-owner-experience-20261026` in its matching `.worktrees/` directory.
The original main checkout and two older dirty worktrees remain preserved.

## Deployment completed

The owner approves deployment and the dated existing-Workspace setup rollout.
The application and receipt workers are live; the first sender check is
27 October 09:00 IST. See the [actual deployment and final acceptance](whatsapp-owner-release-deployment-20261026.md).
Preparation/implementation checkpoints below retain their original context.

## Owner experience

Setup preparation, errors, saved-message review and confirmation output appear in
one feedback region near the page heading. Preview/review/confirmation forms
target its URL fragment, so the browser scrolls to the result without JavaScript.
Signed owner review, CSRF, source uniqueness and explicit confirmation remain.

Confirmation distinguishes a capture-only **Setup preview saved** (will not send)
from **Setup request recorded**, with the canonical current delivery status and
a delivery-history link. Reconfirming the same review returns its existing source;
the page explains that another copy is not sent. It never labels API acceptance as
delivery or silently creates/retries a message.

## Routine receipt worker

```sh
python manage.py reconcile_platform_whatsapp_receipts --workspace-id 1 --limit 100
```

The command needs the ordinary restricted runtime settings and no outbound token.
It selects only actual matching pending receipts in the named RLS scope and calls
the existing exact-source reconciliation service. Wrong-recipient/stale/unrelated
receipts cannot fill the selected batch. Each delivery is its own durable unit;
repeat/concurrent runs do not duplicate links or attempts. No provider IO, claim
recovery, retry, source promotion or message creation occurs. Late receipts still
match after STOP or pilot expiry. Historical attempts without reserved recipient
bindings retain the attended exact-source command.

The [decision](../adr/2026-10-26-platform-whatsapp-routine-receipts.md) preserves
the distinction between receipt processing and sending authority.

## Deployment preparation

The repository includes `deploy/systemd/rokkad-whatsapp-receipts@.service` and its
timer. They are **templates only, not installed or enabled**. Each instance pins
one numeric Workspace ID and runs against the actual restricted web container.
The one-minute timer has no persistent catch-up. It runs beyond quiet hours and
pilot expiry because it records existing evidence rather than sending messages.

After compatible code release and operator review of the actual Docker path,
web-container name and restricted settings, the JCL instance can be installed as:

```sh
install -m 0644 deploy/systemd/rokkad-whatsapp-receipts@.service /etc/systemd/system/
install -m 0644 deploy/systemd/rokkad-whatsapp-receipts@.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now rokkad-whatsapp-receipts@1.timer
```

The unit uses Docker access, matching the existing host/container operator
boundary; the process inside the web container still uses the restricted database
role. Removing/stopping this receipt timer never revokes or extends sending scope.
Review the no-send receipt command result and history on existing evidence after
deployment; no new customer message is needed for acceptance.

## Verification and remaining rollout

All **250 platform WhatsApp tests pass** in a new disposable PostgreSQL 16
container, with fictional recipients/provider mocks and explicit restricted-role
checks. This includes the bounded receipt queue, wrong-scope/recipient/time
rejection, STOP, expired/disabled sending controls, repeat/concurrent execution,
unchanged unresolved claims, signed review and idempotent confirmation. The local
harness uses a test-only fast password hasher for fixture creation; normal CI
settings retain their existing hasher. Package discovery uses the repository's
required `--top-level-directory .`.

Offline headless Chrome checks actual fictional Django-rendered responses at
**1365, 390 and 360 pixels**, with JavaScript both enabled and disabled and every
network request intercepted: six states pass. Prepare uses a native form submission;
confirmation passes native keyboard submission without JavaScript and mouse
submission with JavaScript. Fragment navigation keeps review/result visible,
delivery history is linked and no horizontal overflow occurs. Desktop/mobile
screenshots are visually checked. These are fictional browser acceptance, not a
new production message or browser-session acceptance.

Migration-drift detection reports no changes. Ruff, changed-file Black, supported
app boundaries, documentation links, preserved archives and hygiene checks pass.
The task-created database/container is removed; no persistent test volume or
normal development database is used.
[PR 23](https://github.com/rajeshr188/rokkad/pull/23) merges reviewed source `ec8b44ef`
after all eleven required checks pass in
[full CI 40278054443](https://github.com/rajeshr188/rokkad/actions/runs/40278054443).
Main is synchronized and clean; the implementation branch and older dirty
worktrees remain preserved. The disabled units still need actual host verification
at compatible release preparation; local tests do not establish an installed timer.

Today's delivered/read JCL result and consumed allowance remain unchanged.
Subsequent increments define setup-rollout recipients/dates/limits and separately
prepare subscription templates/consent/activation. This increment neither selects
those business limits nor activates additional sending.

The owner subsequently selects existing Workspaces for the next audience. The
[separate rollout proposal](../plans/whatsapp-existing-workspaces-rollout-20261026.md)
records readiness and proposed controls without activating them.
