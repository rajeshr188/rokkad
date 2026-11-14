---
status: deployed
owner: project
updated: 2026-11-13
tags: [production, deployment, origination, recovery]
related: [release-readiness-20261113.md, origination-upgrade-recovery-rehearsal-20261113.md, production-capacity-review-20261113.md]
---

# Origination production cutover, 13 November

This records the completed application switch following the accepted
[release verification](release-readiness-20261113.md). The owner explicitly
answered **Approve both** for the 33-member derived configuration transfer and
the described maintenance, backup, two-migration, application-switch and reopen
scope on 13 November. Main `22bf77a2` is deployed and public access is restored.
Keep the existing 4 GiB server. No resize, historical database deletion, generic
Docker prune, provider activation or financial correction is included.

## Completed deployment

Public routing was restored at **14:30:26 UTC (20:00:26 IST)**. Maintenance
began at 13:40:31 UTC and lasted 2,995.616 seconds, approximately **49 minutes
56 seconds**. This exceeded the intended short window: production-aware verifier
assumptions needed correction and the post-release storage upload retried and
ran slowly. These are operational follow-ups, not a reason to repeat the
migrations or change financial rules.

Web, monitoring and reports run candidate server image `e4b32e6f2ee0`, source
`22bf77a2`, with restricted database role `rokkad_prod_runtime`, unchanged
commands/environment/limits and the candidate static volume. All eleven original
timers resumed. PostgreSQL and Caddy container identities/start times are unchanged;
public routing matches the preserved original file. Live local/public login and
homepage probes return 200. Three public static hashes, including both forms of
the shared submit-guard script, verify. All three new application cgroups have
zero OOM kills and zero restarts; the previous web cgroup's historical count of
15 is not erased or described as zero.

Both approved migrations applied **once** through owner-only settings with
5-second lock and 60-second statement timeouts. The migration plan is empty.
Four automatic Workspace defaults changed to SIMPLE with four audit rows;
explicit choices remain. Across 234 tables, all 230 unaffected tables and the
preserved columns of accounts/profile and Workspace rows match; 2,077,295 rows
were fingerprinted. Audit/migration append operations were checked separately.
RLS flags, policies and trigger definitions match. All 15 financial read samples
match the exact original pre-upgrade fingerprint. No payout, approval, correction
or source/custody rewrite was performed by deployment.

Restricted read-only acceptance covers 21 screen cases across three Workspaces:
19 render successfully and two produce the exact denial required by existing
subscription read-only policy. Six Workspace isolation contexts pass. No access
extension, billing-state update or permission relaxation was used to pass a check.
The compatible recovery image also passes restricted startup and all 15 financial
samples against the actual migrated production schema. Inventory's unchanged
actor-9/512 MiB/no-extra-swap/0.5 CPU binding derives the new web image correctly.

The final quiesced point `20261113T134142Z` is fully hash/catalogue/readback
verified and pinned outside ordinary expiry in the private release prefix, with
a matching local server hold. The genuine post-release point
`20261113T140242Z` also passes complete encrypted remote readback and existing
retention verification. Its slow upload continued after the 600-second caller
observer timed out; a bounded continuation observed the same backup to actual
successful completion at 14:28 UTC. No duplicate dump or backup-policy change
was used to manufacture success. Backup acceptance now binds the new image,
real-restore/source/import proofs and actual decrypted configuration, with stale
schema-unchanged/additive-only claims removed.

All 33 prepared-packet members and all 1,064 actual installed-configuration
members pass remote readback and local decryption. The latter includes 130
configuration files and 921 static assets. Its cipher SHA-256 is
`fcf601cb3881fe5207114608785a11ff9c87187afeaa41aedc83b355483a86ee`.
The maintenance-time configuration package contains both the captured maintenance
proxy file and the explicit `reopen-public-routing.Caddyfile` member; the latter
matches the restored public file. Backup acceptance is separately preserved and
readback-verified, avoiding a self-referential configuration archive. This remains
scoped existing-host recovery evidence, not exhaustive new-host bootstrap.

