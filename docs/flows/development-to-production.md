---
status: active
owner: project
updated: 2026-12-31
tags: [development, releases, deployment, recovery]
related: [../adr/2026-11-15-lean-release-and-retention.md, ../plans/lean-development-production-20261113.md]
---

# Development to production

Use one task branch/checkout, one accepted source revision and one verified image
per release. A local commit, GitHub merge, image build and production deployment
are separate states. Keep the existing shared-VPS Compose architecture, RLS and
owner/runtime separation. Additional orchestration or a permanent staging server
is not required for this workflow.

## Development and Git

1. Inspect Memory, Status, dirty work, worktrees, task branches and integration
   state. Fetch before selecting a new base; do not switch away from unique dirty
   work or create another branch merely to hold an audit note.
2. Define one outcome and the meaningful boundary tests. Reuse the existing
   Django services and one disposable test database. Never test against production
   or ordinary owner development data.
3. Make scoped local commits after relevant local tests, quality and review.
   Retain uncommitted/local-only work explicitly at handoff. Keep generated
   artifacts/private evidence in ignored task output, not source commits.
4. Publish one coherent PR when selected. Push interim revisions only for a
   concrete collaboration/validation need; do not push result-only notes that
   trigger another run. CI selects docs conservatively, cancels superseded runs
   and retains the required financial/RLS/foundation/boundary checks. Do not
   suppress tests to meet a billing target.
5. Merge only after the applicable final-revision checks pass. Verify accepted
   main before selecting a release. Fast-forward a clean main normally; retire
   completed task refs/worktrees only after unique history, local files, processes
   and recovery holds are accounted for.

## Build once outside production

**16 November correction:** artifact profile `/2` derives the config digest from
the archive, validates the descriptor graph and ordered layer DiffIDs, and records
builder/target engine IDs separately. An engine ID may identify an OCI index or
manifest instead of the config. If import creates a new index, a streamed target
export must match the original raw config digest and ordered DiffIDs; no extra
disk archive is created. Occupied references cannot be overwritten.
The tool accepts one linux/amd64 Docker save image without attestations and requires
Docker API 1.48+ for platform-specific save/load. Old `/1` metadata is not promotion
acceptance. See the [local rehearsal](../implementation/release-workflow-rehearsal-20261116.md)
for actual startup/static/recovery acceptance; no application release is selected.

Select the **full 40-character accepted commit**, referred to below as
`COMMIT_SHA`. The artifact tool intentionally rejects a moving branch/tag.

```sh
python scripts/release_artifact.py build --revision COMMIT_SHA --output .tmp/releases
python scripts/release_artifact.py verify .tmp/releases/COMMIT_SHA --load
```

Stage `scripts/release_artifact.py` and its `scripts/image_archive.py` helper from
the same accepted tool revision on the target before running verification. The
verify command needs no Git checkout, Django import or application credentials.
Use its returned `target_engine_image_id` for that engine's runtime binding;
never substitute the config digest or builder engine ID without verification.

The build uses `git archive`, so ignored/untracked files and the surrounding
OneDrive checkout are not build inputs. The committed Docker allowlist excludes
secrets, media, dumps, historical documents and developer tools. Source tree,
input Git blob IDs, image config digest, platform and archive hash/size are recorded
in `manifest.json`. The image config digest is not a registry-manifest digest or
the archive SHA-256. Apt repositories are not hermetic; a repeated build is not
the same accepted artifact even when source matches.

Build on the existing workstation or a deliberately selected CI builder. Reuse
the existing encrypted artifact transport; a private registry is optional.
Never install a CI runner or run builds/full browser suites on production.
Verify byte identity after transport/load. Do not rebuild on the target or use
`:latest` as the release/recovery identity.

Archive verification proves transport identity, not application acceptance.
Verify installed dependencies, non-root/restricted startup and owner-role
rejection, required affected journeys, migration compatibility and recovery.
Collect static once from that selected image, with safe build/review configuration,
into a release-specific volume; verify its manifest/tree hash. Do not put real
production secrets into image layers or require cloud uploads during a build.

## WhatsApp sender files

The service and subscription entry points run on the Linux host. Stage
[whatsapp_sender.py](../../scripts/whatsapp_sender.py) in `/opt/rokkad/scripts/`
beside the [service sender](../../scripts/run_whatsapp_service_sender.py)
and [subscription worker](../../scripts/run_whatsapp_subscription_worker.py).
Use the same reviewed revision for the shared module and all installed
entry points. Keep them together for rollback. The container image alone
does not install these files.

Retain each unit's own binding, lock and invocation. A service attempt
requires the reviewed Workspace, announcement and delivery IDs. The
subscription worker accepts no source IDs. Verify local imports with
`--help` from outside the checkout. The separate `--check` step reads
provider state and belongs to an authorized release review. A readiness
check does not authorize activation or a retry.

## Preflight and controlled promotion

The versioned Compose template includes bounded web/monitor/report readers and
logs. `ROKKAD_MEDIA_VOLUME` must select the existing persistent media volume;
`ROKKAD_STATIC_VOLUME` must select the already collected/verified release static
volume. Both are external, preventing an accidental empty replacement. All
readers share those explicit bindings. `ROKKAD_NETWORK` selects the existing
DB-connected external network; no unrelated default bridge is created. Database and TLS proxy remain operator-
configured; historical names do not authorize replacement of their live volumes.

The current host retains its stable deployment root. Stage one manifest/artifact
directory for the selected source, not another complete dated repository copy.
Render non-secret reader bindings from the versioned template and preserve the
encrypted effective configuration separately. Keep every web/worker/timer reader
in the release inventory, including scheduled mail and provider receipt consumers.

