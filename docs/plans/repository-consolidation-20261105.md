---
status: approved-integrated-batch-completed
owner: project
updated: 2026-11-05
tags: [repository, worktrees, recovery, origination]
---

# Repository consolidation, 5 November

On 14 November, the owner authorizes the later
[retirement and progress-preservation procedure](../implementation/worktree-retirement-20261114.md).
It verifies compact reconstruction and expires the 29 expanded source-folder copies
retained by this earlier operation. The existing bundle, artifact ZIPs and recovery
manifests remain protected. The dated outcomes below describe the original move.

The owner authorizes reconciliation before continuing origination. After the
43-folder effects review, the owner approves the narrower recommendation: handle
the 29 integrated worktrees first and keep the 14 with separate history in place
for individual review. This does not approve archiving those 14 or merging their
application changes.

## Actual outcome

- Starting point: 49 worktrees and 68 local branches at main f5c09a1b.
- Earlier work retires ci-speedup and closing-handover; both original tips and
  local files remain recoverable. The ci-speedup name is safely deleted in the
  approved batch; closing-handover's unique branch ref remains. Earlier stalls and the broad automatic-review
  rejection are historical checkpoints, not the current narrowed approval state.
- The newly approved batch archives and unregisters all 29 integrated folders.
  Their complete source folders remain under the local recovery directory;
  source contents are moved, not deleted. The previously verified ignored-file
  archives remain independently available.
- Ordinary git branch -d deletes 34 reviewed merged local branch names.
  work/owner-reports-release-20261021 is retained: Git refuses deletion because
  its tracking branch lacks the local tip, although that tip is included in main.
  No force or upstream-configuration change is used to bypass this guard.
- Current state: **18 registered worktrees and 34 local branches**. Main remains
  f5c09a1b. All 14 review folders, all 22 refs with unique ancestry, the protected
  main/release/dirty checkouts and all retained ref tips are unchanged.
- Post-move local-file hashes and bundle checksum pass. Both dirty checkouts'
  status matches the original inventory. No application behavior, remote branch,
  production deployment, provider or financial record is changed by cleanup.
- No new origination branch is created. Review the 14 preserved folders before
  choosing one active continuation.

## Verified recovery

The self-contained bundle restores all 131 original refs, all 68 local branch tips and every original worktree head into an independent mirror. Full strict Git fsck passes. Bundle: `.local-backups/repository-consolidation-20261105/all-refs-before-retirement.bundle`. SHA-256: `1428e95c3a5cb7b8f088a4171de8ebae072198fd6b39e6d2f48582e7173d2768`.

The same ignored recovery directory holds hash manifests, per-folder ignored-file ZIPs, snapshots of dirty files and binary tracked patches. Archive contents were read back and compared to source hashes. Private contents stay out of tracked documentation. Detailed execution and source/patch-equivalence comparisons are under `.tmp/repository-consolidation-20261105/`.

Recovery retains the worktree-specific ignored files, including media, backups, environment files, outputs and caches. Do not discard the originals or archives on the basis of an ignored filename. No disk-space saving is claimed.

## Reviewed original scope and narrowed approval

The table below preserves the original 43-folder proposal, annotated with the
actual result. The owner subsequently approves only the 29 integrated folders;
the other 14 remain in place. The branch table records the 34 ordinary deletions
and the one Git guard hold. Every unmerged ref and protected recovery/release
anchor is preserved.

The original machine-readable proposal remains at
`.local-backups/repository-consolidation-20261105/remaining-scope.json` with SHA-256
`f15329d3643865638ebda7f2941d6c4ce770537bc7de2ded8a7c0df9bbd8b60c`.
It is superseded for execution by `approved-integrated-scope.json` in the same
directory. That directory also holds `approved-integrated-results.json`,
`approved-merged-branch-results.json` and `approved-batch-verification.json`.

Each approved move checks both resolved absolute boundaries, exact clean HEAD,
ancestry, unchanged local files, verified recovery and runtime dependencies. It
then uses one same-volume rename and ordinary Git unregistration of the absent
original path. There is no force, blanket clean, source-folder deletion, worktree
prune, remote change or service stop. No disk-space saving is claimed.

