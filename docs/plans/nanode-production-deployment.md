# Nanode production deployment plan

## Phase 1A acceptance

The following gates supersede earlier planning assumptions below. The
production host stays at its existing size. Keep application changes frozen.

- Verify the running revision, restricted access, service availability,
  timer next runs, failures, restarts and memory events. An enabled timer
  without a future run does not establish worker health. Review expired
  messages without replaying them.
- Keep active and immediate rollback images ready. Before unloading another
  copy, check running and stopped users, configuration pins, verified local
  reload materials and full private remote readback. Preserve release anchors,
  static assets, media and named checkpoints. Never run broad pruning.
- Account for the largest temporary dump, encrypted staging, verification,
  database growth and the warning reserve together. Keep container log
  rotation bounded. Preserve historical journals until archived and verified.
- Review the installed selector and actual backup schedule independently
  of repository defaults. A local point can become stranded when it leaves
  both the newest two local and newest two remote sets on the same run.
  Keep the third recent remote point for overlap. Require an exact
  retained match by timestamp, bytes and digest plus full remote verification
  before local expiry. Keep every uncovered dump. Resolve existing holds
  separately with owner authorization. Do not shorten recovery history.
- Reconcile file fields and archive receipts with the corresponding storage
  scopes. Unreferenced files, other prefixes and incomplete uploads are
  investigation candidates only. Preserve failed or ambiguous evidence.
- The exact release passed five fictional entry, saved-term, selection,
  settlement and custody scenarios in offline containers. Application and
  PostgreSQL limits were 330 and 300 MiB with 0.6 and 0.4 CPU, swap disabled.
  Initial database setup took 316 seconds and the five tests took 13 seconds.
  A small independent synthetic restore matched 285 applied migrations,
  169 forced-RLS tables and 169 policies. These are component checks.
- Before a downgrade, use an authorized isolated 1 GB host with a representative
  encrypted checkpoint and private media. Measure authenticated traffic,
  exports, background jobs, backups and restore under a single host budget.
  Require stable memory, acceptable counter latency, disk headroom, working
  schedules and matching financial, custody and recovery checks. Remove the
  temporary environment and verify billing. A downgrade needs separate approval.

### Protected historical database copies

Keep the private archive index and completion markers outside rolling
expiry. Each protected object contains an age-encrypted PostgreSQL custom
dump. It is a database point only. For recovery, match the marker to the
requested source and trusted index, verify ciphertext size and SHA-256,
then decrypt with the owner identity in an isolated environment. Verify
the plaintext length, SHA-256 and pg_restore catalogue before restoring
into an empty database. Reconcile roles, grants, application version and
matching private media separately before use. A readable catalogue alone
does not demonstrate a successful restore.

The approved backlog passed per-object verification. One matching source
also passed an isolated database restore and structural checks. Keep the
two recent local copies and the remote overlap. The representative 1 GB
host test is on hold and current capacity remains unchanged.

## Historical proposal

The registry, backup schedule and retention examples below are historical
proposals. They do not describe the installed configuration or grant permission
to publish an image, change retention or move production.

The Nanode will run one production Compose stack. GitHub Actions will build
the application off-host and publish the tested image to a private GitHub
Container Registry package. Compose will use a single pinned registry digest
for web, monitoring and reports. The production operator will stage and promote
one release at a time. PostgreSQL and the proxy retain independent lifecycles.
Registry publication and Nanode pull access still need setup and validation.

## Prepare and rehearse

1. Build from the approved `main` commit with the existing Dockerfile and
   allowlist. Test the runtime image, publish it with a commit tag and record
   its registry digest, source commit, platform and CI result. After the
   workflow lands on `main`, use the successful **Workspace RLS checks** run
   for the current commit. Dispatch **Publish tested release** on `main`
   with that run ID. The publisher checks the originating run and reuses its
   tested image for up to one day. Rerun Workspace RLS checks on `main` only
   if the artifact expires or is missing. Use the digest in the publication
   summary. Give the host pull-only
   package access and confirm package visibility is private before staging.
   Keep the verified archive workflow available
   for recovery while registry delivery is being proven.
