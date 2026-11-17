---
status: active
owner: project
updated: 2026-11-17
tags: [status, release, housekeeping]
---

# Status

This file owns the current source/release ledger. Use the [active plan](plans/active.md)
for selected next work and [Memory](AGENT_MEMORY.md) for durable rules. Historical
execution is preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md);
its old approvals and next-step headings are not active instructions.

## Source and release ledger

| State | Identity | Meaning |
| --- | --- | --- |
| Production, last verified 16 November | Source `22bf77a2`, engine `e4b32e6f2ee0` | Not freshly inspected during this local housekeeping. |
| Integration main, cached | `d1349fc852ca2ed0106969009e045489ffe93889` | PR 48 merged; includes the subsequently rejected origination design. No fresh fetch in this task. |
| Current application source, local only | `8e5baa6b157d2853e89c80e4df1efd37f838efa7` | Restored production loan behavior plus independent fixes and setup consolidation; not pushed, merged or deployed. |
| Root task branch | `work/loan-lifecycle-followup-20261116` | One active checkout; later housekeeping commits change documentation/tooling, not this application source. |
| Compatible recovery checkout | `.worktrees/release-recovery-20261113`, `7f0721aa` | Retain for schema-compatible recovery; not an ordinary feature branch. |
| Held release | `d1349fc8` application artifact | Its earlier 16 November, 22:00 IST approval was superseded by the owner's explicit hold. It must not deploy from an old schedule/note. |

Select the new accepted revision through review/final-revision checks, then build
one verified artifact and choose a current maintenance window. A local commit,
merge, pull or elapsed window is not a deployment. Follow the
[release flow](flows/development-to-production.md).

## Current application behavior and acceptance

The owner selected [restoration](adr/2026-11-16-restore-production-loan-behavior.md)
after rejecting the accumulated origination redesign. Workspace entry preferences,
SIMPLE/EXTENDED approval/disbursal, reversal-to-APPROVED, renewal, document eligibility
and unpaid valuation follow the production baseline. Rejected experiments remain
preserved history. No fresh lending-engine rewrite is selected.

Retained improvements include persisted-decimal LTV review, compact numeric/LTV
presentation, ticket contact autofit `2bc3e9af`, shared collateral conversion,
repayment-balance attention, earlier-receipt disclosure, separated/paginated
lending/monitoring setup, collateral corrections, retired generic Data tools,
CI selection and operational/release tooling. See the
[restoration record](implementation/production-loan-restoration-20261116.md).

The [focused setup decision](adr/2026-11-16-focused-flexible-loan-setup.md) supports
flexible bullet principal part-payments. One DRAFT product is prepared for new
Workspaces; other products/history stay intact. Essential-first lending setup
preserves saved defaults, actual dates and signed review. One live setup summary
and one reviewed monthly-rate writer replace duplicate checklists/editors; old
paired-metal submissions retain a narrow compatibility adapter. Detailed portfolio
diagnostics remain in Loan health. Quote-age limits and financial values are
unchanged. See the [assessment and delivery](implementation/setup-to-monitoring-simplification-assessment-20261116.md).

Recorded local acceptance: restoration 788 selected tests; focused setup 308;
final setup consolidation 480 tests in 210.341 seconds and 29 desktop/mobile/
no-JavaScript browser checks. These selections overlap and are not a combined
unique count or a full hosted matrix. Initial stale assertions and reused-database
fixture failures remain diagnostic evidence; the final consolidation suite passes
on a fresh exact disposable DB. That test DB is retired. Formatting, lint, app
boundaries, documentation and repository checks pass at the recorded checkpoints.
Final-revision hosted checks for the new application candidate remain pending.

## Local environments and retained progress

- Review: `http://127.0.0.1:8003/w/origination-review/settings/setup/`, fictional data,
  source snapshots bound to `8e5baa6b`; its DB/media remain for owner review. It is
  a source overlay on an existing verified image, not a newly built release image.
- Ordinary synthetic development: isolated `rokkad-dev`, localhost port 8000,
  separate database/media. Its existing image differs from the port-8003 review.
  See the [development baseline](implementation/development-baseline-20261114.md).
- Keep the compatible recovery checkout, original private recovery packet, three
  old stashes and all unique experiment/history refs. Do not apply old stashes or
  merge experiments merely to reduce the list. The [14 November preservation](implementation/worktree-retirement-20261114.md)
  and [pre-housekeeping ref inventory](archive/context/2026-11-17/git-refs.json)
  retain their provenance. No new checkout is needed.

## Housekeeping checkpoint, 17 November

The owner selects a bounded housekeeping pass before more application refactoring.
Four context documents have exact-byte originals, rebased reading copies and
checksums in the [snapshot](archive/context/2026-11-17/INDEX.md). Current Status,
Memory, active plan and roadmap separate present decisions from dated execution.
Seven completed local branch names are retired after full ancestry/upstream/
checkout checks: 42 names become 35. All other refs, both checkouts and three
stashes remain; no Git object or remote ref is pruned. The
[retirement receipt](archive/context/2026-11-17/local-branch-retirement.json)
records exact restoration identities. The [environment map](implementation/development-baseline-20261114.md#17-november-intentional-environment-map)
classifies the two intentional local environments and protected shared resources.
No production/provider action, push, hosted CI, database migration or application
change is selected here.

The local Docker inventory is shared across projects: 238 images in total,
including 100 Rokkad-tagged images, 96 other/shared and 42 untagged. Four running
containers provide the two intentional local environments. Global image/cache
usage is not a Rokkad deletion scope; do not add shared-layer size figures or
claim physical host disk reclaimed. Unknown-source builds, offline legacy custody,
recovery/runtime images and data volumes remain protected pending exact review.

## Operational and deferred boundaries

Recorded installed operations: shared 4 GB/two-CPU/$24 base compute, isolated
sequential receipt cycles and the owner-selected four-hour backup routine.
These are operational changes, separate from application deployment. Fresh health,
capacity, timer and backup checks are required at the next production preflight.
See [efficiency work](implementation/development-deployment-efficiency-20261115.md)
and [four-hour backup decision](adr/2026-11-16-lean-four-hour-backups.md).

Keep protected historical R2/source/image/journal custody and its existing holds;
the owner stopped expanding one-time historical archival. The known suppressed
verification-mail bounce still needs source review; do not clear/replay it.
Workspace WhatsApp authorization, billing renewal/failure/settlement, paid identity
metering, physical print/regulatory acceptance and broader monitoring capacity
retain their specific gates in [future work](plans/future-work.md). Old provider
windows and D00062 discussions grant no new sending or financial authority.
Large local load runs and discretionary portability expansion remain deferred.

Housekeeping acceptance checks context/source/evidence hashes, current links,
repository hygiene and unchanged application paths. Its scoped checkpoint stays
local. Next prepare exact Rokkad image custody/expiry candidates, review the
retained application preview, and select one publication/release batch before
deeper PawnLoan refactoring. Do not reopen unrelated cleanup or CI optimization.