| Folder under `.worktrees/` | Expected head | Source disposition |
| --- | --- | --- |
| closing-main-integration-20261022 | `253df66f` | Archived and unregistered; full source preserved |
| dashboard-release-20261021 | `cdd39842` | Archived and unregistered; full source preserved |
| dashboard-release-docs-20261022 | `60999370` | Archived and unregistered; full source preserved |
| dashboard-views-20261021 | `afa1a1b6` | Kept in place; individual review pending |
| future-work-review-20261021 | `08f558b5` | Kept in place; individual review pending |
| fw-032-same-screen-completion-20261031 | `c80b0d22` | Kept in place; individual review pending |
| icons-color-mode-20261027 | `ba2443cb` | Archived and unregistered; full source preserved |
| icons-color-mode-release-records-20261027 | `a90fdccb` | Archived and unregistered; full source preserved |
| loan-lifecycle-guidance-20261023 | `e903d5f2` | Archived and unregistered; full source preserved |
| loan-lifecycle-merge-record-20261023 | `1a9fa09b` | Archived and unregistered; full source preserved |
| loan-list-active-default-20261023 | `9e347c13` | Archived and unregistered; full source preserved |
| loan-list-performance-20261023 | `5ec176e2` | Archived and unregistered; full source preserved |
| loan-list-release-record-20261023 | `65afa7f7` | Kept in place; individual review pending |
| loan-workflow-release-20261017 | `aab8b4d7` | Archived and unregistered; full source preserved |
| main-baseline-review-20261031 | `a6f96d4d` | Archived and unregistered; full source preserved |
| main-reconciliation-20261031 | `3b2c5b6d` | Archived and unregistered; full source preserved |
| maintained-main-20261022 | `02bd0056` | Archived and unregistered; full source preserved |
| origination-experience-experiment-20261030 | `ffa1c2e8` | Kept in place; individual review pending |
| origination-simplification-20261017 | `a5a5f7e3` | Kept in place; individual review pending |
| origination-ux-20261018 | `9de83695` | Archived and unregistered; full source preserved |
| owner-reports-release-20261021 | `5b9d5ac6` | Archived and unregistered; full source preserved |
| payout-timing-20261020 | `5bbabd37` | Kept in place; individual review pending |
| phone-onboarding-20261026 | `88cd64a5` | Kept in place; individual review pending |
| project-cleanup-20261031 | `36851be0` | Archived and unregistered; full source preserved |
| read-performance-20261021 | `f822ad5f` | Kept in place; individual review pending |
| register-lending-simplicity-20261101 | `d0acf50d` | Kept in place; individual review pending |
| staff-completion-merge-record-20261023 | `844aa3dd` | Archived and unregistered; full source preserved |
| ticket-printing-pr-20261021 | `7fc4da8a` | Archived and unregistered; full source preserved |
| ticket-setup-20261020 | `a07d96e0` | Kept in place; individual review pending |
| unified-closing-20261017 | `bdd82d9f` | Kept in place; individual review pending |
| whatsapp-deployment-record-20261026 | `03672d8b` | Archived and unregistered; full source preserved |
| whatsapp-jcl-pilot-20261022 | `d7f07e8c` | Archived and unregistered; full source preserved |
| whatsapp-owner-experience-20261026 | `ec8b44ef` | Archived and unregistered; full source preserved |
| whatsapp-pairing-refresh-20261017 | `fa91a471` | Kept in place; individual review pending |
| whatsapp-privacy-review-20261022 | `6ee656a4` | Archived and unregistered; full source preserved |
| whatsapp-records-20261026 | `31d9d2c0` | Archived and unregistered; full source preserved |
| whatsapp-release-review-20261026 | `928200ae` | Archived and unregistered; full source preserved |
| whatsapp-rollout-plan-20261026 | `f0c41a6b` | Archived and unregistered; full source preserved |
| whatsapp-service-20261026 | `63fe9fc7` | Archived and unregistered; full source preserved |
| whatsapp-service-records-20261027 | `919bca5b` | Archived and unregistered; full source preserved |
| whatsapp-subscription-20261026 | `25709faf` | Archived and unregistered; full source preserved |
| workspace-whatsapp-acceptance-20261027 | `4d104935` | Archived and unregistered; full source preserved |
| workspace-whatsapp-records-20261027 | `12009f1f` | Kept in place; individual review pending |

