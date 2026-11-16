---
status: prepared-not-installed
owner: operations
updated: 2026-11-15
tags: [production, receipts, mail, capacity, recovery]
related: [production-capacity-baseline-20261115.md, production-oom-and-cleanup-assessment-20261113.md, ../adr/2026-10-26-platform-whatsapp-routine-receipts.md]
---

# Receipt isolation, mail diagnosis and shared CPU resize preparation

## Scope and outcome

The owner selects preparation of receipt isolation, mail-health diagnosis and a
shared 4 GB resize with backup/rollback checks. This checkpoint does not install
the proposal, acknowledge a bounce, change a timer, resize the server or deploy
repository main. Live application source stays `22bf77a2`; accepted repository
main stays `5923d971` after fresh fetch. Use the existing local task branch.

The proposal is concrete and metadata-verified. Natural-cycle performance,
actual cancellation in the new production container and installed recovery
custody remain acceptance work after selection of the live operations change.
No hosted CI, package change, database migration or application-domain change is
needed for this preparation.

## Prepared receipt change

Files for review:

- [Host runner](../../scripts/run_whatsapp_receipts.py).
- [Replacement service](../../deploy/systemd/rokkad-whatsapp-receipts.service)
  and [timer](../../deploy/systemd/rokkad-whatsapp-receipts.timer).
- [Boundary tests](../../scripts/tests/test_whatsapp_receipt_runner.py).

Replace the three simultaneous receipt instances with one minute-based oneshot
cycle, explicitly configured for the same Workspaces 1, 2 and 3 and limit 100
per Workspace. One disposable Python process initializes Django once, keeps the
existing runtime/schema startup check, then calls the unchanged
`reconcile_platform_whatsapp_receipts` command sequentially. Each command retains
its own Workspace context and durable source transactions. No outer cross-scope
transaction, discovery of additional Workspaces or new message queue is added.
Close database connections between scopes. A scope failure is reported and does
not prevent attempting the next scope; no immediate scope retry is introduced.

The host derives the exact running image digest, effective runtime environment,
non-root user and production network from web. Credentials travel in stdin,
never argv or a new environment file. Existing mounts are read-only. The
disposable container has a proposed 512 MiB RAM limit, no additional swap,
half a CPU, bounded PIDs and temporary storage, a read-only root filesystem,
dropped capabilities and no-new-privileges. These limits are containment,
not a proven peak requirement or reservation. Reuse the accepted inventory-runner
pattern; no general runner framework is introduced.

A fixed job name prevents overlapping cycles, including manual duplicates.
Invocation-specific labels prevent a losing concurrent launcher from stopping
another invocation's container. Timeout/SIGTERM cleanup stops only the exact
owned container. The job has a 75-second execution timeout; the oneshot allows
150 seconds for preflight/cleanup, with a 30-second stop timeout. A timer does
not launch another copy while its service is active; a slow cycle can miss the
next minute and must therefore fail freshness acceptance rather than be described
as preserving cadence automatically. No replay backlog or sending gate changes.

The receipt command has no outbound token requirement, provider IO, source
creation, sending, claim recovery or automatic retry. The proposed runner must
preserve that contract. Ordinary financial and billing evidence is unaffected.
Historical per-Workspace templates remain retained until installed acceptance
and recovery review establish that their runtime use can end.

## Verification completed and still required

Local boundary tests cover explicit scope/limit validation, secret transport,
immutable image/reader safety, check-only behavior, running-job exclusion,
reader drift, sequential progress after a scope failure, startup guard denial,
sanitized reports and owned-container cleanup on timeout/cancellation.
No production receipt command was run by the preparer.

The proposed runner's `--check` passes against live metadata, using image
`e4b32e6f2ee0`, the same runtime network/environment and two read-only mounts.
It explicitly reports that the runtime/schema guard is not executed in check
mode. The real cycle retains that guard. Host SSH Python and `/usr/bin/python3`
both report 3.14.4. `systemd-analyze verify` exits 0 using temporary candidate
unit files, which are removed afterward; its two warnings concern unrelated
installed XFS units. No daemon reload, unit install or service invocation occurs.

