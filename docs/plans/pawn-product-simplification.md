---
status: active
owner: project
updated: 2026-12-31
tags: [plans, loans, usability, simplification]
---

# Pawn product simplification

This plan preserves the engineering sequence and evidence for each milestone.
See [Status](../STATUS.md) for the latest deployment and the
[release checklist](active.md#release-checklist) for outstanding checks.

## Lending configuration update on 28 December

[Saved repayment terms](../adr/2026-12-28-legacy-repayment-terms.md) supersede
the catalogue and seeding assumptions below. Lending rules govern current
entry. Historical schedules retain source identities for legacy entry and
exchange. Existing agreements retain their own servicing inputs.

## Phase 1 business ownership

[DP1 and DP2](../adr/2026-12-21-business-data-ownership.md) share a single
integration gate. The workbook covers A04?A06 entry and ordinary exports.
The owner copy covers business setup, saved agreements, retained exceptions,
private evidence, vault and register continuity. Keep infrastructure recovery
separate. Defer adapters and retirement of active legacy consumers.

| Acceptance | Local evidence |
| --- | --- |
| Flexible Excel entry, review and repeat protection | [Workbook tests](../../apps/tenant_apps/data_portability/tests/test_simple_business_data.py) |
| Same-owner Cloud transfer and isolation | [Owner copy tests](../../apps/tenant_apps/data_portability/tests/test_owner_copy.py) exercise HTTP, restricted worker, expired trial, duplicate and changed destination, tampering, late failure and cleanup. |
| Financial and physical continuity | Same suite checks product-free partial payment, resumed servicing, correction, void, historical opening debt, missing archive facts, release, renewal, vault observations, saved ticket PDFs and reviewed reservations. |
| Release limits | No claim of live dataset, browser/device, every legacy profile or 1 GiB host performance. Production deployment needs separate approval. |

This is the active roadmap for turning the accepted pawn MVP into a product
an owner can set up and run with minimal training. The [completed MVP roadmap](../rokkad-mvp-unified-goal.md)
holds the earlier acceptance evidence. The [current-state architecture](../adr/2026-11-21-current-state-lending-architecture.md)
and [lending defaults](../adr/2026-11-27-current-pawn-lending-defaults.md)
remain the design contracts.

## Phase 1 product completion and pilot readiness

The owner accepted M1A through M5 as implementation checkpoints. The
[closure ledger](consolidation-closure-20261221.md) and
[requirements map](cloud-scope-assessment-20261221.md) retain detailed evidence.
[PR #79](https://github.com/rajeshr188/rokkad/pull/79) merged into main at
`5bff2af5`, with the same tree as [green 750de36d](https://github.com/rajeshr188/rokkad/actions/runs/50693893113).
[Automatic main checks](https://github.com/rajeshr188/rokkad/actions/runs/50696029936)
passed at 5bff2af5 in 22m29s with 5,093 Django executions. This evidence
covers the integrated baseline only.
The corrected revision supersedes 1bd2483b. Earlier hosted failures remain
in the closure ledger. Publication and register activation remain separate.

### Pilot acceptance matrix

**Historical entry failed at `7a500aaf`.** The F12 workbook evidence below covers
import and dated reporting. Direct historical entry failed in
[`test_historical_entry_and_selected_release_on_desktop`](../../django_project/browser_acceptance.py#L624).
The repaired scenario removes a second item, leaves the original rules
unavailable and preserves the original principal of 500 and payout of 480.
Accepted principal starts at 320. A receipt for 100 leaves 220. Combined
with a second loan of 500, the selected release collects 720. Check ticket,
Form H, individual receipts, closure and returned custody. These are
synthetic amounts. The corrected five-case Chromium group passed on a
fresh test database. The separate local populated 0134 to 0137 upgrade
and synthetic dump, restore and media verification passed. The earlier
representative recovery result covers only 0135 and 0136.

| Requirement | Verified evidence | Remaining gate |
|---|---|---|
| F01 A04-06 | Mixed legacy and chronological writers serialize licence-wide claims. Sibling race, retained cutoff, cross-licence reuse and date correction passed. | Reconcile each real register, including reservations and aliases. |
| F06 A16-19 | Representative restore through 0136, restricted reads and second restore passed. | Closed. Refresh checkpoint before any authorized cutover. |
| F04/F12 A26-31 | [Workbook fixture](../../apps/tenant_apps/data_portability/tests/test_simple_business_data.py) with 8 g known gold plus one item with unknown gross, net and purity. Jan 10 opening 40,000 + issues 50,000 - collections of principal 5,000 = closing 85,000 (65,000/20,000). Interest received 500. Net money movement -44,500. Jan 11 one return, three held, 100 g silver. Jan 12 late entry, no payout that day. Jan 13 verified correction restates opening to 38,000 and closing to 83,000 with unchanged receipts. | Two actual import passes, duplicate retry refusal, licence and date filters, metal and exact ticket search, pledge books, payment and handover with unknowns and native restore exercised. Maturity examples use supplied dates at the report boundary. The workbook cannot represent arbitrary due dates independently of whole-month tenure. |
| W02 R04 F05 | [Statement](../../apps/tenant_apps/loans/selectors/reports.py) identifies receipts, voids, auction allocations and corrections by licence and series. CSV, XLSX and PDF exercised. Same-name Parties remain separate. Correction tests preserve old PDF bytes. | Owner checks duplicate cases, actual payment allocations and corrected copies against originals. |
| W04-07 F03 F13 | Existing charges retained. [Pickup review](../../apps/tenant_apps/loans/services/release_batches.py) resumes a bookmarked selection from recorded evidence after sign-in. One returned, one paid and held, one blocked. Refresh creates no money or handover. Supported top-up retry passed. | No automatic settlement on resume. F13 signed form and recovery passed. Separate interest receipt 1,000, principal carried 40,000, successor 40,000, zero principal receipt, payout or handover. Check renewal rules and documents per licence before live use. |
| W08 F14 A29/A34 | Duplicate observation, missing and unexpected packets checked. Known gross and net totals and unknown counts by metal. | Inspect discrepancies and test label media, reprint and scanner on site. |
| R05 F15 A36-37 | Weighted 70% to 87.5% shock, 5,000-row ranking, stale/missing exclusions and strict threshold. Two same-name borrowers split 60,000/30,000. Separate band test uses supplied balances 2 and 35 days late, unknown date and zero due. [Period yield](../../apps/tenant_apps/loans/selectors/owner_reports.py) 1,000 on average daily closing principal 100,000 gives 1% for the period. Zero or insufficient evidence withholds the figure. | Yield is limited to reconcilable current histories. Check representative mixed histories and actual workload. No annualization or contractual change. |
| W09-10 F16 A35/A38 | Synthetic permissions, notices, dispatch and document checks. | Confirm recipients, delivery evidence, exceptional outcomes and approved statutory wording with qualified reviewers. No live sends. |

At `44a75825`, the final F12/F13 and reporting group passed 60 tests.
Four desktop and mobile Chromium setup and counter journeys passed in
149.6 seconds. The populated 0134 to 0135 to 0136 test compared loans, collateral, versions
and counters and verified both nullable columns. SQL review showed only
two DROP NOT NULL operations. No migration drift. No prior loan was updated.
Separate local groups passed 103 recovery, authorization, RLS, valuation
and custody checks, 108 renewal, reporting and document checks, 72 workbook,
release and document checks, and 66 directory and correction checks.
Groups overlap. An earlier command named the nonexistent test_ticket_documents
module. The corrected groups used documents, imported_ticket_preview and
ticket_autofit. Initial failures also caught a missing model import, a cash
display precision assertion and unhandled missing native measurements.
Focused reruns passed after correction.

F12 uses January 10 and 12 as separate recording dates. A repeated admission
failed without adding a fifth loan. The paid packet stayed held until January
11. The unmeasured item was paid on January 14, returned January 15 and
restored without either measurement. A separate selector test used the
supplied January 8 and 12 maturities and unknown date. Those inputs were
not written into the real agreement fields. F13 used separate issue and
renewal dates. The signed counter form, retry and restore retained one
interest receipt and linked successor. The old principal closed through
refinancing. No physical return was posted. No partial-payment rule changed.

At `80461dda`, 223 local Django tests passed in 471.788 s on PostgreSQL
with a retained test schema. This includes current-state origination,
reporting, exports, business workbook exchange, inventory, access and RLS.
A branch push alone does not run hosted CI. Require a green exact-head PR before integration.

Local PostgreSQL groups on the pilot work overlap. Inventory 14, release
and corrections 107, history and renewals 85, stock and notices 78,
reports 73, pledge activity and auction 69, portfolio and pickup 21,
numbering 7. Four Chromium setup and counter journeys passed on desktop
and mobile during development. These are synthetic checks. No physical
printer, scanner, real delivery or user acceptance is implied.

### Recovery acceptance

Closed. On the authorized isolated copy, the pre-upgrade restore, owner-only
0135 and 0136 migrations and fresh post-upgrade restore passed. All business
rows and sequence positions, scoped reads, payment and custody inventories,
active payoff outcomes including manual reviews, and private-media hashes
matched. Retain migration, isolation, recovery-pair and historical agreement
regressions. Operational receipts and register-level findings stay private.
This does not authorize a deployment or numbering cutover.

### Small-host operating limits

Use a prebuilt, revision-pinned image. For the 1 GB trial set
`WEB_CONCURRENCY=1` in the runtime env file. The image default remains two.
Run migrations separately. Stagger backups and heavy reports. Keep matched
encrypted database and media recovery pairs off-host and verify receipts
before any retention cleanup. A database dump alone cannot recover media.

On the isolated host, PostgreSQL 16 used a 330 MiB container limit, 64 MiB
shared buffers, 2 MiB work memory, 32 MiB maintenance work memory, 20
connections and no parallel gather. Confirm the full connection budget
before reusing this configuration. A two-worker preload trial lost a
Gunicorn process at a 390 MiB application limit despite successful HTTP
redirects. One synchronous worker passed at that limit with a separate
read-only calculation process in the same container. Check worker restarts,
kernel OOM counters, free space and response times together.

The source trial used a temporary image build with copied wheels, isolated
Unix database sockets and application settings for offline testing. HTTP
probes covered login redirects only. Vault and payoff workloads called
Django directly. The final source overlay included the vault changes at
`f1bd0e84`. The runtime environment switch came later. The release image passed a separate synthetic authenticated payment and
PDF smoke check. Sustained load on a smaller server remains a pilot task.

### Phase 1 completion

The [production pilot](../archive/context/2026-12-31/STATUS.md#phase-1-production-pilot) ran the verified
`b86a49aa` image. Main checks, the exact-image synthetic counter check,
paired checkpoint verification and migration reconciliation passed.
[Eligible registers were activated separately](../archive/context/2026-12-31/STATUS.md#forward-only-ticket-activation).
Physical devices, the actual vault count,
historical exceptions and any capacity change remain pilot work.

| Requirement | Implementation and evidence | Remaining gate |
|---|---|---|
| Routine corrections | Single save, optional edit note, actor and before/after history. Keep stale and conflicting edits atomic. | Check ticket reprints and supported counter paths. |
| Vault reconciliation | Verified paid and held versus returned in F13. Paged physical counts, ticket lookup, unplaced stock and discrepancy review passed. F14 spans multiple insert batches. Changed custody disables the original location shortcut. | Verify actual label and scanner hardware. |
| Small-host operation | Isolated 1 CPU, 1 GB, 25 GB restore, migrations, media verification, encrypted database dump and restricted vault and payoff reads passed with swap disabled. | Keep existing production capacity. Verify sustained authenticated load before any later downgrade. |
| Regression cost | One class fixture replaces 26 identical collateral setups. Normal and reversed runs passed. Separate moved-custody case added. | Preserve privileged and restricted role checks, concurrency, failure and restore tests. |

### Rehearsal and owner acceptance

Use isolated copies only. Keep identifiers and detailed reconciliation
outside Git. The existing [retirement inventory](consolidation-closure-20261221.md#retirement-and-release-gates-in-priority-order)
still applies to historical catalogues, dated policy and schedule evidence,
migration mappings, legacy counters, reprints and recovery readers.

1. Obtain named source, private-media scope, isolated destination, retention
   and access authorization. Disable external dispatch, workers and production
   credentials. Verify snapshot hashes and matching recovery code before use.
   Verify each restored pair with `scripts/verify_pawn_recovery_pair.py`
   against the separately retained receipt and restored file references.
2. Record per-workspace counts and hashes before and after migration and
   recovery. Compare saved terms, balances, receipts, reversals, documents,
   media, custody, aliases and counters. Record elapsed and blocked time
   separately, plus restricted-role denial. Stop on any unexplained delta.
   Run `check_loan_release_inventory --workspace-id ID --cohorts-only`
   on a compatible copy and compare to contract, opening, checkpoint and
   document inventories. Counts overlap. Preserve pre-upgrade rollback
   media. After product-free writes use forward-compatible recovery.
3. Inventory printed identities per licence and chronology per register.
   Record conflicts, historical aliases, reservations, skipped slots, dates,
   proposed first governed ticket and evidence owner. Keep unresolved books
   closed to activation. Refresh the review after any intervening write.
   Use `check_pawn_series_chronology --workspace-id ID --by-series`.
   The counter is a stored value, not a proposed ticket. Additional claims
   exclude identical issued strings after normalization and can include
   shared unassigned evidence. Never sum them as unique loans or infer
   duplicate resolution. Review the source claims and paper books.
4. The owner permits unknown historical net weight and purity independently.
   Never substitute gross, zero or inferred purity. Verify applicable
   refinancing terms and disclosure requirements for each licence. Document
   actual interest, principal and custody. Keep agreed calculations. Review
   partial-payment charging examples prospectively before any change.
   Require approved statutory wording, actual labels and scanner results,
   print originals and corrected copies and verify cancellation history.
5. Require separate cutover and per-register activation authority. Retain
   the historical readers listed in the closure ledger.

## Continuous consolidation - engineering history

The [test consolidation gate](consolidation-closure-20261221.md#test-consolidation-and-verification-cost)
belongs to M1-M5 closure. Compare hosted costs at the same integration gate,
preserve the full suite and use targeted local checks between gates.

Use work/pawn-product-independence, one checkout and one local commit per
verified checkpoint. M1A is retained at 2bb3d570 on PR #79 against 9e4bcb1b.
Its hosted run applies only to that revision. Compare
origin/main and the merge base at each significant boundary. Review changes
to shared files before bringing main forward by normal merge. Keep recovery
checkouts, unpublished work and local commits until a verified remote checkpoint.

The [workflow](../../.github/workflows/workspace-checks.yml) selects suites
with [ci_changes.py](../../scripts/ci_changes.py). Ready PR synchronizations
start checks. This task branch alone has no push trigger. Main pushes run
checks. Documentation-only and narrow UI selection already exist. Preserve
the conservative fallback, final result job, permissions and concurrency.
No workflow or protection changes. Run local focused and subsystem tests
per commit. Add restricted role, migration, financial, portability, browser
and concurrency tests early when those boundaries change. Batch pushes to
this PR at integration gates. Require review and green exact-revision checks,
then rehearse the representative database and private media before pilot approval. Release publication and deployment
remain separately authorized. A local commit is recoverable only locally.

- M1B replaces ordinary version selection with saved terms. See the
  [decision](../adr/2026-12-21-current-pawn-saved-terms.md).
- M1C retirement inventory. Remove the unused automatic chooser and new
  current Workspace catalogue seeding. Keep legacy product administration,
  draft validation, scheduled obligations, older package readers, mappings
  and version-backed reprints while those callers exist.
- Follow handover stages S2 through S5 for M2 settings, M3 chronology
  rehearsal, M4 financial and report parity, M5 exchange and operations.
  Physical book checks, charging changes and live activation remain gated.

### M1C local evidence

27 PostgreSQL checks passed including both setup modes, role isolation,
catalogue administration, copying terms and desktop/mobile first-time issue.
Both Workspace creation paths skip product writes for current lending.
No existing rows are removed. A switch back to legacy entry on an empty
catalogue requires legacy setup. Retain the seed command and admin routes
for those workspaces. Keep mapping and schedule readers until an authorized
cohort inventory and restore comparison show they are unused.

### M2 local evidence

62 tests passed including four Chromium journeys, entry layout, routine
entry and guidance. One settings resolution supplies both tenure and rate
guidance on entry change for current, earlier-date and legacy modes.
Review and write still resolve again. No settings are cached across forms.
The corrected concurrency and migration batch also passed all 16 tests,
covering the nine fixture failures from the earlier 118-test run.

### M3 local evidence

13 local checks passed for register bounds, dates, two competing sibling
registers, independent licence issue and renewal, same-register concurrency
and a synthetic forward cutoff. The first separate-licence fixture supplied
the wrong licence for its archive check and was corrected. See the
[decision](../adr/2026-11-27-pawn-series-chronology.md).
No backfill or activation. Existing same-number evidence remains valid.
Before rollout reconcile all books, unassigned aliases and import writers,
measure preview on large books and rehearse recovery on an authorized copy.
The database retains the old per-register constraints.

### M4 local evidence

69 PostgreSQL and deterministic checks passed including standalone versus
consolidated position after a 100 principal receipt on 500, no product SQL,
pre-balance dates unavailable, legacy projections, interest, payments and
owner reports. No change to charging or payoff rules. F03's proposed
original-principal convention remains illustrative. Production cohort
parity and full fixture sign-off remain outstanding.

### Integration gate

The [closure assessment](consolidation-closure-20261221.md) supersedes
the checkpoint-only evidence below. Batch one update to PR #79. Review
the actual candidate SHA, outstanding acceptance gaps and remote checks.
No merge, deployment or production activation is authorized by this gate.

### M5 local evidence

82 monitoring and Business Data tests and 49 dashboard, overview and
isolation tests passed locally. No product SQL for portfolio and summary.
Unusable assessments stay out of totals. Removed the unused product filter
and replaced the dashboard product breakdown with licence and register.
Ruff and Black passed across the branch. No hosted rerun or live activity.

These are scoped implementation checkpoints. Before a release candidate,
verify all writers and imported aliases against the licence rule, compare
frozen cohort money and documents, rehearse migration and paired media
restore, and complete outstanding F01-F16 evidence including live-rate
ranking, physical verification and owner-dependent legal decisions.
Keep the new charging convention and operational deployment reconciliation
separate. The last remote check found main unchanged at 9e4bcb1b.

### M1B local evidence

Migration 0135 applied on disposable PostgreSQL 16 with no model drift.
Overlapping runs passed 60 current-origin tests, 43 workbook tests and
six operator/browser journeys. The strengthened saved-key check passed
a fresh 49-test migration, agreement, renewal, exchange and operator batch.
The issue probe found no product-version SQL. Legacy concurrency fixtures
initially supplied the single-payment version for current issuance. The
corrected callers pass no product, while legacy drafts still supply theirs.
The earlier M1A hosted run 50677059570 failed in loan shards 2 and 3.
Numbering, draft submission and monitoring fixtures passed local reruns.
No hosted result for the subsequent local checkpoints.

## Starting baseline

On 29 November 2026 remote `main` resolved to `4e90e0f1`. The last
verified production release runs source `141bf44b` with Loans migration
`0131`. Its read-only checks covered JCL, JSK and Lakshmi. The eight active
registers kept their printed layouts and numbering. The isolated recovery
restored 48,015 loan records and the exact runtime was recovered separately.
[Release and recovery record](https://github.com/rajeshr188/rokkad/blob/d9916f3902be4d279c909edf1ef076ec078c56d9/docs/STATUS.md#pawn-mvp-closeout-28-november-2026)

Local source includes the closeout documentation at `5dbdf513` and the
tested bulk-release fix at `8d4116e1`. The fix remains a separate release
checkpoint. This work uses one branch in the primary checkout. Three
pre-existing local edits and the separate release recovery checkout are
retained.

Tracked inventory at the starting revision counted 1,363 files under
`docs/`, including 293 ADR files, 377 implementation files and 287 archive
files. Loans has 872 tracked files and 476 Python files outside tests and
migrations. There are 220 loan HTML templates and 134 migration scripts
plus package initialization. Counts indicate where to investigate.

| Classification | Current responsibility and evidence to check |
| --- | --- |
| Retain | Workspace RLS and authorization, licence/register identities, saved agreements, current balances, actual payments and custody, issued documents and recovery. |
| Simplify | First-time setup, counter entry, statutory work and operator-facing labels. Compare desktop and mobile journeys with realistic records. |
| Consolidate | Settings and quote resolution, ordinary correction entry points, portfolio calculations and workbook paths. Trace callers and reconcile outputs before replacing a duplicate. |
| Complete | Statutory operating procedures and supported outputs, ordinary payment/release corrections, and safe cancellation. Confirm legal or physical dependencies explicitly. |
| Migrate | Legacy numbered registers and remaining dated lending defaults one scope at a time. Compare dates, issued references, terms, publication and recovery on approved copies before activating. |
| Retire | Verified unused routes, writers, settings, dependencies and stale guidance after checking dynamic dispatch, migration and recovery responsibilities. |
| Defer | Irreversible retirement with outstanding dependencies, and prospective charging changes awaiting applicable instruments and qualified review. |

## Architectural consolidation baseline (1 December 2026)

The owner selected architectural consolidation and repository simplification
as the continuation of this roadmap. Work proceeds on
`work/architectural-consolidation-20261201` from local checkpoint `26d75854`.
Fresh remote comparison found the checkpoint five commits ahead of
`origin/main` at `8ed35099`, with no remote commits missing. Production still
serves verified source `dc632677`; the Chennai Nanode is a restored rehearsal
and has not accepted public traffic. A production cutover is not part of this
consolidation branch.

### Tracked footprint at the reporting checkpoint

Git tree counts use the same paths for the baseline and the candidate.

| Measure | Local baseline `26d75854` | GitHub base `8ed35099` | Review `0474d2b9` |
| --- | ---: | ---: | ---: |
| Files under `docs/` | 1,368 | 1,366 | 1,366 |
| Files under `apps/tenant_apps/loans/` | 881 | 881 | 882 |
| Loans Python files outside `tests/` and `migrations/` | 483 | 483 | 483 |
| HTML files under `templates/loans/` | 236 | 236 | 236 |
| Loans migration Python files including `__init__.py` | 137 | 137 | 137 |
| Loans source files referencing `current_state_lending_enabled` | 25 | 25 | 22 |

The sole added Loans file is the current lending settings validation test.
The review diff under `apps/` and `templates/` adds 4,889 lines and removes
1,733 across 98 files, including tests. Python dependency manifests and lockfiles
have no diff against the GitHub base. Three fewer Loans source files reference
the rollout helper. The remaining callers and net source growth keep the
maintainability score at its previous level.

### Candidate schema verification

The `9e94178a` consolidation candidate has no migration-file changes relative
to cached `origin/main`. Django's migration dry run found no pending model
changes. This supports reviewing the application changes independently of later
schema retirement. Retiring legacy tables, indexes or fields still requires a
production-shaped dependency review and verified database and private-media
recovery evidence.

### Follow-up source footprint

The local retirement candidate `f567abd9` is 17 commits ahead of the verified
main merge `9410fd67`. Git reports 675 lines added and 779 removed across
30 runtime files. The test changes add 607 net lines in 16 files. Two
benchmark scripts add 136 net lines and 12 documentation files add 202 net
lines. The branch has no migration or Python dependency changes. These
counts measure the branch diff. The retained register, policy and recovery
requirements still determine when their compatibility code can retire.

These counts use committed Git trees and the same paths at every revision.
Loans runtime Python excludes `tests/` and `migrations/`. The rollout count
is the number of runtime Python files containing `current_state_lending_enabled`.

| Measure | Starting GitHub base `8ed35099` | Follow-up base `cddee020` | Draft candidate `e1011e11` |
| --- | ---: | ---: | ---: |
| Tracked files under `docs/` | 1,366 | 1,367 | 1,367 |
| Tracked files under `apps/tenant_apps/loans/` | 881 | 883 | 885 |
| Loans runtime Python files | 483 | 483 | 485 |
| Loans templates | 236 | 236 | 237 |
| Loans migration Python files | 137 | 138 | 138 |
| Loans runtime files referencing the rollout switch | 25 | 22 | 19 |
| Agent memory lines | 316 | 324 | 110 |

Against `cddee020`, `e1011e11` adds 1,860 and removes 1,523 Loans runtime
lines, for a net increase of 337. The earlier net counts were 352 at
`925da00b` and 250 at `e3e8e84d`.
The follow-up added shared money parsing, lending rule fields, a
current-defaults comparison command and a Workspace-wide pledge-book snapshot
service. It removed the Loans views and borrower-correction re-export modules.
The portfolio and risk-alert notice routes and Loan Health use the shared
loan-level rule in place of their direct rollout checks. Python dependency
manifests and locks match both baselines. No follow-up migration files changed.
The `e1011e11` local PostgreSQL fixture had no pending migrations or model
changes. The remaining ordinary compatibility paths leave both
assessment scores at 5/10.

The cleanup at `e0ae9d13` removed direct dependencies and repeated reads
from origination, release and renewal. Compared with merged `9410fd67`,
the Git trees each have 485 Loans runtime Python files, 237 Loans HTML
templates and 19 runtime files that reference the rollout helper. The
removed calls and query counts are in the [December record](../archive/context/2026-12-31/STATUS.md#consolidation-follow-up).
Those results establish a simpler path within the workflows and leave the
remaining rollout and repository footprint checks open.

### Candidate acceptance gaps

| Requirement | Verified evidence | Remaining acceptance |
| --- | --- | --- |
| Ordinary lending, servicing and corrections | Current-state HTTP regressions cover issuance, payment, bulk closing, renewal, cancellation and reversals. The switch-disabled tests verify record-selected servicing. | Review remaining legacy writers and establish which Workspace defaults can enter current setup without a rollout switch. |
| Numbers, settings and financial terms | Chronology tests cover issue, earlier date correction and renewal. Converted scopes resolve current settings without dated-policy queries, and prior agreements retain their terms. The 3 December read-only preview found JCL LINODE-11 eligible at that checkpoint. | Refresh the pilot preview, compare the latest paper ticket and reserved numbers, and review the exact digest before any separately authorized activation. Record the source findings for the seven flagged registers and verify effective settings across real unconverted scopes. |
| Reports, monitoring and documents | Current balances feed borrower statements. Daily activity, cash reports, saved risk and live rate impact have local regressions. Desktop and mobile Chromium counter journeys and synthetic monthly report measurements passed on the candidate. The owner confirmed satisfactory paper-book, physical print, statutory, counter and calculation checks on 2 December. | Retain the underlying per-register findings, print settings, qualified review record and walkthrough measurements where required. Verify performance with representative operating workloads. |
| Data exchange and recovery | Workbook tests cover import, export and occupied-Workspace refusal. The matched production JCL pilot verified 13,083 restored private-media files and 987 saved document hashes. A read-only Nanode audit confirmed encrypted R2 completion at `20261203T053020Z` and `20261203T080005Z`. Both operational checkpoint prefixes lacked a separate private-media archive. | Locate and verify a matching private-media archive and receipt held elsewhere, or capture a new coordinated pair. Independently restore the database and private media for the intended recovery scope and verify the protected receipt. |
| Repository and migration footprint | The tracked inventory compares equivalent paths. Ruff, Black, documentation and migration checks have passed on local candidate revisions. | Finish dependency-led legacy retirement and consolidate the active documentation after the supported compatibility paths are settled. |
| Integration | Focused and combined PostgreSQL runs passed on identified local revisions. | Review the candidate diff, then verify the selected hosted jobs on the exact revision before integration. |

### Draft review assessment

The [canonical operation map](#canonical-operation-map) and
[Monitoring sources](#monitoring-read-and-refresh-responsibilities) identify
the owning calculation, servicing, reporting and worker paths. The
[retirement inventory](#dependency-led-implementation-inventory) records
completed removals, while the [rollout inventory](#rollout-switch-dependencies)
and [numbering dependencies](#numbering-dependencies-to-retire-after-register-conversion)
state where earlier agreements, records or unconverted registers still need
compatibility. The footprint above provides the comparative source and
dependency counts and retains both assessment scores at 5/10.

The [accepted financial read contract](../domain/pawn-loan-financial-read-models.md)
and [current defaults decision](../adr/2026-11-27-current-pawn-lending-defaults.md)
explain the shared financial, correction and setup paths. The
[production recovery evidence](#migration-and-paired-recovery),
[owner review](#review-record) and [commercial review](#commercial-readiness-assessment)
record data preservation and the remaining operational acceptance.
The pinned 3,376-test Loans run on `2bb347d8` ended without a final result.
The repeat against `eb4df561` passed all 334 changed-module and adjacent
checks across three isolated PostgreSQL batches. Its application source
matches `e1011e11`. All 76 JavaScript and 33 CI workflow checks also passed.
Hosted verification for the exact integration revision is pending. The
separately authorized numbering and production recovery exercises remain
open after those application checks.
The dated readers were compared on the same restored fictional register.
Lending terms and its metal rate selected the same saved rows at both
revisions. Total SQL statements for the pair fell from eight at `683eb630`
to six at `e1011e11` across ten runs per revision. This measures the query
cost of the policy read; sustained workloads remain a separate check.

### Dependency-led implementation inventory

#### Merged consolidation assessment (2 December 2026)

[PR #67](https://github.com/rajeshr188/rokkad/pull/67) merged into `main`
as `e9a3bceb`. The five unpublished operational recovery commits remain on
their local branch. The table below records the consolidated paths and the
evidence still needed for retirement.

- **Architecture and ordinary operations.** The operation map assigns
  current settings to the shared Workspace, licence and series resolver,
  and ordinary entry to current-state origination and chronological
  issuance. Accepted loan records select current servicing even with new
  issuance disabled.
- **Calculations, Monitoring and corrections.** Saved agreement terms and
  accepted balances carry through payoff, risk, reports and workbook
  exchange. Monitoring shares the valuation and balance inputs and keeps
  saved assessments for alerts and historical evidence. Contextual
  correction services preserve payment, custody and document history.
- **Retirement and footprint.** For accepted current loans the old borrower
  notice action is retired, and duplicate current settings checks now use
  the same resolver. The merge changed 102 files, adding 5,331 lines and
  removing 1,735 across code, tests and documentation. The measured Loans
  rollout references fell from 25 files to 22. The merge added no migration
  or Python dependency change. Historical compatibility remains where
  old agreements, incomplete imports, exact reprints and recovery need it.
- **Verification.** The full Loans suite passed 3,359 tests. Workspace
  isolation, desktop and mobile counter journeys, migration rehearsals and
  hosted Workspace RLS checks passed. The isolated retained-history report
  processed 10,000 rows in 13.640 seconds. The JCL paired restore verified
  13,083 files and 987 saved hashes.
- **Acceptance and remaining rollout.** The owner confirmed paper-book,
  print, statutory, counter and calculation checks. The sign-off does not
  establish that production registers were converted or that all current
  and dated settings were compared in unconverted scopes. The merge is
  not a production deployment. Those limits and the remaining caller
  inventory keep repository maintainability and architectural simplicity
  at their existing 5/10 assessments.

| Classification | Current implementation | Dependency and next proof |
| --- | --- | --- |
| Retain | `current_state_origination`, `current_state_payments`, `current_state_closure`, `current_state_renewal`, current balance and custody records | These are the accepted ordinary writers. Reconcile their outputs with retained documents, cash reports, monitoring and workbook restore before renaming or combining modules. |
| Retain | `chronological_issuance`, `series_chronology` and the database ticket identity/uniqueness guards | They enforce editable suggestions and the number/date invariant. Seven production registers still require paper-book reconciliation before their old allocation dependencies can retire. |
| Retain | `current_lending_settings` with Workspace, licence and series field inheritance | It is the canonical source for converted scopes. Prove independent validation and compare every unconverted scope before removing the dated-policy fallback. |
| Consolidate | `current_state_payoff`, `pawn_economics`, collateral economics, accepted-balance and monitoring valuation readers | Map each calculation input and consumer, then remove duplicate adapters only after worked-example parity for mixed metals, repayments, payoff, reports and monitoring. |
| Consolidate | Current-state corrections, release corrections, cancellation, collateral correction and retained legacy correction entry points | Preserve actual payment/custody facts and concise before/after history. Inventory record cohorts and route ordinary current records to one contextual correction family before retiring a writer. |
| Migrate | Registers using `number_allocation`, `LoanNumberSequence`, reservations, starting/cutover fields or legacy allocation modes | Refresh production-shaped register conflicts, preserve every issued identity and date, and convert only reconciled registers. Other document sequences remain separate where required. |
| Migrate | Scopes resolved through `PawnLoanEconomicPolicy`, `PawnMetalInterestRatePolicy`, `PawnLoanFeePolicy`, `LoanProduct` or `LoanProductVersion` | Compare effective current values with saved agreements. Move current defaults first; retain only calculation profiles required by bound historical loans. |
| Temporarily retain | `current_state_rollout.current_state_lending_enabled` and its two environment settings | The default is still off and 25 non-test Loans modules branch on it, including access, setup, origination, servicing, auctions, notices, reports and management commands. Verify every supported Workspace and replace behavior branches with record-capability checks before deleting the rollout switch. |
| Temporarily retain | Opening, archive, closed-position, paper and recorded-history readers/importers | They preserve real historical cohorts, missing facts, issued documents and recovery. Narrow them behind named admission/read boundaries; do not let them select the new-loan writer. |
| Temporarily retain | Saved monitoring assessments, workers and invalidation | Live rate impact is fast only for the measured calculated-valuation cohort. Keep stored transitions and alerts while sharing valuation, balance, threshold, custody and rounding functions. |
| Simplify | Business setup, licence/register setup, Lending rules, fees and repayment catalogue presentation | Keep one owner journey. Remove duplicate forms only after earlier agreements and active product bindings no longer call them. |
| Retire after proof | Superseded ordinary origination, approval/disbursal, servicing and numbering writers | A name or test is not proof of use. Require no URL, form, command, dynamic dispatch, migration, restore or supported historical caller and a passing production-shaped reconciliation before removal. |

### Canonical operation map

A fresh read-only Nanode inventory found nine active loan registers and
zero chronological or forward-only activations. The original seven flagged
registers still show date-order or format exceptions. JCL LINODE-11 had no
exceptions across 885 numbered loans. JSK2 adds a distinct import cohort:
1,470 of 1,471 retained references do not match its present numbering format.
The chronological audit cannot establish date-order parity for references it
could not parse. JSK2 remains outside the pilot while its occupied paper
slots are unresolved. Any future review must preserve the existing register
and printed ticket identities.

The 3 December read-only preview accepted a proposed 4 December cutoff
for JCL LINODE-11 at number 887. The highest reserved slot was 886 and
there were no unresolved references. Refresh the preview, compare the latest
issued ticket and reservations against the paper book, and record approval of
the exact digest before activating the pilot.
JSK2 remained blocked at A53387. A narrow format probe matched 1,470
references to an A-prefixed numeric candidate, including the one canonical
reference, but found one collision and one unmatched reference. Formatting
alone therefore cannot establish unique occupied paper slots.

The follow-up review at `71cd4f37` is based on `main` at `cddee020`.
It removes 55 net lines across 19 non-test Loans files. Accepted-balance
selection is shared across servicing and counter routes, and entry
guidance and readiness share policy and rate selection with setup.
The review adds regression evidence and changes no schema or dependency
files. Older payoff and dated policy readers remain where the operation
map identifies an outstanding dependency.

On the same application revision, 15 targeted PostgreSQL performance
regressions passed. They check dashboard batch query limits, dated
calculation parity, restricted Workspace reads, and paginated Khata
reads. They measure query behavior on fixtures. Production response
times require a separate measurement.

The later Workspace-wide pledge-book download change at `f94dd3a4`
passed 60 focused PostgreSQL tests for pledge books, compact PDFs and
report jobs. A separate local renderer check produced a 358-page PDF
in 2.16 seconds and a 10,000-row Excel file in 1.56 seconds from
10,000 fictional rows. The check verified the last PDF ticket and
the Excel row count. It excludes query time, HTTP and Nanode load.

The later combined local run at `8195d0e5` passed 222 PostgreSQL tests in
487 seconds. It covered current origination and positions, opening renewals,
lending setup concurrency, notices, collateral corrections, pledge-book
reports and downloads, and borrower statements and exports. The format-only
commit `207b8d0c` preserved all five affected Python syntax trees. The full
Loans suite on `363fb06c` separately passed all 3,363 PostgreSQL tests.
That result applies to the earlier application revision.

At `38e8c535`, the follow-up combined run passed all 206 tests in 558 seconds.
It covered the tenancy registry, control-plane contracts, current
origination and balances, numbering concurrency, lending setup, closing,
notices, risk communication readiness, and reports and exports.

The dedicated portability run passed 81 tests on the same application
revision. It covered simple business workbooks, setup compatibility,
source evidence, version-four loan history and guided opening imports.
This verifies exchange and import behavior on fixtures. It does not
replace the paired production database and private-media restore.

The five POSIX backup-pipeline tests also passed locally in a cached
Linux container with networking disabled. The tests cover lock
inheritance, concurrent admission, stage order and preventing publication
or expiry after snapshot failure. The container read the reviewed
checkout's scripts and used temporary test files.

The current recovery verifier also rechecked the retained fictional
Phase 10b database, media archive and cold-restored media tree. The
database references matched all seven archived objects, and all six saved
evidence hashes matched the restored bytes. Four verifier tests passed.
This reuses the isolated fictional restore and does not refresh the
production recovery checkpoint.

The integrated PostgreSQL suite passed 129 tests on this revision in a
dedicated local database, including entry guidance, settings conversion,
opening import, position, release batches, auctions, counter work and
notices. This is separate from browser, recovery and production acceptance.

Chromium on `363fb06c` passed the desktop and mobile current-state counter
journeys through payment and release. The first-loan desktop and mobile
journeys and the earlier-loan mobile journey stopped at the same three
navigation actions on both `363fb06c` and baseline `cddee020`: Add borrower,
Existing loan monitoring and Quick actions. These baseline failures leave
the three end-to-end journeys unverified in that run. A mobile capture
showed the result of losing Bootstrap during setup. Reusing the existing
pinned Bootstrap fixtures for the first-loan and historical-entry tests
resolved the failure. All five journeys then passed on the same
consolidation application code, including both counter reruns.

The 2 December production checkpoint comparison covered all eight active
registers for JCL, JSK and Lakshmi under a restricted read-only login. The
merged current resolver returned the same effective terms and configured
monthly rates as the dated readers in every scope. No Workspace, licence or
register in that scope had a current settings row, and neither reader found
a bronze rate. This verifies fallback parity on the checkpoint and explains
why the fallback is still required. Any conversion must preserve the absence
of a bronze rate unless the owner explicitly configures one.

Rolled-back saves then exercised all 15 Workspace, licence and register
scopes across the eight active registers. They preserved the effective terms,
including explicit unset tenures and the absence of a bronze rate. Lakshmi's
rehearsal used an isolated replay of the approved access extension.

The expanded 3 December read-only production comparison included JSK2.
All four lending Workspaces still had zero current settings rows. The
original eight registers matched the dated reader for policy and metal
rates. JSK2 has neither policy nor rates in either reader. Its current
terms need owner input before lending or migration parity can be tested.

A PostgreSQL regression copies dated local values through the existing
current-defaults writer at Workspace, licence and register scope. Each
save preserves effective values and inheritance sources. After the last
save, current resolution makes no dated policy or metal-rate queries,
preserves an explicitly unset tenure and leaves the unconfigured bronze
rate absent.

The dated policy readers also serve direct callers beyond the unconverted
scope fallback. Historical origination and paper entry need terms effective
on the original loan or payout date. The agreement summary uses dated
evidence when the record lacks a saved calculation snapshot. Policy review
compares an effective-date change with the prior terms, and the correction
rate lookup uses the requested loan date. The older Lending rules preview,
draft entry, setup and readiness routes also use the dated readers for
their supported historical, older-entry or rollout-disabled cases. Keep
these callers until their record cohorts and entry routes are verified.

| Operation | Ordinary path | Compatibility boundary |
| --- | --- | --- |
| Setup | `web.license_setup`, `web.economic_setup` -> `current_lending_settings` | Dated policies, fees and product catalogue remain for unconverted scopes and bound agreements. |
| New and earlier loan | `web.origination` / `web.current_state_actions` -> `current_state_origination` and `chronological_issuance` | Opening, archive and recorded-history admission preserve incomplete historical cohorts. |
| Payment and payoff | `web.current_state_actions` -> `current_state_payments` / `current_state_payoff` | Legacy schedules and historical calculation profiles remain record-dependent readers. |
| Release and custody | `web.current_state_actions` -> `current_state_closure` | Paper and recorded settlement readers preserve earlier handovers and unknown evidence. |
| Renewal | `web.current_state_renewal` -> `current_state_renewal` | Earlier product-version agreements remain bound to their saved calculation contract. |
| Corrections | Current-state position, collateral, payment, release and issuance-cancellation services | Legacy/opening/recorded corrections remain only for records not yet represented by the current contract. |
| Monitoring | Current position and collateral valuation -> live projection and saved risk assessment | Worker persistence remains for transitions, alerts and expensive/appraisal-dependent valuation. |
| Reports and documents | Canonical loan, balance, payment, custody, auction and issued-document readers | Exact old reprints and statutory/historical source disclosures remain immutable compatibility. |
| Business data | Simple XLSX business exchange plus matching-schema backup/private-media recovery | Narrow historical converters remain for actual unsupported source cohorts. |

On 3 December an isolated replay of the preserved JSK-KNB archive
reconciled 1,952 loans and 1,992 collateral items, with 53,680,480 principal
and 8,899,146 interest at import. All 1,952 passed the transition review
and the rollback-only checks for principal, interest, fees and custody.
The test body verified rollback. PostgreSQL ran out of disk space during
test-role teardown, so the command exited with an error. A separate local
regression passed for a representative imported opening in a series
closed to new lending. The current release writer collected the same
1,010 as legacy servicing, assigned the existing series' release number,
returned the collateral and left source import retries idempotent. The
production-shaped release check still needs a fresh checkpoint. A 3 December
read-only production census found 1,952 active loans and 1,952 opening
events, with zero other loan events, accepted balances, current payments or
releases. This confirms that no new lending or recorded settlement had
changed the cohort at the census time. It does not compare every stored
field. A follow-up regression quotes payoff one month after activation,
checks the suggestion against the historical collection total, records
confirmation and releases at that total. The first payoff suggestion can
still consult historical servicing when an item-level interest position is
unavailable, so that reader remains a dependency.

### Monitoring read and refresh responsibilities

Monitoring inputs and live rate impact now use the same accepted balance
check as servicing. The selectors preserve the saved agreement's
valuation method where it applies. Live rate impact still uses its
prefetched batch and the existing valuation functions.
The follow-up passed 31 local tests covering monitoring inputs, valuation
basis, query efficiency and live rate impact.

The [Monitoring architecture](../architecture/post-origination-loan-monitoring.md#pipeline-and-source-map)
defines the live comparison, portfolio reads, saved assessments and worker
responsibilities. Candidate timing and acceptance evidence stays on this roadmap.

### Rollout switch dependencies

| Path | What the switch controls | Evidence needed for removal |
| --- | --- | --- |
| Current origination and chronological issue | Entry availability and the write gate for a new loan | Verify Workspace readiness and register numbering before replacing the switch with setup and register checks. |
| Renewal | The accepted current balance selects the renewal workflow. The switch still gates the issue of a new successor ticket. | The switch-off regression refused both the current form and a paper-mode submission against the accepted loan without creating a renewal or successor. Keep the issuance gate until a shared readiness check can replace it. |
| Existing current loan detail, payment and corrections | The scoped accepted balance selects the detail and servicing handler. With issuance disabled, the old detail URL redirects to current detail, payment succeeds, and the retired notice action stays hidden and returns 404 directly. | The historical detail still uses the switch for legacy notice presentation. |
| Combined closing | The switch still controls the initial purpose when no loans have been selected. An all-current selection uses the same release review and explicit combined handover confirmation under either setting. | Mixed or retained-only selections with no explicit purpose show the chooser. Earlier review forms can still confirm handover per loan. |
| Daily reporting | The cash daybook serves enabled Workspaces and Workspaces with accepted current balances. Other Workspaces use the event activity view. | Preserve earlier event evidence, including corrections and non-cash activity, when converging on one ordinary cash view. |
| Borrower notices | Suppresses the legacy workflow across enabled Workspaces. The accepted balance independently retires it for individual current loans in direct notices, the notice register's Retry action, scheduled dispatch, Monitoring and auction preparation. | Verify remaining Workspace-level notice screens and historical intents. The local notice register regression preserves failed delivery evidence after conversion and verifies that the unavailable retry action stays hidden while its endpoint returns 404. |
| Business Data and historical import | The workbook flag and the shared current-lending check control the exchange, queue admission and legacy import routes. Accepted current loans preserve that access and keep legacy mutations blocked with issuance off. | Empty prepared Workspaces still use the issuance setting. Verify full recovery and retained evidence access before retiring historical tools. |

Record-specific servicing can already work independently from the setting.
New issuance, settlement presentation, and borrower communications still
need separate verification because the switch controls different behaviors.
At `8c8b52a9`, 22 non-test, non-migration Loans files still reference the
switch. Compared with `b87787e2`, the direct notice view and auction service
and view now depend on the shared notice rule.

The 3 December live Nanode census used a read-only transaction and counted
accepted balances by `source=CURRENT_STATE`. The rollout switch evaluated
true in all four lending Workspaces. The status counts distinguish open
servicing from retained history.

| Workspace | Loans | Accepted current balances | Active loans | Active with accepted balance |
| --- | ---: | ---: | ---: | ---: |
| JCL | 30,091 | 2,484 | 2,433 | 2,433 |
| JSK | 5,970 | 1,531 | 1,492 | 1,492 |
| JSK-KNB | 1,952 | 0 | 1,952 | 0 |
| Lakshmi | 12,126 | 2,436 | 2,352 | 2,352 |

JSK-KNB's opening records require the historical servicing boundary today,
even though the Workspace can issue new loans. The loan detail and
collateral-photo routes select current servicing from the accepted row,
and the current action endpoint explicitly requires that row. Removing
historical servicing based on the Workspace switch would strand the imported
active loans. The existing Workspace transition command is the candidate
conversion path. Rehearse it on an isolated restore and reconcile balances,
custody and release behavior before considering a production conversion.

### Implementation sequence

1. Prove Workspace and record cohorts behind the rollout branch; make the
   current implementation the default for new Workspaces without changing
   historical record interpretation.
2. Reconcile and convert the remaining registers, then remove ordinary pawn
   dependence on counters, reservations and cutover configuration.
3. Give current lending settings independent validation; migrate current
   scopes and isolate historical calculation profiles and fee/product bindings.
4. Consolidate calculation consumers and correction entry points using
   production-shaped parity fixtures.
5. Reconcile live and saved monitoring responsibilities, then reports,
   documents, workbook exchange and recovery against the same facts.
6. Remove only dependency-free source and schema in reviewable batches; then
   consolidate canonical documentation and run the integrated acceptance set.

The first code batch should address the rollout boundary only after a cohort
inventory proves what production and restored Workspaces still require. The
default-off setting and broad behavioral branching make deleting the flag now
unsafe.

Ordinary New Loan and servicing use the current-state origination, payment
and closure services. Loan details also expose compatibility paths for
earlier records. Canonical chronological issue is available per register.
Legacy numbering remains live. Lending rules resolve Workspace, licence
and series defaults field by field, while unconverted scopes and fee setup
still use reviewed dated records. The loan cash daybook, pledge-book
preview and saved print batches, exceptional-redemption actions, auction
readiness and surplus recording already exist. Confirm exact coverage
against the [workflow map](../domain/pawn-mvp-workflows.md) and
[statutory traceability](../domain/pawn-mvp-statutory-traceability.md).

### Lending defaults conversion check

Run `python manage.py check_pawn_lending_defaults --workspace-id <id>` on
an isolated PostgreSQL restore before and after using the existing Lending
rules editor to copy dated defaults. The command uses a read-only snapshot
and reports the Workspace, active licences and their active registers.
Compare `local_values`, `effective_values` and `sources` for every scope on
the same local date. A copied scope should gain `has_current_record` while
the three comparison fields stay equal. `dated_fallback_fields` identifies
effective values still inherited from dated policy, including values from a
parent scope when the register already has a current settings row.
`dated_lookup_scopes` lists the applicable scopes that lack a current record.
A scope can still be queried even when every effective field comes from
current Workspace defaults. Empty licence and register records express
inheritance, provided the dated rows at those scopes carry neither current
values nor future changes.
`licence_expires_on` records the separate issuance boundary for licence
and register rows. Review
`scheduled_dated_changes` before copying a scope. The
`masked_by_current_settings` flag identifies dated rows the resolver already
skips because the same scope has a current record. Fees, product bindings and historical
agreements require their own checks.

A read-only 4 December production snapshot found zero current settings rows
across eight Workspaces, five active licences and nine active registers.
Three Workspace scopes, four licence scopes and eight register scopes used
dated values. The other seven scopes had no resolved terms. One Workspace
scope had a calculation policy and two metal rates that expire on
1 January 2030. No future starts were found. Its one active licence
expires on 10 January 2030. On production, the read-only issuance guard
allowed both registers on 2 January. The licence expiry therefore leaves
nine days after the terms expire. Resolve the policy expiry before copying
that Workspace. The other three Workspaces with active registers had
six of seven registers with all calculation defaults and at least one
monthly rate. A disposable PostgreSQL run rebuilt their pseudonymized
production configuration and matched the captured local values, effective
values and inheritance across all scopes. Copying both complete
Workspaces and their active licence and register scopes preserved the
terms and eliminated dated calculation and rate reads for six registers.
The remaining Workspace lacked complete defaults and was held. This run
contained configuration only. A separate synthetic issuance regression
verified gross-to-net agreement inputs, the licence fee override, the
selected product and the earlier saved agreement across a defaults copy.
The production cohort still uses dated fees at all three licences and
product selection at both Workspaces. A separate isolated restore of the
4 December production checkpoint copied the reviewed values for both
Workspaces and all six registers. The full rows for 27,258 numbered loans,
their current balances, policy snapshots and disbursal snapshots matched
by checksum. Effective fees, product selection and its tenor boundaries
also matched. All six registers resolved without dated calculation or
rate reads. The rehearsal writes rolled back. The owner then approved
review `dafbb0a0c463` for the six JCL and JSK registers. The 4 December
production apply copied all 11 reviewed settings scopes and verified
persisted terms, inheritance, fee policies and product selection. The
six registers resolved without dated calculation or rate queries. The
expiry mismatch and incomplete Workspace defaults still block global
fallback retirement.

A 12 December read-only census found complete calculation defaults and
at least one metal rate for all nine active registers under active licences.
Six avoid dated calculation and metal-rate queries. JSK2 queries its licence
and register scopes, which contribute no effective fields or scheduled dated
changes. All 15 effective fields already come from current Workspace settings.
Lakshmi's LINODE-3 and LINODE-4 still use dated calculation and rate records
ending on 1 January 2030, while their active licence expires on 10 January 2030.
Across the nine registers, eight resolve dated fee rows and all nine still
use the product catalogue. Treat these dependencies separately when reviewing
scope conversion. The census made no production writes.

The 3 December rehearsal on the freshly restored fictional candidate copied
six licence and register scopes across three Workspaces using the existing
reviewed settings writer. All effective values, inheritance sources and ten
existing agreements matched. The Workspace-level records were absent, and
each register lookup still queried dated calculation and rate policies for
that ancestor. A Workspace owner must review complete Workspace defaults
before its remaining fallback can retire. All rehearsal writes rolled back.

The follow-up rehearsal at `0dc338eb` explicitly selected each fictional
licence's complete terms as its Workspace defaults, then copied all nine
scopes. Licence and register values and inheritance sources matched their
pre-conversion state. New Loan quotes matched and made no dated calculation
or metal-rate queries. Each Workspace issued one trial loan. Ten prior
agreements were preserved, and all writes rolled back. Real Workspace
defaults and the remaining fee and product dependencies still require review.

### Numbering dependencies to retire after register conversion

The 12 December read-only register preview found no duplicate printed slots
or numeric identity mismatches. Compare the paper book's latest issued number
and date and any paper-only reservations before signing a final cutoff review.
The production counter remains active.

The local restored-copy rehearsal exercised three fictional registers on the
current application code. Each rejected an unmatched review digest, applied
the reviewed cutoff on its existing sequence, rejected the numbers just
below and above its next ticket, and issued one new loan at the reviewed
number. It preserved ten prior tickets, including their dates and assigned
identities, nine document hashes, and all release sequence settings.
All writes rolled back. The local run establishes application behavior.
The production paper-book mappings and activation reviews remain required.
The same three registers passed again with duplicate-slot rejection enabled
in `30237fb3`.

The 4 December production read-only inventory found nine active pawn
sequences on counters and nine active release sequences. It found no
unnumbered drafts. Eight registers had stored chronology exceptions,
with 124 reversed date boundaries and 1,472 unparseable ticket references.
JCL `LINODE-11` had no flagged exceptions among 893 issued tickets. Its
new software-only preview found reserved slot 894, counter 895, and
candidate `RA00895` with digest `3dcc69d9c8e7`. Paper confirmation and a
fresh approved digest still govern activation.

| Caller | Dependency and retirement condition |
| --- | --- |
| Current-state New Loan | The chronological path assigns the ticket under a register lock and checks retained references. A register still on a counter allocates the next unused pawn reference. Remove that fallback after every issuing register has a verified chronological path. Existing paper tickets use chronological historical entry where eligible or the supported historical admission workflow. |
| Historical draft approval | `approve_pawn_loan` still allocates a pawn reference when an existing draft has none. Before retiring this writer, prove that every such draft can be resolved through the supported issuance or disposition workflow. |
| Register reservation and licence continuation | Both call `reserve_sequence_through`. Reconcile their pawn-ticket dependencies before removing pawn reservations. Keep coverage for the document kinds these operations still support. |
| Release documents | Current-state closure and historical release both allocate a release document number. Regression checks must verify that pawn-ticket conversion preserves release numbering. |

## Milestones and acceptance

### Architectural consolidation progress estimate

As of 3 December 2026, the ten milestones in the architectural consolidation
brief average approximately **65%** complete. Each milestone carries equal
weight in this tracking estimate. Partial credit reflects implementation and
verified evidence, and each remaining gate is tracked separately.

The [current implementation map](../architecture/current-implementation.md)
records responsibility and service boundaries for the local candidate. Its
remaining compatibility paths identify what still needs production evidence
before retirement. Compared with the fetched `origin/main` at `d9916f39`, the
runtime candidate `b19e3dc8` changed 18 application source, command and
template files, with 175 added and 208 removed lines. It changed no migrations.
This measures the candidate's source footprint against its integration base.

| Milestone | Estimate | Remaining gate |
| --- | ---: | --- |
| 1. Canonical pawn lending | 80% | Verify the remaining admitted record cohorts and retire superseded ordinary writers. |
| 2. Chronological numbering | 45% | Reconcile paper slots, convert eligible registers in place, and retire pawn-counter dependencies. |
| 3. Lending settings and policy | 60% | Compare and convert active scopes and isolate the remaining fee and product dependencies. |
| 4. Economics, servicing and corrections | 80% | Finish historical parity and retirement review across the remaining corrections. |
| 5. Monitoring | 75% | Verify representative sustained load and retire any redundant calculation or refresh paths supported by the results. |
| 6. Reports, documents and data portability | 75% | The post-cutover pair passed on 4 December. Verify the remaining representative workloads. See [Status](../STATUS.md). |
| 7. Repository architecture | 70% | Retire the remaining ordinary compatibility paths where verified and update the responsibility map with the final boundaries. |
| 8. Legacy and repository cleanup | 40% | Finish dependency-led source and schema retirement and verify upgrade and recovery. |
| 9. Documentation and agent context | 80% | Update the canonical guides and inventories once the final dependencies settle. |
| 10. Integrated verification and acceptance | 45% | Finish full regression, check the final candidate and record the release and acceptance evidence. |

### Evidence needed to close the ten consolidation milestones

#### Audit decision, 13 December 2026

Keep the ten-milestone objective and its last estimate of approximately
two-thirds complete. Measure further progress by supported paths retired and
verified, after accounting for remaining callers. Put discretionary cleanup
behind the following checkpoints.

1. **Integrate PR #77.** Format the six files reported by Black and repair
   the completed-plans link to the removed archive directory in one commit.
   Run the selected hosted checks once on the corrected revision. Merge only
   after the checks pass and the revision is approved.
2. **Verify the deployment candidate.** Confirm the live revision. The audit
   comparison from the last recorded production revision, `cddee020`, to
   `6ba36df1` covered 126 commits with no migration file changes. Rehearse the
   exact candidate image with the matching runtime configuration and verify
   rollback. Exercise ticket issue and printing, payment, release, and reports
   before requesting deployment approval.
3. **Retire one legacy origination route.** Start with the legacy draft split
   route. Check switch-off entry, restored configuration, and any retained
   drafts that still need the route. Verify a supported disposition for those
   records and then remove the route and code with no remaining callers.
   Retain shared approval and draft services while historical valuation or
   renewal still uses them.
4. **Continue numbering and dated settings independently.** Reconcile each
   register with its paper book before approving its cutoff. Verify dated
   fee and product dependencies before removing their fallback paths.

The **PR #77** Loans, portability, billing, rates and Workspace boundary
checks passed. Python quality and foundation checks failed on formatting
and the removed-directory link. See the
[hosted check run](https://github.com/rajeshr188/rokkad/actions/runs/48959695948).

| Milestone | Verified to date | Evidence still needed |
| --- | --- | --- |
| Canonical pawn lending | All eight active production Workspaces use current lending and had no outstanding drafts or approvals in the 12 December census. A fictional reactivation passed entry and servicing checks. | Exercise the exact recovered configuration and inspect any historical cohorts that still need legacy writers before retiring those writers. |
| Numbering | Focused tests cover simultaneous issuance and reviewed historical insertion. Production still had nine active pawn counters on 10 December. | Reconcile paper-only slots and approve cutoffs register by register. Recheck chronology and reprints after each verified conversion. |
| Lending settings | Six production registers resolve calculation and rate defaults without dated lookups. | Resolve the remaining scope coverage, fees and product bindings before removing dated dependencies. |
| Economics, servicing and corrections | Focused PostgreSQL tests cover accepted balances, valuation, current payments and closing. | Compare representative historical and current correction outcomes and retained evidence before retiring equivalent legacy paths. |
| Monitoring | Signal invalidation and scheduling regressions passed. | Measure sustained representative live and saved monitoring workloads on the final revision. |
| Reports and portability | Focused tests cover directory exports and saved evidence. Prior paired recovery is recorded at its tested revision. | Verify final report parity, workbook roundtrips, reprints, and same-checkpoint database and private-media recovery. |
| Repository architecture | The current implementation map names the service boundaries. Eighteen Loans modules still referenced the rollout helper at the audit revision. | Recheck the retained dependencies after the remaining writer and rollout changes. |
| Legacy cleanup | The branch removed unused code and reviewed archives, and the preservation manifest passed. | Verify dependency-led removals against upgrade, restore and remaining caller evidence. |
| Documentation | The active status page and worktree index are current. Earlier status evidence is pinned to the merged revision. | Recheck canonical guides and final caller inventory at integration. |
| Integrated acceptance | Focused regression, deployment entry-point and archive checks passed. | Complete exact-revision Loans and broader regression, desktop and mobile browser, performance, hosted CI, and recovery checks. Tie owner and qualified statutory acceptance to the reviewed workflows and artifacts. |

### Order of work

The six converted production registers have verified current calculation and
metal-rate defaults. Their dated policy rows still serve other entry points.
The shared draft economics resolver's callers identify these retirement gates:

| Live entry point | Calculation and rate source | Evidence needed before removing the dated lookup |
| --- | --- | --- |
| Current counter entry and current renewal | Current settings for today's date, with compatibility fallback for scopes lacking current settings | Verify the remaining active scopes, including Lakshmi's coverage through licence expiry. |
| Draft split and draft replacement | Dated settings at the source or proposed loan date. The existing routes are gated to Workspaces with legacy origination enabled. | Verify that any remaining drafts can be completed or resolved before retiring legacy origination. If current entry needs a split workflow, establish its own review contract against current settings. |
| Legacy draft review and legacy renewal | Dated settings, with a separate retained-evidence path for historical approval | Verify remaining draft and loan cohorts before retiring or replacing these entry points. |
| Fresh valuation review | Dated settings at the review date | Compare the review and saved evidence under current settings before moving this caller. |

Current entry still resolves dated fees. M1B removes ordinary version selection.
Retained agreements keep their original references.

Before a Workspace switches away from legacy origination, check for `DRAFT`
and `APPROVED` loans separately. A draft containing recorded payout preparation
needs review of that preparation. An outstanding approval needs its payout
status checked before any decision to replace it. The retirement decision
requires a fresh count and a disposition for any outstanding records. A route
test proves the guard works but cannot establish those counts.

The 12 December restricted-role production census found no drafts or
approvals across all eight active Workspaces, each using current lending.
The rollout setting still defaults off for an installation without an explicit
environment value. A recovery rehearsal should exercise restored application
configuration as well as the restored database. Check entry and servicing
after returning an archived Workspace to active use, and repeat the production
cohort count before release. Historical draft handling requires evidence from
any retained cohorts found by these checks.

At candidate `4292131c`, 18 runtime Loans modules reference the rollout
helper, including its definition. Remaining uses include entry and setup
readiness, chronological issuance, renewal, notices, and operator transition
commands. Selected-loan closing uses the accepted balance to choose its path.

1. Keep the reviewed balance transition usable for historical loans. Centralize
   the fingerprint contract and use local transition, servicing and isolation
   regressions for changes to the shared services.
2. Reconcile active lending defaults and paper-register mappings on isolated
   copies. Remove a dated-policy or numbering fallback only after the affected
   scopes have a verified replacement. Preserve issued numbers and release
   numbering.
3. Reconcile retained servicing, correction and portability callers against
   recovered data. Remove unused source first. Verify upgrade and recovery
   before retiring schema or persisted evidence.
4. Run the integrated suite on the final revision and record the remaining
   production acceptance against that revision.

The agent memory now links to the canonical contracts and keeps durable
operating rules together. Historical approvals, old host and pilot details,
and superseded implementation notes remain in their source records or Git
history. The [documentation index](../README.md) routes developers to the
existing architecture, pawn lending, statutory, exchange and operations guides.

The starting ratings are the owner's qualitative audit. Repeat the same
assessment in H using comparison evidence from these milestones.

| Area | Starting rating | Comparison evidence |
| --- | ---: | --- |
| Repository maintainability | 5/10 | Tracked footprint, live caller inventory and one developer walkthrough of an ordinary change. |
| Architectural simplicity | 5/10 | Compare active writers, financial representations and compatibility dependencies per workflow. |
| Loan editing and corrections | 6/10 | Compare successful corrections, actions taken, reconciliation results and error recovery. |
| Statutory readiness | 6/10 | Traceable requirements, reconciled samples and signed-off external operating procedures. |
| First-time onboarding | 7/10 | Desktop and mobile walkthroughs from new business to first ticket. |
| Counter operations | 8/10 | Observed steps to record, find, collect, print and release using realistic fictional records. |
| Lending terms and settings | 8/10 | Effective values and their origins, inheritance and saved terms after defaults change. |
| Pawn lending functionality | 8/10 | Normal and exceptional workflows, including dates, custody, auctions and lender authority. |
| Monitoring and reporting | 8/10 | Reconciled drill-down evidence and measured performance with representative portfolios. |
| Data portability and recovery | 8/10 | Workbook round trips, failed import rollback and actual independent restore. |
| Loan numbering | 9/10 | Neighbour bounds, earlier insertion, concurrent issue and parity of retained printed references. |

| Milestone | Status | Acceptance and immediate work |
| --- | --- | --- |
| A. Statutory and functional completeness | In progress | Align the application guide with actual statutory workflows, reconcile sample outputs and the cashbook, and map licence, pledge, claimant, auction, inspection and filing coverage. Record each supported manual process and qualified review requirement. |
| B. Settings and first use | In progress | Owner can complete desktop and mobile setup from business to first issued ticket. Verify effective-value sources, overrides, individual reset, and unchanged terms on earlier loans. |
| C. Editing and corrections | In progress | Common mistakes have contextual actions. Test date chronology, payment and release reconciliation, genuine-vs-mistaken issuance, identity retention, authorization, retries and concurrent corrections. |
| D. Counter operations and usability | In progress | Test setup, search, ordinary and historical loans, payoff, servicing, bulk work, reports and exceptional actions on desktop and mobile. Capture clicks, material decisions and validation/recovery before and after. |
| E. Numbering and lending rules | In progress | Reconcile real register-shaped copies, preserve original dates, labels, PDFs and calculations, verify concurrent issue and workbook recovery, then retire dependencies with no remaining caller. |
| F. Architecture | In progress | Document one ordinary read/write path per operation. Reconcile monitoring, reports and workbook outputs. Use representative workloads before changing assessment infrastructure. |
| G. Repository cleanup | In progress | Verify dependency and historical value before retirement. Refresh the inventory and canonical document links. Preserve migration history and verify any proposed forward migration and restore. |
| H. Integrated review | In progress | Run regression, browser, migration, access, performance and recovery checks. Obtain owner review of sample prints, financial calculations and counter workflows. Publish the evidence, remaining limits and a commercial readiness assessment. |

Rate orders, permitted-charge instruments, the commencement question around
the 1994 payout provision, and the operative cashbook and return procedure
stay on the statutory matrix. Preserve original payout records. Product
release and irreversible production operations require separate authority.

## Milestone A progress

The statutory guide now leads owners from the existing Form E and auction
workflows to the cash daybook and monthly statement. It describes the
surplus actions available on a completed sale and the external notice and
filing steps that still need verification. Workspace members see the
handover-list link only when they have the administrative permission.
All 16 statutory-notice tests passed on a freshly migrated disposable
PostgreSQL 16 database. The suite covers the authenticated guide, the
scoped report links, member visibility, notice evidence, frozen PDFs and
cross-Workspace access. The documentation link, archive and application
boundary checks passed.

The Form E source notes now use the same confirmed payout reader as the loan
cash reports. Original principal stays in its own column. The notes show
net payout and withheld amounts, flag an earlier entry with unconfirmed cash
and record the net top-up separately for a retained-pledge renewal.
Twenty-two PostgreSQL tests passed. The fictional cases reconcile a
₹500 principal and ₹475 payout with ₹10 withheld interest and ₹15 withheld
fees. A late ₹100 principal payment appears on its business date. Voiding
the receipt keeps its reference in the register and leaves the affected
cash totals unavailable. The renewal case separates ₹490 carried principal
from ₹75 net cash. The tests include the working report, generated PDF,
saved reprint hash and physical page mapping.

For each report batch, Form E shares one collateral prefetch between current
entries and historical transcription corrections. The accepted-balance rule
selects current entries, and a reviewed correction still projects the amended
particulars with its audit warning while retaining the original evidence.

The loan cash daybook now shows **Period reconciliation** for the selected
licence and date range. It reuses the source rows and carries confirmed
advance principal, known principal and interest receipts, and renewal cash
into the same export. In the fictional cross-month fixture the selected
licence showed ₹20,000 in advances and a ₹500 receipt split into ₹300
principal and ₹200 interest. Another licence was excluded. Moving the
start date past the advances retained the receipt and excluded the
payouts. Separate cases verified unconfirmed earlier cash, missing renewal
allocations, voids and renewal cash recorded once across two series.
Thirty-six PostgreSQL tests passed for owner reports and current-state
sources. The report supports reconciliation against the underlying records
while the prescribed cashbook, return format and deadline await review.

Release detail now connects the redemption evidence to the matching
recorded payment receipt. The comparison uses the saved reference,
Workspace, loan, business date, status and settlement allocations.
Previously paid handovers direct staff to earlier payments. Paper,
corrected and unresolved cases still need their original evidence.
Existing issued memo bytes are retained and new projections use the
release memo label. See the [redemption receipt field map](../domain/pawn-mvp-statutory-traceability.md#redemption-receipt-evidence)
for the Form H questions requiring qualified review.
Twenty-two release and document tests passed. Four focused follow-up
tests verified the payment PDF link, mismatched source rejection, paper
and corrected releases, and byte-identical reprinting of an earlier memo.

Continue with the setup journey and correction audit while the authority
reviews the prescribed receipt, return and branch procedures. Record
product acceptance separately from the outstanding statutory verification.

## Milestone B progress

Current-state business setup uses Business details, Licence and series,
Lending rules, and Ticket and first loan. An existing link to Getting
started opens Licence and series, and a link to How you lend opens
Lending rules. Setup links directly to creating the first register when
the sole eligible licence has none. The first-loan step opens the
existing ticket samples and provides a link back to setup.
Saving or changing the scope of lending defaults preserves setup
navigation. The final screen shows the setup checklist once and keeps
monitoring under a disclosure.

All 31 onboarding checks passed, including two restricted-role Chromium
journeys at 1440 and 390 pixels. Each journey used the guided links through
trial, licence, series, defaults, repayment activation, ticket sample,
borrower creation and first ticket. Five screenshots per viewport are
retained in the local browser evidence directory. This verifies rendered
viewport width and the setup workflow. Physical print and attended
usability still need review.

Current defaults now put gold and silver monthly rates, standard tenure,
interest method, valuation and maximum loan-to-value ratio first. The
additional defaults disclosure keeps bronze, upfront interest, part-month
rules and rounding available. Slab and compounding parameters appear for
their selected or inherited methods. The first Workspace save exposes
calculation values that still need to be entered. Other stored values
are submitted when the form hides their controls.

Each field shows its saved effective value and source. **Use parent
default** clears one licence or register input for the next save. Entering
zero or choosing No still saves an explicit override. Without JavaScript,
the owner can clear the input or select Inherit manually. The existing
policy resolution, stale revision check and saved agreements use the same
services.

All 28 targeted checks passed on PostgreSQL. The Chromium journeys repeat
first setup at 1440 and 390 pixels, reveal the calculation parameters,
reset an individual register override and complete the first ticket.
Separate assertions cover inherited zero and No, stale edits, and earlier
agreed loan terms after defaults change. The rendered screenshots remain
in the local browser evidence directory.

Existing businesses now open lending defaults, loan fees and monitoring
settings directly from Loan setup. Guided setup's optional fees link opens
the same fee screen. It shows saved fee codes, scopes, amounts, dates and
payout treatment before any edit. Revising a fee carries the identity and
scope of the selected rule forward and asks for an explicit amount and date.
The existing saver and effective-date resolver still handle both versions.
Seventy focused checks passed, including desktop and mobile first-loan
Chromium journeys with the optional visit to Fees. Six final regression
checks verified the dated fee split, history pagination, older setup links
and current-state routing. The fee case retains the earlier ₹7 amount for
its original date and applies ₹9 from the revised date.

| Setup dependency | Live responsibility and retirement condition |
| --- | --- |
| Current defaults | Today's ordinary origination and renewal use the resolved Workspace, licence and register defaults. The resolver still reads dated rows at unconverted scopes. Compare every active scope before removing that fallback. |
| Dated rate and calculation history | Historical approval can read saved evidence or the rules for the earlier agreement date. Legacy draft and approval paths and readiness screens still resolve dated rules. Keep those readers and the reviewed editor until callers and dated terms have been reconciled. |
| Dated fees | Quotes and renewal resolve fees by agreement date and Workspace/licence. Each code resolves independently, with a licence rule taking priority over the Workspace rule. Historical approval can read the recorded basis. The fee screen is a separate entry to the existing writer. Preserve retained versions and existing payout facts. |
| Repayment catalogue | First setup activates flexible bullet lending. Earlier loans retain their product version, and other active versions still have callers. Retirement needs evidence from those bindings and production-shaped recovery copies. |

Owner review of everyday settings and sample prints stays in the integrated
review.

## Milestone C progress

The standard Edit Loan and Print loan ticket routes were checked together
on disposable PostgreSQL. Changing the principal from ₹480 to ₹470 issued
a new PDF with the same ticket number and the corrected principal. The
earlier document remained available byte for byte through its issue link.

Current loan detail groups agreement editing, payment correction, release
records and recent changes under More loan actions when available. A
payment review shows the original date, receipt, allocation and the
recorded balance before and after the proposed void. The authorized
operator confirms the void with a reason. The existing payment command
locks the latest balance and retains the voided receipt and audit record.
The confirmation returns to the original payment row with a shortcut to
record the actual receipt, or to review outstanding interest when the
retained calculation requires it.

Nine focused checks passed. At 390 pixels, the counter journey reviewed
a ₹110 receipt against ₹390 due, voided it back to ₹500 due, recorded
the correct ₹100 receipt and completed release with ₹400. It verified
the voided PDF, the replacement receipt and the final custody state.
Separate PostgreSQL checks verified a stale review leaves the receipt
recorded and that cash reports reconcile the retained void.

| Correction | Current boundary and next verification |
| --- | --- |
| Agreement and collateral | The current-state editor handles active records through one revision. An issue-date correction respects neighbouring numeric tickets and existing payout, payment and release dates. A change to printed terms or item details issues a new ticket copy when printed. Earlier copies remain available from Documents & history. |
| Payment | The original receipt can be voided and actual receipt recorded through the existing payment actions. Verify older receipts, manual interest review and safe retries, and assess a linked replacement if the existing two operations leave material ambiguity. |
| Release | An owner can correct an individual false current-state release from its record, including a release from a batch. The command restores accepted debt and custody, retains earlier receipts and preserves the reversed record. Older whole-closure correction still uses its original source evidence. A real later return or cash refund needs separate reconciliation. |
| Cancellation | Current-state loan detail offers a reviewed cancellation for an unchanged mistaken issuance with no actual payout or pledge. The ticket stays reserved, the accepted balance is cleared, and the issued artifact is retained. Loans with real transactions or later activity require separate reconciliation. |

The current loan detail routes position and collateral changes through
`current_state_corrections`. Interest confirmation uses the same position
writer. It routes receipt voids through `current_state_payments`, reviewed
release reversals through `current_release_corrections`, and zero-cash
issuance cancellations through `current_state_cancellation`. These services
own the balance revision check and invalidate Monitoring after a successful
change. The retained settlement correction reader still restates the older
release or renewal from its saved evidence for reports and exports.

The [release correction decision](../adr/2026-11-29-current-state-release-correction.md)
records the review conditions and retained evidence. New releases retain
the pre-release balance date and per-item interest position. Older releases
without those facts require the owner to confirm interest before further
payments or release. The daybook and pledge book carry the correction.
Twenty-eight focused checks passed, including a mobile release review and
authenticated correction for a linked receipt, a zero-cash handover and an
older release that requires interest review. A final mixed-batch test
verified the correction leaves the other loan and its custody intact.
The [issuance cancellation decision](../adr/2026-11-29-current-state-issuance-cancellation.md)
records the zero-cash and custody conditions, report treatment, and the
original ticket and number retention. Next, complete the integrated
correction review and measure ordinary counter journeys for Milestone D.
The mobile journey opened the cancellation review and kept the valid
loan. Thirty-eight PostgreSQL checks passed for the final cancellation
and workbook paths. They verified a byte-for-byte reprint, refusal to
generate an unissued ticket, a reserved number, zero cash in reports,
retention in Business Data, and rejection after a payment.

The integrated check found two gaps. The balance-only route could set an
issue date after a recorded payment, and printing reused the original
artifact after a saved agreement correction. Date validation now applies
across both edit entry points. Ticket issuance uses the latest correction
that changed printed facts. Servicing-only changes keep the same issued
ticket, and cash reports keep the original payout date.
Twenty checks passed together for the active agreement, ticket, payment,
release and cancellation paths. The mobile journey corrected an item,
issued its updated ticket, retrieved the earlier PDF and continued from
payment correction through release. A final PDF read verified the changed
business date on the new ticket, with the original payout date preserved
in cash reporting. The next checkpoint measures ordinary counter actions
and validation recovery on desktop and mobile.

## Milestone D progress

The counter sample uses one fictional gold pledge in Chromium at 390×844
and 1440×1000. Entry starts with a borrower and register selected. It issues
a ticket, deliberately submits a principal amount above the accepted balance,
records a valid receipt, corrects it and completes a release. The harness
uses the same steps at both widths. Captures and focus readings are saved
under `.tmp/pawn-product-simplification-20261129/counter-audit/`, with
separate directories for the baseline and the updated run.

| Step | Control actions in the sample | Observed result |
| --- | --- | --- |
| 1. Record the loan | Confirm payout and save, two actions after filling the loan | The saved loan exposes the ticket action and current balance. |
| 2. Record or retry a payment | Open payment and submit, two actions after filling the values. On rejection, use the error link and resubmit after editing. | Both widths retained the payer and entered amount. Baseline focus landed on the payment section heading, and the error sat outside its form. The updated form focuses the error summary and links to the amount. |
| 3. Correct a payment | Open More, select correction, select the receipt, confirm void, open replacement and submit, six actions excluding reason and amounts | The receipt changes to void and a replacement remains available from the same loan. |
| 4. Release and find the memo | Open release, confirm handover and submit, three actions. Open Documents & history to see the memo link. | The release review displays the amount and custody confirmation. On a narrow screen, the receipt remains in the first payment column and status may require horizontal scrolling. |

Counts exclude typing, photo selection, test navigation and PDF machine
reads. The test checks keyboard focus and viewport overflow for the loan
journey. Live counter timing, touch behavior and screen-reader output
remain to be verified.

Both baseline journeys and all seven final PostgreSQL and Chromium checks
passed. On each updated viewport the full error summary was in view.
Tab selected its link and Enter focused the invalid principal input. The
ledger kept only valid payments and the existing void. The failed entry
recorded no receipt.

The next sample starts with the exact ticket in Loans. Search, open the
result, choose Check payoff for a date and submit it. The mobile baseline
lost the ticket filter on submit and required opening Documents & history
after the handover to find the memo. The payoff form now carries the
Workspace-scoped return link. A successful handover opens Documents &
history at the release memo and the matching receipt when money was
collected. Back to results preserves the search and status filter. Closed
loans appear under All statuses or Closed. Captures
and navigation assertions are in
`.tmp/pawn-product-simplification-20261129/ticket-search/`.

The corrected-release case now distinguishes a repeat of the same reviewed
handover from a fresh handover after a correction. The new release receives
its own number. The reversed release and receipt remain in history. The
regression covers an earlier saved release and handovers both with and
without a payment. Twenty-one PostgreSQL checks passed, including the
positive payoff estimate, ordinary and exceptional handovers, and the
bulk-release suite.

Both final Chromium journeys passed at 390 and 1440 pixels. The memo and
receipt were visible immediately after saving. Focus landed on the release
confirmation and Tab reached the memo. The receipt PDF showed INR 400
for the released ticket. Back to results kept the number and the All
statuses filter.

The historical sample used a chronological register with ticket 9 already
issued. Staff entered the earlier date and ticket 7 in New Loan, saved
INR 500 original principal and INR 320 accepted debt, printed the
ticket, then received INR 100. The mobile baseline placed payout
deductions inside the interest-rules disclosure. They now have their own
label beside the accepted-balance section, with the distinction between
original deductions and existing debt explained at entry. The original
net cash remains unconfirmed in cash reporting.

Selecting both loans in the list opened review directly. Staff checked
the amounts, confirmed payment and handover once, and completed the
INR 720 batch. The shared payer name and reference stayed optional in
this sample. Before the change, reaching a current-state payment receipt
from the batch took an extra stop on the individual release. Each batch
row now links directly to its release memo and its verified payment
receipt. The prior INR 100 receipt stays on its loan. The restart link
opens an empty selection for the next batch. Captures are in
`.tmp/pawn-product-simplification-20261129/historical-bulk/`.

Both Chromium journeys passed at 390 and 1440 pixels. Each batch receipt
PDF matched its ticket and amount. Twelve PostgreSQL checks passed,
including a mixed batch, rejected writes, retry, and reversal of one
release while the other loan stayed closed.

Earlier New Loan records can now include actual cash paid at issue.
Staff enter the amount shown in the original record and both deductions,
with zero for a confirmed absence. The amount plus deductions must equal
original principal. If the cash amount is unknown, leave it blank and
continue recording the agreement and accepted balance. Confirmed facts
use the existing protected origination record and appear on the issue
date in the daybook and in the pledge book. The mistaken-issuance action
remains limited to new issuances.

The PostgreSQL sample reconciled INR 477.81 net cash, INR 4.94 advance
interest and INR 17.25 fees against INR 500 original principal. The
daybook placed the cash on the issue date and the pledge-book PDF showed
the same amount. The 19 checks covered unknown values, mismatches,
duplicate submissions, today's payout, renewal and cancellation.
Desktop and mobile Chromium journeys confirmed the saved amount on the
loan and continued through payment and bulk release.

The existing workbook now carries confirmed cash evidence in five
optional Loans columns. A synthetic round trip uses an earlier payout
date and INR 510 original principal alongside the corrected INR 500
loan agreement. Restore rebuilds the protected payout evidence and
the daybook places the INR 490 cash on its original business date.
Partial amounts, mismatches and future dates fail before any writes.
Unknown payouts stay blank and older header layouts still load.
All 53 focused checks passed, including a restore into a separately
prepared Workspace and comparison of the re-exported rows.

## Milestone E progress

A restricted read-only review on 29 November checked the retained local
pilot copy at Loans migration `0129`. It checked 38,082 issued tickets
in eight active registers with a current licence. The results describe
the retained copy, queried in a read-only transaction.

| Workspace | Register | Issued tickets | Numbering preflight |
| --- | --- | ---: | --- |
| JCL | LINODE-10 | 8,155 | 5 date-order boundaries |
| JCL | LINODE-11 | 831 | Pass. Next suggestion matches the saved counter. |
| JCL | LINODE-4 | 7,042 | 87 date-order boundaries |
| JCL | LINODE-8 | 5,101 | 6 date-order boundaries |
| JSK | LINODE-1 | 3,371 | 19 date-order boundaries |
| JSK | LINODE-2 | 2,517 | 2 date-order boundaries and 1 ticket outside the configured format |
| Lakshmi | LINODE-3 | 8,582 | 1 date-order boundary |
| Lakshmi | LINODE-4 | 2,483 | 4 date-order boundaries |

A date-order boundary is an adjacent pair in numeric order where the
higher ticket has an earlier recorded issue date. Paper evidence must
establish which date is correct. All eight registers still used their saved
counters on this copy. LINODE-11 remains the first pilot candidate. Its
latest paper ticket and physical print sample remain owner review items.

On 1 December, the local rehearsal container was checked for a copy suitable
for refreshing this inventory. The matching-schema paired restore contained
12 loans and the rollback upgrade contained four. Those databases are
fictional recovery fixtures. The 29 November counts above remain the latest
verified register-level evidence as of 1 December.

On 2 December, the JCL paired checkpoint supplied an isolated production
database for all three Workspace inventories. The merged numbering selector
checked 38,368 issued tickets under the restricted runtime role. JCL
LINODE-11 still had no exceptions across 872 issued tickets. The seven
flagged registers remained the same. JSK LINODE-2 now had two tickets
outside the configured format, up from one. The date-order counts remained
the same. Compare each exception with the paper records before making any
numbering or date changes.

In a current-state Workspace, **Configure series → Check this register**
now runs a read-only review for a register that still uses its counter.
It reports the total number of exceptions and links to the relevant loans
in pages of 40. A reversed date pair shows both printed tickets and both
saved dates. If the inventory is clear, the same preflight as the reviewed
conversion checks the register and shows the proposed next ticket when one
is available. Compare conflicts against the paper book before correcting
any saved date. Switching remains a separate reviewed conversion.
The scoped read matched the earlier full inventory on the restricted
pilot copy. JCL LINODE-4 reported 87 exceptions and returned 40,
JCL LINODE-11 reported none, and JSK LINODE-2 returned all three.
The updated review covers all 87 JCL LINODE-4 exceptions across three
pages of 40, 40 and seven on the same restricted copy.
The follow-up passed three focused PostgreSQL checks. The HTTP test opens
both pages of a 43-exception synthetic register and verifies the link to
the final ticket.
Opening a ticket from the review carries the review page through loan
detail and the existing agreement or current-loan correction. After a
successful save, **Back to register review** returns to a fresh review of
the same register. The original correction prerequisites still apply.
If the retained checkpoint or source record does not support a date
correction, leave the exception open until the source can be reconciled.
Seven focused checks passed, including authenticated current-state and
legacy agreement correction journeys and rejection of a return link to
another Workspace.
All 13 focused tests passed, including the read-only setup request,
historical schema upgrades and concurrent ticket issuance.

Seven registers inherited the Workspace full-month default. JSK
LINODE-2 used its register's started-weeks default. Its 825 active
loans included 587 full-month agreements and 238 started-weeks agreements,
all with frozen simple-interest policies. Preserve that split when
changing defaults or converting numbering.

Separate PostgreSQL connections competed for one suggested ticket. Exactly
one loan issued, the retry took the next valid number, and the legacy
counter held its value. A busy issued loan made conversion return a
fresh-review message before changing the register. Applying a fresh
review after releasing the lock mapped the original and left the
unnumbered draft intact.

Eleven PostgreSQL and domain checks passed, including saved lending
terms and the same printed number in distinct registers. A Chromium
conversion rehearsal also passed and compared the original ticket and
release memo byte for byte.

Today's New Loan readiness, payout calculations and renewal reuse a
single resolution of the current lending rules and metal rates per
calculation. Dated records still supply unconverted scopes and earlier
quotes. A restricted read-only comparison on the retained copy found
the same eight dated policy records and sixteen gold and silver rate
records through both readers. Bronze rates were absent through both
readers on all eight registers.

The authenticated two-metal readiness request now reads the defaults
table once. The saved-agreement regression starts with a started-weeks
loan, changes the defaults to full month, then issues and services a
new loan. The original agreement stays on started weeks.
All 52 focused checks and both desktop and mobile first-loan
Chromium journeys passed.

On the same copy, flexible bullet was the only product available for
new loans in JCL, JSK and Lakshmi. The saved product bindings were:

| Workspace | Active flexible-bullet loans | Active LINODE-LEGACY loans |
| --- | ---: | ---: |
| JCL | 686 | 1,755 |
| JSK | 373 | 1,086 |
| Lakshmi | 632 | 1,703 |

Keep the legacy versions for servicing and recovery. Servicing
eligibility, opening payoff and repayment obligations read the saved
product terms. Business workbook restore also maps the saved product
code and version. These are current dependencies for retirement review.

## Milestone F progress

The portfolio summary, grouping reports and owner maturity and borrower
reports now share the recorded-balance reader. It loads accepted balances
in batches and fetches lifecycle events only for loans using the retained
calculation. A missing or invalid balance remains unavailable. The summary
also reads closed and other retained records for dated reporting. Active
groupings retain their active-loan scope.

New Loan now leaves register selection to the form. The presentation
layer no longer performs an unused register lookup when opening the
ordinary page. On the restricted JCL, JSK and Lakshmi copy, the ordinary
page made one fewer query in each Workspace. Valid prefilled links and
unavailable-register links kept the same selection behavior and query count.

For today's lending, the readiness check and the selected-register
guidance each reuse their resolved current defaults for rules and rates.
Older loan dates continue to use the dated policies. On the retained
copies, prefilled-register requests dropped from 116 to 91 queries for
JCL, 117 to 92 for JSK, and 111 to 86 for Lakshmi. Ordinary requests
saved five queries when the form needed a register selection and 25 when
it already had one. The selected register, tenure, valuation method,
advance periods and displayed metal rates matched the earlier results.
All 51 focused PostgreSQL checks passed, including setup readiness,
inheritance and reset, and preservation of earlier agreements.

| Responsibility | Ordinary source and retained boundary |
| --- | --- |
| Loan setup and terms | Current lending defaults resolve rates and calculation rules. Origination saves the agreed terms. Retained dated policies supply unconverted and earlier entry. |
| Loan position | The accepted balance drives current servicing and projections. Earlier lifecycle contracts use the retained balance reader. |
| Payments and release | Current-state payment and closure services update the accepted balance and record cash and custody. Bulk completion delegates to those services per current-state loan. |
| Portfolio reports | The shared portfolio reader backs summary, grouping and borrower and maturity reports. The daybook reconciles saved cash records on their business dates. |
| Monitoring | Risk assessment reads the loan position and current valuation inputs. Saved assessment freshness continues to control Monitoring and dashboard health. |
| Workbook and recovery | Business Data carries accepted rows and explicit supported evidence. Full recovery also includes issued documents and other retained records. |

On the restricted read-only LINODE-11 sample, the old and shared readers
returned identical summaries for 833 retained loan rows. Both used 19
queries. After warm-up, alternating calls took about one second each.
Both measurements used the same retained dependency code. This sample
contained legacy balances. The mixed synthetic sample
separately verified that the event query included the legacy loan only.
The measurement covers report reads. Monitoring refresh capacity remains
a separate measurement.

The broader regression exposed a compatibility break in legacy release
correction. The existing reversal and mistaken-paper-closure commands
now pass the original release's Workspace to the shared reversal model.
This restores the existing compensation and reopen paths under the same
validation used for current-state release correction.
The initial suite passed 78 of 79 checks. After the fix, all 91 checks
in the overlapping release and monitoring suite passed, including the
previously failing Monitoring reopen journey.

Monitoring detail, portfolio totals and worker scheduling now agree on
the saved valuation deadline. A missing deadline follows the usual
assessment-date check. A malformed or timezone-free deadline makes the
assessment stale and eligible for refresh. The SQL filter validates the
timestamp before conversion, so one unreadable stored value can leave a
loan pending without interrupting the portfolio. A synthetic case
reproduced the original query error and then verified a successful refresh.
All 47 targeted checks passed across portfolio, dashboard, scheduling,
evidence timing and worker efficiency.

Five restricted-role single-loan passes used the same query counts before
and after the change, ranging from 120 to 122. The median pass was 296 ms
before and 318 ms after on the isolated test fixture. This bounded sample
measures one worker claim at a time. Production throughput and scheduling
capacity remain open.

Both filters also counted the same 442 current assessments for their
saved assessment date on the restricted LINODE-11 copy. Those rows
carried no valuation deadline. The synthetic regression covers deadline
validation and refresh when the retained value is unreadable.

The workbook now treats only accepted current-state balances as authoritative.
An active legacy loan uses the recorded position even if it has a shadow row.
The export's concurrent-change check still watches changes to either type of
balance. For Loans and Collateral, the workbook uses the latest unreversed
release. Full recovery still carries the reversed release, its issued memo
and the complete release numbering history.

The counter regression compares a corrected release with the cash daybook,
an actual Monitoring refresh and the workbook. The reopened loan carries its
accepted balance and vault custody. Earlier cash stays recorded and the
workbook picks up a new release only after the genuine handover is saved.
All 112 focused PostgreSQL checks passed across workbook export and restore,
origination and servicing, portfolio reports and Monitoring.

The restricted read-only pilot copy held 6,235 active loans across JCL,
JSK and Lakshmi. None of those loans had a balance row, and the copy had
no reversed release in those Workspaces. The reported defects reproduced
on fictional counter records. The older copy establishes the retained
scope of the change and cannot stand in for current production data.

## Milestone G progress

The tracked inventory at `4eb19b86` counted 1,366 documentation files,
with 295 ADR, 377 implementation and 287 archive files. The Loans app
had 876 files and 478 Python files outside migrations and tests. There
were 225 loan HTML templates and 136 migration scripts, excluding the
migration package initializer.

The root README now describes the current product and delegates release
claims to Status. The documentation index takes owners and developers
directly to the current workflow, statutory, data and operating guides.
The generic Roadmap page points to this roadmap for active work. The
accepted MVP, dated delivery records and deferred work have their own
existing references. The Business Data contract now distinguishes workbook
restore, historical import and complete recovery, and lists the sheet
relationships and units.

The current glossary now defines pawn lending and Workspace terms. Five
former domain guides for accounting, Contact, Girvi, generic inventory and
Workspace authorization retain their URLs and point to the maintained
guides. Their full historical text is available at verified main revision
`4e90e0f1`. Across the glossary and those five pages, this removes 355
net lines of superseded material. The file count stays the same because
historical ADRs, audits and notes still link to those addresses.

| Audited item | Decision and evidence |
| --- | --- |
| Original collateral UUID and licence revision backfills | Retired three functions left over from the earlier migration chain. The current initial migrations declare the final fields. Loans migration `0004` calls the same licence and media guards and imports none of the three backfills. Repository searches found no other caller. |
| Retired Girvi ticket composition overview | Removed the unlinked duplicate from active app documentation. [Girvi print architecture](../archive/girvi/template__current_arch.md) remains in the archive. The exact removed text is in Git at `4eb19b86`. |
| Khata receiving template | Kept. Its live deposit action constructs the template path dynamically. |
| Monitoring policy invalidation receiver | Kept. The app loads it during Django startup and registers it with `post_save`. |
| Numbering, dated terms and historical servicing | Kept pending per-register reconciliation and source/restore review. Seven retained active registers still need paper date reconciliation. |
| Retained portability | The route table sends several legacy entry URLs to Business Data where both rollout settings apply. Saved batch GETs remain available and their write methods are blocked there. Archive detail, attachments and original exports have separate routes. Treat those readers and the legacy-mode writers as live until the saved data and recovery cases have been reconciled. |
| Operator commands | The documented document-integrity inspection, bounded monitoring refresh and queued notice dispatch keep their production and recovery roles. Audit remaining commands against scheduler configuration, published runbooks and saved data before retirement. |

The retirement changes source and guidance. The SQL guards and migration
files are unchanged. A fresh disposable PostgreSQL database applied the
current Loans and Business Data migration leaves. All six licence and
collateral guard triggers were present. All 45 focused tests passed for
licence and collateral behavior, Khata receiving and Monitoring signals.
The full current documentation link scan, archive integrity and supported-app
import boundary checks passed.

The September loan-entry and shell plan and the two November origination
plans now point to First loan setup, Pawn workflows and the current-state
architecture. The pages retain their addresses for links in the frozen
status archive and give the Git revision for the original delivery records.
The August exact-recovery auction guide had no tracked references. It
described the retired DEA posting and per-tenant migration path, and its
content remains available at `98c46726`. Use the Pawn workflow and statutory
guides for current auction operation and requirements.

The Git inventory found two checkouts, 49 local branch refs and five
stashes. Nine branch tips are reachable from the verified GitHub main
at `4e90e0f1`. The [active work index](active.md) distinguishes the
development and recovery checkouts, the closeout and bulk-release
checkpoints, and branches with separate ancestry.

The older guided import, staged archive, opening, history, file restore
and Party bundle reviews now display reference information when the
current-state workbook is enabled. They omit preparation, confirmation
and cancellation controls that the server already rejects. The retained
source document directory points eligible importers to Business Data.
Saved reconciliation, original evidence and authorized exports remain
available through their existing routes.

All 60 focused PostgreSQL checks passed. The request journeys reopened
saved import pages under the current-state settings and confirmed the old
controls were hidden. The suite exercised the legacy import actions with
the settings off, direct blocked requests, and retained archive and loan
history exports with the settings on.

The command audit distinguished ordinary workbook and worker operations
from retained recovery. The reviewed Linode replay, source-media copy,
source Party preparation and opening/servicing restore commands process
formats or evidence outside the ordinary XLSX contract. Workspace-wide
current-state conversion still serves the unconverted balance cohort.
These entry points need evidence that their recovery and migration
responsibilities are covered before they can be retired.

The release-memo time fix at `d0c68a1c` served as a developer walkthrough.
The named download route resolves the Workspace-owned release and reads
its recorded handover facts. The fixed and configurable layouts both use
the release-memo projection, so the fix reused the existing date formatter
there. Focused PostgreSQL and Chromium checks covered the midnight
boundary, the date-only paper case, and the byte-identical older reprint.
The fixed recovery response now renders the projection prepared by
the view once. Its existing authorization and recovery audit still run
through the issuance service. The issued-document lookup and artifact
retrieval still use the saved fingerprint. All 63 focused checks passed,
including a one-projection assertion for the fixed download, a
byte-identical reprint after the recovery download, and a desktop
Chromium counter journey through release.

## Milestone H progress

The release candidate adds daily buying-price entry and confirmation, Form H
printing, the shared HTMX search feedback component, and an unissued ticket
preview. Issued ticket reprints use the verified saved PDF. See [Status](../STATUS.md)
for the verified desktop, mobile and document cases.

Keep release acceptance separate from product-goal acceptance. The prior
product audit still calls for an owner-led first-use run, physical print and
paper-book reconciliation, qualified statutory procedure review, and a matched
production-shaped database and private-media restore. The checks under this
milestone record which evidence exists and where those reviews still apply.

The exact committed source at `f287c4a8` passed eight integrated checks
on isolated PostgreSQL. Seven Chromium journeys covered desktop and mobile
first-loan setup, register conversion and reprints, historical entry and
bulk release, desktop and mobile counter servicing and corrections, and
Workspace switching. The eighth exercised workbook exchange between
prepared Workspaces. Captures and fictional PDFs were saved with the run
under `.tmp/pawn-product-simplification-20261129/integrated-f287c4a8/`.

The follow-up at `2cef07bf` passed nine Chromium journeys and the
workbook exchange. It added checks for historical terms in New Loan
and dashboard queues and search. The mobile appraisal test initially
opened the legacy form with an appraisal-only policy. The corrected
test explicitly selects the current-state form and passed on rerun.
It verified gold-rate autofill, a preserved staff override, a return
to the suggested amount, and a blank suggestion when the silver
quote was unavailable. This brings the follow-up to ten successful
Chromium journeys and one workbook exchange across the two runs.
Model drift and pending migration checks passed on the rehearsal
database. The logs are under
`.tmp/pawn-product-simplification-20261129/integrated-2cef07bf/`.

### Counter and concurrency regression

The runtime at `cc17dd45` passed 83 checks on isolated PostgreSQL.
They covered mixed-metal valuation and per-item limits, ordinary and
historical entry, top-up and opening-position renewals, corrected
payments and releases, exceptional redemption, auction, and cash report
reconciliation. The top-up journey checked the carried balance, actual
cash and retained collateral. The concurrency cases verified distinct
chronological numbers, a single issue on retry, and a single correction
when two staff confirmations compete for the same batch.

A new payment regression starts two transactions with the same accepted
balance revision. One records the receipt and its audit row. The other
must reload because the balance changed. The accepted principal and
revision move once. Logs are under
`.tmp/pawn-product-simplification-20261129/counter-verification-cc17dd45/`.

On the published draft `0553bba0`, all 67 focused PostgreSQL tests passed
for statutory notices, auctioneer handover, recorded auction, owner
reports and renewal with a top-up. The tests covered evidence windows,
frozen notices, stale handover reviews, restricted Workspace isolation,
custody reversal and reconciliation of actual cash and carried debt.
Nine additional tests on the same revision covered lost-ticket redemption,
an ownership claim after the notice windows, assignment to another
claimant, representative release with a court order or declaration and
bond, redemption before sale, surplus handling and Form E.

### Migration and paired recovery

The published draft head `c21bd503` passed 219 local PostgreSQL
portability tests. The suite covered the five-sheet workbook, guided
openings, retained archives, loan history, file restore and legacy
closed positions. It exercised atomic rollback on stale review or
tampering and preserved supported payouts, allocations, settlement,
custody, original references and retained media. Logs are under
`.tmp/pawn-product-simplification-20261129/pr65-portability-c21bd503/`.

A separate local clone of the retained pilot database advanced from Loans
`0129` through `0133`. Fingerprints for loan identities, saved principal and
product bindings, collateral custody, release references and dates, and
issued-document hashes matched across the two schemas. Restricted read-only
queries saw only their own Workspace's records. The current portfolio
reader returned a balance for all 20 sampled active loans in each Workspace.

An authenticated pass on the retained copy exposed a New Loan error when
an old link pointed to an unavailable series. New Loan now clears that
selection and asks staff to choose a running series. A valid link still
prefills its series. With this fix, 11 lending and reporting page checks
passed in each of JCL, JSK and Lakshmi under the restricted read-only
role. The checks included valid and invalid New Loan links, active and
closed loan records, collateral, releases, loan health and cash daybook.
Home was excluded because it saves the user's last Workspace preference.
All 45 focused PostgreSQL tests passed for series availability, routine
entry and number suggestions.

| Workspace | Loan records | Active loans | Issued-document records |
| --- | ---: | ---: | ---: |
| JCL | 29,953 | 2,441 | 869 |
| JSK | 5,890 | 1,459 | 533 |
| Lakshmi | 12,019 | 2,335 | 2 |

The retained clone checks cover stored document hashes. Chromium reprints
used fictional media. A separate paired recovery rehearsal used the same
candidate source with the earlier fictional PostgreSQL dump and its
matching private-media archive. It applied Loans `0132` and `0133`,
opened all earlier artifacts under the restricted runtime login, and
used the existing workflows to stage two issuance cancellations and three
release reversals. The cancellation and release workflows also exercised
the original ticket and receipt history.

A fresh dump and matching ZIP from that candidate database were restored
into a second empty database and a separate media directory. The restricted
login matched fingerprints across 12 fictional loans, including balances,
payments, and correction audit rows. Authenticated downloads matched all
nine issued PDFs, the statutory auction catalogue and its three evidence
attachments. Auction sale, dated remittance, custody and evidence rows
matched too. The runner and logs are in the same ignored integration
evidence folder as the Chromium run.

The 3 December local candidate `207b8d0c` repeated the fictional paired
recovery through Loans `0134`. The dump and private-media archive were
restored into a fresh database and media directory. The restricted login
matched fingerprints for twelve loans, two cancellations and three release
reversals. Authenticated bytes matched for nine issued PDFs, the auction
catalogue and its three attachments. The ignored evidence directory
`.tmp/pawn-product-simplification-20261129/integrated-207b8d0c/` holds the
runner, log and artifact digests. The production cutover checkpoint requires
its own paired rehearsal.

The local candidate `248b3730` repeated paired recovery from that fictional
checkpoint with a reviewed forward-only register added. A fresh PostgreSQL
dump and matching private-media archive restored into an empty database and
media directory. A restricted runtime login matched all 14 loans, the
register settings, issued ticket identities, the cutoff audit, nine issued
PDFs, the auction catalogue and its three attachments. After restore, both
workbook preview and apply rejected a second reference for the reserved paper
number, and preview accepted an unused historical slot. The runner, log and
receipt are under the ignored local evidence directory
`.tmp/pawn-product-simplification-20261129/integrated-207b8d0c/`.

The JCL pilot completed a matched production database and private-media
rehearsal at checkpoint `20261202T024501Z`. A restricted reader verified
13,083 restored media references. Every cold-restored file matched the
archive, and all 987 saved document hashes matched. See the
[recovery result](https://github.com/rajeshr188/rokkad/blob/d9916f3902be4d279c909edf1ef076ec078c56d9/docs/STATUS.md#jcl-paired-recovery-rehearsal-2-december-2026).
On 2 December the owner confirmed satisfactory paper-book comparison,
physical print results and qualified statutory review. See the
[owner confirmation](#review-record) for the evidence scope.

The local receipt for post-switch recovery point `20261128T121915Z`
lists the encrypted database and runtime archives. The inspected local
artifact folder holds those two archives and the recovery receipts.
A matching private-media archive was unavailable in that folder. Use a
verified checkpoint that pairs the database with the corresponding
private media for a production-shaped rehearsal. The later JCL checkpoint
above supplies the matched pair used for that pilot.

The restricted read-only inventory on the retained Loans `0133` clone
covered all 19 registered file fields and validated the source keys as
archive paths. The counts include historical evidence references and
deduplicate keys within each Workspace.

| Workspace | Distinct referenced objects | Objects with a saved database hash |
| --- | ---: | ---: |
| JCL | 12,927 | 869 |
| JSK | 5,894 | 533 |
| Lakshmi | 12,949 | 2 |

For the first real-data drill, use the owner-selected JCL pilot scope in a
protected recovery location. Derive the object list from the database dump
being restored and record the captured object versions or conditional-read
identities alongside the archive. Verify each saved database hash. For
objects without a saved hash, a conditional read confirms the bytes at
capture time. To claim a historical recovery point for those objects,
verify their version at that point. If historical versions cannot be
established, use a new coordinated checkpoint. Keep the dump and media
isolated throughout restore and release only aggregate results from the
protected location. The JCL drill covers the selected pilot scope.

The 3 December read-only Nanode check sized the full recovery scope at
32,094 referenced objects and 1.16 GiB of media across eight Workspaces.
All references resolved. Capture the dump from the same exported transaction
snapshot used for the reference inventory. During a scheduled write pause,
record the R2 identities and keep the exporting transaction open until
`pg_dump --snapshot` exits. Reopen writes after the snapshot is exported and
the identity manifest is stored securely. A fictional PostgreSQL check reopened
writes before the dump imported the snapshot and verified that the dump
contained only the earlier row. Copy media after reopening using conditional
reads against the captured identities. If an identity changes or a required
object is missing, stop and recapture. Independently restore and verify the
matched pair before accepting it.
The fenced former host had 7.67 GiB free before restore staging. Use a
protected restore target with capacity for the compressed dump, archive,
extracted bytes, restored database and temporary files.

Use the [local pair verifier](../../scripts/verify_pawn_recovery_pair.py)
after restoring a checkpoint. Supply the original database dump and media
ZIP, the cold-restored media directory, the restored database's object-key
inventory with known SHA-256 values, and the protected checkpoint receipt.
Generate the inventory with `collect_reference_hashes(workspace_ids)` from
the [media reference registry](../../apps/orgs/services/storage_references.py)
inside a restricted read-only session on the restored database. Save the
JSON mapping in the protected location. The registry uses saved checksums of
the stored bytes, including eligible ticket snapshots and exact legacy media
receipts. Objects without a saved digest still appear in the inventory.
Conflicting saved checksums for one key stop the check.
The verifier matches all database references, archive entries and restored
files. An extra file in the restore directory fails verification. It checks
each file against the archive member and reports aggregate counts and digests.
Keep the reference inventory and restore material in the protected location.

The verifier passed against the retained fictional pair. The read-only
inventory covered all 19 installed media fields and seven referenced objects.
The shared checksum inventory matched the saved digest for each of the seven
restored objects. Focused checks rejected a different database dump, missing
references, changed bytes and an unsafe archive path.

### Pre-reopen rollback rehearsal

The local rehearsal restored the earlier fictional database and its
matching private-media archive into two fresh copies. The source at
`141bf44b` read the restored Loans `0131` copy, the source at
`a1233fda` migrated the other copy through `0133`, and the rehearsal
returned to `141bf44b` with the retained `0131` database and media.

Each stage checked the migration leaf and used a restricted login in a
read-only transaction. The normal loan list and detail routes opened in
two Workspaces. Four loan records and their selected balances, payments
and releases had matching fingerprints. Two issued PDFs and four
statutory downloads matched their saved hashes at each stage. The local
evidence is under `.tmp/pawn-product-simplification-20261129/rollback-a1233fda/`.
This rehearsal covers the pre-reopen choice on fictional data.
Production-shaped database and media recovery and preservation of
accepted writes after reopening remain separate acceptance items.

### Owner print and calculation review

The published draft `c21bd503` and production predecessor `141bf44b`
resolved identical ticket layouts and print profile definitions on the
same retained clone. The comparison used the restricted PostgreSQL role
in read-only mode and covered four JCL, two JSK and two Lakshmi registers.
Their saved layout and print-profile assignments and paper geometry
matched. Stored artifact references and hashes also matched across
869 JCL, 533 JSK and two Lakshmi issued-document records.

All 54 focused document, print-profile and overlay checks passed on
the published draft. The earlier fictional original and corrected
tickets rendered with the same A4 geometry. Visual inspection of the
first page found the same printed number and visible signature spaces.
The retained comparison checked stored hashes. Physical printing and
reading the corresponding private-media bytes are still open.

The [owner preview on port 8017](http://127.0.0.1:8017/) serves the deployed
source `d7292de3` on the isolated owner-review database.
On 30 November the local database was restored from the saved review dump,
upgraded through Loans `0133` and checked under its restricted role. The
fictional loan list, loan detail and release list returned HTTP 200 with an
authenticated review session on the deployed revision. The completed
[sample Form H](http://127.0.0.1:8017/w/current-state-origination/loans/internal/releases/2/form-h.pdf)
also returned a PDF after sign-in. Earlier authenticated checks on
`423ef14c` opened the fictional loan and verified the register prompt for an
old link. Production serves `d7292de3`. Use the local review account for any
practice operation that saves a record.

The [calculation review](../domain/pawn-mvp-calculation-review.md#candidate-counter-sample-for-owner-review)
now includes the amounts and printed records from the exact candidate
counter journey. The sample distinguishes the original ₹110 receipt
from the void and replacement, and ties the ₹400 release memo to its
settlement receipt and to the Form E preview.
The focused Chromium follow-up passed and saved the voided, replacement
and settlement receipts in `outputs/pawn-simplification-owner-review/`.
The rendered samples show the same ticket and the reviewed cash amounts.

New release memos now print the handover date and time using the existing
local document format. Date-only paper handovers keep their existing
wording. Previously issued memos are retrieved using their saved issue
identity and bytes.
All 13 focused checks passed, including fixed and configurable output
across midnight, date-only evidence and a byte-identical reprint of an
older memo. The desktop Chromium run generated a new memo and its
rendered return time fits on one line.

#### Owner review on the local preview

1. Sign in with the local review account and open the fictional
   [RV-00001 loan](http://127.0.0.1:8017/w/current-state-origination/loans/current/3/).
   Use the fictional Workspace for any action that saves a change.
2. Check that the original ₹500 principal and ₹100 payment leave ₹400
   outstanding. Open the payment receipt and review the settlement and
   handover on the loan. Confirm the fictional handover to generate its
   Form H receipt, or use the completed release from the correction sample.
3. Print the ticket, payment receipt and Form H using the printer,
   stock and scaling used at the counter. Check the margins, signature
   space and legibility of the ticket number, business date and amounts.
4. Compare the [correction sample](../domain/pawn-mvp-calculation-review.md#candidate-counter-sample-for-owner-review)
   with how staff would correct a receipt and then release a pledge.
   Record any extra steps or unclear fields. The sample carries its own
   voided and replacement receipts.
5. Record whether the workflow, amounts and prints are acceptable, or
   identify the screen, calculation or printed field that needs a change.
   Include the printer, paper size and scaling when reporting a print issue.

The saved fictional print samples let staff check the stationery without
recording a release. In the local checkout, open `form-h-paid.pdf` and
`form-h-manual.pdf` in
`.tmp/pawn-product-simplification-20261129/form-h-visual/`. Both are
one-page A4 samples. The paid sample totals ₹5,310.55 from ₹5,000.50
principal, ₹300.05 interest and ₹10.00 fees. The manual sample leaves the
amounts blank and directs staff to the earlier receipts. Use these two
files to review the layout, amount columns, and signature space on the
intended paper and printer.

Use the separate fictional counter journey under
`outputs/pawn-simplification-owner-review/` to review the ticket,
payment correction and cash reconciliation. Its saved release payment
receipt records ₹400 of principal and zero interest and fees.

For a Form H and payment receipt comparison on the same loan, use fixture
`RV-00002` in the local preview. Both its [Form H](http://127.0.0.1:8017/w/current-state-origination/loans/internal/releases/2/form-h.pdf)
and [linked payment receipt](http://127.0.0.1:8017/w/current-state-origination/loans/current/4/payments/3/receipt.pdf)
show ₹700 principal and zero interest and fees. The payer is unrecorded
on the receipt and left blank on Form H. For the physical review, check
both documents on the intended printer and record how staff would obtain
and record the missing payer particulars.

The [paper-register review](#milestone-e-progress) lists the seven registers
that still need comparison with their paper books. Resolve each flagged
date or format against its source before considering a numbering change.
The [statutory traceability guide](../domain/pawn-mvp-statutory-traceability.md)
lists the questions for the qualified reviewer. The JCL pilot's matched
database and private-media restore is recorded under
[paired recovery](#migration-and-paired-recovery).

#### Review record

On 2 December 2026 the owner confirmed completion of the paper-book
comparison, physical print checks, qualified statutory review, counter
walkthrough and calculation check. The owner's summary confirmation did
not include individual register findings, printer settings, qualified
reviewer details or walkthrough measurements.

Record each result as accepted or needs changes. Include the workspace or
fixture, reviewer, date and the evidence or issue. Keep customer details in
the workspace or private review record.

| Review | What to record |
| --- | --- |
| First use and counter operation | Have an owner start a trial, finish business setup and issue the first ticket. Have a staff operator find an existing loan, check payoff, record a payment correction and release a pledge in the fictional workspace. Record elapsed time, prompts that required help and whether the amounts reconcile. |
| Counter prints and calculations | Record one result per printer and stock used for JCL and JSK, plus Lakshmi if it uses a different setup. Check a loan ticket, payment receipt and Form H at the usual scale. Compare the amount on each document with the settled balance and the daybook. Record any clipping, unclear fields or mismatched amounts. |
| Paper registers | Record findings for the seven flagged registers in [Milestone E](#milestone-e-progress). For the first pilot register, compare the latest paper ticket and proposed next number before changing the numbering mode. |
| Statutory procedures | Record the qualified reviewer's source, effective date and finding for each open row in the [traceability guide](../domain/pawn-mvp-statutory-traceability.md). Record the operating procedure and responsible person for each licensed location. |
| Paired recovery | The JCL pilot passed. The [paired recovery evidence](#migration-and-paired-recovery) identifies the checkpoint and results. Archive digests are retained in the protected receipt. |

### Trial, billing and account access verification

The local suite at `d0c68a1c` passed 214 of 221 tests on isolated
PostgreSQL. It covered no-payment trials, access expiry, annual and
recurring payments, failed-renewal recovery, duplicate callbacks,
refunds, and restricted Workspace access. Seven account-journey tests
stopped while creating a test Workspace because the reused test database
lacked the seeded Owner role. The account test now creates its fixture.
All ten account tests passed on both the reused and freshly migrated
databases. Two offline Chromium walkthroughs passed on the fresh database.

The walkthroughs checked the new-owner billing screens and the subscribed
owner's route from dashboard to invoices at 360, 390 and 1,365 pixels.
The existing first-ticket browser journeys started a trial and issued a
ticket at desktop and mobile widths. The billing tests used fictional
provider responses. The pilot still needs evidence from its configured
payment provider and an observed operator session.

### Monthly statement workload

The local PostgreSQL benchmark reconciled closing principal across 5,000
fictional active loans with accepted balances. It used 24 queries and
took 0.39 and 5.63 seconds in separate runs. The 10,000-loan historical
fixture reconciled closing principal and disclosed unavailable earlier
history. With the existing selector it used 126 queries and took 14.12
to 32.29 seconds across unprofiled observations. The first run exceeded
the existing 30-second test limit.

An attempted cutover query rewrite took 91.95 seconds on the same
fixture as a 21.62-second baseline and was discarded. The execution
plan showed that each historical balance row also loaded the complete
borrower record. The monthly balance reader now loads the loan, policy
and provenance it needs and uses the already validated inputs for
each reported date. Earlier-history warnings and evidence validation
are part of the same read.

On the 10,000-loan fixture, the final candidate ran in 21.15 and 20.71
seconds under a restricted PostgreSQL role, with 126 queries per run.
The full statement and warnings matched the baseline, which ran in
22.04 and 21.36 seconds. The 5,000-loan accepted-balance regression
reconciled in 26.32 seconds with 24 queries. All 44 report, compact
position and workload checks passed. Timings varied across sessions.
The checks measure the selector with fictional data and exclude page
rendering and concurrent workloads.

### Mixed monitoring workload

The local load driver now creates historical synthetic seed loans on
their actual fictional issue dates with quotes recorded on those dates.
When it expands the test portfolio, it attaches each loan's policy and
disbursal snapshots after the matching rows exist. This keeps PostgreSQL
integrity checks and Workspace isolation active throughout setup.

The two-Workspace smoke run refreshed all 50 active loans after a quote
change. It observed completion at 31.63 seconds against a 60-second
target, with no worker or foreground errors.

The same candidate at `52f63451` refreshed all 2,000 active loans across
two fictional Workspaces, with 400 closed loans retained in the dataset.
Two restricted-role workers completed the wave by the 368.75-second
observation, inside the 600-second test window. The source quote and
sampled canonical balances matched. There were no worker or foreground
errors.

| Foreground operation | Samples | Median | 95th percentile |
| --- | ---: | ---: | ---: |
| Monitoring list and summary | 58 | 0.83 s | 1.22 s |
| Repayment and reversal on command-created seed loans | 58 | 0.42 s | 0.49 s |

These are isolated service timings on the mixed legacy contract fixture.
Browser rendering, current-state-only portfolio throughput and launch-scale
capacity remain outside this measurement. Raw output is under
`.tmp/pawn-product-simplification-20261129/monitoring-52f63451/`.

At `3029e771`, the local PostgreSQL current-state workload issued 100 loans
through the current origination service across two fictional Workspaces.
Two restricted-role workers ran alongside 51 pairs of portfolio reads and
payment-and-void operations. The first worker passes took 8.22 seconds
including the foreground activity and assessed 99 loans. A second pass
completed the remaining assessment. All 100 final exposures matched the
canonical current positions, all collateral values matched the seeded
quote, and both Workspaces stayed isolated.

| Foreground operation | Samples | Median | Maximum |
| --- | ---: | ---: | ---: |
| Monitoring list and summary | 51 | 0.088 s | 0.125 s |
| Current payment and void | 51 | 0.070 s | 0.118 s |

This run measured first assessment and concurrent service calls on the
local host. The local driver and output are
`.tmp/current_monitoring_benchmark.py` and
`.tmp/current-monitoring-3029e771.log`.

A follow-up at `aa177e58` ran four consecutive quote waves against the same
100-loan workload. Before each refresh, publishing the new quote cleared the
current assessment count in each Workspace. After each refresh, all 100
assessments referenced their own Workspace's new quote and matched both the
updated collateral value and the canonical balance. The two workers recorded
no errors across 400 verified assessments and 168 foreground operation pairs.

| Quote | Worker time through catch-up | Portfolio median | Payment and void median |
| --- | ---: | ---: | ---: |
| ₹3,000 | 7.95 s | 0.096 s | 0.070 s |
| ₹3,200 | 7.31 s | 0.137 s | 0.073 s |
| ₹2,800 | 7.77 s | 0.130 s | 0.073 s |
| ₹3,300 | 8.68 s | 0.089 s | 0.071 s |

Each wave finished before the next quote was published. Overlapping quote
waves, sustained production-scale activity, and HTTP rendering remain outside
this local service measurement. The local driver and output are
`.tmp/current_monitoring_quote_waves.py` and
`.tmp/current-monitoring-quote-waves-aa177e58.log`.

At `085e25ba`, the local HTTP variant substituted authenticated Loan Health
requests through Django middleware and template rendering for the selector
calls. Each of the 79 timed requests returned HTTP 200 and a 50-loan page
scoped to the expected Workspace. Across three quote waves, the per-wave
median request time ranged from 0.250 to 0.264 seconds, with a maximum of
0.346 seconds. The workers caught up in 8.70 to 9.49 seconds per wave.
All 300 results matched the active quote and canonical position. This run
used Django's in-process client and excludes network, browser and Nanode
capacity measurements. The local driver and output are
`.tmp/current_monitoring_http.py` and `.tmp/current-monitoring-http-085e25ba.log`.

The authenticated loan directory was also measured on the retained
read-only JCL, JSK and Lakshmi copy at published draft `0553bba0`. Three
active and three closed requests per Workspace all rendered successfully.
After the first request in the application process, active responses took
0.15 to 0.20 seconds. Closed responses took 0.28 to 0.67 seconds. JCL's first
active request took 1.72 seconds, with 0.13 seconds inside database calls.
An earlier probe recorded 13.30 seconds for its first JCL directory
request. The repeat did not reproduce that delay. These are single-process
local page-render timings. Browser navigation and production tail latency
remain unmeasured.

### Commercial readiness assessment

The integration diff against verified GitHub main `4e90e0f1` passed
Ruff, Black, documentation links, archive integrity, repository hygiene
and the counter and directory JavaScript checks. Formatting commit
`e468002d` preserves identical Python syntax trees in all 47 files it
touches. Hosted verification and owner acceptance are tracked separately.

[PR #65](https://github.com/rajeshr188/rokkad/pull/65) targets `main`.
Earlier draft head `423ef14c` preserved the initial integration evidence. The
[first hosted run](https://github.com/rajeshr188/rokkad/actions/runs/46215833132)
on `c21bd503` and the
[run on `0553bba0`](https://github.com/rajeshr188/rokkad/actions/runs/46218110743)
ended before the selection and Python quality jobs started. The
[run on `fcc7f226`](https://github.com/rajeshr188/rokkad/actions/runs/46221084888)
and the [run on `423ef14c`](https://github.com/rajeshr188/rokkad/actions/runs/46234133128)
reported the same account payment or spending-limit restriction. Local
selection requires eight database jobs and browser checks for this
diff. The local integration run passed all 75 JavaScript checks and
121 of 127 Python operator and CI checks, with six skipped.

The 30 November release review ran 115 Django checks on disposable PostgreSQL.
Seven owner journeys still expected the retired release-memo button. After
updating them to verify Form H on both detail pages and continued access to
saved memo PDFs, all seven passed again. The other 108 passed in the initial
run. Nineteen backup retention checks passed in a Linux container. Production
preflight verified 12.1 GiB of free space and the existing recovery coverage.
The smaller journal cap requires verified custody of the affected archives
before activation.

[The first full hosted run on `1ffe2275`](https://github.com/rajeshr188/rokkad/actions/runs/46400836490)
passed Python quality, portability, rates and boundary checks. Its billing
suite found that the landing page omitted annual pricing when the offer was
public. The foundation suite's JavaScript test lacked the focus behavior
provided by a browser button. The annual-offer visibility test and all 69
JavaScript checks passed locally after those corrections.

The loan regressions also exposed stale counter and risk fixtures, a
pledge-book query assertion that counted unrelated history lookups, and
missing Hindi translations for the monitoring field groups. The correction
and grouping checks passed on disposable PostgreSQL. The new monitoring
scope still requires a linked amendment to change an existing policy.
The first-use monitoring form also states which settings apply to existing
loans and which set new lending terms. Its open-state and Hindi setup checks
both passed locally.

[Hosted run 46405548558](https://github.com/rajeshr188/rokkad/actions/runs/46405548558)
passed on `d7292de3`. PR #65 merged into `main` at `5a5c2030` with the same
source tree. The exact production artifact was verified after loading and
recovered from the private backup store using the owner key. An isolated
production backup passed upgrade and rollback from Loans `0131` to `0133`
and back, with seven lending-data fingerprints preserved.

The first live attempt reversed its schema changes before reopening after
a blanket grant failed on a retained table. The retry verified the existing
runtime permissions, passed 18 authenticated routes and three retained PDF
hash checks across JCL, JSK and Lakshmi, and reopened production after 236
seconds. Loans `0133`, the three matching runtime readers, public HTTPS,
169 forced-RLS tables and post-switch backup `20261130T114316Z` were verified.

The server freed 331 MiB by removing two redundant encrypted runtime
downloads after checking their protected off-server bytes. The installed
backup policy remains in service. The follow-up implementation preserves
the server's incomplete-upload reporting and passed 20 Linux retention
tests. Operator activation remains pending. On 30 November 2026, with owner
approval, 21 archived production journal files (1,098,907,648 bytes) were
encrypted and saved to Rokkad's private recovery bucket. A full download
verified the encrypted object, and a local restore check with the owner key
verified the inventory and every file hash without saving plaintext. The
original journal fingerprints were confirmed. The active journal cap remains
1 GiB. The proposed 512 MiB cap still awaits activation.

The [review record](#review-record) records the owner's confirmation and
the matched JCL restore. It includes the evidence limits for this pilot.
The starting ratings are the owner's assessment. The comparison below
records measured changes and conditions for broader rollout.

| Area | Starting rating | Candidate evidence | Open acceptance |
| --- | ---: | --- | --- |
| Repository maintainability | 5/10 | The release-memo walkthrough traced both layouts to the same formatter and removed a repeated projection. Git tree counts rose from 1,363 to 1,365 tracked documentation files and from 872 to 877 Loans files between `4e90e0f1` and deployed source `d7292de3`. | Resolve the retained Git and documentation inventory. |
| Architectural simplicity | 5/10 | The ordinary workflow map identifies the origination, servicing, closure and recorded-balance paths. The released-loan correction was reconciled across the daybook, Monitoring and workbook. | Verify the remaining compatibility callers and their recovery cases before retirement. |
| Loan editing and corrections | 6/10 | Counter journeys exercised the balance review, retained voided receipt, replacement payment and release. A separate restore preserved issuance cancellation and release reversal evidence. | Owner reviews the amounts, documents and correction steps. |
| Statutory readiness | 6/10 | Form E, the cash daybook, release documentation and the statutory guide identify recorded amounts, unconfirmed earlier cash and external steps. | A qualified reviewer confirms applicability and the procedures used at each licensed location. |
| First-time onboarding | 7/10 | Desktop and mobile Chromium journeys started a free trial, set up the register and issued the first ticket. | An owner completes the same sequence without coaching and records elapsed time, attempts and assistance. |
| Counter operations | 8/10 | Desktop and mobile runs measured payment, correction and release actions. The integrated run also covered historical entry and bulk release. | Observe a staff operator and check physical ticket and Form H output on the intended printers. |
| Lending terms and settings | 8/10 | The setup shows where effective values come from. Targeted checks verified clearing an individual override and retaining earlier terms. | Confirm the shown defaults and accepted calculations against the operating rules and sample prints. |
| Pawn lending functionality | 8/10 | Integrated and targeted checks covered normal servicing, historical entry, repayment, custody, correction and auction evidence. | Review exceptional claimant, auction and filing handoffs with the relevant operators. |
| Monitoring and reporting | 8/10 | Corrected release reconciled across reports and workbook. Monthly reports reconciled 5,000 active and 10,000 historical rows. A restricted two-worker monitoring wave refreshed all 2,000 active loans while foreground work continued. | Verify sustained performance and freshness at the intended operating scale. |
| Data portability and recovery | 8/10 | Workbook exchange and fictional paired recovery passed. The production database backup passed isolated forward migration and rollback with seven matching fingerprints. The matched JCL pilot verified 13,083 restored files and 987 saved document hashes. | The production media rehearsal covered the JCL pilot scope. |
| Loan numbering | 9/10 | Targeted checks covered concurrent issue and earlier insertion. The converted-register journey preserved a reprint and the retained migration preserved recorded references. | Reconcile seven retained registers with their paper books and confirm the physical ticket samples. |

## Final Phase 1

### Pilot operational release

The [ordinary entry rule](../flows/unified-loan-recording.md#phase-1-counter-entry)
supersedes earlier instructions to enter an opening position for delayed pledges.
Use one combined review with the pending vault count and release changes.

| Acceptance | Evidence to retain |
| --- | --- |
| Ordinary and delayed issue | Signed review, original item rates, real date, separate creation time, Active loan, one dated payout on retry, no invented receipts. Desktop and mobile counter journeys cover a delayed chronological ticket followed by a partial payment, combined return, ticket and receipt PDFs. |
| Existing agreements | Recorded simple and compound positions, unknown and confirmed original payouts, dated reporting and later servicing remain covered independently of the ordinary form. |
| Settlements and custody | Individual pickup, independent decisions, combined payment, placement capacity, stale selections, unresolved missing items and workspace count with unticketed stock. Verify real packets with the owner. |
| Portability | Excel carries real dates, agreements, receipts and custody state. The complete owner copy additionally restores packet locations, verification history and renewal evidence. Confirm subsequent handover adds no receipt. |

### Deployment preflight and reconciliation

- Keep detailed evidence private. Record the approved head, clean main tree,
  successful exact-revision checks and tested main image ID, checksum and
  revision. Check the diff and migration plan. Stop on unexpected migrations.
- Obtain owner cutover authorization. Verify available disk, memory, reader
  health, backup timers and a maintenance window. Keep current capacity.
  Use isolated checks outside live web workers.
- Drain writes and background work. Capture a consistent fresh encrypted
  database, referenced media and receipt checkpoint. Verify remote readback,
  restore tooling and recoverable prior image before switching readers.
- Compare per-workspace loan counts, principal, interest, fees, genuine
  receipts and payouts by actual date, ticket identities and sequence
  positions, saved agreement digests, custody and locations including
  paid-held stock, document and media references before and after.
- Verify restricted-role isolation, authenticated read-only loan and vault
  screens, static assets and all reader image IDs. Stop on any mismatch.
  Protect new transactions. Never restore an earlier database over new writes.
- Resume work and timers only after reconciliation. Verify health, resource
  pressure, encrypted runtime recovery and the next backup. Keep numbering
  activation and physical verification separate.

### Existing acceptance evidence

| Responsibility | Local evidence and remaining acceptance |
| --- | --- |
| Storage | Owner sidebar, standalone named boxes, retained hierarchy, signed stock selection, atomic placement and transfer, and numbered groups on a ticket. Existing location capacity counts articles. Recheck physical labels and actual locations with the owner. |
| Count | Workspace, licence, register or location. Frozen packet membership and paid status, sealed count versus article check, duplicate scan rejection, resumable sessions and retained discrepancy controls. Test with actual scanner before counter use. |
| Copy | Cloud owner-copy test covers packet grouping, signed copy, completed count, renewal and restored original evidence. Older article-only sessions stay article-only. |
| DP3 and DP4 | The [common facts reader](../implementation/phase1-business-facts.md) uses existing Cloud copies and completed legacy reviews. Removed direct Excel apply on upload and the test-only historical preview alias. Keep legacy intake for disabled workspaces, reviewed evidence readers, per-article actions and original storage hierarchies. Each has distinct consumers. |
| Host | See the capped workload below and earlier small-host operating limits. Retain production capacity. |

An assigned number groups held articles on one pledge. The initial group is
1 for convenience. It does not certify that the packet was ever seen, or
that a historical loan had only one physical package. Confirm multiple
packets before starting a count. A count freezes expected membership, not
business activity. After a move or return, review the individual records.
A completely unidentified object requires owner investigation. Never make
up a ticket or attach it to an arbitrary pledge.

### Capped workload, 22 December

Fictional rows only. PostgreSQL 16 and the application shared a local
Docker host on an internal network, with 0.4 CPU / 300 MiB and 0.6 CPU /
724 MiB respectively, no swap. One job at a time. An existing Linux image
plus the locked Excel dependency and tracked files exercised the worker and
authenticated Django client under a restricted role. Fixture shape was
29,953 loans (27,512 earlier closed positions), 5,919 customers, one
register, 3,331 articles, no payments or rates and no media corpus.
Timings include local processing, exclude internet and physical scanners.

| Check | Observed |
| --- | --- |
| Counter repeat at a039e70d | Loan list 608 ms, detail 302 ms, stock 265 ms, freeze 615 ms, record 115 ms, resume 138 ms. Client process peak 181 MiB. |
| Worker at 7199a641 | Excel 27.9 s, 2,032,927 bytes. Reader accepted all loans in 17.6 s. Combined Form E 67.1 s, 3,764,098 bytes. Highest of these process peaks 224 MiB. |
| Encrypted business copy | Write 7.7 s, 1,492,796 bytes. Preview left zero loans. Confirmed restore produced 29,953 with matching principal, interest, 6,662 frozen rows and four sealed article observations across two sessions. |
| Restore planning | Preview and apply took 398 + 381 s originally. With a039e70d's transaction-local planning change, 249 + 237 s, 188 MiB peak and original plan mode restored. Same archive and limits, separately restored and analyzed baseline without transient jobs. Single trials, cache and statistics can vary. Receipt and deferred checks still run. |
| Independent recovery | Two-workspace database 98.9 MB. Custom dump 4.40 MB in 2.7 s. Fresh database restore 35.0 s, same aggregate checks. Three synthetic databases together used 550 MiB including cluster overhead. |
| Deployment checks | Fresh migrations including loans 0138-0140 and portability 0036 passed. Updated source, migration check, Django check and static collection passed (three commands 20.9 s). Application files with static output 38 MiB. |

Container peaks including cache were 476.3 MiB application and 300.9 MiB
database. PostgreSQL reached its memory limit and reclaimed pages. No OOM
kills. Stagger copies, backups and reports. Retain the single-worker trial
guidance above. The trial did not reserve host OS memory, enforce a 25 GB
disk quota, exercise a new release image or measure sustained concurrent
counter traffic. Real media, retained images, WAL and backup scratch space
must fit independently. The earlier isolated host trial covers private media
and encrypted recovery. Neither result approves a production downgrade.
