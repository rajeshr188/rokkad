---
status: completed
owner: project
updated: 2026-11-17
tags: [repository, worktrees, retention, recovery, progress]
related: [worktree-retention-assessment-20261113.md, ../plans/repository-consolidation-20261105.md, ../STATUS.md]
---

# Worktree retirement and preserved progress

## 17 November local branch-name retirement

The bounded housekeeping pass keeps the two purposeful checkouts and all three
stashes. Seven completed local branch names are retired after verifying every
tip is fully reachable from main `d1349fc8`, any cached upstream contains it,
and no checkout uses it. Normal `git branch -d` succeeds; no object, remote ref,
tag, worktree, stash or unmerged history is pruned. Local branch names fall from
42 to 35. The remaining names include unique experiments and release/recovery
anchors, so they are not declared unused to meet a numeric target.

| Retired local name | Tip retained in main |
| --- | --- |
| chore/python-quality-20261107 | `f5c09a1b` |
| feature/ticket-template-designer | `e2fae88d` |
| fix/closed-source-details-20261101 | `ce1c552c` |
| girvi-django6-partials-refactor | `98d0a162` |
| work/icons-color-mode-20261027 | `ba2443cb` |
| work/origination-entry-default-visibility-20261107 | `c493417f` |
| work/origination-simplification-20261105 | `8bff8b9f` |

The [pre-operation inventory](../archive/context/2026-11-17/git-refs.json) and
[retirement receipt](../archive/context/2026-11-17/local-branch-retirement.json)
record full identities and exact restoration arguments. Checksum verification
binds both records. Remote state is cached; no remote branch is changed.
The original verified recovery packet below remains protected. The rest of this
document records the dated 14 November operation and its original acceptance.

The owner authorizes proceeding with the reviewed recommendation, then explicitly
requires preservation of critical unfinished, uncommitted and unmerged work. The
local cleanup is complete: **22 registered worktrees become two**, with all
**39 local branch refs unchanged**. Main remains `22bf77a2`; the compatible
recovery checkout remains at `7f0721aa`.

The [13 November assessment](worktree-retention-assessment-20261113.md) retains the
original per-folder inventory. This record describes the subsequent execution.

## Actual result

| Item | Verified outcome |
| --- | --- |
| Registered working layout | Root main and `.worktrees/release-recovery-20261113` only |
| Linked checkouts retired | 20, including the original printing checkout and external refactor after their local files/deletion patch were preserved |
| Old expanded recovery copies expired | All 29 named `source-folders` copies from the November consolidation |
| Original file contents removed | 189,034 files / 3,419,652,220 logical bytes, excluding newly created disposable test copies |
| New permanent recovery packet | Approximately 111.26 MiB at final verification |
| Net logical reduction | Approximately 3.08 GiB, before the small Git administrative-file savings |
| Observed filesystem free-space change | Approximately +373.62 MiB during the operation; not an allocation-equivalent measurement of the logical reduction |
| Original local root work | All inventoried local file hashes/status unchanged before the documentation updates recorded here |
| Production/application behavior | No deployment, database operation, provider action, financial correction or application-code change |

Logical file lengths differ from allocated NTFS/cloud-backed space. Other disk
activity can also affect the free-space reading. Do not describe the logical
reduction as 3 GiB of proven physical disk reclaim. Removing the expanded copies
also removes their duplicate search/indexing surface.

No branch, stash, remote ref or original Git object was pruned. Current/rollback
images, retained encrypted recovery material and existing artifact ZIPs stay
protected. The older November consolidation directory remains a recovery
dependency, with its compact archives and manifests rather than full source copies.

## Recovery proved before expiry

The permanent packet is under ignored
`.local-backups/worktree-retirement-20261114/`. Its `RECOVERY.txt` and
`restore_local.py` explain recovery into a new local directory without overwriting
existing work. No external transfer was made.

- A fresh self-contained `all-refs.bundle` preserves the original 110 ref states
  and every original worktree head. SHA-256:
  `93dc0f82690789c95af30146cd599718a6675a1e902f54f874c7e68a330637c9`.
  An independent mirror restore, strict Git fsck and exact tip comparisons pass.
- Per-folder manifests account for original files through Git source, original
  line-ending representation, already verified archives or new exact-byte extras.
  Local media, printing originals, environment evidence and review outputs are
  preserved. Reproducible caches and obsolete `.git` pointer files are excluded
  from the required reconstruction set.
- Archived bytes were read back and compared with source hashes. Uncovered
  sensitive-file types would stop preparation rather than create a new plaintext
  sensitive snapshot. Existing private archives remain dependencies.
