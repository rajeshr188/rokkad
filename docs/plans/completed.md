---
status: active
owner: project
updated: 2026-10-22
tags: [plans, completed]
related: [../STATUS.md, ../archive/]
---

# Completed Work

## Task dashboards and financial-read release (2026-10-22)

PR #8 is merged; application source `cdd39842` is deployed with current main's
closing and printing changes retained. All eleven exact-source CI jobs pass,
including 3,137 Loans tests. Three matching application readers, four scheduled
readers, six timers, restricted/read-only acceptance, hashed assets, encrypted
pre/post backups, exact-image recovery and off-server image preservation pass.
Existing financial and printing rows remain unchanged. Physical alignment and wider
FW-030 measurements remain separate. See the
[release acceptance](../implementation/dashboard-release-20261021.md).

## Closing picker and manual backup health release (2026-10-22)

The closing picker/default and manual backup-health diagnostic are deployed at
`08f558b5`, image
`sha256:2c4f5837991d1f72f8d2cd5892912b6a6e2227d9a52de72f77a52c3f8d16a425`.
[PR #9](https://github.com/rajeshr188/rokkad/pull/9) integrates the changes into main
while preserving printing PR #5. Printing's physical acceptance and production
promotion, dashboard PR #8 and root WhatsApp work remain separate.

All eleven required jobs pass for the exact deployment revision and the combined
main integration. Exact encrypted application recovery, fictional desktop/mobile
checks, three-Workspace restricted read-only acceptance, protected configuration,
all three application readers/four scheduled readers, public static/HTTPS and
encrypted pre/post backups pass. No migrations, financial corrections or test
settlements are applied. General Loans-list search is unchanged. The health
command is installed for manual use and returns OK after the post-release backup;
no schedule, alert routing or retention change is introduced.

See the [release acceptance](../implementation/closing-release-20261022.md).

## FW-023 read-only backup health diagnostic (2026-10-21)

The selected local diagnostic is complete: safe metadata/service/image checks,
existing disk/staging/freshness/recovery boundaries, explicit warning/critical
exit codes and CI coverage. All 17 new cases pass on Windows/Linux; the Linux
backup suite passes 44 with one existing missing-age integration skip. The exact
source returns OK in one read-only production observation. No producer, retention,
app data or unattended schedule changes. Wider capacity and alert/schedule adoption
remain FW-023 follow-ups. See [acceptance](../implementation/backup-health-20261021.md).

## Owner reports, preparation and monitoring release (2026-10-21)

Unified temporary preparation/payout timing, bounded worker reads, indexed due work
and delayed retries plus seven owner reports are deployed as `c1ae606e` from
maintained `main`. Large monthly/summary selections use private background jobs.
All eleven exact-source CI jobs, 3,043 Loans tests, compatible reader/schema/recovery
checks and encrypted pre/post backups pass. Wider capacity and detailed-export
bounds remain FW-004/FW-029, not completed by this release. See the
[release record](../implementation/owner-reports-release-20261021.md).

## Historical handover correction (2026-10-21)

Owner-authorized handovers for 665 releases / 667 items are appended in production
without changing original financial/cash evidence. Independent verification covers
all 833 original closed releases with no collateral still held, and encrypted
pre/post backup checks pass. The associated closing-picker/default UI remains
checkpoint `1dd4c014`, subsequently released at `08f558b5`. See the
[correction record](../implementation/closing-picker-handover-20261021.md).

## Lending setup, approval numbering and searchable closing (2026-10-18)

Business lending terms, narrow amendments, independent entry preferences,
permanent numbering at approval, draft ticket restrictions, one Releases
destination and searchable loan/Party relationship selectors are deployed as
`4d291dba`. All seven exact-source CI jobs pass, including 2,813 Loans tests.
Three owner-only migrations, schema-only upgrade/reversal rehearsal, unchanged
canonical rows, restricted three-Workspace acceptance, matching readers/static
assets, exact application recovery and encrypted pre/post backup checks pass.
Existing numbers, agreements and monitoring are preserved. See the
[release record](../implementation/origination-numbering-release-20261017.md).

## Shared origination and explicit closing release (2026-10-17)

Reviewed draft terms/setup, contextual correction guidance, safe unposted register/
product replacement and one explicit current/completed one/many closing flow are
deployed as `a14b5a7f`. Seven exact-source CI jobs, 481 combined local regression
tests, 366 fresh boundary tests and 30 browser checks pass. Restricted production
screens, financial/policy/grace parity, exact source/recovery, compatible readers,
static assets and encrypted pre/post backups pass. Saved contracts and risk V13
remain unchanged. Source/dirty worktrees and WH02306 are preserved. See the
[release record](../implementation/loan-workflow-release-20261017.md).

## FW-024 repository hygiene and reviewed retention (2026-10-17)

Core cleanup `d4a5d5ed` and reviewed retention record `693031a7` are committed/pushed.
The exact latter revision passes all six CI groups, including 2,695 Loans tests
in 2,069.620 seconds. Pinned offline fixtures, clean static regeneration/untracking,
current documentation compaction and complete original/reference preservation,
generated-file guards and integration-push/JavaScript CI are verified. Selected
local pruning preserves all original branch tips in a restored/integrity-checked
bundle. Eight build copies remain exactly recoverable from retained base ZIPs and
translation overrides. Both dirty trees and unmerged histories remain intact.
See [cleanup](../implementation/repository-hygiene-20261017.md),
[retention](../implementation/repository-retention-20261017.md) and
[successful CI](https://github.com/rajeshr188/rokkad/actions/runs/38978549791).
At that cleanup checkpoint, mixed-artifact retention and the canonical-main
transition were separate maintenance. The main transition subsequently completed;
see the [current review](future-work.md#fw-024-repository-hygiene-and-reproducible-development-artifacts).
Routine mixed-artifact review remains scoped maintenance.

## Counter workflows and consolidated monitoring release (2026-10-17)

EC-01 through EC-07, LA-01 through LA-06's implemented scope, and represented-position
coverage are deployed as commit `1889e488` / image `450699d7a608...`. All six CI
groups pass, including 2,695 Loans cases. Five migrations, source/balance parity,
restricted roles, exact encrypted image recovery and coordinated readers pass.
Live source/three-Workspace acceptance and encrypted pre/post backup verification
pass; disposable copies and redundant plaintext dumps are removed.
See the [release record](../implementation/counter-release-20261016.md).
Worker scheduling remains FW-004, repository cleanup remains FW-024, and no
retrospective JSK rate correction is performed.

## Combined Loans boundary simplification and correction release (2026-10-16)

LS-01 through LS-06 and the committed collateral/agreement corrections are live
on compatible web, monitoring and scheduled readers. Ten rehearsed migrations,
paused balance parity, restricted roles, 99 hashes per reader, 23 read-only screen
checks, three-Workspace worker progress, HTTPS/static delivery and all six timers
pass. Fresh encrypted pre/post backups and stopped-writer release recovery verify;
redundant plaintext checkpoint is removed. No loan/policy correction is performed.
See the [release record](../implementation/loan-boundary-release-20261016.md) and
[deployment proof](../implementation/loan-boundary-release-20261016.deployment.json).

## Storage media category correction (2026-09-30)

Current photo/document types now retain their category when ticket/import history
also references them. History-only and genuinely multiple-type files remain
distinct; ownership, deduplicated totals and cleanup references are unchanged.
Deployed with explanatory Workspace copy after 52 tests and candidate/live page
checks. Inventory 4 displays 2,303 JCL collateral photos instead of two; all six
Workspace category sums reconcile. Cleanup operator image was rebased and verified.
See [Status](../STATUS.md) for current images and dated snapshot counts.

## FW-015 reviewed offline cleanup workflow (2026-09-30)

Implemented `cleanup_storage` candidate listing, exact planning/private review,
verified recovery preparation, digest-approved execution, interrupted-run recovery
and create-only restoration. Existing active-superuser/restricted-role authority,
forced-RLS reference collection, reference-table locks, signed durable private
checkpoints and 50-object/64-MiB batch limits apply. Recovery has no automatic expiry.
Thirty new tests, nineteen regressions and the architecture check passed. Real R2
acceptance used two synthetic objects, which were removed afterwards. The operator
image is available on the server; production web and customer media were unchanged.
No production candidates in inventory 3. See [the runbook](../implementation/reviewed-media-cleanup.md).
Pricing, quotas, billing and online/automated cleanup remain explicitly deferred.

## Historical rehearsal retirement (2026-09-30)

Following owner approval, stopped/froze both exact historical scopes and compared
all 321 tables and 58,899 source objects with verified recovery. Fresh full archive
readback passed. Removed both source databases, two stopped hosted runtimes and
1,665,493,265 bytes of exact-manifest R2 media. Production's 29,770 references,
HTTPS, shared services and timers pass unchanged. Retain all five private recovery
archives (2.30 GB) without automatic expiry; old legacy server and unrelated billing
rehearsal remain. See [the retirement record](../implementation/rehearsal-retirement-20260930.md).
The subsequent reusable offline cleanup increment is recorded above; no real
production orphan batch was selected during retirement.

## Rehearsal recovery packages (2026-09-30)

Prepared both historical database/media/configuration packages, retained matching
application/PostgreSQL images and restore instructions. Isolated restores matched
321 public tables across both snapshots, reconstructed/hash-checked 58,899 media
files and resolved every checked current/historical media reference. All five private
R2 archive objects passed full SHA256 readback. Test resources were disposed of;
original environments remained at this checkpoint and were retired subsequently. See
[recovery evidence](../implementation/rehearsal-recovery-20260930.md) for limits,
exact scopes and private evidence locations.

## FW-015 committed-media retention prerequisite (2026-09-30)

Deployed Party default/gallery/document retention and removed unsafe physical
deletion from draft collateral attachment removal. Permissions, draft/renewal guards,
audit and failed-upload compensation remain intact. All 165 relevant tests and four
import-boundary tests passed; candidate/live checks each rendered 22 pages and six
deployed source hashes matched. No schema or destructive storage operation.
See [Status](../STATUS.md), the [decision](../adr/2026-09-30-retain-detached-party-and-collateral-media.md)
and the separate [cleanup/retirement plan](recoverable-media-cleanup.md).
Subsequent whole-rehearsal retirement and the reusable offline cleanup command are
recorded above. Actual production cleanup still requires an approved candidate batch.

## FW-015 storage visibility (2026-09-30)

Delivered prefix-scoped metadata inventory, forced-RLS Workspace summaries,
platform review classifications and dated usage/category displays. All 37 focused
tests, fictional desktop/mobile review, 22 production page checks and 16 source
hashes passed. The first scan found 29,770 objects / 880,056,600 bytes, all referenced
within the production application prefix. No deletion, quarantine or billing was
implemented. Broader cleanup remains future work; see [Status](../STATUS.md) and
[storage guide](../flows/storage-usage.md).

## FW-010 guided suspension/restoration (2026-09-29)

Deployed reasoned suspend/restore review screens, canonical restoration access
preview and lifecycle history. Existing authority, lifecycle/audit service and
commercial policy are retained. Signed, expiring confirmation prevents stale or
replayed actions. Thirty-seven focused tests, desktop/mobile review and 15
restricted read-only production renders passed. Server-only backup and rollback
artifacts are recorded in [Status](../STATUS.md). See the
[operator guide](../flows/platform-console.md) for use. Ownership recovery,
deletion and delegated platform roles remain separate work.

## FW-010 first platform console increment (2026-09-29)

Deployed read-only overview, searchable/paginated Workspace directory, current
access and invitation detail tabs, links to existing management workflows and an
operator guide. Sixteen focused tests, desktop/mobile review and restricted
production checks passed. Existing authority, trial/mail settings and business
workflows are preserved. See [Status](../STATUS.md) and the
[console guide](../flows/platform-console.md). The broader FW-010 role/delegation
and new-action backlog is not complete.

## Architecture Cleanup

- Contact stale Girvi loan references were removed or moved behind selectors/facades.
- Contact summary logic was separated from the `Customer` model.
- DEA facade boundaries were clarified and import tests were added.
- Girvi facade was introduced for cross-app reads.
- Girvi dashboard metrics were moved to `GivenLoan` / `TakenLoan`.

## Setup And Posting Fixes

- Rates were exposed through visible navigation paths.
- Rate-source setup became discoverable.
- Rate forms were upgraded with crispy helpers.
- Girvi disbursal handles missing voucher type setup and customer account provisioning through DEA facade helpers.

## Historical Implementation Phases

Archived completed phase notes:

- [Multi-tenant completed phases](../archive/multi-tenant/completed-phases/)
- [Root implementation reports](../archive/root/)
- [Girvi migration/refactor reports](../archive/girvi/)
- [DEA voucher/payment reports](../archive/dea/)