2. Pull the digest ahead of the maintenance window. Prepare the candidate
   static files and resolved Compose bindings. Keep the current service running
   during staging. Use one application stack during promotion and run the
   browser suite and any builds off-host.
3. In rehearsal, confirm a successful signed-in counter transaction and a
   completed report and monitoring job under backup load. Check HTTP response
   times, worker progress, memory pressure and disk low-water mark. The prior
   rehearsal verified page reads and process health. It did not test completion
   of these jobs under load.
4. Verify one encrypted off-site recovery point independently before scheduling
   the switch. Route the R2 download directly to the authorized key holder.
   Confirm the release and recovery records cover exact images, database,
   runtime configuration and existing private media.

## Promotion and rollback

1. Record the candidate and rollback digests, expected migration, static
   bindings, timer states and the route back to the old origin. Budget for the
   candidate layers, static files, dump, restore, database growth and temporary
   files. Require at least 8 GiB of projected and measured free space after
   staging and restore, and stop if the reserve or recovery checks fail.
2. For the initial move, pause source writes and drain workers, timers and
   provider callbacks. Stream the final snapshot directly from source to
   target over authenticated encrypted transport. Verify integrity, restore
   the snapshot and apply the reviewed migration once with the owner role.
   The runtime retains restricted credentials. Future releases on the Nanode
   use a quiesced checkpoint and the existing database, with a restore if
   recovery requires it.
3. Verify recent loans and payments, all Workspaces including JSK-KNB, saved
   reprints, old ticket numbers and unchanged register settings. Check exact
   web and worker identities, HTTPS, migrations and the configured job states.
   Open the Nanode to writes only after these checks. Keep the old origin
   fenced to writes. Register activation is a separately reviewed change.
4. Before target writes, a failure returns traffic and writers to the old
   origin. After target writes, keep the Nanode authoritative while planning
   forward recovery or reconciling new writes before moving the database back.
   An app rollback restores the recorded image and static configuration only
   after confirming compatibility with the migrated schema.

The image and database checkpoints need the matching runtime configuration.
Compose loads `.env.production.runtime` separately from the image. During an
isolated recovery rehearsal, confirm that the restored runtime selects the
expected current-lending cohort before exercising loan entry and servicing.
Check `CURRENT_STATE_LENDING_ENABLED` and `CURRENT_STATE_LENDING_WORKSPACE_SLUGS`
from the recovered process settings. Record the result without copying the
runtime environment or its credentials into release evidence.

## Close the release

- Keep one live application image, one verified compatible rollback image and
  at most one staged candidate on the Nanode. Keep recovery copies off-host.
  Explicitly record temporary protected holds until custody is verified.
- Verify the first post-release backup and restore evidence, then review the
  exact superseded image IDs, static volumes and staging paths. Remove those
  whose rollback and recovery holds have expired. Record free space before and
  after. The database and media volumes are outside release cleanup.
- Use rotating container logs and bounded host journals. Track filesystem free
  space, Docker disk usage, database growth and backup age separately. Apply
  registry retention independently of the Nanode image inventory.

## Historical retention proposal superseded by Phase 1A

- Keep the four-hour database backup schedule. Retain the two latest local
  database dumps and any additional points without verified retained R2 coverage.
- In the private R2 backup bucket, retain the union of the two most recent
  verified points and the latest verified point on each UTC day in the rolling
  14-day window. Each checkpoint has its own object identity. Publish and verify
  its bytes before expiring an eligible older checkpoint. Preserve named
  migration and recovery holds and skip expiry on publication or verification
  failure. Exercise an encrypted restore monthly and after material changes to
  the recovery path.
- Review release archives separately for verified coverage of the live image
  and compatible rollback. Record a purpose and review date for every protected
  exception. Keep live private media outside backup expiration rules.

Before rollout, produce an inventory-only retention preview against current R2
objects and verify that the selector preserves the intended recent and daily
points. Confirm a decrypted restore and review the shorter recovery-history
window with the owner before enabling expiry. The existing server policy remains
in effect until that rollout is approved.

The existing [deployment runbook](../flows/development-to-production.md)
describes the artifact, host preflight and backup operators. This plan is
pending implementation and rehearsal. Production remains on the old origin.
