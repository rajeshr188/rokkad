---
status: audited-proposal
owner: operations
updated: 2026-11-15
tags: [storage, retirement, recovery, production]
related: [../implementation/development-deployment-efficiency-20261115.md, ../flows/development-to-production.md]
---

# Remaining production storage retirement

The owner accepts prioritizing larger server cleanup before historical R2
expiry. This checkpoint is a read-only inventory and review plan, not permission
to discard unique history. No image/container/database/file/R2 object is deleted,
no customer rows are exported, no application/configuration change is installed
and no hosted CI is triggered. Earlier approval of eleven runtime-copy expiries
does not extend to these additional resources.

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