Before rollout acceptance, a supervised real cycle must prove all three scopes
progress, bounded memory, safe stop/removal and no provider sends. Observe
multiple natural minute cycles and ordinary web activity, compare combined
memory/CPU demand with the baseline, and require no new web/job OOM kills or
receipt starvation. Investigate any cycle near/above the minute cadence before
enabling it as the replacement schedule. Local mocks and metadata inspection
do not establish these performance outcomes.

## Mail-health diagnosis

At 16:30 IST, the retained health report contains only `recent_bounced`.
Dispatch, feedback and recovery report success, due count is zero, no queued
source problem/truncation is present, and the sticky-alert directory is empty.
The external heartbeat is deliberately withheld because a health flag exists;
no new heartbeat request was made by this task.

Restricted read-only SQL confirms:

- The September invitation bounce and complaint are SES simulator records,
  already suppressed and older than the current review baseline.
- A real account-verification delivery has a Bounce event at **14 November,
  11:31:49 IST**. Its recipient is suppressed. No recipient address or message
  content is exported. The retained event kind does not establish the provider's
  detailed bounce reason.
- There are no FAILED or UNKNOWN mail deliveries in the inspected terminal set.
  The queue's one ACCEPTED delivery is not proof of recipient-server delivery.

The cutoff is `2026-09-26T13:22:52.236759+00:00`; the new bounce legitimately
trips `recent_bounced`. This is not fixed by restarting a worker, dismissing
suppression, retrying the verification or merely advancing the date. Preserve
the evidence and suppression. Review the source account/email with the owner
through the private operator evidence and resolve any address problem through
the supported account process. Only a separately selected acknowledgement may
advance `reviewed_before`, after rechecking every intervening bounce/complaint.
Do not move it beyond unreviewed events, erase provider evidence or bulk-clear
alerts. This task leaves the cutoff and all mail state unchanged.

## Shared 4 GB offer and backup checks