| Reviewed local merged branch | Expected head | Outcome |
| --- | --- | --- |
| `docs/closing-release-acceptance-20261022` | `253df66f` | Deleted safely |
| `docs/dashboard-release-acceptance-20261022` | `60999370` | Deleted safely |
| `docs/icons-color-mode-release-20261027` | `a90fdccb` | Deleted safely |
| `docs/whatsapp-deployment-record-20261026` | `03672d8b` | Deleted safely |
| `docs/whatsapp-release-review-20261026` | `928200ae` | Deleted safely |
| `docs/whatsapp-rollout-record-20261026` | `31d9d2c0` | Deleted safely |
| `docs/whatsapp-service-deployment-20261027` | `919bca5b` | Deleted safely |
| `review/main-baseline-20261031` | `a6f96d4d` | Deleted safely |
| `work/ci-speedup-20261019` | `25c330ab` | Deleted safely |
| `work/closing-main-integration-20261022` | `1c723f83` | Deleted safely |
| `work/counter-release-20261019` | `9de83695` | Deleted safely |
| `work/dashboard-release-20261021` | `cdd39842` | Deleted safely |
| `work/integrated-release-preparation-20261026` | `c5d04e1c` | Deleted safely |
| `work/loan-lifecycle-guidance-20261023` | `e903d5f2` | Deleted safely |
| `work/loan-lifecycle-merge-record-20261023` | `1a9fa09b` | Deleted safely |
| `work/loan-list-active-default-20261023` | `9e347c13` | Deleted safely |
| `work/loan-list-performance-20261023` | `5ec176e2` | Deleted safely |
| `work/loan-workflow-release-20261017` | `aab8b4d7` | Deleted safely |
| `work/origination-simplification-20261017` | `ed585f33` | Deleted safely |
| `work/origination-ux-20261018` | `9a01e763` | Deleted safely |
| `work/owner-reports-release-20261021` | `5b9d5ac6` | Retained: Git upstream guard |
| `work/project-cleanup-20261031` | `36851be0` | Deleted safely |
| `work/reviewed-candidate-20261025` | `b09f3fb4` | Deleted safely |
| `work/staff-completion-merge-record-20261023` | `844aa3dd` | Deleted safely |
| `work/staff-loan-completion-20261023` | `dd72eabb` | Deleted safely |
| `work/ticket-printing-pr-20261021` | `7fc4da8a` | Deleted safely |
| `work/unified-closing-20261017` | `ed585f33` | Deleted safely |
| `work/whatsapp-jcl-pilot-20261022` | `d7f07e8c` | Deleted safely |
| `work/whatsapp-owner-experience-20261026` | `ec8b44ef` | Deleted safely |
| `work/whatsapp-privacy-review-20261022` | `6ee656a4` | Deleted safely |
| `work/whatsapp-rollout-plan-20261026` | `f0c41a6b` | Deleted safely |
| `work/whatsapp-service-20261026` | `63fe9fc7` | Deleted safely |
| `work/whatsapp-setup-delivery-20261026` | `95a8b804` | Deleted safely |
| `work/whatsapp-subscription-20261026` | `25709faf` | Deleted safely |
| `work/workspace-whatsapp-acceptance-20261027` | `4d104935` | Deleted safely |

## Retained existing checkouts

| Checkout | Reason |
| --- | --- |
| Root main | Active operational documentation and local services; main stays f5c09a1b |
| closed-source-details-20261101 | Deployment/preflight scripts read this source. Keep it through operational handover even though the release has subsequently completed |
| ticket-template-designer | Twenty uncommitted/untracked entries; dirty snapshot preserved |
| External rokkad-girvi-refactor | Seven tracked deletions; dirty patch preserved; outside the internal retirement boundary |

Fresh native Windows process references/current directories, running Ubuntu WSL
processes and three containers' mounts pass before the approved batch. No approved
folder is active. The archive command repeats native dependency checking before
moving files. Future cleanup needs its own fresh checks.

## Complete original folder register with current dispositions