Exactly four additional task-created encrypted transfer copies (21,695,616 bytes)
were removed after verification. Local encrypted copies and off-host objects,
both selected images/static sets, original recovery resources and the final
quiesced database hold remain. No historical database/image/backup prune or server
resize occurred. The earlier three transfer files and unused import manifest
cleanup are recorded in the preparation checkpoint below.

At the 14:34 UTC health check, disk space is below the 8 GiB warning threshold,
and the normal timer's 14:30:29 catch-up backup is publishing. The already accepted
post-release point remains verified. These conditions are reported as disk and
`latest_publication_in_progress` warnings; they are not described as a fully green
backup-health state. The existing 15-minute publication grace, 120-minute freshness
checks and 5 GiB stop threshold remain unchanged. Keep the 4 GiB server and
investigate transport latency before selecting further deployment/sizing work.

The normal resumed 14:30:29 UTC cycle subsequently completed successfully,
including full remote publication/readback and conservative retention. Its
publication exceeded the existing 15-minute grace and briefly raised
`latest_backup_not_remotely_completed`; no threshold or acceptance flag was
relaxed. At **14:50:10 UTC (20:20:10 IST)**, homepage/login are 200, all three
readers remain on the candidate with zero restarts/new OOM kills, and all eleven
timers are active. Backup health is **WARNING only for disk**; the publication
alert has cleared. Free space is 7,759,335,424 bytes (about 7.23 GiB), latest local
point is 14:30:29 UTC, and its verified retention evidence is timestamped 14:47:39
UTC. Slow publication still needs the next small reliability investigation;
successful completion of one cycle does not prove that delay is fixed.

Release receipts are private on the host and under ignored local
`.tmp/release-staging-20261113/`. Automatic approval review rejected an optional
additional combined deployment-summary upload as a new metadata payload outside
the prior explicit scope. That upload did not execute; the existing host/local
receipts are the safer alternative. Approved database/configuration/image/static
recovery copies remain verified off-host. This optional summary does not block
the completed live release and is not retried through another transfer path.

### Verification corrections retained in the audit trail

- The migration role has privileged schema access but lacks SELECT on a retained
  legacy table. Full fingerprints use the existing bootstrap backup read path,
  with SQL forced read-only; no blanket privilege grant or retired app dependency
  was introduced.
- An unordered outer Workspace query changed list order after the Workspace
  update. Reordering the same financial payload exactly reproduced the original
  hash, proving an order-only difference. The verifier now explicitly preserves
  that order; the expected hash and financial values were never changed.
- RequestFactory surfaces permission exceptions directly. Page acceptance now
  accepts a denial only when it exactly equals the actual current read-only or
  blocked subscription decision. No commercial guard was bypassed.
- Docker environment arrays were compared as key/value mappings, preserving exact
  values while allowing ordering differences. A final homepage probe briefly
  timed out during simultaneous worker/timer startup; independent live checks
  passed afterward. No post-reopen database restore or application rollback ran.

Rehearse these production-aware verifier cases before the next maintenance window;
use service/progress observation without restarting a healthy slow backup.

## Earlier approved execution checkpoint

The 33-member derived packet passes full remote readback and local age decryption;
all member hashes match. Cipher SHA-256 is
`31b26958098888ee83e0e05b4880a9bd11607605b8d1762edb87264ddad156a6`.
The former automatic-review rejection is resolved by the owner's explicit new
authorization. Fresh production checks still pass with disk warning only.
The pre-maintenance backup started at 13:36:19 UTC while public access remains
open. Subsequent phases must have actual completion receipts before advancing.
Approved operational controls persist independently of the SSH session, compare
all 230 unaffected tables and the preserved columns of the two changed business
tables, and verify expected audit/migration append operations separately.

## Selected release and staging

Candidate source is maintained main `22bf77a2a74f19678ac2bfae3cb5eed896bbc922`.
Compatible recovery runtime is `2964af5adeb9a525d0ef73b4150b928788b9f6f5`,
validated through the separately recorded `7f0721aa` verification head. The full
recovery CI run retains its failed obsolete-caption assertion; accepted combined
coverage and unchanged-runtime proof are in the readiness record. No new app
changes or CI runs are part of staging.