```sh
python3 scripts/check_release_host.py --current-image sha256:CURRENT_RUNTIME_IMAGE_ID
```

This read-only check verifies expected live reader/static identity, current
backup health, staging reserve, a restricted read-only DB connection and local
verified HTTPS. Use the current engine's inspected runtime identity; it can be an
OCI index ID. An optional `--candidate-manifest` increases the staging reserve.
It does not validate candidate archive bytes, assert CI, test adversarial RLS,
apply migrations or authorize deployment. Keep those separate acceptance gates.

Use the existing reviewed maintenance/drain procedure for a small single-host
release. Freeze source/config/artifact identities and stop/reopen criteria first.
Record the original timer states, finish in-flight work and verify a fresh
quiesced recovery point. Apply migrations once through owner-only migration
settings before starting code that requires the new schema. Runtime processes
keep restricted credentials; never share the database-owner env file with web.

Promote the verified image bytes and static bindings to every affected reader.
Verify startup/schema/static identity, read-only owner/staff journeys, isolation,
background-job progress, public health and the post-release backup. Restore only
the reviewed timer/send states. Record one sanitized deployment receipt and actual
maintenance duration. A one-node Compose recreation can cause downtime; do not
promise zero downtime or autoswitch on every main push.

## Recovery, retention and routine costs

Keep the current image, one compatible recovery/rollback image and at most one
staged candidate locally, **plus separate protected holds until custody is proven**.
Move eligible historical executable archives to verified encrypted off-host
custody before exact local expiry. Preserve source history and audit records.
Never use blanket `docker system prune`, `down -v`, wildcard database drops or
unverified archive deletion as release cleanup.

Run `bash scripts/check_host_disk.sh` for the root filesystem and bounded
Docker, deployment and journal inventories. The check exits unsuccessfully
at 80% usage. To schedule it, install the script in
`/usr/local/lib/rokkad/check_host_disk.sh`, copy the matching
`deploy/systemd/rokkad-disk-check.*` units to `/etc/systemd/system/`, then
run `systemctl daemon-reload` and `systemctl enable --now rokkad-disk-check.timer`.
Use `journalctl -u rokkad-disk-check.service` to inspect results.

For reviewed image expiry, run
`bash scripts/cleanup_release_images.sh --dry-run LIVE_ID ROLLBACK_ID EXPIRED_ID...`
with full image IDs and set `ROKKAD_STAGED_IMAGE` if staging a candidate.
Use `--apply` during a quiet deployment window after reviewing the output.
The command handles images only. It leaves volumes and shared parent layers
alone. Continue to verify off-host custody before expiring any protected hold.

Check WAL using `pg_ls_waldir()` with an authorized PostgreSQL operator
connection and compare totals over time. If WAL grows persistently, inspect
replication slots, archive failures and open transactions. Never delete WAL
files manually. Review the database container's Docker logging configuration
separately from the app Compose settings.

Follow the [verified backup rotation policy](../adr/2026-11-16-lean-four-hour-backups.md).
Preserve the installed schedule. Keep the newest three remote points plus
the latest available point on each of seven UTC dates. Keep two recent local
snapshots plus all uncovered points. Never apply an expiry plan to historical
archives or private media. Use gzip level 1 and low
priority for the dump client inside the DB container. The versioned
[timer drop-in](../../deploy/systemd/rokkad-production-backup.timer.d/70-four-hourly.conf)
selects the cadence; install it together with the matching operator/health policy
and accepted retention record. Check Status for actual rollout acceptance.
The 15 November operation closes the old uncovered-point transition by preserving
the same bytes in protected history archives. It does not reduce recovery-point
coverage. Rehash/catalogue and encrypt before publishing completion; never let a
failed upload authorize expiry. Keep image/config/key custody and real isolated
restore acceptance separate from upload success.

The scheduled/manual whole-cycle entry point is
`python3 scripts/run_operational_backup.py`. It holds the same kernel file lock
across snapshot, publication and retention, forwarding that exact descriptor
to child operators. A maintenance expiry process cannot enter the gaps between
steps. Individual generator/publisher commands remain available for controlled
diagnosis; they are not a substitute for the whole scheduled pipeline. The old
standalone local-deletion CLI is retired so it cannot bypass off-server coverage.
Inventory local dumps once and let the covered pipeline select what stays.
The completion report includes the size of eligible local dump copies.

Keep the persistent system journal under the versioned 512 MiB ceiling.
Journal storage is separate from the protected evidence archive. Verify custody
of required historical journals before installing a lower cap on a live host.

An incompatible migration needs a rehearsed compatible image or forward recovery.
An old database restore after customer writes resume can discard new activity;
it is not an ordinary image rollback. Do not reverse posted financial evidence.

Run cheap availability, backup freshness, disk/OOM and worker-progress checks.
Keep expensive reconciliation/report work outside web, with measured concurrency
and resource limits. Review storage/holds weekly, dependency/base advisories on
their selected cadence, and practice an isolated downloaded/decrypted restore
monthly and after material recovery changes. Capture actual RPO/RTO evidence;
four hours is the recovery-point target; provider transfers can fail, so monitor
successful verified completion rather than timer execution alone.

GitHub Actions for private repositories uses included quotas/metered usage;
R2 has storage/operation allowances and charges beyond them. Keep publication
batched and artifacts bounded. No assumption of permanently free CI, storage or
registry service is a capacity/recovery plan.
