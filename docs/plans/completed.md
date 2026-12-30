---
status: active
owner: project
updated: 2026-12-30
tags: [plans, completed]
related: [../STATUS.md, ../archive/]
---

# Completed Work

Dated entries record their own delivery checkpoint. Current production versus
merged/unreleased work is reconciled in [Status](../STATUS.md) and the
[current register](future-work.md#current-review-24-october-2026).

## Phase 1A release checkpoint

PR 88 merged and deployed at 6e7c4f7c on 27 December 2026. The
[production receipt](../STATUS.md#phase-1a-production-release---27-december-2026)
records the checks, backup exception and read-only measurements.
Actual end-to-end browser latency remains unmeasured.

### Included

- Keep the tested GET-only ticket lookup from 539b46b5. Saving reads fresh
  references under the existing allocation rules.
- Compact the direct New Loan header and item layout. Provide explicit
  mobile keypad hints, jump links and an estimated payout copied from
  the server's review. Clear it on changed amounts. The final button
  identifies that saving also records the payout.
- Consolidate the 214cfd83 and 4950c8cd incident and deployment records.
  Keep their original refs. No migration or worker, schedule, backup
  policy or capacity changes.

### Checks for owner review

All 127 focused PostgreSQL and Chromium tests passed, including
ticket allocation under contention, ordinary and chronological issue and
release, payout review and form validation. The combined run passed 126.
The mocked photo cleanup test passed separately after restoring logging
for its log assertion. The offline browser case
(`scripts.check_new_loan_counter.NewLoanCounter.test_counter`) uses
fictional Django fixtures and replayed responses. At 1365, 1024 and 390 px
the Save button moved up 282, 166 and 115 px respectively in the same
fixture. Error links focused the relevant field, editing principal
removed the stale payout review, and unsaved-change protection remained
active. These checks do not measure live page speed or replace CI.

Deferred production risks, findings and recommendations are tracked in
[Phase 1A future work](future-work.md#phase-1a-follow-up).

## Phase 1A pawnlending

On 22 December 2026 the owner accepted the deployed application at
`1a386950` as functionally closed and operationally stable at current
capacity. [Status](../STATUS.md) records recovery checks, backup rotation
and timer verification. A smaller server requires a separate decision.
See the [deferred reviews](future-work.md#phase-1a-follow-up).

## Verified operational optimization and shared 4 GB resize (2026-11-15)

Receipt isolation and the versioned atomic single-lock hourly backup pipeline
are installed and pass real supervised/natural cycles. Fifty-nine old snapshots
are preserved in encrypted verified R2 archives before exact redundant-copy expiry;
eleven separately approved runtime duplicates also expire with exact remote-byte
proof. Available disk increases to 17.67 GiB without losing restore points.
The explicitly approved same-instance cold resize changes $43 G7 Dedicated to
$24 shared 4 GB/two CPUs/80 GB base compute, with no disk resizing or application/
schema release. Fresh quiesced/local-key and post-boot backup checks, restricted
role, unchanged DB/migrations/mounts, public/static and restored timer checks pass.
The natural post-resize hourly backup completes in 142 seconds; concurrent-job
samples retain at least 2.31 GiB available RAM and under 0.5% CPU steal.
Daytime capacity and smaller-plan eligibility are separate future acceptance.
See the [assessment](../implementation/development-deployment-efficiency-20261115.md)
and [ongoing development/release flow](../flows/development-to-production.md).
Local tooling/documentation commits are retained without push or hosted CI.

## Integrated six-migration production release (2026-10-26)

The owner approves deployment. The subscription journey and earlier lifecycle/
density/staff work are live at **07:07 IST** on image `8d14e684b714`, following
an 8-minute-50-second maintenance pause. All six migrations apply through the
owner-only role. Three running and four scheduled-mail readers are compatible;
seven timers resume. Recovery/backup acceptance, 89 canonical-table fingerprints,
15 financial samples, 40 restricted read-only pages and public/static checks pass.
The dated JCL sender is rebound and validated without dispatch, preserving pairing,
credential/version and cap. Identity features remain off; no customer correction
or billing/provider transaction is used as a smoke test. See the
[deployment record](../implementation/integrated-release-deployment-20261026.md).

## Reviewed checkpoint integration and release preparation (2026-10-26)

[PR 20](https://github.com/rajeshr188/rokkad/pull/20) merges as `3f32c80d` after all
eleven required final-head CI checks pass. Local/remote main advance while the
original branch/snapshot and other dirty worktrees remain preserved. A complete
source-bound release image and separate static volume are staged; restricted
read-only schema checks see exactly six pending migrations, with identity features
off. The [release packet](../implementation/integrated-release-preparation-20261026.md)
records the expanded scope, changed production baseline and dated sender binding.
Preparation applies no migration and switches no live reader. Deployment needs
separate approval; paid identity and customer corrections remain outside it.

## Bounded JCL WhatsApp setup activation (2026-10-26)

The owner approves resumption/deployment. The tested pairing/queue overlay and
separate restricted sender/timer are deployed, with validated replacement-token
custody/recovery and genuine JCL pairing/setup-only consent at revision 9. Exact
image recovery and full pre/post backups pass after stale image acceptance is
repaired. The allowance is only 26 October 09:00–18:00 IST, one first attempt /
INR 10 after a fresh owner-confirmed JCL request. No source/message is created by
activation; actual queue delivery and any wider rollout remain future acceptance.
See the [activation record](../implementation/whatsapp-setup-activation-20261026.md).

## First live monthly payment and routine receipts (2026-10-25)

JSK's first INR 1,499 capture/webhooks/invoice/cycle and six-seat paid access are
verified through 24 November 00:00 IST. The paid-access display fix is deployed;
the first approved receipt is delivered once with SES feedback. Public monthly
billing and routine receipts are approved and activated at 10:43 IST. Actual
renewal/failure/settlement remains open; the new subscription-journey presentation
is a separate unreleased local candidate. See the
[pilot record](monthly-billing-pilot.md).

## JCL WhatsApp delivery, setup link and STOP pilot (2026-10-25)

The fresh attended JCL pilot passes phone delivery/read, setup-link opening and
authenticated STOP/suppression. A genuine subsequent re-enrollment restores only
setup opt-in. Journal/latest-receipt custody is sequence 4. Earlier failed
attempts and consumed allowances remain. The next pairing/queue candidate is
explicitly held staged, with no new dated window or sending authority. See the
[accepted pilot](whatsapp-launch-completion-20261024.md) and
[held candidate](../implementation/whatsapp-setup-rollout-20261025.md).

## Approved redundant unpacked recovery cleanup (2026-10-24)

The owner reviews the historical rehearsal folders and explicitly approves their
removal. Fresh full-byte local/R2 archive and complete file/use checks pass.
Only the unpacked `baseline/` and `hosted/` copies are deleted: about 2.09 GiB
reclaimed. All five recovery objects remain on the server and in R2, with parent
records unchanged. Independent verification confirms retained hashes, unchanged
readers/timers, HTTPS success and backup health **OK** at **9.58 GiB free**.
This completes the selected FW-023 headroom slice; wider growth/alert choices are
future work. No deployment, retention change or customer action occurs. See the
[execution and acceptance](../implementation/redundant-recovery-copies-review-20261024.md).

## Recovered mail-watchdog incident (2026-10-24)

The original 15 October feedback startup timeout and subsequent recovery are
reviewed; current workers and the restricted read-only queue are healthy. Original
alert/journal evidence is preserved, only that recovered alert is archived, and
the existing health service reports no flags with its external heartbeat sent.
Independent verification passes. Configuration, sending scope, reviewed-event
baseline and live readers/timers remain unchanged; no customer message is sent.
Capacity investigation is also complete, with the remaining headroom warning and
remediation boundary tracked under FW-023. See the
[operational outcome](../implementation/backup-mail-operations-review-20261024.md).

## Loan-list Active default and performance follow-ups (2026-10-23)

PRs 13/14 are merged and their releases accepted. Current production source
`5ec176e2` includes Active default, validated historical matching, blocking-only
setup readiness and batched balance evidence. Three readers/four scheduled image
bindings, six timers, exact-source checks, financial parity, recovery and pre/post
backups pass at release; a 24 October read-only observation confirms the three
live readers still use that source. Remaining residual measurements belong to
FW-022/FW-030, not a repeat implementation. See the
[release record](../implementation/loan-list-production-release-20261023.md).

## WhatsApp receive-only privacy/recovery release (2026-10-22)

PR 12 and its receive-only release are accepted. The subsequent explicitly
approved attended journal custody procedure is adopted, but the one JCL setup
attempt fails with Meta 131042 and remains consumed. The receive-only software
rollout is complete; actual outbound delivery/read/STOP and another dated pilot remain
FW-011 acceptance work. See the [code release](../implementation/whatsapp-receive-only-release-20261022.md)
and [actual pilot outcome](../implementation/whatsapp-jcl-live-pilot-20261022.md).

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

- [Multi-tenant completed phases at the PR #76 baseline](https://github.com/rajeshr188/rokkad/tree/d9916f3902be4d279c909edf1ef076ec078c56d9/docs/archive/multi-tenant/completed-phases)
- [Root implementation reports](../archive/root/)
- [Girvi migration/refactor reports](../archive/girvi/)
- [DEA voucher/payment reports](../archive/dea/)