Private host preparation directory:
`/home/rokkad/deploy/cutover-20260924/origination-release-20261113-22bf77a2`.
Operator sources and private receipts are under ignored local
`.tmp/release-staging-20261113/`; no plaintext configuration or customer dump is
exported into the repository.

The frozen two-image archive is SHA-256
`457c51106313e36b6afd8b0f0f60b1a7ffd61c7d72c72b03985ccbbff809631a`.
All 31 content-addressed members are checked before host acceptance. A Docker
format difference requires an explicit import bridge: this host reads only the
candidate from Desktop's OCI index, although Docker `manifest.json` names both
images. A streamed import excludes only `index.json` and `oci-layout`, retaining
all 34 other archive members, including every unchanged configuration and
filesystem blob. Transport TAR SHA-256 is
`ab8d6e5ca2e58818c04582da44dc0c88e2eea2b77a21ae2252d3685f13d13c53`.
There is no second disk archive. Server image identities are bound by source
label, complete image configuration and all nine ordered filesystem layers;
do not confuse local configuration digests with server manifest identities.

| Role | Frozen local image | Selected server image | Separate static volume |
| --- | --- | --- | --- |
| Candidate | `590239d22d9a` | `e4b32e6f2ee0` | `rokkad-origination-candidate-static-20261113` |
| Compatible recovery | `e88a1702536a` | `280f1fa15c05` | `rokkad-origination-fallback-static-20261113` |

Each static set contains 921 files. The original image `0556cb6cec01` and original
static volume `rokkad-integration-static-20261102-ce1c552c59e8` stay protected.
The current real PostgreSQL and Caddy containers retain their historical
rehearsal names; both are live infrastructure.

## Exact configuration changes

Prepare both candidate and compatible-recovery versions of these bindings.
Install neither during staging. The private manifest records full image IDs,
all original/configuration hashes, target paths and proposed file hashes.

| Reader | Prepared change | Preserved behavior |
| --- | --- | --- |
| Web, monitoring, reports | Compose image and external static-volume name | Normalized Compose must otherwise compare equal: environment, commands, ports, networks, mounts, restart policy and limits |
| Mail dispatch, feedback, recovery | One append-only overriding drop-in per service with selected image/static mount | Exact effective command, environment files, credentials, permissions and existing service state |
| Mail health | Selected image/static in existing watchdog command JSON | Health URLs, state directory and alert behavior |
| WhatsApp setup | Its one `IMAGE` assignment | AST comparison must show no other helper change; token/grants/templates/dated pilot remain identical |
| WhatsApp subscription | Existing binding's `image` field | Policy, fingerprint, templates, web-container and network bindings |
| Three WhatsApp receipt workers | No pinned-image edit; they execute through live web | Existing Workspace scope and timer state |
| Storage inventory | No helper or timer edit; it derives live web binding | Actor 9, isolated 512 MiB memory/no extra swap/0.5 CPU execution |
| Backup system | Separate acceptance renewal after actual candidate evidence | Existing bucket, key custody, retention policy and uncovered history |

The service sender remains inactive and its missing activation binding is not
created. Closed WhatsApp pilot dates are not extended. Do not execute old
deployment/rehearsal one-shots merely because systemd lists them as active/exited.
All eleven currently active timer instances, including three receipt instances,
must be recorded and restored to their original state after acceptance.

Runtime environment and `ROKKAD_PRODUCTION_MEDIA_LOCATION` must compare exactly
before/after. Media retains the existing production R2 namespace. Owner
credentials remain solely in the existing host migration environment and the
short-lived owner process; never add them to web, workers, proposed Compose or
an exported preparation packet.

## Coordinated maintenance procedure

These are the ordered execution steps for the approved cutover, not actions
already performed during staging. Use the frozen prepared files and retain a
phase receipt after every successful step. Recheck hashes, live identities,
capacity and current migration/default scope at the actual start; stop on drift.

1. Take and remotely verify the ordinary pre-maintenance recovery point while
   the original web image is still running. Check that sufficient disk remains
   for the final dump, encrypted publication/readback and working reserve above
   the existing 5 GiB stop threshold. Do not change retention to make room.