On 15 November, Linode's public API reports `g6-standard-2` available in core
region `in-maa`: 4,096 MiB RAM, two shared vCPUs, 81,920 MiB disk and 4 TB transfer,
at $24/month base compute ($0.036/hour). No Chennai price override is listed.
The optional provider backup add-on is separately priced at $5/month; its
activation/account status is not assumed. Compare compute with the supplied
$43 G7 bill: potential $19/month saving, before tax and other unchanged services.
Sources: [CPU price list](https://www.akamai.com/cloud/pricing/cpu),
[plan API](https://api.linode.com/v4/linode/types/g6-standard-2),
[regional availability API](https://api.linode.com/v4/regions/in-maa/availability).

Guest-visible root and swap disks total 81,888 MiB, 32 MiB below the candidate
nominal allocation. No disk shrink is expected for this same-size plan change.
The account's complete allocated-disk/configuration inventory still needs
checking; guest visibility is not provider-side allocation proof.

At **16:37 IST**, the existing backup diagnostic verifies fresh completion
metadata: local point **16:30:00 IST**, remote evidence **16:31:29 IST**. Its sole
warning is disk space, about 7.31 GiB available. The acceptance record is bound
to the exact live image and records successful database restore, exact runtime
image recovery, owner password-manager/offline custody and selected retention.
This task reads that prior acceptance; it does not perform a new restore or
download/re-hash remote backup bytes. Recheck at the actual maintenance window.

## Receipt installation and rollback checklist for later selection

1. Review the exact local commit and prepared manifest. Re-fetch the live
   receipt-template hashes, image and current timer states; stop on drift.
   Preserve original service/timer bytes and instance enabled/active states in
   a root-private operation record. Package the helper/new units/originals and
   recovery instructions with verified encrypted off-host custody before edits.
2. Stop only the three old receipt timers, let existing receipt services finish,
   and confirm no receipt process remains inside web. Do not stop the web reader
   or unrelated mail/backup/monitoring/report jobs for this operator change.
3. Install the reviewed helper root-owned at
   `/etc/rokkad/run-whatsapp-receipts.py` and the two new units; validate hashes,
   check-only metadata and unit syntax. Reload systemd. Keep the old timers
   disabled and the new timer disabled during the supervised acceptance cycle.
4. Complete guard/cycle/resource/cancellation acceptance above. Only then enable
   the one replacement timer, observe natural cycles and preserve the resulting
   recovery/configuration supplement. Do not run old and new schedules together.
5. If acceptance fails, stop the new timer and its service, verify its owned
   disposable container is gone, restore original unit bytes and the exact old
   instance states, and reload systemd. Retain the failure evidence. This restores
   the known shared-web budget risk, so continue on 4 GB while diagnosing it.
   No receipt evidence or database rows are rolled back/deleted.

## Same-instance resize and rollback checklist for later selection

1. In Cloud Manager, confirm instance **106198891**, `rokkad-rls-prod`, Chennai,
   its expected public IP, current G7 type, complete disk/config inventory,
   target `g6-standard-2`, actual price/add-ons and console access. This account
   check and maintenance window are not yet selected or completed.
2. Keep the running application image/schema fixed. Require receipt-isolation
   acceptance and mail-bounce review. Recheck filesystem reserve against the
   8 GiB warning/5 GiB stop and actual backup working-space needs. The same-size
   resize does not solve disk pressure; do not use it to justify unsafe expiry.
3. Record all original timer states, service/image/static/config bindings and
   successful startup order. Enter the existing maintenance route, drain writes
   and in-flight jobs, create/verify the normal quiesced recovery point and its
   off-host bytes, then stop services gracefully. Preserve the exact compatible
   configuration/media/image recovery bundle and console credentials off-host.
4. Select a **cold same-instance resize** to the reviewed shared 4 GB offer,
   preserving allocated disks and avoiding automatic disk expansion/shrink.
   Expect migration/boot downtime; do not promise a short fixed duration. The
   [provider resize procedure](https://techdocs.akamai.com/cloud-computing/docs/resize-a-compute-instance)
   preserves data/configuration/IP. No DNS cutover, new application image or
   financial/schema change belongs in this operation.
5. After boot, explicitly start any deliberately stopped containers in dependency
   order: PostgreSQL/proxy, then web and background readers. Check mounts,
   restricted DB identity/RLS/startup, migration identity without applying new
   migrations, public HTTPS/static bytes, read-only owner/staff journeys and
   image/config identity. Restore exactly the accepted timer states, including
   the receipt replacement if installed. Require fresh backup completion and
   observe latency, CPU steal/pressure, OOM counters and job freshness through
   representative activity before accepting the cheaper plan.
6. For CPU/performance/boot failure, keep maintenance closed, use console access
   and resize back to the original recorded G7 plan if available. Recheck its
   availability immediately before proceeding; spare capacity is not guaranteed.
   Keep the isolated receipt schedule if it is healthy; a plan rollback need
   not undo it. If data/configuration is damaged, restore the exact accepted
   application/database/media boundary, not an arbitrary earlier image. Do not
   discard post-backup customer writes or advance DNS to a stale database.

Smaller 2 GB/Nanode targets remain outside this operation. Their disk reduction
and memory/CPU/backup acceptance require further preservation-led cleanup and
measurement. No provider plan mutation, filesystem shrink or resource deletion
was executed during preparation.

## Git and private evidence

The existing task branch retains all three earlier local documentation commits.
Keep this verified preparation as a scoped local commit; do not push, open a PR
or run hosted CI simply to publish the operator proposal. Bundle it in the next
selected publication with required exact-revision checks before integration.
Main, recovery checkout, stashes and existing owner review data remain preserved.

Private metadata and the local rollback/proposal package live under ignored
`.tmp/production-capacity-20261115/`. Only source/templates/tests and this scoped
summary belong in Git. No provider credentials, health capability URL, recipient,
configuration body, generated archive or database record is staged.

Final verification passes all 13 local runner boundary tests, maintained-source
Ruff, changed-file formatting, 3,426 documentation links across 965 current
documents, repository hygiene, preserved document archives and whitespace checks.
The 20 KiB local proposal archive has six byte-verified members including the
original receipt templates and manifest; encrypted off-host custody is not yet
performed. At 16:42 IST, all five fixed production identities remain unchanged
and web's OOM-kill counter remains four. No installed performance acceptance or
new restore is claimed.
