---
status: assessed
owner: project
updated: 2026-11-13
tags: [repository, worktrees, retention, development, review]
related: [repository-retention-20261017.md, ../plans/repository-consolidation-20261105.md, ../STATUS.md]
---

# Worktree footprint and retirement assessment

The owner subsequently authorizes this recommendation. The
[14 November execution](worktree-retirement-20261114.md) completes retirement and
records the additional unfinished-progress audit. The following assessment retains
the original 13 November inventory and its pre-execution limits.

Keep the main checkout and the current schema-compatible release-recovery source
available. Most other expanded worktree folders can eventually be retired while
preserving their branch history and unique local artifacts. The first three
candidates are integrated, clean and contain only committed files plus caches.
Do not discard the experiments, untracked printing originals or external edits.

This is an investigation and exact candidate list, not a completed cleanup or
authorization to remove folders. No worktree, branch, artifact or process was
removed, moved or stopped. Existing local edits remain intact.

## Current release and scope

The user confirms successful deployment. The current
[production record](origination-production-cutover-20261113.md) identifies main
`22bf77a2`, server image `e4b32e6f2ee0`, and the compatible recovery image
`280f1fa15c05`. This review does not reuse the earlier pre-deployment status.
The recovery checkout has newer verification commits and must remain distinct
from the frozen runtime image's source identity.

Fresh local review finds **22 registered worktrees: main plus 21 linked
checkouts**, and **39 local branches**. Twenty linked folders are inside
`.worktrees/`; one is the external sibling `../rokkad-girvi-refactor`.
Root main is still `22bf77a2`. At initial inspection it has seven modified tracked
files and 47 untracked individual files, including ongoing documentation and
handover material. Those files are not part of this retirement proposal.

## Do worktrees weigh down the project?

