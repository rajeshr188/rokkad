---
status: verified-read-only
owner: project
updated: 2026-10-26
tags: [repository, deployment, whatsapp, rollout, status]
related: [whatsapp-owner-release-deployment-20261026.md, ../plans/whatsapp-existing-workspaces-rollout-20261026.md]
---

# Repository and next rollout verification, 26 October

This review refreshes GitHub refs/CI and checks the running server without changing
production configuration, starting jobs, creating sources or sending messages.
Live database evidence is collected under `rokkad_prod_runtime`, with PostgreSQL
read-only transactions. Evidence is in `.tmp/repo-status-20261026/live-status.json`.
The live check completes at **16:54:43 IST**.

## Repository and integration

| Item | Verified result |
| --- | --- |
| Maintained checkout | `main`, `8b16b6b8f36e8f570571d7b33dfb806a0d38952c`. |
| Fresh remote main | `f851999fa3cf5c0c5c16c24e0c6bbf111a64ff6e`; local main is one documentation commit ahead, zero behind. |
| Application parity | All committed changes between released source `7db0982d` and local HEAD are documentation. No application-code edits are pending in the main checkout. |
| Initial dirty files | Two verification-note edits: Status and the WhatsApp setup reference. This audit adds its own documentation; it does not claim a clean worktree. |
| Current remote CI | Latest main run [40289199962](https://github.com/rajeshr188/rokkad/actions/runs/40289199962) succeeds. This is the latest integration result, not a new full local test run. |
| Next feature candidate | Draft [PR 27](https://github.com/rajeshr188/rokkad/pull/27), `58cb52117eeeb5165d5207953b0d853060cc0291`, adds the subscription WhatsApp worker. It is separate from main and production. |
| Other open PRs | Older documentation PR 15 and draft PR 1 remain open; neither is assumed to be the next release. |
| Preserved worktrees | 34 registered worktrees inspected. Existing ticket-designer changes and seven legacy Girvi template deletions remain untouched. The legacy sibling's Git ownership warning is handled only with a single-command read-only override; no global Git setting changes. |

The documentation commit ahead of remote main is already included in PR 27's
published branch. It should not be described as absent from all remote branches.
This verification does not push, merge, commit, rebase or clean any worktree.

## Production acceptance

Web, monitoring and reports all run
`sha256:7719ee8ea8153ae39a6a23fc8a6e7318d1ac14e65f8d44deb1f433a2b927a2a8`.
All **2,200 packaged files per reader** match the accepted release manifest with
zero mismatches. All three processes are running, with zero restart counts.
Public HTTPS returns 200 and the restricted migration plan is empty.

Subscription journey, lifecycle/density/staff and the owner WhatsApp review/results
are already released; see the linked deployment records for their prior deeper
acceptance. Surepass sandbox/self-test flags remain off in production. This review
does not repeat a financial workflow or trigger a provider operation.

Backup health has only `disk_below_warning_threshold`, with **6,578,712,576 bytes
(6.13 GiB)** free. Local completion is 16:30:03 IST and remote-completion metadata
is 16:32:06 IST. This is fresh metadata/stat verification, not a new archive
download/restore. Planned disk maintenance remains separate; no artifacts are
deleted by this audit.

## Next operational rollout: already approved and installed

The older 25 October staging hold is superseded by the separately recorded
26 October approval and actual application/control installation. Repeating that
hold as current status is incorrect. The new verification does not itself create
or extend sending authority.

The live web policy and sender policy agree on
`existing-setup-first-attempt-20261027-v1`: **27–29 October, 09:00–18:00 IST**,
setup only, exact JCL/owner 1, JSK/owner 1 and Lakshmi/owner 4 bindings. Ceilings
remain **three cohort first attempts/day, two/contact, INR 10 reserved/day**.
There is no automatic extension, retry, capture promotion or historical backfill.

The actual setup timer is enabled/active and next runs **27 October 09:00 IST**.
All three receipt timers are active and their services last exit successfully.
Web remains without the outbound token and web dispatch remains off; the separate
sender owns its existing credential. These web flags do not mean that the approved
separate sender is uninstalled. Future budget rows remain absent; today's one
reservation of INR 2.497100 is preserved without a pricing hold.

| Workspace | Fresh live state | Next owner action |
| --- | --- | --- |
| JCL | Verified revision 9, setup only, no suppression; Delivery 3 is Read; three historical sources/attempts. | Use the received setup link. Do not repeat the message or manufacture another pairing. |
| JSK | Same genuine revision-9 pairing; setup/subscription/service choices false; no source/attempt. | Save JSK setup opt-in; review and confirm one fresh request during the approved window if wanted. |
| Lakshmi Pawn Broker | Canonical owner 4 has no pairing/consent; no source/attempt. | That owner signs in, pairs their own number, selects setup assistance, then reviews/confirms during the approved window. |

Owners can establish pairing/choices before the window. They must not confirm
capture-only previews in advance as a substitute for a fresh in-window request.
Missing consent or no actual request means no message, even when a timer runs.

## Following feature release: subscription communication

PR 27's recorded local acceptance is 270 WhatsApp tests, a subsequent 20-test
queue rerun, and nine wrapper tests on Windows and isolated Linux. Its new units
are uninstalled and production subscription/service sending remains off. At the
final GitHub check during this audit, hosted quality/foundation/boundary/billing/rates
checks pass, while portability and three loan checks are still running. No final
all-green hosted result is claimed.

Three English utility template drafts cover trial start, recorded payment and
trial ending. The recorded provider submission attempt was refused with HTTP
400/code 100 for business-account permission; no template was created or runtime
permission broadened. That is a template-management prerequisite, separate from
the already accepted Meta business verification and approved setup template.
This audit does not retry creation or claim fresh provider approval.

Next: finish PR review/CI, create/review the exact templates through an authorized
account and record actual approved IDs/categories. Then prepare a compatible
release, separate Workspace subscription consent and a new bounded production
policy for approval. Do not alter the installed setup policy or replay old trials,
invoices or captures. Paid identity remains disabled pending the separate
provider/commercial/retention and durable-call work.