| Original checkout | Original branch | Disposition |
| --- | --- | --- |
| root main | `main` | Keep |
| ci-speedup-20261019 | `work/ci-speedup-20261019` | Retired earlier; merged branch name deleted safely; exact recovery preserved |
| closed-source-details-20261101 | `docs/release-preparation-20261102` | Keep |
| closing-handover-20261021 | `work/closing-handover-20261021` | Retired; exact recovery and branch retained |
| closing-main-integration-20261022 | `docs/closing-release-acceptance-20261022` | Archived and unregistered; full source preserved |
| dashboard-release-20261021 | `work/dashboard-release-20261021` | Archived and unregistered; full source preserved |
| dashboard-release-docs-20261022 | `docs/dashboard-release-acceptance-20261022` | Archived and unregistered; full source preserved |
| dashboard-views-20261021 | `work/dashboard-views-20261021` | Kept in place; individual review pending |
| future-work-review-20261021 | `work/future-work-review-20261021` | Kept in place; individual review pending |
| fw-032-same-screen-completion-20261031 | `work/fw-032-same-screen-completion-20261031` | Kept in place; individual review pending |
| icons-color-mode-20261027 | `work/icons-color-mode-20261027` | Archived and unregistered; full source preserved |
| icons-color-mode-release-records-20261027 | `docs/icons-color-mode-release-20261027` | Archived and unregistered; full source preserved |
| loan-lifecycle-guidance-20261023 | `work/loan-lifecycle-guidance-20261023` | Archived and unregistered; full source preserved |
| loan-lifecycle-merge-record-20261023 | `work/loan-lifecycle-merge-record-20261023` | Archived and unregistered; full source preserved |
| loan-list-active-default-20261023 | `work/loan-list-active-default-20261023` | Archived and unregistered; full source preserved |
| loan-list-performance-20261023 | `work/loan-list-performance-20261023` | Archived and unregistered; full source preserved |
| loan-list-release-record-20261023 | `work/loan-list-release-record-20261023` | Kept in place; individual review pending |
| loan-workflow-release-20261017 | `work/loan-workflow-release-20261017` | Archived and unregistered; full source preserved |
| main-baseline-review-20261031 | `review/main-baseline-20261031` | Archived and unregistered; full source preserved |
| main-reconciliation-20261031 | `(detached)` | Archived and unregistered; full source preserved |
| maintained-main-20261022 | `(detached)` | Archived and unregistered; full source preserved |
| origination-experience-experiment-20261030 | `experiment/loan-origination-simplicity-20261030` | Kept in place; individual review pending |
| origination-simplification-20261017 | `preserve/origination-review-20261017-20261022` | Kept in place; individual review pending |
| origination-ux-20261018 | `work/counter-release-20261019` | Archived and unregistered; full source preserved |
| owner-reports-release-20261021 | `work/owner-reports-release-20261021` | Archived and unregistered; full source preserved |
| payout-timing-20261020 | `work/payout-timing-20261020` | Kept in place; individual review pending |
| phone-onboarding-20261026 | `work/phone-onboarding-20261026` | Kept in place; individual review pending |
| project-cleanup-20261031 | `work/project-cleanup-20261031` | Archived and unregistered; full source preserved |
| read-performance-20261021 | `work/read-performance-20261021` | Kept in place; individual review pending |
| register-lending-simplicity-20261101 | `work/register-lending-simplicity-20261101` | Kept in place; individual review pending |
| staff-completion-merge-record-20261023 | `work/staff-completion-merge-record-20261023` | Archived and unregistered; full source preserved |
| ticket-printing-pr-20261021 | `work/ticket-printing-pr-20261021` | Archived and unregistered; full source preserved |
| ticket-setup-20261020 | `work/ticket-setup-20261020` | Kept in place; individual review pending |
| ticket-template-designer | `feature/ticket-template-designer` | Keep |
| unified-closing-20261017 | `preserve/closing-review-20261017-20261022` | Kept in place; individual review pending |
| whatsapp-deployment-record-20261026 | `docs/whatsapp-deployment-record-20261026` | Archived and unregistered; full source preserved |
| whatsapp-jcl-pilot-20261022 | `work/whatsapp-jcl-pilot-20261022` | Archived and unregistered; full source preserved |
| whatsapp-owner-experience-20261026 | `work/whatsapp-owner-experience-20261026` | Archived and unregistered; full source preserved |
| whatsapp-pairing-refresh-20261017 | `work/whatsapp-pairing-refresh-20261017` | Kept in place; individual review pending |
| whatsapp-privacy-review-20261022 | `work/whatsapp-privacy-review-20261022` | Archived and unregistered; full source preserved |
| whatsapp-records-20261026 | `docs/whatsapp-rollout-record-20261026` | Archived and unregistered; full source preserved |
| whatsapp-release-review-20261026 | `docs/whatsapp-release-review-20261026` | Archived and unregistered; full source preserved |
| whatsapp-rollout-plan-20261026 | `work/whatsapp-rollout-plan-20261026` | Archived and unregistered; full source preserved |
| whatsapp-service-20261026 | `work/whatsapp-service-20261026` | Archived and unregistered; full source preserved |
| whatsapp-service-records-20261027 | `docs/whatsapp-service-deployment-20261027` | Archived and unregistered; full source preserved |
| whatsapp-subscription-20261026 | `work/whatsapp-subscription-20261026` | Archived and unregistered; full source preserved |
| workspace-whatsapp-acceptance-20261027 | `work/workspace-whatsapp-acceptance-20261027` | Archived and unregistered; full source preserved |
| workspace-whatsapp-records-20261027 | `docs/workspace-whatsapp-release-20261027` | Kept in place; individual review pending |
| rokkad-girvi-refactor | `girvi-django6-partials-refactor` | Keep |

