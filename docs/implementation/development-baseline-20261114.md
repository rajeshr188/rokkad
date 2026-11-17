---
status: completed-local-publication-held
owner: project
updated: 2026-11-17
tags: [development, git, containers, retention, verification]
related: [container-and-ci.md, worktree-retirement-20261114.md, ../plans/active.md]
---

# Development consolidation and isolated local baseline

## 17 November intentional environment map

Use [current Status](../STATUS.md) for the release ledger. The dated publication
and source descriptions below are historical, not today's branch instructions.

| Purpose | Running resources | Source/data custody |
| --- | --- | --- |
| Ordinary synthetic development | `rokkad-dev-web-1` on localhost 8000; `rokkad-dev-db-1` | Existing Compose image `bbb2b1b96a36`, separate dev DB/media; private owner/runtime configuration stays local. |
| Current owner review | `rokkad-origination-review-20261116-web` on localhost 8003; paired review DB | Fictional source overlay `9c1dc375` on verified base image `26bdff65bf2a`, snapshots checked against commit. Preserve its DB/media until owner review ends. It is not a built release artifact. |
| Compatible recovery source | `.worktrees/release-recovery-20261113` at `7f0721aa` | Retained recovery purpose; no additional checkout is created. |

The local Docker engine is shared with other projects. Metadata inventory finds
238 unique images: 100 Rokkad-tagged, 96 other/shared and 42 untagged. Four running
containers serve the two environments above. Forty-five Rokkad images name an
existing full Git revision; that label alone does not prove an old build contains
only committed source or establish release custody. Ninety-six Rokkad images have
no container reference and require provenance/recovery review before expiry.
Other projects, stopped prototypes, legacy offline custody, all data volumes,
unlabelled/working-tree images and release/recovery artifacts stay retained.

The non-secret metadata selection and Rokkad-only review queue are kept privately
under `.tmp/housekeeping-20261117/`. No environment variables were printed. No
Docker container, image, cache, volume, network or database is removed in this
checkpoint. Global shared-layer/cache figures cannot be added into a Rokkad-only
physical disk-saving claim. Next prepare an exact image retention/expiry list
from source and recovery evidence; no blanket Docker pruning.

### Follow-up: exact local image custody and expiry

The [17 November receipt](local-image-custody-20261117.json) records the complete
96-image review and eight exact local retirements. Inspection never starts the
images. Thirty-three project trees match labelled Git content after selected text
line endings; unknown/fingerprint builds remain retained rather than assuming
their source was committed. The retirement subset uses stronger executable proof:
matching config digest and ordered layers in previously independently decrypted,
fully verified and Docker-loaded exports, plus fresh unchanged R2 completion and
object identities. Those protected remote copies remain; no new archive is uploaded.

Only eight old October local images are removed, without force or parent pruning.
Global image count is now 230; 88 of the originally unreferenced Rokkad images
remain held. All 13 original containers, their mounts, other image identities,
volumes, cache, checkout/stash/source and remote objects survive. No physical host
disk reclaim is claimed. The previous inventory above describes preparation,
not a current deletion queue. Continue release review before more storage cleanup.

Do not move or delete `media`, backup/export/recovery packets, `output`, `outputs`
or task folders based on names. `outputs/` is the preferred new synthetic-capture
location; old paths may still be source or reader dependencies. The generated
`staticfiles/` directory is not maintained source, but active readers still need
checking before expiry. Application source stays in its normal versioned paths.

The owner requests the recommended sequence: consolidate pending documentation,
establish a current synthetic development environment, then review exact artifact
cleanup candidates. The existing shared development database, preserved progress
and production remain intact.

## Source and delivery state

Final publication scope: the owner explicitly selects **push the branch only;
no PR or hosted CI yet** to private `rajeshr188/rokkad`. This resolves the earlier
hold for branch backup only. Pre-push inspection finds no open PR and zero branch
workflow runs; the unchanged workflow push allowlist excludes this task branch.
Verify the remote head after publication. A PR, CI dispatch, merge or deployment
requires later scope; none is implied by this branch-only approval.

Subsequent checkpoint: the narrow CI-cost improvement is locally verified and
committed. The CI guide now includes `docs/README.md`
in eligible prose diffs, with contract/code/CI changes still selecting full checks.
Automatic review rejects the later push as well: it interprets the owner's general
"ok proceed" as local-work authorization and requires explicit destination/scope
confirmation. The owner is offered a branch-only private push without PR/CI or a
push plus one full PR run. Publication remains held; no external write succeeds.

The root checkout uses one task branch, `docs/development-consolidation-20261114`,
based on main `22bf77a2`. No third worktree is created. The compatible recovery
checkout remains at `7f0721aa`; the original 39 branches and three stashes remain
protected. The new task branch is the only additional local branch.

All 58 previously pending documentation files are preserved in a readback-verified
local ZIP before consolidation. Four scoped commits preserve release/recovery
records, product audits/prototype specifications, Git/worktree practices, and
current indexes/status/memory. A follow-up attribute sets LF checkouts only for
the checksum-bound prototype handover directory. All 30 declared file checksums
match both local files and committed Git blobs. The specifications remain
unimplemented; preservation does not select them as product work.