- An actual reconstruction of retired `python-quality-20261107` verifies all
  3,447 recovered source files / 41,458,369 bytes. Its disposable directory and
  mirror were removed after their successful proofs were retained.
- The external refactor's seven tracked deletions are retained in a binary patch.
  Applying that patch to the restored Git index reproduces exactly those seven
  deletions. Its branch and original working-file representation remain recoverable.

Fresh checks cover exact HEAD, hidden index flags, local files, active process
working directories and Docker mounts. The interrupted long-running verification
workers were task-owned. Operations were subsequently serialized. Later worktrees
used a checked same-volume staging rename, ordinary Git unregistration and expiry
of the exact verified staging copy. Native PowerShell `-Force` handles hidden Git
pointer files in those duplicates; no force Git removal or blanket pruning is used.

The old `/rokkad-local-origination-preview` Docker container is stopped and still
references its former checkout path. It was not removed or restarted. Restore the
recorded source path or prepare a new reviewed preview before using it again.

## Unfinished and forgotten progress retained

The owner specifically asks not to lose work that was initiated but never merged
or committed. The additional progress audit therefore preserves more than branch
tips:

| Progress | Preserved evidence |
| --- | --- |
| All 39 local branches | Exact unchanged refs, base bundle and `branch-progress-register.json`; unique ancestry is recorded without assuming it represents a missing feature |
| All three stashes | Original stash state plus stash/reflog metadata and complete underlying objects |
| Root's 55 uncommitted local files | Rehashed `root-uncommitted-files.zip`, working/staged binary patches and an index snapshot; original root files remain in place |
| All 33,912 Git objects present at audit | Base bundle plus an additional pack of the 3,555 objects missing from that base; actual mirror import, strict fsck and complete object-set inclusion pass |
| Eleven commits without an active ref | `unreferenced-commit-register.json`, complete object inventory and additional object pack; no garbage collection or automatic application |
| Named paused source | FW-032 `c80b0d22`, origination experiment `ffa1c2e8`, preparation `f881a6af` and register-lending review `d0acf50d` remain present |
| Compatible recovery source | Five separate recovery/verification commits through `7f0721aa`; the frozen runtime image is not relabelled as a later test commit |

One automatic Codex capture ref was added during the conversation. Its objects
are included in the progress audit. This did not move any original branch, tag
or stash. Final verification confirms all original ref values remain and counts
111 current refs.

The eleven unreferenced commits comprise six components of two older retained
stashes, one documentation patch exactly represented in main, and four historical
variants. Exact patch equality proves `9c2ca68a` is already represented by main
`80d12c14`; the other variants must not be labelled missing features merely because
they have different hashes or patches.

### Historical variants to review before applying or dropping recovery holds

| Preserved variant | Subject | Main commit with matching subject | State |
| --- | --- | --- | --- |
| `ed9810c9`, `58f9a150` | Ticket printing setup and workflow reuse | `a44a876f` | Different patches; retain both original variants and compare supersession before any application |
| `8b6eed22` | Paper setup warnings and monitoring amendment guidance | `5c016ddb` | Different patch; retained for explicit comparison |
| `aeabfde2` | Blocking setup facts for loan-entry readiness | `285ac0af` | Different patch; retained for explicit comparison |

The July RLS and March DEA-related stashes remain historical evidence. Preservation
does not select a new tenancy/accounting migration or revive retired modules.
Likewise, saved RA choices and origination experiments remain separate from the
deployed application. No automatic merge, cherry-pick, stash application or release
is part of this cleanup.

The root documentation remains uncommitted for ordinary review. Its snapshot
precedes this cleanup's documentation additions; the latter are intentional new
sections in Status, Memory, the active plan and indexes. Do not silently discard
either the existing material or this execution record during a later main sync.

## Future working layout

Keep main, the currently needed compatible recovery checkout and at most one active
task checkout. Paused work normally needs a named ref and verified local artifacts,
not a permanent expanded copy. At task close, make the keep/retire decision explicit.

Before another cleanup, consult both the progress register and archive dependency
manifests. Retained source, private originals and pending historical comparisons
must survive. Keep filesystem-heavy verification serial on this environment;
Windows was responsive while the command runner and concurrent scans stalled.

Detailed checkpoints, manifests, receipts, restore proofs and diagnostics remain
under the ignored recovery packet and `.tmp/worktree-retirement-20261114/`.
Application tests were not rerun because application code and behavior did not change.

Final documentation checks pass for 3,282 local links in 951 files and all 26
preserved originals/reading copies. Scoped whitespace checks pass. Post-documentation
verification confirms unchanged original refs/stashes, all 49 unrelated original
local files unchanged, the six documented editing paths accounted for, unchanged
application source, matching recovery hashes, two registered worktrees and no
remaining old/staged expanded source copies.