2. Install the syntax-checked maintenance Caddy response only for Rokkad's current
   application upstream. Verify public application requests return 503. Keep
   Caddy, PostgreSQL, unrelated routes and TLS state intact. Let existing requests
   finish; do not count the maintenance response as proof they finished.
3. Stop the eleven recorded timers, then wait for their actual service instances
   and any disposable readers to finish. Stop monitoring/reports gracefully and
   verify their transactions drain. Do not force-kill an in-flight provider
   attempt, reset a delivery claim or replay an unknown-outcome message. If a
   service cannot drain, hold maintenance and investigate before proceeding.
4. With public access blocked, scheduled/background writers drained, and web
   idle, create the **final quiesced backup** through the existing backup
   service. Keep the original web container running until publication completes:
   the installed publisher requires a running original image and captures its
   matching configuration. Record the dump checksum/catalogue and actual full
   encrypted remote readback. Preserve this release restore point outside
   ordinary expiry, with an exact private release-custody receipt. The first
   pre-maintenance backup alone is not the final recovery boundary.
5. Stop the original web gracefully. Verify zero remaining application-role
   connections/transactions and no active backup dump before schema changes.
   Preserve PostgreSQL and proxy IDs/volumes. Record exact per-Workspace eligibility
   immediately before migration; the preparation baseline is four automatic
   EXTENDED defaults among six Workspaces. Drift requires review, not a stale
   four-row assumption. Capture immutable financial/custody and policy evidence
   for before/after comparison using the rehearsed readers.
6. Run the candidate in one disposable owner-only container on the existing
   network, with a read-only filesystem, bounded memory/CPU/PIDs, no published
   port and no worker startup. Load existing runtime and migration environments
   privately, use `DJANGO_SETTINGS_MODULE=django_project.settings.migration`, and
   verify the actual database/owner before applying ordinary Django migrations:
   `python manage.py migrate --noinput --settings django_project.settings.migration`.
   Set connection options `lock_timeout=5000`, `statement_timeout=60000`,
   `idle_in_transaction_session_timeout=65000`; bound the outer process too.
   Expected pending migrations are exactly
   `accounts.0004_remove_userprofile_ui_density` and
   `orgs.0014_company_simple_loan_workflow_default`. Abort on a lock timeout or
   unexpected plan; do not terminate unrelated sessions to force it through.
7. Verify both migrations, removal of the column, the exact eligible Workspace
   updates/audits, unchanged explicit workflow choices and unchanged immutable
   financial/custody evidence. The migration creates no approval or payout.
   Start only bounded restricted read-only acceptance readers first. Check
   runtime role/forced RLS, Workspace isolation, configuration/media parity,
   supported loan entry/review/detail/servicing screens and candidate static
   file hashes. Use scoped synthetic/local evidence for payout/replay checks;
   never create a production loan/payment as a deployment smoke test.
8. Install the candidate Compose, three mail drop-ins, health binding, setup
   helper and subscription binding as one recorded change. Reload systemd;
   start web first with original limits, then verify its exact image, source,
   runtime role, environment and static mount. Keep maintenance and all timers
   paused. Validate scheduled commands without dispatch; validate inventory's
   newly derived binding in check-only mode. Do not run a provider readiness
   command if it would send or extend activation.
9. Before reopening, renew backup acceptance using the real restore, image
   recovery, import/source binding and actual configuration-recovery proofs.
   Preserve prior key-custody/policy choices; replace stale schema-unchanged or
   additive-only claims with these two migrations' upgrade/recovery evidence.
   Merely changing `runtime_image` or copying old booleans is insufficient.
   Encrypt/preserve the actual installed configuration with the existing private
   bucket and recipient, verify readback and local decryption, then run and
   remotely verify a fresh post-migration/candidate backup. Do not enable
   automatic expiry against an unaccepted runtime. If verification fails, keep
   maintenance and backup publication available while resolving it.
10. Record the reopen decision. Restore original public routing, verify HTTPS,
    start accepted monitoring/reports and resume only the original active timers.
    Once any background writer or public activity resumes, use the post-write
    recovery rules below. Check backups, HTTP/static assets, container health,
    queue outcomes, memory/OOM and disk after reopening. Preserve exact previous
    image/static/configuration and release restore-point holds; no broad cleanup.