Publication is held locally. Automatic review rejects the attempted push/PR
because it requires owner confirmation of the destination for production/recovery
documentation. Connected repository metadata confirms private visibility and
admin/push access to `rajeshr188/rokkad`, but the subsequent rejection still asks
for confirmation. The owner instead raises CI cost; this is not treated as approval.
No successful push, PR, integration or deployment occurs in this task.

The current conservative CI selector requires a full run for this diff, including
`AGENTS.md`, `.gitattributes`, architecture documentation and prototype JSON/hash
files. A draft PR does not avoid its `pull_request` trigger. Successful main run
`42451930545` uses about 128 summed job-minutes (about 26 minutes elapsed);
this is an observed workload, not a billing estimate or guaranteed future duration.
Task-branch pushes alone are outside the existing push-branch allowlist, but opening
or updating a PR triggers checks, and merging to main triggers another run.

Finish local edits before publication, then use one PR revision instead of repeated
intermediate runs. A future narrowly tested docs-selector improvement can reduce
costs, but it is not implemented here. No skip-CI marker, workflow relaxation,
protection change or unverified merge is used to disguise missing checks.

## Fresh synthetic development environment

The existing tracked Compose recipe creates new `rokkad-dev` services and named
`rokkad-dev_postgres_data` / `rokkad-dev_media` volumes. Neither existed in the
preparation inventory. PostgreSQL is not published on a host port; web binds only
`127.0.0.1:8000`. All old preview, legacy and unrelated containers/volumes remain.

- Application source: main `22bf77a2a74f19678ac2bfae3cb5eed896bbc922`; the local
  documentation branch changes no application source or migration.
- New local web image: `84cc8989dab21d783da4570ef624b1bb16c86d67d28f9fd3c73f47a90b0edb27`,
  with the source revision label set during the existing pinned build.
- Database: `rokkad_container_dev` in the new private PostgreSQL 16 service.
  Owner-only provisioning/migration services apply the schema. The plan is empty.
- Web: `django_project.settings.container_dev`, `rokkad_runtime`, no superuser or
  BYPASSRLS, and no owner/migration credentials in its environment. All 63 applicable
  runtime lock entries match installed distributions.
- Synthetic fixtures use existing Workspace, trial, membership and Party services:
  fictional owner/staff, a synthetic Workspace and customer, plus the existing
  two-Workspace RLS smoke fixtures. No real data is copied or provider worker started.
  The local trial expires on 14 December 2026; later renewal/recreation needs its own
  explicit local fixture step, not relaxed access policy.
- The fresh container collects 242 current static files. Retired `mptt` and
  `slick_reporting` directories are absent; submit-guard bytes match current source
  in the collected directory and over HTTP. Old root `staticfiles/` is preserved.
  Local collected static lives in the container layer; collect it again after
  recreation if needed. DEBUG runserver also serves current source static files.

Open `http://localhost:8000`. Fictional login credentials are stored only in ignored
`.tmp/development-consolidation-20261114/login.private.json`; environment credentials
are in ignored `.env.container`. The ordinary root `.env` is untouched.

Use the [existing Compose runbook](container-and-ci.md#local-development-separate-from-the-existing-local-database)
for rebuilds and explicit owner migrations. Stop without erasing data:

```sh
docker compose --env-file .env.container stop
docker compose --env-file .env.container up -d db web
```

Do not use the ordinary shared Windows database for current feature verification:
the earlier read-only check found 118 pending migrations there. It was neither
migrated nor replaced. These local checks make no new production-health claim.

## Exact artifact expiry

One redundant application-image readback copy is expired from the dated local
release-readiness directory after independent SHA-256/size verification:

| Expired file under `.tmp/release-readiness-final-20261113/` | Retained identical replacement |
| --- | --- |
| `offhost-recovered-application-images.tar.gz` | `candidate-and-recovery-images.tar.gz` |

Both equal the existing recovery manifest: 431,806,346 bytes and SHA-256
`457c51106313e36b6afd8b0f0f60b1a7ffd61c7d72c72b03985ccbbff809631a`.
The retained archive is rehashed after expiry. Existing load/image-identity proof,
encrypted recovery objects, keys, receipts, static assets, media and database
artifacts remain. No running process references the dated directory at preparation.
An exact replacement receipt remains alongside the archive; if a historical helper
needs the old filename, copy the retained identical archive to that absent path.

This removes approximately 411.80 MiB of logical duplicate bytes; physical disk
reclaim is not measured. No directory sweep, customer-original expiry, Git pruning
or Docker image/volume pruning occurs. Larger mixed artifact collections retain
their current recovery/original-data holds. They do not block the next product slice.

## Verification and limits

Local checks pass for documentation links, preserved archive originals, whitespace,
handover checksums, image runtime pins, empty migration plan, runtime restrictions,
password login, dashboard/setup/customer pages, static HTTP bytes, and no-context /
cross-Workspace read/update isolation. Nonmembers receive the existing audited
redirect to the Workspace selector with context cleared. An initial fixture expected
a 403/404; that transaction rolled back, and the fixture was corrected to the actual
middleware contract. An initial HTTP probe used a noncanonical Party URL; the
canonical `/w/synthetic-development/parties/` passes. No application fix was needed.

Expected local DEBUG/HTTP deployment warnings remain local. Complete hosted
application suites are not rerun for these documentation/local-environment changes.
Private task receipts and one-off helpers remain under the dated ignored task folder;
they are not a new maintained seeding framework or a substitute for versioned source.