## Fourteen folders retained for individual review

Separate ancestry is not proof that functionality is absent from main.
Review final source and intent before choosing continue, defer or archive.

| Folder under `.worktrees/` | Previous work |
| --- | --- |
| dashboard-views-20261021 | Task dashboards and older combined work |
| future-work-review-20261021 | Closing, backup health and release planning |
| fw-032-same-screen-completion-20261031 | Complete an eligible new loan from its reviewed entry screen |
| loan-list-release-record-20261023 | Loan-list release documentation |
| origination-experience-experiment-20261030 | Broader entry, review and correction experience experiment |
| origination-simplification-20261017 | Original preserved origination review source |
| payout-timing-20261020 | Shared preparation, payout timing, reporting and monitoring snapshot |
| phone-onboarding-20261026 | Phone verification and pending WhatsApp onboarding |
| read-performance-20261021 | Dashboard/report evidence reuse |
| register-lending-simplicity-20261101 | Setup/import designs, walkthrough and proposed future RA choices |
| ticket-setup-20261020 | Guided printing setup and workflow reuse |
| unified-closing-20261017 | Original preserved closing review source |
| whatsapp-pairing-refresh-20261017 | Preserve pairing when forms are replayed |
| workspace-whatsapp-records-20261027 | Release, permission and diagnostic evidence |

## Origination reconciliation

| Source | Decision |
| --- | --- |
| Main | Canonical loan/item/photo facts and revision contracts already exist; do not redo them |
| Shared preparation f881a6af | Keep ref. Branch-side diff spans 100 files, including transfer/import/schema/submission work; do not merge it wholesale for helper cleanup |
| Experience experiment ffa1c2e8 | Preserve unselected experiment and findings; broad redesign remains paused |
| FW-032 c80b0d22 | Preserve separate completion feature; not a prerequisite for common preparation cleanup |
| Register-lending design d0acf50d | Preserve four-file design packet; setup/import mapping and future RA choices remain separate |
| Earlier payout/origination branches | Preserve refs and recovery. Compare final source/intent before reuse |

Different ancestry is not proof of missing functionality. Patch-equivalence results and branch-side file lists are retained locally. The [loan preparation checkpoint](loan-origination-simplification-20261105.md) records the follow-up that merged on 7 November. Current pawn work is tracked in the [simplification roadmap](pawn-product-simplification.md).

## Working practice and recovery

Use main plus one checkout per genuinely active task. Paused refs need no live working folder after recovery and runtime dependencies have been verified. A fresh chat or date alone does not justify another branch. Never delete local recovery, media or dirty work during routine Git cleanup.

To recover, consult refs-before.txt and recovery-proof.json; restore the exact ref from the bundle if required, create a worktree at that tip and restore the matching ignored ZIP. Dirty snapshots also require their binary tracked patch, including deletions. Do not apply a snapshot over unrelated source. Any archived raw source folder is recovery material; its old .git pointer is not a live worktree.