They add local files and operational complexity. They share Git objects and refs;
they do not each duplicate the whole Git history. Branches can preserve work
without keeping an expanded checkout permanently. See the primary
[Git worktree documentation](https://git-scm.com/docs/git-worktree).

| Measured area | Logical size | File count | Interpretation |
| --- | --- | --- | --- |
| All 21 linked checkouts | 887.27 MiB | 80,001 | Duplicated source plus per-checkout caches, outputs and local files |
| Shared `.git/worktrees` metadata | 7.52 MiB | 149 | Small per-worktree indexes/administrative files |
| Shared `.git/objects` | 107.04 MiB | 4,688 | One shared object store; not multiplied by 21 |
| November consolidation recovery directory | 3,797.93 MiB / 3.71 GiB | 112,546 | Preserved expanded folders, compressed ignored-file archives, bundle and receipts |
| Expanded `source-folders` within that recovery directory | 2.36 GiB | Included above | Twenty-nine retired checkouts remain as full folders |

Sizes are sums of file lengths from metadata, not allocated NTFS disk use or
guaranteed physical reclaim. Cloud placeholders, compression and filesystem
allocation can differ. Main's own outputs, environment, `.tmp` and other backups
are outside this linked-worktree total. The two recovery-directory rows overlap
and must not be added together.

Idle folders do not consume application CPU/RAM. Running preview/test processes
would. Many duplicated files can add antivirus, editor/indexing, broad search,
backup and OneDrive-sync work; this review measures files, not a performance
benchmark proving slowdown. The repository is inside OneDrive, but sync activity
and its exclusion settings were not measured.

`.gitignore` excludes `.worktrees/`, and the Docker build has an explicit source
allowlist excluding worktrees and recovery folders. These local checkouts are not
shipped to production through that build. Their retirement will not reduce the
production server's disk/RAM or change application behavior. Ordinary ignored-aware
searches already avoid them; broad `--no-ignore` scans can still visit duplicates.

## First retirement candidates: three folders

All three have no tracked edits, no untracked files and no hidden
skip-worktree/assume-unchanged flags. Ignored content was enumerated separately.
They contain no ignored non-cache files at inspection.

| Folder under `.worktrees/` | HEAD | MiB | Evidence / disposition |
| --- | --- | --- | --- |
| `closed-source-details-20261101` | `7bdaea07` | 39.62 | All commits included in main; only Ruff cache beyond tracked source. Retire after checkpoint/process recheck |
| `python-quality-20261107` | `f5c09a1b` | 39.54 | Fully included in main, no ignored files. Retire after checkpoint/process recheck |
| `form-submit-guard-20261108` | `16e2bb6a` | 46.29 | Squash-integrated: complete committed tree equals main's tree; ignored content is caches only. Retire after current checkpoint/process recheck |

Combined footprint: **125.45 MiB and 11,000 files**, before preserving small
receipts/checkpoints. Retain branch refs initially; deleting branch names offers
negligible space savings and is not necessary to remove the folders.

`form-submit-guard` has one ancestry-only commit that is not an ancestor of main,
but `git cherry` marks its patch equivalent and the complete tree hashes match.
An ancestry count alone would wrongly classify it as missing application work.

## Integrated candidate with local evidence: one folder

| Folder | HEAD | MiB | Required preservation |
| --- | --- | --- | --- |
| `origination-simplification-20261105` | `c493417f` | 71.20 | Source fully included in main, two commits behind. Preserve/reconcile about 12.10 MiB of non-cache media, visual outputs and private task evidence; establish that the old preview no longer depends on it |

This folder has no tracked edits or untracked Git-visible files, but it has
ignored content. That is why a clean `git status` is insufficient. After its
local artifacts and runtime dependencies are resolved, all four integrated
candidates total **196.65 MiB and 16,593 files**.

## Retain history, then retire inactive expanded folders: fourteen

Each following checkout is clean of tracked edits and Git-visible untracked
files. Each retains some unique ancestry relative to main. That does not prove
its functionality is missing from production: rebases, squash merges, later
reimplementations and documentation differences can preserve separate ancestry.
No automatic merge, cherry-pick or branch deletion is recommended.

Their expanded folders are unnecessary once their committed history, relevant
ignored files and lack of active use are verified. Keep named refs, including the
explicitly protected experiments. If one is selected for current work, retain that
checkout or recreate it from its ref; do not resume it merely to justify the folder.

| Folder under `.worktrees/` | MiB | Unique ancestry commits | Required retained value / disposition |
| --- | --- | --- | --- |
| `dashboard-views-20261021` | 46.34 | 3 | Dashboard/reconciliation history; preserve media and visual captures before retirement |
| `future-work-review-20261021` | 36.66 | 3 | Closing/backup review history; two patches have main equivalents, one does not. Preserve ref; only caches outside source |
| `fw-032-same-screen-completion-20261031` | 48.67 | 1 | Explicitly protected `c80b0d22` experiment; preserve ref and local media, then archive inactive checkout |
| `loan-list-release-record-20261023` | 37.26 | 1 | Unique release-documentation commit; preserve evidence/history, no ignored files |
| `origination-experience-experiment-20261030` | 50.13 | 7 | Explicitly protected `ffa1c2e8` experiment/preparation lineage; preserve refs and local media |
| `origination-simplification-20261017` | 48.68 | 1 | Original preserved review source; retain ref plus media, captures and task evidence |
| `payout-timing-20261020` | 36.51 | 5 | Separate entry/report history; private environment and task evidence need protected custody; do not print or commit secrets |
| `phone-onboarding-20261026` | 38.49 | 1 | Phone/WhatsApp history; preserve ref; no ignored non-cache files found |
| `read-performance-20261021` | 36.44 | 1 | Separate performance history; preserve ref; only Ruff cache outside source |
| `register-lending-simplicity-20261101` | 39.27 | 6 | Paused RA lending decisions and interactive review; retain `d0acf50d` history without activating those choices |
| `ticket-setup-20261020` | 51.11 | 3 | Printing workflow history; preserve captures and task files |
| `unified-closing-20261017` | 46.54 | 1 | Original preserved closing review; retain ref and task/media evidence |
| `whatsapp-pairing-refresh-20261017` | 34.89 | 1 | Separate pairing history; preserve ref; only Ruff cache outside source |
| `workspace-whatsapp-records-20261027` | 38.75 | 7 | Historical authorization/rejection/recovery evidence; preserve ref, no ignored files. Never reinterpret old rollout windows as live authority |

Combined footprint: **589.72 MiB and 53,283 files**, before replacement custody
for non-cache artifacts. Preserve the separate `f881a6af` preparation checkpoint
even though it has no worktree row of its own. Keeping a branch/checkpoint is
different from keeping another expanded source folder.

## Keep in place until separately resolved

| Checkout | MiB | Reason |
| --- | --- | --- |
| Root main | Not included in linked total | Maintained/deployed source plus ongoing local documentation and handovers; keep |
| `.worktrees/release-recovery-20261113` | 39.57 | Five unique compatibility/verification commits ending at `7f0721aa`; preserve current schema-compatible recovery source/ref and runtime provenance. Keep readily available through release acceptance |
| `.worktrees/ticket-template-designer` | 43.82 | Committed tip is in main, but 20 untracked PDF/Word/printing assets total about 3.14 MiB; another 7.53 MiB of ignored non-cache outputs also need custody. Capture/verify originals before retiring |
| External `../rokkad-girvi-refactor` | 17.51 | Committed tip is in main, but seven tracked template deletions remain local. Preserve the exact patch and relevant files before any retirement; small saving and outside the workspace root |

The external checkout was readable using an invocation-local Git trust setting;
no global safe-directory configuration was changed. No hidden index flags or
filesystem traversal errors were found in the linked-checkout inventories.

## Active-use and recovery checks

Read-only Windows process inspection found no explicit `.worktrees/` or external
refactor path references in the inspected relevant process command lines. The
Python preview processes observed used another project's environment. **This does
not establish every process's working directory or exclude an editor/relative-path
dependency.** Resolve that final boundary before removing a candidate. No process
was terminated. The local Docker daemon listed no running containers at the check;
that does not inventory every stopped container or other Docker/WSL context.

The November consolidation bundle passes fresh `git bundle verify`; its current
SHA-256 is still
`1428e95c3a5cb7b8f088a4171de8ebae072198fd6b39e6d2f48582e7173d2768`,
matching the retained record. Bundle headers advertise the older reviewed tips.
The November 8 form/origination tips and November 13 recovery tip are not among
those advertised heads. Do not use that older checkpoint as evidence that all
current refs/local files are preserved. A Git bundle never includes arbitrary
untracked/ignored contents or local tracked modifications.

This assessment inspects file metadata and paths, not private file contents or
full byte-for-byte artifact recovery. Previously archived local-file coverage must
be rechecked against today's inventory before relying on it to delete originals.
No sensitive artifact was newly transferred or archived during the review.

## Larger opportunity: previously retired source copies

The [5 November consolidation](../plans/repository-consolidation-20261105.md)
explicitly moved 29 integrated checkouts into `source-folders`; it did not claim
disk savings. They now occupy about 2.36 GiB within the 3.71 GiB recovery directory.
The largest expanded folders are:

| Archived source folder | MiB |
| --- | --- |
| `loan-workflow-release-20261017` | 726.37 |
| `origination-ux-20261018` | 534.80 |
| `icons-color-mode-20261027` | 66.28 |
| `loan-lifecycle-guidance-20261023` | 57.53 |
| `ticket-printing-pr-20261021` | 56.14 |

That recovery directory also contains large ignored-file ZIPs, including roughly
710.61 MiB and 497.40 MiB for the first two folders. Some recovery material is
therefore represented both expanded and compressed. This is a duplication
candidate, not proof the expanded contents are fully reconstructible today.
Some local artifacts may be private or irreplaceable; filename/age is insufficient.

For real savings, keep one verified compact recovery representation of each
necessary local artifact plus recoverable Git source. Test reconstruction before
expiring a named expanded duplicate. Moving another whole folder to an ignored
directory in the same repository merely relocates the bytes. Do not compress
everything afresh and call that a space saving without measuring both copies.

## Recommended execution order

1. Keep main and the current compatible recovery checkout available. Reconcile
   ongoing documentation through normal review separately; do not sweep it away.
2. Prepare a current self-contained ref checkpoint and prove restoration of the
   exact candidate tips. Recheck status, hidden flags, file inventories and active
   use immediately before each action. Existing historical checks are evidence,
   not standing authority to remove new files.
3. Retire the first three integrated folders using ordinary `git worktree remove`
   without force, after the final checks. Retain branch names initially. Expected
   removed logical footprint is about 125.45 MiB; measure actual disk afterward.
4. Preserve and verify the completed origination checkout's unique non-cache
   artifacts, then retire it when the preview dependency is resolved. Total of the
   first four candidates is about 196.65 MiB, reduced by retained artifact storage.
5. Retire the fourteen inactive review/experiment checkouts in explicit batches
   after preserving refs and local artifacts. This preserves future choices and
   avoids treating unmerged history as disposable. Keep a checkout only for work
   currently being pursued.
6. Resolve the template-designer originals and external deletion patch separately.
   They can later be retired without losing those facts; they are not safe blind
   cleanup targets today.
7. Review the old 2.36 GiB expanded recovery copies against the bundle, ignored-file
   archives and original manifests. Prove reconstruction and expire only named
   redundant copies under a separate concrete scope. Keep recovery archives,
   customer/source evidence and keys protected.

This can reduce the long-term expanded set to **main + the current recovery
checkout + at most one active task checkout**. The 20 linked folders other than
recovery total about **847.70 MiB**, which is an upper bound on removable logical
contents, not a guaranteed net saving after artifact preservation. No branch
history must be deleted to achieve this simpler working layout.

Going forward, close each task with an explicit keep/retire decision. Short-lived
worktrees are useful during concurrent work; paused ideas normally need retained
refs and artifacts rather than permanently expanded source. Use the shared
`.venv314`, separate test DBs and review ports, and maintain recovery provenance.
Keep normal tooling ignore-aware. Further editor/watcher exclusions can be a
separate small improvement if measurements show scanning overhead.

Private metadata-only inventories and helper scripts are under ignored
`.tmp/worktree-audit-20261113/`. They record exact heads, status/flags, ancestry,
patch/tree equivalence, local-file categories and sizes. No application or
production tests were needed for this read-only inventory/documentation review.