## Recovery decision

Before writers reopen, a failed upgrade can deliberately restore the final
quiesced database plus its original image/static/configuration. Confirm no
unaccounted writes first. This is a coordinated recovery action, not automatic
image rollback. Each migration commits separately: if column removal succeeds
but the default migration fails, do not assume the original image can start or
that the compatible image's migration guard will accept a partial plan. Resolve
the bounded forward migration or deliberately restore the final backup while
maintenance remains closed.

After public **or background** writers resume, preserve the current database and
media. Use the prepared compatible recovery image and its matching static/readers,
or a forward fix, after the same drain/parity checks. Its UI retains the earlier
entry/review presentation. It preserves actual new payouts/photos on the migrated
schema. The original image expects the removed column and is unsafe with that
schema. Reversing migration 0014 does not restore historical workflow choices.
Do not automatically restore an earlier database over newly entered activity.

## Historical preparation checkpoint and reviewed approval scope

Host staging and both binding sets pass. All 31 image members, both complete
runtime configurations, nine ordered layers per image and both 921-file static
sets verify. Normalized Compose differs only in images/static; sender AST differs
only in the image assignment. Maintenance routing passes offline adaptation in
a disposable network-isolated Caddy container. The executable's existing file
capability requires retaining `NET_BIND_SERVICE` even for parsing; no live proxy
reload or public listener is used for that check.

Bounded read-only checks on both actual server runtime images and the separate
candidate owner settings pass. They confirm exactly the expected two migrations
and four eligible defaults among six Workspaces. No schema or business row changes.

At 13:25 UTC (18:55 IST), all five live service identities/start times, all 127
original configuration hashes, 126 protected binding files and all eleven timers
are unchanged. All 21 prepared files verify. Public HTTPS returns 200; web OOM
kills remain 15. The latest completed backup is 13:00 UTC, remotely verified at
13:01:40. Backup health is WARNING **only for disk**, caused by retaining the
staged candidate/recovery images. Free space is 8,048,173,056 bytes (7.495 GiB),
above the conservative 6,588,414,904-byte working reserve (5 GiB floor plus four
current dump sizes and 128 MiB). Recheck this guard at cutover; do not lower it
or delete protected history. After acceptance, measure and propose exact obsolete
release holds separately before any further cleanup or downsizing.

Exactly three task transfer files totaling 453,313,185 bytes and the task's unused
initial OCI import manifest were removed after verification. The two selected
images, both static volumes, original live/recovery resources and every historical
backup remain. No transfer file over 1 MiB remains in this task's host directory.

Automatic approval review rejected the proposed additional encrypted upload of
the **derived** reader bindings/cutover packet: the earlier transfer authorization
covered the original configuration/static snapshot, not this new payload. That
operator did not execute; no derived packet was uploaded. The concrete prepared
files remain private on the host, and their hashes/validation receipts are local.
The original image/static/configuration recovery objects remain verified off-host.

The owner subsequently approved both of these reviewed actions, now completed:

1. Encrypt the 21 prepared configuration/log files plus four proof records, six
   operator sources, this cutover plan and a manifest (33 members), upload only
   to existing private `rokkad-production-backups` under `releases/v1/`, verify
   full remote readback and local decryption. These files can contain derived
   operational secrets/URLs; the host migration credentials, dedicated backup
   credentials and private age key are excluded. The existing recipient/key
   custody stays unchanged; no plaintext packet enters the repository.
2. Execute the maintenance procedure above: final quiesced and post-release
   encrypted backups/configuration in the same existing private bucket, the two
   owner-only migrations, coordinated candidate-reader switch, smoke/parity
   verification and deliberate reopen. Retain compatible recovery. No financial
   transaction, provider activation, broad cleanup or server resize is included.

The first rejected derived-configuration upload was resolved by the explicit new
approval and genuine custody verification before switching. Capacity, exact
Workspace scope, configuration and live state were refreshed at execution.
The original preparation checkpoint performed no live migration or switch;
subsequent authorized execution is recorded above. Provider activation and server
resize remain outside this release.
