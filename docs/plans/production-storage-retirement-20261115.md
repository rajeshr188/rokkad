---
status: in-progress
owner: operations
updated: 2026-11-16
tags: [storage, retirement, recovery, production]
related: [../implementation/development-deployment-efficiency-20261115.md, ../flows/development-to-production.md]
---

# Remaining production storage retirement

The owner accepts prioritizing larger server cleanup before historical R2
expiry. The original 15 November inventory below is read-only; its cohorts and
dispositions describe that snapshot. The separately approved first runtime batch
is now [completed](#approved-runtime-retirement-completed-16-november): eighteen
local exports and twelve images retire after protected recovery verification.
Other database/checkpoint/source/log/R2 decisions remain proposals. No application
release or hosted CI is triggered. Earlier eleven-file approval alone did not
authorize this batch; the owner approves its own exact scope after verification.
The [16 November data/log audit](production-data-log-retirement-20261116.md)
now freezes the next proposed scope; it does not execute another expiry.

## Evidence and exact resource list

Fresh inventory completes **15 November, 22:54 IST / 17:24 UTC**. It reads Docker
metadata, current systemd/configuration references, database catalogues/sizes,
directory allocation and existing protected R2 image completion/object metadata.
It does not execute old images, restore databases or fetch whole R2 archives.
Current source is local commit `27019b6d` on the existing task checkout; GitHub
main information is cached from the earlier fetch, not refreshed by this audit.

Exact full image IDs, tags, source/ref relationships, file paths/fingerprints and
database names/OIDs/owners/sizes are retained privately under
`.tmp/production-retirement-audit-20261115/`. The review manifest is
`review-plan.private.json`, SHA-256:

```text
1544be82f2ba50899652b2c252b7c3734083f18f9ab2ef202587ffc3c636ed0e
```

Treat it as an inventory snapshot. Recheck exact identities and holds before
execution; do not let a rerun overwrite the reviewed plan and authorize a
different scope. Private configuration bodies, credentials and customer records
are excluded from this versioned document.

## Images: reduce the working set without losing old implementations

| Cohort | Images | Finding and disposition |
| --- | ---: | --- |
| Container/configuration/recovery holds | 12 | Keep. Includes current application, compatible recovery, base holds, PostgreSQL/Caddy, scheduled-operator references and images used by stopped source/admission containers. A conservative configuration reference can be reviewed later; it is not deletion authority. |
| Existing protected R2 archive records, no detected current hold | 19 | Candidates for independent recovery verification, not currently approved for deletion. |
| Unresolved independent custody | 100 | Keep pending classification. Absence of a standard runtime completion record does not prove there is no custom archive, public immutable base digest or reproducible source. |

The 19-image cohort has **1,112,761,949 bytes / about 1.04 GiB of individually
unique logical image data** in Docker's accounting. Their combined displayed
image sizes greatly overstate likely recovery because layers are shared. Group
layer-to-history mapping did not establish a reliable total reclaim forecast;
do not present 1.04 GiB as guaranteed physical free space or add all virtual
sizes. Measure actual filesystem change only after a selected verified batch.

All sixteen images with 40-character Git commit identities have their source
commits retained by local branch/tag refs. Three others carry **64-character
source-overlay fingerprints**, documented in the
[Party merge record](../implementation/party-merge-consolidation-20261016.md) and
[loan boundary record](../implementation/loan-boundary-release-20261016.md).
Those are not missing Git commits. Older bounded derivative images can inherit
base revision labels, so a label alone is not a reconstruction contract.

Eight of the nineteen images have corresponding ciphertext byte verification
from the earlier eleven-file copy-expiry operation. The fresh audit checks R2
marker/object metadata and size; it does **not** claim a new whole-byte readback,
owner-key decryption or Docker-load acceptance. Before image retirement, bind
those proofs to the exact image/config identity and current recipient, account
for source overlays, and recheck readers, stopped containers and recovery holds.
Use explicit full IDs; no generic prune or removal by age/dangling label.

## Large files: distinguish copies from original evidence

These are 68 files of at least 32 MiB in the bounded deployment-tree inventory,
outside the operational-backup/media/static trees. This is not a full byte-level
classification of every server file.

| Cohort | Files | Allocated GiB | Required next check |
| --- | ---: | ---: | --- |
| Older database checkpoints | 27 | 3.81 | Match the exact point to protected off-host custody and its compatible runtime; retain unresolved migration/incident anchors. |
| Encrypted runtime exports | 18 | 3.84 | Verify archive key/decryption/internal image identity and equivalent independent custody. Identical filenames/source labels do not prove equivalent images. |
| Source/build packages | 13 | 0.75 | Account for original source/overlays and any uncommitted changes before expiry; a package is not disposable merely because it looks generated. |
| Original/import/admission JSONL records | 10 | 0.76 | Protect as source evidence. Do not include in ordinary build-artifact cleanup. |

Keep source/configuration/helper files in directories still referenced by readers
or recovery. Retire eligible named payloads rather than recursively removing a
dated release folder. The largest dated subtree is the 6 October continuation
work, about 2.84 GiB; its size is a review priority, not proof of duplication.
Current six hourly local backups remain under their existing retention policy.

## Older databases: their own custody is required

There are 28 non-template databases: `postgres`, the live production database and
**26 older copies totaling 6,814,046,806 bytes / about 6.35 GiB**. All 26 show zero
connections in this sample and no detected name reference in the inspected
current operator/configuration/container environment bindings. This is not a
complete static dependency proof and does not establish that their data is
disposable.

Twelve schema-named databases total about **0.32 GiB**. The other fourteen total
about **6.03 GiB** and include September acceptance/upgrade/restore work, an
October continuation stage and the closed-position rehearsal. Names alone do
not prove empty/synthetic data or equivalence to production.

The operational backup generator dumps **only the live database**. Its six local
copies, rotating R2 points and the 59 archived historical production snapshots do
not automatically protect these other databases. Review provenance and any
unique rehearsal/admission changes; capture verified encrypted recoverable
copies where needed before exact database retirement. Preserve owner/grant/RLS
and runtime/schema dependencies required for an isolated restore. A new archival
scope containing customer data needs its own concrete destination/manifest
review; do not silently extend the earlier 59-snapshot approval.

Never drop by wildcard, rename a rehearsal-named live service as cleanup, or
delete the PostgreSQL volume. Keep production and its current image/schema fixed.

## Logs and off-host history

Journald reports about **3.9 GiB**, within the roughly 4.35 GiB `/var/log` usage.
After identifying/preserving required incident/security evidence, a **1 GiB local
journal cap** is a reasonable bounded follow-up proposal. Select the local age
policy explicitly; a size cap does not guarantee a fixed number of retained days.
Do not vacuum or install a setting that causes automatic expiry before custody
and the exact retention scope are accepted. No logging setting changes here.

The ten protected R2 historical-dump bundles preserve the 59 points whose server
copies were removed. They are not permanent by definition, but deleting them now
would remove those restore points. Keep the selected 24-hourly/30-UTC-daily
rotation and the named migration/recovery anchors. First close local image/file/
database dependencies and verify the retained restore set; then produce exact
R2 expiry candidates. R2 expiry cannot free Linode disk. Keep bucket-wide
lifecycle rules away from protected source/image/configuration/history prefixes.

## Recommended execution order and Git handoff

1. Finish independent recovery/source verification for the nineteen-image cohort
   and the eighteen local encrypted exports. Produce exact eligible file/image
   manifests and a bounded estimated benefit; preserve all unresolved holds.
2. Select checkpoint/source-package copies only when exact off-host equivalence
   and migration/incident dependencies are resolved. Exclude the ten originals.
3. Preserve/review the twenty-six old databases, then retire an exact cohort.
   Use the existing private backup destination only within the selected scope;
   retain verified restore metadata and compatible executables.
4. Preserve required journal evidence and select the bounded local log policy.
5. Review older R2 points after those dependencies close. Preserve the chosen
   recovery window and named anchors, rather than retaining every point forever
   or deleting all historical archives at once.

For each execution batch, recheck live IDs/configuration, stable file/database
identity, connections/open handles, independent ciphertext/decryption/restore
proof, free-space reserve and the exact approved retirement scope. Record actual
space reclaimed and run cheap health/freshness/job checks. This proposal does
not require application deployment, a new framework or hosted CI.

Keep the audit in one scoped local documentation commit on the existing task
branch; no new checkout/ref or publication is needed. Source/workflow checkpoints,
recovery worktree, stashes and the synthetic review data remain retained. Before
the next selected publication, fetch/review current main and bundle the local
operator/documentation commits into one PR with applicable exact-revision checks.

## Independent runtime recovery checks (15-16 November)

The owner selects independent verification before further retirement. The original
review-plan hash stays unchanged. Fresh checks at **15 November 18:43:58 UTC /
16 November 00:13:58 IST** find no reader/configuration/mount/open-handle holds
on the selected twelve images and eighteen files. All five fixed service IDs,
images, start times and restart counts match the post-resize baseline.

| Scope | Result |
| --- | --- |
| Twelve existing R2 archives | Ciphertext readback, owner-key authenticated decryption, config/ordered layer/OCI descriptor checks and independent workstation Docker import pass. |
| One 164-layer archive | Ciphertext, decryption and internal hashes pass; import fails with `max depth exceeded`. Retain the production image. |
| Six related 149–161-layer images | Conservatively retain pending compatible independent import; their recovery is not tested. |
| Eighteen local encrypted exports | Exact source fingerprint/ciphertext hash, owner-key decryption, internal graph and independent Docker import pass. No image is started. |
| Workstation cleanup | Owned verification replicas/downloads cleared; all original image IDs remain inspectable and original containers retain identities/start times/restarts. |

An unrelated concurrent PostgreSQL candidate rebuild moves its own tag. The old
image remains inspectable although default listing hides it as an intermediate.
Neither image/tag belongs to a verification archive. Retain both and leave that
task alone; do not reset its tag to make a global snapshot comparison pass.

Production runtime IDs can be OCI index digests, distinct from config digests.
Verify their descriptor hash/size bindings to the same config and ordered layers.
Parser boundary checks accept a valid nested index/distinct config and reject
corrupt layers, missing descriptors and unrelated expected identities. The owner
key remains local. Thirty archives pass independent import; seven images remain
held, including the one observed failure and six conservative exclusions.

### Exact proposed publication and conditional expiry

The immutable scope is
`.tmp/production-retirement-audit-20261115/runtime-publication-retirement-scope.private.json`,
SHA-256:

```text
473c5d8830c04ab4475c3347081fa89adb8dfc5abcdccef8fb38ddc35e853a3b
```

It lists eighteen source paths/fingerprints, ciphertext hashes, image/config
identities and deterministic private R2 keys, plus twelve exact image IDs/tags/
source identities. Export payload is **4,119,856,245 bytes**, allocated locally as
**4,119,965,696 bytes / 3.84 GiB**. The twelve images account for
**1,109,981,788 bytes / about 1.03 GiB individually unique logical data**, not a
physical reclaim guarantee. Available disk is **18,960,752,640 bytes / 17.66 GiB**;
no reclaim is claimed before expiry.

Automatic approval review rejects publication of the first five verified exports:
earlier rollback/configuration permission does not unambiguously cover runtime
images. **No upload occurs.** One concrete combined approval is requested: upload
the eighteen encrypted runtime exports and an encrypted alias/source/proof index
to the existing private `rokkad-production-backups` bucket, verify full remote
bytes and local key recovery, then expire only those eighteen matching server
files and twelve unused images. These are sensitive organizational artifacts;
no private key or additional customer-database export is included.

Drivers bind the scope hash. A new hold only narrows retirement; it cannot add or
substitute resources. Before expiry, seal original aliases/source refs, acceptance
receipts and verifier code in the independently verified encrypted recovery index.
Recheck remote completion/object identity, source fingerprints/hashes, live and
stopped readers, mounts, open handles and recovery holds. Use exact file paths and
full image IDs, no force/parent pruning, a durable per-item journal and measured
free space. A refused removal remains held. No production original has been
removed; no runtime export has been uploaded.

Seven deep-layer images, the twelve original explicit holds, other unresolved
images, every database/volume, source/build package, checkpoint, original/import
record, journal and R2 history remain outside expiry. Newly protected exports can
inform a later image review; they do not expand this twelve-image batch.

### Health, release-tool gate and Git handoff

At **18:37 UTC / 00:07 IST**, HTTPS is 200, the restricted read-only DB role passes,
backup health is OK and local/remote `20261115T180000Z` match. Ten recent receipt
cycles pass and web-cgroup OOM kills remain zero. Application stays at
`22bf77a2`/`e4b32e6f2ee0`; main `5923d971` is not deployed. No schema, application
or financial-data change occurs.

The maintained artifact utility still assumes inspect IDs are config digests.
Close this with archive-graph validation and builder/target boundary tests before
production promotion; existing build/transport evidence is insufficient. The
[release flow](../flows/development-to-production.md#build-once-outside-production)
records this gate and distinguishes the host preflight's runtime identity.

Keep private resumable drivers/proofs in the dated ignored folder. Commit this
documentation checkpoint locally, retaining seven prior local commits, recovery
checkout and three stashes. No push, PR, hosted CI or application deployment.
Continue publication/expiry only after exact-scope approval. Do not repeat passed
verification or overwrite frozen manifests merely because the session continues.

## Approved runtime retirement completed (16 November)

The owner's subsequent “ok” approves the combined exact scope above, resolving
the earlier automatic-review rejection. The authorization is retained locally
and inside the encrypted recovery index. Publication preserves all eighteen
existing ciphertexts unchanged in private `rokkad-production-backups`, with
individual complete readback hashes and protected completion records. No private
key leaves the workstation. The index preserves original image aliases, source
refs, thirty independent recovery proofs, approval and verifier code; all eleven
members pass authenticated local owner-key decryption and member hashes.

The protected index completion record is
`releases/v1/protected-runtime-retirement-20261115/complete.json`. Its ciphertext
is 461,112 bytes, SHA-256:

```text
035e90b1f57edc643cbe691b84bce32f9d38456d40ece2173eded6bc9ee88a51
```

The fresh derived expiry plan, constrained to the approved scope, has SHA-256:

```text
7f404afcec938cd065885874ecc644666ad4c97420c23bf1a6dd1b338bd2b274
```

Source fingerprints/hashes, exact aliases, current/stopped readers, configuration,
mounts, open handles, protected completion records/object identities and unchanged
fixed services all pass again before expiry. One earlier read-only snapshot races
with a self-removing receipt container and is safely retried before any upload or
expiry. That failure is not evidence of an application restart or a lost resource.

At **16 November 01:49:48 IST / 15 November 20:19:48 UTC**, the durable item journal
records **eighteen exact file unlinks and twelve full-ID image removals**, with
no force, parent pruning or refused removals. The observed filesystem result is:

| Measurement | Bytes | GiB |
| --- | ---: | ---: |
| Available immediately before expiry | 18,988,699,648 | 17.68 |
| Available immediately after expiry | 24,773,689,344 | 23.07 |
| Observed net gain | 5,784,989,696 | 5.39 |

This is measured net filesystem change, not a sum of virtual image sizes. Small
ongoing log/backup activity can move later samples. All encrypted R2 copies and
restore points remain; zero R2 objects are expired. All databases/volumes, source
and import records, source/build packages, checkpoints and journals remain outside
the batch. The protected index's small encrypted operator copies remain retained.

At **01:50 IST**, read-only custody checks confirm all twelve retired images and
eighteen selected paths absent, **119 other original image IDs inspectable**, all
**50 original non-runtime large files** unchanged in inode/size/mtime, and all
**28 original database catalog identities** retained. Large owned verification
downloads are cleared. The seven deep-layer recovery holds remain; compatible
import has not been established for them.

Final public home/login and verified local HTTPS return 200. Restricted read-only
DB role, backup health OK, matching local/remote `20261115T200003Z`, ten recent
receipt cycles and zero web-cgroup OOM kills pass. Both accepted timers stay
active and the three superseded receipt timers stay disabled. Five fixed service
IDs/images/start times/restarts remain unchanged. Application source/image stays
`22bf77a2`/`e4b32e6f2ee0`; main `5923d971` is not deployed. Application containers
are not recreated; no financial transaction, migration or release is performed.

Private local receipts include `exact-expiry-accepted.private.json`,
`post-retirement-accepted.private.json`, `health-current.private.json` and the
eighteen `proofs/local-*.published.private.json` records. Root records remain under
`/var/lib/rokkad/operations/runtime-retirement-verification-20261115/`; its
`expiry/journal.jsonl` and `expiry/accepted.json` are the execution authority for
continuation. **Do not rerun expiry** or overwrite frozen manifests.

Keep eight prior local commits, recovery checkout and three stashes; checkpoint
this completion locally without push/PR/merge/hosted CI. Next review older DBs,
checkpoints and journal custody before selecting another exact expiry scope.
Further downsizing still needs disk reserve and representative daytime capacity.
Close the separate artifact-tool portability gate before promoting a new image.
