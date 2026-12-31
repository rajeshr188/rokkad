---
status: archived
owner: project
updated: 2026-12-31
tags: [status, release, housekeeping]
---

> Snapshot from 31 December 2026. Earlier instructions and approvals apply only to the work recorded here.
> See the [current guide](../../../STATUS.md) or the [original text](STATUS.md.source.txt).

# Status

## Phase 1C review candidate

Shared issue and conversion checks preserve contractual terms and custody.
New separate payout selection, Khata account creation and Funding origination
routes are retired. Retain delegated handovers, existing servicing, returns,
historical readers and access controls. The scoped C3 work is closed.
Further removals require proven replacements or reconciliation. No rollout.

## Test consolidation

Loans uses five measured shards. Full checks also run Billing and Rates
against separate fresh copies of the job-local migrated database. Keep
populated upgrade and restricted-role checks independent. The boundary
suite includes previously unselected modules, including Workspace role
DML. For earlier slug routing decisions see the [historical status](../2026-09-09/STATUS.md).

## Operational scope

Counter text searches reuse the first page and count in memory when the
entire result fits. Broad searches keep exact totals. Portfolio review
reads alerts only for comparable saved assessments. Report preparation
fetches Workspace and actor together and skips expired summary payloads
during cleanup. Backup health checks the file named by a checksum when
present. Keep independent byte verification, restore and monitoring drills.

Daily monitoring and infrastructure capacity stay unchanged. Counter and
dashboard latency under concurrent jobs, assessment catch-up, verified
four-hour backup coverage and complete two-hour recovery remain release
gates. No real data, scheduled job, deployment or schema change is needed
to run these regression checks.

## Public routes and loan forms - 31 December 2026

The legacy public URL configuration reuses the active public routes.
One portal test now checks all six routes in the Workspace URL configuration
and rejects both lookup by path and reversal by name in both public configurations.

Auction, repayment, renewal and notice views share the action form renderer.
Notices and financial actions share the existing balance lookup for display.
Unavailable balances remain distinct from zero and permission failures propagate.
Loan forms share widget classes while batch and closure forms preserve custom
classes. No change to posting, permissions, schema or deployment.

Local checks passed for 84 database-free Django tests and 347 tests in
the isolated PostgreSQL lab. Separate auction sale and remittance checks
confirmed the shared template context and rupee amounts. Python quality,
import boundaries and documentation links passed.

## Loan health under load - 31 December 2026

[PR 103](https://github.com/rajeshr188/rokkad/pull/103) merged at f30778fe.
All 11 applicable [main checks](https://github.com/rajeshr188/rokkad/actions/runs/52806182788)
passed. The follow-up reads pending counts from the displayed summary,
checks financial evidence and freshness separately and limits alert
detail joins to one page. It changes no writer, migration or deployment
settings.

The [9,000-loan rehearsal](../../../plans/phase-1a1.md#loan-health-during-catch-up-on-31-december)
reduced the time to read stale evidence. The first combined run still
missed the counter targets. Keep daily monitoring. Require repeatable
results on the integrated build, operator sign-off and independent
recovery before rollout.

## Workspace template cleanup - 30 December 2026

The local cleanup branch includes PR 103 at `f30778fe`. The
[active plan](plans/active.md) now separates release gates from the
[completed Phase 1A review](../../../plans/completed.md#phase-1a-release-checkpoint).

Removed two obsolete navigation layouts and seven superseded dashboard,
Workspace and invitation templates. Existing URLs, redirects and the
public tenant page remain in place. Navigation tests render the live
menu and check that older links still reach the current Workspace list
or invitations page. The icon check now covers every HTML template.
Removed five redundant imports from loan entry and draft splitting.
No schema, permission or financial changes.

Locally, 71 Django checks passed without a database. The 129-test
PostgreSQL run exposed three stale expectations for the home, pricing
and FAQ pages. Updated the assertions to match the existing pages.
All seven public and authentication tests and the Workspace navigation
journey passed on a fresh database. All 78 JavaScript tests passed.
No deployment.

## Phase 1 monitoring and counter optimization - 30 December 2026

[PR 102](https://github.com/rajeshr188/rokkad/pull/102) integrated at
ac0c53d1. All 11 applicable [main jobs](https://github.com/rajeshr188/rokkad/actions/runs/52767461478)
and four local browser tests passed there. The follow-up preserves
per-loan locks, evidence rechecks and the daily worker. It reduces query
construction for monitoring, repeated Loan health calculations and
directory link validation.

In the [matched trials](../../../plans/phase-1a1.md#faster-evidence-checks-and-counter-reads-on-30-december)
300-loan batches averaged 28.9% less elapsed time. The full interrupted
scan took 271.86 s to the final alert with the host tests stopped and
479.83 s under contention. One guest-only report priority trial met
the daily-mode screen targets but missed Loan health during catch-up.
No deployment settings changed. Keep the pilot, representative load,
operator testing and independent recovery open before rollout.

## Phase 1 counter performance - 30 December 2026

The verified [PR 101 main build](https://github.com/rajeshr188/rokkad/actions/runs/52750801105)
passed its 11 applicable jobs and independent image verification. Four
browser checks passed locally at fc7be674. In the isolated 2 GB guest,
direct collateral PDFs timed out and lookup P95 reached 37.209 s.
The last alert resolution was observed 414.74 s after timer start. The
interrupted scan restarted and reviewed 8,999 active loans with no skips
or errors. The five-minute allowance still failed.

The [background PDF change](../../../adr/2026-12-30-background-collateral-pdf.md)
uses the private report worker above 100 matching loans. Migration 0145
extends the report section constraint. Loan health groups the saved
assessment totals and omits unused register and severity queries on the
page. Full summary readers retain both breakdowns. All 130 focused
reporting, monitoring and dashboard tests passed locally. The synthetic
upgrade through 0145 preserved the recorded totals and restricted reads.

The [revised trial](../../../plans/phase-1a1.md#counter-load-and-catch-up-on-30-december)
delivered the prepared PDF twice without timeouts. With more CPU allowed
for the test review, lookup P95 reached 1.168 s and the last alert took
332.85 s. Both still miss target. Keep the daily worker. No production
CPU or timer change follows. Operational acceptance, independent recovery
and operator checks remain open.

## Phase 1 release archive check - 30 December 2026

The [main build at 71a0a063](https://github.com/rajeshr188/rokkad/actions/runs/52744841857)
produced a matching checksum but included an extra attestation manifest.
The release verifier rejected that archive. Do not promote it.
The foundation job now uses the production builder's single-platform
settings and checks the saved image against the revision, engine identity
and ordered layers on PRs and main. Only eligible main runs upload it.
Verify the downloaded replacement and complete the
[operational checks](../../../plans/future-work.md#milestone-0-deferrals) before rollout.

## Phase 1 integrated on main - 30 December 2026

**Development baseline** `860bdc43ee2ce3c297fc654cc8632602b60b103b`.
The monitoring and optional Jewellery changes are integrated. All three
merges preserved the exact file trees checked on their PRs.

| Scope | PR checks | Main checks |
|---|---|---|
| [Monitoring #97](https://github.com/rajeshr188/rokkad/pull/97) | [cfac277c](https://github.com/rajeshr188/rokkad/actions/runs/52717044882) passed | [439a96b1](https://github.com/rajeshr188/rokkad/actions/runs/52721118175) passed |
| [Jewellery and shared checks #98](https://github.com/rajeshr188/rokkad/pull/98) | [7937c791](https://github.com/rajeshr188/rokkad/actions/runs/52722420093) passed | [ae1fcab2](https://github.com/rajeshr188/rokkad/actions/runs/52726151030) failed in the counter browser test |
| [Review button #99](https://github.com/rajeshr188/rokkad/pull/99) | [862cf9a6](https://github.com/rajeshr188/rokkad/actions/runs/52728408565) passed | [860bdc43](https://github.com/rajeshr188/rokkad/actions/runs/52731737403) passed |

The PR 98 navigation fix passed all 16 management shell tests. At ae1fcab2,
34 focused tests passed in the isolated Windows lab, including seven browser
journeys, the mixed-workspace copy and the Workspace registry. Hosted CI
exposed an early form submission. The updated counter test passed locally
and in CI with the script blocked on one visit and enabled on the next.

At 860bdc43, 39 focused checks passed locally in 312.335 seconds including
setup and teardown. This repeated the 34 checks and added five restricted-role
Loans isolation tests. No failures or skips. The eight hosted Django groups
reported 5,291 test executions. The local and hosted groups overlap.
The full workflow took 18 minutes 45 seconds. It built and verified the
image on this revision. Verify the matching image again before rollout.

[Development readiness](../../../plans/milestone-0-consolidation.md) is complete.
[Production readiness](../../../plans/future-work.md#milestone-0-deferrals) remains
open. The last documented deployment is PR 88. No release or activation
of Jewellery is implied. The [financial requirements](../../../implementation/finance-readiness.md)
are approved. Obtain separate implementation authorization before starting
Phase 2.0.

## Jewellery review controls - 30 December 2026

The first main run after PR 98 lost the entry form during the approval
return journey. The form could submit to a JSON endpoint before the deferred
script installed its handler. Review now stays disabled until the handler
is ready. The counter browser test blocks the script for one navigation,
checks that review is unavailable, then reloads with the script and
continues through count, observation and approval return. No changes to
the settlement, posting or confirmation rules.

## Phase 1 development integration - 30 December 2026

The owner approved [parallel milestones](../../../plans/milestone-0-consolidation.md#parallel-milestones).
The whole-server trial and the independent recovery exercise are release
checks. The new order supersedes the 29 December sequencing below.
Use a fresh clone of the rewritten repository. Earlier dated commit IDs
describe the original history. Do not merge or push from an old clone.

The combined review includes the monitoring changes in PR 97, Jewellery
through 934726b2, an isolated Windows lab, repository hygiene checks and
browser coverage for shared navigation and trading. See the checked revision above. Keep
Jewellery rollout disabled and retain daily monitoring. No deployment,
production verification or financial implementation is part of this work.

PR 97 merged at 439a96b1. The initial PR 98 hosted run exposed a missing
Workspace identity in the management shell. Jewellery navigation now
requires a matching, nonempty Workspace context before checking access.
The shell regression checks that the ordinary routes remain available
and the Jewellery link stays hidden without that context.

## Phase 1A.1 whole-server acceptance scope - 29 December 2026

The owner confirmed [whole-server acceptance before integration](../../../plans/phase-1a1.md#next-milestone).
Skip four-hour backup frequency verification for this milestone. Keep the
independent two-hour restore test and all existing backup safeguards.
The frequency finding remains open separately for release review.
[Hosted checks](https://github.com/rajeshr188/rokkad/actions/runs/52523164605)
passed on `9d401107`. PR 97 remains open. No operational changes.

## Phase 1A.1 checked risk publication - 29 December 2026

The [local writer change](../../../adr/2026-12-29-reuse-reviewed-position.md)
reuses eligible live calculations after a locked source check. The
[9,000-loan rehearsal](../../../plans/phase-1a1.md#final-local-9000-loan-comparison)
completed interrupted catch-up in 204.423 s with 177,288 SQL statements,
26,098 write statements and the same 47,995 affected rows. The repeat
took 2.823 s with no writes. The earlier run had different concurrent load.
All 187 focused tests passed. No hosted rerun, merge or deployment.

Keep the current launcher, report worker and 2 GB host. The [matrix](../../../implementation/phase-1a1-completion-audit.md#acceptance-matrix)
has 43 pass, 10 retained, 4 fail and 17 blocked. Verify actual scheduled
recovery and lookup latency on a representative host, the four-hour
recovery point and independent restore before rollout. No production
access, infrastructure changes or Jewellery edits.

## Phase 1A.1 isolated Linux comparison - 29 December 2026

The [local VM trial](../../../plans/phase-1a1.md#local-whole-vm-rehearsal) used
the PR 88 image and the PR 97 staging package with 100 fictional loans.
The three configurations agreed on current risk and alert identities.
Scheduled review ran without the daily resident. Minimum available
memory rose from 766 to 897 MiB versus PR 97 daily, but lookup P95
reached 1,006 ms against a strict sub-second target. The fresh fictional
restore took 194 s. PR 88 also passed on a separate restored DB. Both
VMs are stopped. The [74 criteria](../../../implementation/phase-1a1-completion-audit.md#acceptance-matrix)
now show 43 pass, 10 retained, 5 fail and 16 blocked. Keep the default
workers and hold rollout. No approved production copy was identified.
No production, cloud, merge or deployment action.

## Phase 1A.1 local staging package - 29 December 2026

The owner limited staging to local preparation. The [package record](../../../plans/phase-1a1.md#local-staging-package)
identifies the Linux amd64 build from f5f85e81 and its offline checks.
The archive and walkthrough stay outside Git. No host was provisioned,
no data was transferred and no acceptance status changed.

## Phase 1A.1 hosted checks - 29 December 2026

[PR 97](https://github.com/rajeshr188/rokkad/pull/97) is open and
unmerged at f5f85e81 against b56a345e. See the
[hosted comparison](../../../plans/phase-1a1.md#hosted-verification) and
[74 criteria](../../../implementation/phase-1a1-completion-audit.md#acceptance-matrix).
All selected [checks](https://github.com/rajeshr188/rokkad/actions/runs/52495696195)
passed in 19m 50s. Monitoring test time fell 26.0% relative to PR 92,
below the provisional 30% improvement. No release image was published.
The direction is accepted. Retain the daily launcher and report worker.
The 2 GB rehearsal, direct PDF contention, real portfolio census, verified
four-hour recovery points, independent two-hour restore and owner
walkthrough remain open. No production access or deployment.
The [local walkthrough](../../../plans/phase-1a1.md#m6-owner-walkthrough)
now shows approaching maturity and overdue alert priority across two
fictional borrowers. This adds no hosted test or owner approval.

## Phase 1A.1 local integration - 29 December 2026

The owner accepted periodic portfolio review as the direction. Local
merge 18780cdb combines c342c28f and verified main b56a345e. Read the
[integrated handover](../../../plans/phase-1a1.md#integrated-local-handover) and
[74 criteria](../../../implementation/phase-1a1-completion-audit.md#acceptance-matrix).
This was the local checkpoint before PR 97. Keep PR 93 and the production recovery anchors.

The review reads the previous conditions, skips daily schedule repair
and reports through an optional persistent receipt and the existing
host collector. Missing or failed service work must stay visible.
Rate and policy invalidation now waits for a concurrent first publication.
Loan health counts all eligible loans without valuation evidence.
The first 9,000 publications exceeded 15 minutes under local test load.
Keep the daily launcher and report worker until a host pilot is approved.
Full direct PDFs remain available by owner decision. At 4,000 loans,
rendering alone took 12.938 seconds. Measure counter delays under load.

The twice-daily backup schedule still fails the four-hour requirement.
Linux offline tests passed 62 backup and 12 off-site retention checks.
Production-derived data, host capacity and independent retrieval,
owner acceptance and operational authorization remain open.
No production change or release.

Implementation checkpoint 62f075fc. All 3,334 loan tests passed in three
local shards started before the final lock and display changes. Separate
83-test and 36-test checks passed after those corrections. The interrupted
9,000-loan two-metal shock took 939.824 s while local regressions ran.
The repeat took 4.002 s and wrote nothing. No whole-host or hosted
improvement is inferred. See the handover for exact test scopes.

## Counter integration - 29 December 2026

PR 92 uses the shared list toolbar for Loans, Parties, Releases,
Collateral and verification sessions. Vault storage uses the same controls
with its ticket and location filters. Keep the existing vault stock links,
blind-count restrictions, payout calculation and scoped borrower actions.
The Hindi action uses the translated More filters label. Hardware scanner
and spoken screen reader checks remain outstanding.

The 216-test run exposed a 65 px Party toolbar. The sort caption now
sits outside the controls. All 16 focused reruns passed, as did all 73
JavaScript tests. Four local browser journeys passed after updating the
payout action locator. They cover first-time setup and ticket issuance,
desktop and mobile issue through payment and release, and dashboard search.
The backup checks used test data. Linux passed 73 checks and skipped the
age integration test, which passed separately on Windows. Verify an actual
protected backup and restore before release.

## Counter and vault integration review - 28 December 2026

Reconciled the counter candidate with unified loan detail and the released
payout strip. Keep the live payout hooks and the single pledge date prompt.
The reconciled checkout passed 51 Django tests, all 73 JavaScript tests
and the two offline Chromium entry and mobile layout checks. The directory
tests cover both initial and changed sort captions. No production change.

After integrating PR 91 head 174bae09, broader testing found the compact
toolbar lacked a Hindi translation. Reused the translated Filter action
across directories. Of 215 checks, 214 passed and one keyboard test still
looked for the old label. Both Chromium checks and the Hindi full-page and
fragment test passed together after updating the keyboard locator.

## Vault and physical verification - 25 December 2026

Local counter review separates storage placement and grouping from count
sessions. The previous placement query links still work. The verification
home highlights the latest open session and keeps earlier sessions searchable.
Non-blind counters can filter the assigned frozen packets by ticket or label,
confirm one sealed packet, or use the individual article form. Blind counters
retain the scanner-only view. Review and signing show outstanding restrictions.
Compensation fields appear for lost-and-compensated resolutions.

The existing custody, recount, permission and signing services remain in use.
No migration is needed. Local browser checks used fictional data and a keyboard.
Physical scanner hardware and spoken screen reader output remain unverified.

## Counter review against deployed PR 86 - 25 December 2026

The owner confirmed PR 86 (`dc1813f9`) is deployed. The local review branch
keeps only the shared search, filter and sort toolbar on the two directories.
Borrower rows and metric selection, loan rows and loan details match PR 86.
The payment preview and mobile action changes were withdrawn.
Releases and Collateral now use the same compact search, filters and sort
controls, with the existing table ordering and filter options.

New Loan omits the step links and extra payout checklist. Shorter prompts
cover ticket assignment, pledge date, photos and tenure. The payout notice,
validation and financial calculations remain in place.

## Daily counter priorities - 25 December 2026

Local changes on the counter review branch. Home groups due and overdue
payments with the owner's due follow-ups. Counts and financial calculations
remain in Today.

Borrower profiles place Contacts and Addresses under More. Owners see the
latest communication and outstanding follow-up from the existing timeline.
Completion clears the reminder. Shared links and summary panels use the
Workspace theme. No migration, permission or posting changes in this pass.

## Counter usability review - 25 December 2026

Dashboard lookup precedes view navigation. Report submission follows the
filters. The customer picker, vault count controls and horizontal report
tables have accessibility fixes. The empty monitoring queue omits unused
column headings. The existing Bootstrap components and theme remain in use.

Fictional owner review at 390 and 1366 px found no automated axe violations
after changes across dashboard, loan entry, borrower list and profile,
vault, overdue, cashbook, reports, business profile, preferences and setup.
This covers initial states only. Verify spoken screen reader output, crowded
lists and physical phone use before treating this as full accessibility coverage.

## Shared list controls - 29 December 2026

Loan, Party, Khata, reference and platform lists share search, filter
and reset controls. Each view retains its own fields, query rules, export
permissions and links. There is no Jewellery app dependency. Loan filter
errors keep their links in the results and appear once. Keyboard focus on
the results heading no longer moves the rows when a user selects a loan.

The first 255-test run exposed a missed checkbox click after paging at
1024 px. Both offline browser checks passed after the fix, including
selection at 390, 1024 and 1365 px. The fixture now serves the local icon
font. Separate runs passed 93 directory and related checks, 72 JavaScript
tests and 67 restore and owner-copy tests. These are local test results.
Keep the protected restore and media comparison on the release checklist.

## Phase 1A.1 review - 29 December 2026

The [architectural audit](../../../implementation/phase-1a1-completion-audit.md)
compares PR 88, PR 93, integrated main and the frozen 454ad6f2 checkpoint.
The daily launcher, three report queues, two resident workers and full
first observation remain. The post-checkpoint change restores the default
monitoring status command, removes an unused full-book rebuild and directs
inactive or unsupported alert groups to evidence review. Preserve alert
history. Architectural sign-off and release are both open.

The audit reruns passed 137 monitoring and related tests and 76 directory
and reporting tests. Five matching module names took 315.631 seconds on
the PR 88 source and 191.304 seconds at 454ad6f2. Most of the difference
came from reusing a populated migration fixture. Hosted savings are unproven.

The [acceptance record](../../../plans/phase-1a1.md) starts at verified main
3c403bf8. Keep 25873c99 as a benchmark. No production, recovery policy,
schema or deployment changes. Whole-host and independent recovery evidence
are outstanding.

The first financial and UI run passed 132 local PostgreSQL tests including
the offline Chromium walkthrough. Loan health shares the overview's live
totals. The single delinquency band definition also drives accepted
positions, transitions, alert escalation and dashboard bands.

The explicit one-shot portfolio review replaces quiet scheduling on
this branch. The 1,000-loan fictional run observed the small price change,
two midnight crossings and repricing. The owner selected current-condition
reviews within 15 minutes, with missed scans flagged. Keep normal deployment
on daily monitoring. The pilot has no production activation.

The pilot finishes a slow scan and signals an overrun even if the host
cannot read its receipt. Local tests covered the exact 900-second limit
and a 901-second scan over two Workspaces. Missing starts still require
independent host observation.

When collateral crosses full coverage within one LTV band, the locked
writer now records that change without replacing the staff alert. Unknown
coverage cannot establish recovery. This uses the existing event table.

Three fictional 4,000-loan runs agreed on open alerts by loan, kind and
severity and on material event types after three missed days. At 9,000,
the review took 5.791 seconds for a small gold move and 553.771 seconds
for catch-up with repricing. The immediate repeat wrote nothing. The
shock exceeded the five-minute allowance for ten-minute starts. Keep
normal detection and recovery acceptance open.

Form E and summary jobs share the restricted session claim. Workbook cleanup
and candidate selection share one transaction. All 74 offline Linux backup
checks passed. The candidate warns when the verified generation exceeds four
hours. The installed schedule, retention and recovery controls are untouched.
Keep the branch local as requested. No hosted candidate checks or PR.

Local safety verification passed 84 cases. A further 33 command, scheduling
and health tests passed after counting deferred failures as missed work.
Concurrent CSV, payments, review and database capture restored 1,000
fictional loans with forced RLS on the loan table.

The first 2,500-loan monthly report missed its latency gate. A restricted
replay also exceeded 30 seconds. Reading the accepted balance directly
from the filtered loan removed a repeated loan join. The new query passed
at 1,000, 2,500 and 5,000 accepted loans and 10,000 historical records.
Warm and cold report checks verified correct principal and private XLSX
delivery. Full-host queue delays remain unverified. The documented
twice-daily schedule cannot meet a four-hour recovery point. Keep release
acceptance open pending the linked matrix.
## Jewellery trading review

The [trading walkthrough](../../../product-review/phase-1b/README.md#trading-refinements)
covers the separate fine-metal position, dated Party bills and corrections to
unissued INR settlements. Reductions reopen the last allocation first.
Karigar work is deferred. There are no new tables, migrations or accounting
entries. The local 63-test run passed, including Chromium, the Jewellery
suite, exception workflows, owner copy and registry checks. The synthetic
replay is independent of the missing original lab
workbook. Its 21 checks, owner review, device trials, whole-host sizing,
integration with current main and hosted checks remain open.

## Combined navigation with simplified lending

The [29 December review](../../../product-review/phase-1b/README.md) checks the
shared Home, Jewellery, Loans and Parties links, direct Party statements
and mobile navigation. The local review settings enable simplified
lending only for Meera and its recovery copy. The ignored demo settings
are separate from the tracked templates. No production settings changed.

The isolated Jewellery branch incorporates main through `090edba1`,
including PRs 90 and 91. The [populated rehearsal](../../../product-review/phase-1b/README.md#integrated-counter--29-december)
found and fixed a preflight failure on schema 0142. The registry now
checks the renamed schedule table from migration 0144. Both migrations
ran with the normal checks enabled. All 177 Workspace tables have forced
RLS. The comparison covered 2,911 protected rows and eight media files.
The combined run passed 219 tests including the Chromium counter,
mixed owner copy and historical migrations. A separate run passed 35
directory, export and setup tests. Five directory JavaScript tests passed.
Seven isolation and migration checks were rerun on the preflight fix
and passed. These overlap the combined run.

Main at `b56a345e` includes the registry fix through PR 95. The next
integration rehearsal must reconcile the shared toolbar and loan counter
changes with the isolated branch and rerun the populated upgrade.

The local demo has four active loans, two closed loans and 51 Jewellery
documents. Chromium checked a partial payment, historical return, purchase,
mobile sale, shared Party and filtered Excel files. A post-write restore
matched 2,927 protected rows and eight files. New issue, payment and
release also passed on that recovery copy. The removed product
setup URL returns 404. Owner review, hosted CI and integration into main
remain pending. No production changes.

## Jewellery decimal display

The shared formatter removes redundant fractional zeros from numeric
fields in report and evidence text. References and tags retain their
original spelling. Stored values, calculations and issued copies are
unchanged. Chromium checked the 17 registers and 48 linked records.
The sample credit now reads 20000 in the Party statement and its Excel
download. All 23 targeted local Jewellery tests passed.

## Live Jewellery stock search

The stock register reuses HTMX and the existing authorised report query.
Typing or clearing the search updates the matching rows, physical totals,
pagination and Excel link after 300 ms of inactivity. Enter and the
ordinary GET form still work. Chromium verified that typing ANK-2 issued
one request, narrowed 15 synthetic rows to one and kept focus. Clearing
restored the list. With silver selected the same sequence went from two
rows to one and back. All 22 targeted Jewellery checks passed locally.

## Shared list toolbar and Jewellery record selection

The [28 December review](../../../product-review/phase-1b/README.md) covers the
shared search, sort, filter and reset controls in 31 lists and reports
at three widths. Specialised setup and report parameter forms retain
their own controls. Jewellery combines search and selection in one field.
Unmatched bill text blocks review. A blank target still uses oldest first.
Paginating Loans no longer moves rows when a checkbox receives focus.
All 108 targeted local tests passed on this change. No eligibility,
posting, permission or schema changes. Local checks remain separate from owner approval, hosted CI and release.

## Compact Party directory toolbar on the Jewellery branch

Customers & parties and Borrowers share one 44 px row for search, sort,
filters and reset. The funnel opens the existing permission-aware controls.
Chromium checked widths of 320, 390, 768 and 1366 px. At 390 px the
closed form fell from 545 to 44 px and the first record moved from y=947
to y=417. The 63 Party and borrower checks passed, followed by a passing
[layout regression](../../../../scripts/check_origination_simplification_layouts.py)
with touch-target checks. No query, permission or data changes.

## Jewellery Phase 1B on its own branch

The [local Chromium counter review](../../../product-review/phase-1b/README.md) now covers 37 saves from an empty business through verified recovery, all 17 reports at two widths and 152 passing targeted integration tests. The follow-up focus change passed a separate Chromium regression. Six repeated retail sales reached detail in a median 530 ms after the change, down from 1,521 ms locally. Owner sign-off, physical checks and hosted integration are pending. The earlier container results below describe older application revisions.

[Owner walkthrough and evidence](../../../plans/jewellery-phase-1b.md), [design review](../../../adr/2026-12-27-jewellery.md) and [acceptance register](../../../plans/jewellery.csv) start from 6e7c4f7c. All 92 rules have scoped engineering examples. The 16 owner workflows remain open. B4–B6 local verification now covers mixed register and workbook reconciliation, reviewed 10,000-row opening stock, corrections, queued exports and combined recovery. The counter walkthrough includes exchange and partial approval return. Mixed copy tests reject a dangling stock origin and roll back interrupted apply. [Container measurements](../../../implementation/jewellery-combined-workload.md) cover pawn and Jewellery together. The c7bcb696 image passed 309 targeted integration tests. The preceding bd2fc65c image passed 323 tests including migration rehearsals. Keep current capacity pending a whole-server trial. Owner acceptance, hosted checks, merge, deployment and enablement remain separate. No live changes.

## Loan unification review - 28 December 2026

The [production receipt](https://github.com/rajeshr188/rokkad/pull/89)
merged as `6c49b348`. The [lending changes](https://github.com/rajeshr188/rokkad/pull/90)
merged as `ba09ddb0` and [loan unification](https://github.com/rajeshr188/rokkad/pull/91)
as `b11604c4`. Both code PRs passed all 11 applicable checks. Each merged
tree matched its tested head. The last verified deployment remains PR 88.
No live reconciliation, migration or worker change accompanied these merges.

All and Closed default to admitted loans
across the list and export. Needs review retains unresolved claims. The
explicit combined filter supports reconciliation. Imported closed positions
use the current detail page with a read-only body. Each detail links to the
same borrower history and authorized source versions linked at admission.

The combined detail template needed a separate closing condition for the
read-only body. After correction, 104 local Django tests and five directory
JavaScript tests passed.

The [identity audit](../../../implementation/loan-identity-audit.md) requires a
current schema. The older local rehearsal cannot establish live counts.
No data conversion, financial changes or deployment. Reconcile separately
after a current read-only inventory and independent evidence review.

## Lending consolidation on 28 December 2026

### Upgrade check on 29 December

The ordinary migration preflight on schema 0142 reported `tenancy.E011`
because the registry looked for the renamed schedule table too early.
The table now enters the Workspace RLS check at migration 0144. The
populated regression runs the database check before and after the rename.
Keep migration checks enabled and rehearse on a protected copy with media
before deploying. This correction introduces no new migration.

### Original consolidation

Checkpoint 95af0d0e on work/lending-consolidation includes the changes below.
The integration branch also includes the PR 89 release receipt.
[Lending rules](../../../adr/2026-12-28-legacy-repayment-terms.md) own current setup.
Removed five catalogue routes, product administration, the seed command
and Workspace creation seeds. Legacy entry can review flexible repayment
in Lending rules. Current issue and renewal do not require a schedule.

- Migration 0143 freezes six repayment inputs on each bound loan. Servicing,
  obligations and risk use the saved agreement. Unbound positions keep SQL
  NULL. A populated rehearsal caught the JSON null default and stopped
  before retirement. The corrected migration requests SQL NULL explicitly.
- Migration 0144 retains identities and source metadata in one forced-RLS
  schedule table. It refuses missing or unversioned sources and mismatched
  agreements. Both old table names and both catalogue models are retired.
  The lending-only main revision protects 169 models.
- Local regression coverage includes setup, current issue, restricted
  access, servicing, documents, historical imports, native recovery,
  earlier signed Cloud copies and current owner copies. Published historical
  field names and source identifiers remain for compatibility.

The isolated populated 0142 to 0144 rehearsal passed on PostgreSQL with
four schedule structures, active and retired terms, and an unbound position.
It compared all original loan and schedule fields, checked provenance,
confirmed both earlier tables were gone and verified forced RLS. Across
the local runs 740 distinct tests passed, including focused reruns after
fixes. This is cumulative evidence across changes, not a single CI run.

PR 90 checks exposed three stale tests. Updated the completed payout
fixture and the operational grace assertion to use saved terms. The risk
schedule test now reverses and reapplies only migration 0099 inside a
rolled-back PostgreSQL transaction, preserving the restricted-role check
without reversing 0144. All three passed together locally.

Rehearse both migrations on a protected copy with
matching media before release. Keep the matching earlier image for native
recovery and pause all writers during the forward-only conversion.

## Phase 1A production release - 27 December 2026

PR 88 is live at `6e7c4f7c439d96191edfa5790cb453c93b7c84dc`.
The [release checkpoint](../../../plans/completed.md#phase-1a-release-checkpoint)
covers New Loan lookup reuse and counter form changes. Daily monitoring
remains enabled. No schema changes or Jewellery work shipped in PR 88.
See [Phase 1A future work](../../../plans/future-work.md#phase-1a-follow-up)
for deferred risks and recommendations as of 28 December.

- [Main CI](https://github.com/rajeshr188/rokkad/actions/runs/52084385463)
  and [publication](https://github.com/rajeshr188/rokkad/actions/runs/52087256901)
  passed. The verified host linux/amd64 image was
  `sha256:07d80bf2f154ee1d6d340b29b6348f8e277308db354ad376d778ba04ab2a7e69`.
- Maintenance ran from 12:51:13 to 13:25:55 UTC (2,081 seconds measured).
  The encrypted checkpoint covered 32,699 media objects and a quiesced
  database. Off-site verification and exact runtime recovery passed.
  Inventory across 167 tables, sequence positions, RLS, restricted payoff
  checks and static assets matched.
- Web, monitoring and reports ran the accepted revision with zero restarts.
  Nine timers resumed. Public and host HTTPS returned 200. Restricted
  preflight passed with 170 forced RLS tables. Mail still flagged
  `recent_bounced`.
- The 08:00 UTC job timed out during publication readback. The 10:46 retry
  verified publication but timed out during retention readback. With an
  approved temporary 45-minute limit, the 12:05:41 and 13:00:34 service
  runs completed at 12:20:13 and 13:25:51 UTC under normal retention.
  Backup health was OK after reopening. The original 15-minute timeout
  was restored and verified. The second run took 25 minutes 17 seconds.
- Read-only form preparation took 2.326 s on PR 87 and 1.293 s on the
  staged image. Early live PR 88 samples were 3.709 s and 2.316 s.
  A same-process comparison on PR 88 measured 2.885 s without reuse and
  1.412 s with reuse, with identical previews and 46 versus 34 queries.
  These individual samples exclude end-to-end browser latency.

## New loan form investigation - 27 December 2026

An isolated read-only production measurement found six licence ticket
history lookups in the direct New loan GET across readiness, automatic
series selection and previews. In one unprofiled comparison, reusing the
two licence sets in memory reduced those preparation steps from 3.176 s
to 0.891 s and 46 statements to 34. Readiness, defaults and previews
matched. This excludes HTTP, middleware, full template rendering and
browser time. The second run may have benefited from warm database pages.

PR 88 uses a fresh lookup per GET keyed
by Workspace and licence. Saves and locked number allocation still read
fresh claims. Selected chronological date validation keeps its own final
availability check. No schema, production configuration or data changes.

## Lean cloud review - 27 December 2026

PR 87 preceded the PR 88 deployment above. The
[production release](../../../implementation/lean-cloud.md#production-release-on-27-december)
reopened at 06:27:36 IST after 12 minutes 51 seconds of maintenance.
Web, monitoring and reports then ran f9aa2b90. The post-release backup passed
both readbacks and applied the existing retention policy. All nine timers
resumed. Public HTTPS and host preflight passed. Platform mail reported
the same recent bounce alert before and after the release.

### Earlier backup incident and rehearsal

The owner-approved full service completed at 04:34 IST on 27 December
in 235 seconds. Publication, independent readback, expiry coverage,
retention and host preflight passed. The existing twice-daily schedule
still misses the four-hour recovery point target.

[PR 87](https://github.com/rajeshr188/rokkad/pull/87) merged as f9aa2b90.
[Main CI](https://github.com/rajeshr188/rokkad/actions/runs/52025906127)
passed. The [verified release image](../../../implementation/lean-cloud.md#merged-image-and-recovery-rehearsal)
passed a 95.6-second local synthetic restore including seven media files
and a monitoring catch-up across two shops. The owner accepted the remaining
risks for this release. A repeat representative peak-load test and independent
production restore with private media remain open.

### Incident history

The
[26 December evening run](../../../implementation/lean-cloud.md#evening-backup-and-owner-verification)
uploaded an encrypted archive but failed during publication readback.
Two subsequent downloads agreed. Local authenticated decryption verified
the embedded database against the original dump, configuration digests
and image reference. This separate check created no completion marker or
retention receipt. No database restore was attempted. The four-hour
recovery point target is still missed. The approved reader-only update
from 5def0208 was installed under both locks at 22:43 UTC on 26 December.
Both operator imports and the rollback digest passed. No job was started.
The [attended run](../../../implementation/lean-cloud.md#attended-service-and-capacity-evidence)
subsequently verified a fresh generation and applied the existing policy.

### First reader rollout on 26 December

**Backup reader deployed, application release on hold.** At 10:20 UTC
on 26 December, the host publisher from d2591114 replaced the previous
reader under both existing locks. The deployment preserved the site path
and a byte-identical sibling rollback copy with suffix `.pre-d2591114`.
Both operator imports and the normalized source digest passed. The web
endpoint returned 200. No backup run, expiry, health reset, application,
schedule or retention change was triggered by the installation.

The preceding GET-only test on the server verified the same 486,150,216
encrypted bytes twice against the publication SHA-256 in 379.19 and
13.84 seconds. The second pass resumed at 1 MiB after an injected
interruption. A separate reconnect experiment also passed both digests.
The first connection recovered without forced reconnects, so the reason
for the variable throughput remains open. This exercised no new upload,
expiry or restore. Additional coverage reads may still exceed the 900 s
unit limit. Candidate and rollback startup passed on a clean PostgreSQL
16 schema. The rollback image configuration, ordered layers and static
manifest matched production.

Production still serves dc1813f9 with one sync web
worker. The installed backup timer runs twice daily. The 16:00 UTC
publication on 25 December timed out. The owner-authorized
[attended backup](../../../implementation/lean-cloud.md#attended-publication)
captured at 04:06:48 UTC on 26 December passed encrypted off-site readback
at 04:09:15 UTC.

The [08:00 scheduled run](../../../implementation/lean-cloud.md#scheduled-backup-on-26-december)
published and verified the 08:00:32 UTC dump. The unit timed out at
08:15:02 during the separate readback required before retention. No
expiry ran. All seven local dumps remain. The applied receipt is still
from 25 December. No timer or retention change. The verified point
reaches four hours at 12:00:32 UTC, before the 16:00 timer. Keep the
incident open. Independent disaster recovery remains unproven.
In a local simulation at the same size, the candidate completed a
second full read despite two stalls and stopped on a third consecutive
stall. The [slow transfer test](../../../implementation/lean-cloud.md#slow-readback-investigation)
reproduced a transfer outlasting the socket timeout. The Linux candidate
limits each range body to 30 seconds and reports interrupted offsets.
All 73 backup tests passed. Keep both verification stages. Production
root cause and full scheduled job timing remain open.

The [Chennai rehearsal](../../../implementation/lean-cloud.md#chennai-staging-rehearsal)
used one temporary encrypted 2 GB / 50 GB Linode and private synthetic
traffic at 06c950c1. Both ordinary runs met the initial detail, payment,
dashboard and ranking targets. Initial monitor catch-up with an export
and encrypted backup missed them. Keep the release on hold. The separate
[synthetic restore](../../../implementation/lean-cloud.md#independent-synthetic-restore)
verified 200 accepted positions, both media files and all 2,000 workbook
rows. The [final rehearsal](../../../implementation/lean-cloud.md#issuance-settlement-renewal-and-vault-rehearsal)
added 24 issues, 24 settlements, 24 renewals and 96 manual vault
operations. P95 including detail missed two seconds on all three loan
saves. The [final restore](../../../implementation/lean-cloud.md#final-local-recovery-and-staging-handoff)
reconciled both shops and all seven files. The owner confirmed deletion
of the temporary Linode after the verified restore.
After deletion all 13 encrypted local files still matched their digests.
Preserve the captures and the separate test key.

[Loan detail](../../../implementation/lean-cloud.md#selected-loan-detail-tabs)
now renders only the selected tab. The new-loan overview fell from
74,931 to 42,880 bytes. Two local HTTPS comparisons improved issue,
settlement and renewal P95 through the redirected detail page in both
orders. Both database copies reconciled. All 135 selected tests passed.
Repeat on representative hardware before clearing the latency hold.

[Precompiling Python](../../../implementation/lean-cloud.md#worker-startup-on-the-linode)
reduced empty monitor startup from 35-37 to 25-27 seconds on the Linode
for about 11 MiB more per image. All 23 preview startup, deployment and
worker tests passed. [Search and repricing](../../../implementation/lean-cloud.md#counter-searches-and-alert-recovery)
gave 0.710 s search P95 alone and 1.362 / 1.075 s during combined jobs.
Both missed the combined lookup target. Lower worker priority delayed
catch-up. Keep current limits. All 224 synthetic payments, 200 critical
alerts and their cures reconciled. The report-only shop still has 50
fixture errors. The operator retains the encrypted local test captures.

On staging the idle report worker exceeded the 60-second stop window.
The [shutdown change](../../../implementation/lean-cloud.md#report-worker-shutdown)
passed local Docker SIGTERM checks at idle and during export. The active
job finished with all 2,000 rows. The patched staging worker stopped
in 3.16 s. Recheck the final packaged image before
release. No production worker was stopped.

The [report recovery exercise](../../../implementation/lean-cloud.md#report-worker-interruption)
recovered a killed worker and verified 2,000 PDF entries. A second client
waited 2.112-2.251 s behind synchronous Excel. The candidate prepares
over 500 entries on the restricted Form E worker. In the repeat run the
longest of 13 warm status probes was 0.095 s. The workbook took 8.871 s
to become ready. All 2,500 entries in a two-licence run reconciled.
The 500-entry immediate and 501-entry background selections passed.
The latter waited about 30 seconds on the idle worker. All 96 Form E
tests passed. Pair web and worker versions and test peak exports on staging.

The [operational record](../../../implementation/lean-cloud.md) is authoritative
for the baseline, inventories, successive timings and release gates. The
[seven-day observation](../../../implementation/lean-cloud.md#external-observation)
started from the local checkout at 01:37 UTC on 26 December. Keep that
checkout available. The first sample showed 46.02% available RAM and
34.63% free disk. Through 08:17 UTC the 68 samples included a 4,424-second gap.
Minimum available RAM was 40.48% and free disk was 32.71%.
No new OOM kill was recorded.
The local summary now distinguishes missing queue receipts from zero
counts and reports receipt ages, connection peaks and working sets.

[Draft PR 87](https://github.com/rajeshr188/rokkad/pull/87) targets main.
Draft CI skips the checks. Require exact-revision CI before integration.
The [candidate](../../../adr/2026-12-26-lean-cloud.md) resumes interrupted encrypted
readbacks while retaining both full verification passes. Local S3 client
tests now cover interrupted small and large reads.

Idle report polling backs off to 30 seconds. The candidate flags verified
backup evidence older than five hours. The installed check still uses
17 hours. Coordinate the timer and health policy. Do not release the threshold alone.
The read-only [operator report](../../../implementation/lean-cloud.md#age-of-the-applied-remote-point)
now separates the remote data age from the time of the retention check.
It flags ages over four hours independently of the grace period. All
72 offline Linux backup tests and six observer tests passed.

[Live monitoring](../../../architecture/post-origination-loan-monitoring.md) now
covers eligible accepted positions on detail, dashboards, worklists, loan
and borrower rankings, collateral bands, Non-performing and owner exposure
exports. Historical and appraisal positions retain V14. Keep administrative
evidence, daily refresh, alerts and communication checks active. The earlier
two-shop rehearsal matched 64 current assessments with two historical
loans separate. The restricted comparison also checks both projections.
Repeat on representative authorized data before changing scheduling.

The [administrative Loan health table](../../../implementation/lean-cloud.md#pending-assessments-in-loan-health)
shows live amounts for supported pending rows. Saved totals, alerts
and reminder checks remain independent. Readiness fell from 31 to 10
queries on six licences, with five for the status selector. Both two
and 50 visible rows used 60 queries. All 53 selected tests passed.

The [integrated candidate rehearsal](../../../implementation/lean-cloud.md#integrated-candidate-rehearsal)
at a949cd24 passed 24 payments with concurrent HTTPS clients, both workers
and a short database dump. P95 for payment including detail was 0.656 s.
The restored database reconciled the eight payments captured during load.
Live positions updated immediately. Saved risk lagged by 172-198 seconds
before all 64 accepted positions matched again.

The [interruption test](../../../implementation/lean-cloud.md#worker-interruption-and-recurring-startup)
recovered all 64 current loans with one critical entry and one open alert
each after killing a blocked worker. Empty one-shot containers took
43-45 seconds on the local 0.4 CPU limit. Keep resident monitoring and
its health receipt active.

The [worker source check](../../../implementation/lean-cloud.md#worker-source-queries)
now uses seven statements per fingerprint, down from thirteen. The
restricted comparison preserved the complete fingerprints on historical
and current fixtures. Keep the independent check after acquiring locks.

The [local exception rehearsal](../../../implementation/lean-cloud.md#exception-pass-after-midnight)
refreshed only the historical loan in 0.268 s against 2.291 s for all
33. The ordinary worker recovered all 32 deferred assessments without
new transitions. A fresh scan after repricing recorded all 32 critical
events and alerts. Keep the daily worker enabled. The experiment still
reads every loan.

The [multi-day rehearsal](../../../implementation/lean-cloud.md#multi-day-deadlines)
deferred 224 reassessments in seven simulated nights. The historical
loan refreshed each night. All 32 valuations became unknown on expiry.
A future quote or policy now shortens later hints in scope. The diagnostic
counts quiet nights. All 62 original checks passed, including concurrent writers.

The [worker pilot](../../../implementation/lean-cloud.md#quiet-worker-pilot)
publishes deadlines with startup reconciliation enabled. All 26 selected
tests passed. Quiet turns used 134 statements against the daily 1,600.
The pilot requires explicit Workspace IDs. Keep production on the daily
default until operator, communication and representative load checks pass.

[Release checks on d66b50b5](https://github.com/rajeshr188/rokkad/actions/runs/51923886495)
caught two price signal test failures. Irrelevant quotes now return
before constructing a query. The scope test checks the day before,
on and after activation, including the rollover rule. Both scope tests
and two restricted PostgreSQL regressions passed locally.
[Final PR checks](https://github.com/rajeshr188/rokkad/actions/runs/52023150932)
passed on 14944a1b.

The [concurrency tests](../../../implementation/lean-cloud.md#concurrent-prices-and-policies)
reproduced missed price and policy changes at rollover and on initial
assessment, plus a deadlock during a new critical transition. The
candidate now invalidates older assessments for applicable changes
and coordinates first publication with the authorized writers.
All 44 selected tests passed locally. Monitor contention before rollout.

The [overview change](../../../implementation/lean-cloud.md#full-business-overview)
cut a 9,001-loan first render from 3.450 to 0.875 s and peak test RSS
from 307.1 to 211.2 MiB. Latest serial P95 was 0.904 s for Business
overview, 1.036 s for populated Loan health and 0.776 s for ranked loans.
An earlier concurrent lookup run exceeded one second. The separate
[detail checks](../../../implementation/lean-cloud.md#loan-detail-verification)
passed for 2d5ad257. These are isolated checks. Full combined
load on 2 GB / 50 GB and independent production-scale recovery remain open.
Use the [deployment and rollback gates](../../../implementation/lean-cloud.md#release-rollback-and-acceptance).

## Directory, borrower communication and historical review - 25 December 2026

Phase 1A shipped from [PR 85](https://github.com/rajeshr188/rokkad/pull/85).
[PR 86](https://github.com/rajeshr188/rokkad/pull/86) passed on c5c2044e.
The identical tree merged as dc1813f9884582b03ae8a7b96d3584554a9b8069.
[Main CI](https://github.com/rajeshr188/rokkad/actions/runs/51757038710)
passed. Production now serves its verified linux/amd64 image. Maintenance
lasted 610.7 seconds. Web, reports and monitoring passed reader checks.
All nine timers resumed. Public HTTPS and sampled static assets returned 200.
Existing business inventory, loan sequences, payoff and RLS checks matched.

The isolated PostgreSQL 16 rehearsal verified both startup guards on the
upgraded schema. The previous application read a synthetic borrower with
communication history retained. Downgrade correctly refused to drop it.
Keep previous application and static assets paired during rollback.

Encrypted pre-release, quiesced database and media checkpoints, runtime
recovery and post-release backup passed remote verification. No full
production database restore was performed. The standard single-stream
readback timed out twice. A temporary bounded range reader verified the
ordered bytes against the full digest for this release. Both independent
checks and normal retention ran. The temporary mount was removed and
backup health returned OK. Prioritise a tested permanent readback fix
and verify the next scheduled completion.

- Loan and borrower sorting distinguishes original principal from the balance
  left. Measure estimated interest sorting performance before wider rollout.
- [Owner communication](../../../implementation/borrower-communication.md) adds manual
  handover, contact history and follow-ups. Party migration 0009 applied
  before reopening. Device handover is separate from delivery.
- Closed loan details, directory, borrower history, exports and Form E use
  verified entry evidence. Missing terms stay unknown. Conflicting historical
  dates remain reviewable without creating transactions or changing balances.
  The owner accepted Loans > Needs review and retained direct archive access
  for older snapshots. Both source paths preserve list context.
- Private reconciliation evidence and operational records remain separate.
  No production data repair is included.

## Phase 1A release preflight - 25 December 2026

The first PR run exposed a stale Form E button label assertion. The
submission guard test now checks the filter form and both download
buttons independently of the display wording. No runtime code changed.

The monitoring test uses the shared tenancy trial clock. Black formatted
the candidate against main. The only Python syntax tree change in this
preflight was the test helper replacement. Local checks passed for app
boundaries, Python quality, 54 targeted Django tests and 77 JavaScript
tests. Keep Standard practice disabled in production. Exact revision CI,
migration, rollback, load and release verification are separate gates.

## Backup transfer diagnostics - 25 December 2026

Local operator scripts emit fixed stage names, outcome and elapsed milliseconds
on stderr for encryption, transfer, readbacks and retention. An interrupted
stage may have only a start record. Full readbacks remain independent.
The current R2 metadata and host lock do not prove object immutability.
No change to production, scheduling, expiry rules or backup traffic.

## Automatic monitoring scope - 25 December 2026

The [monitoring worker](../../../flows/loan-health-monitoring.md#automatic-workspace-selection)
can rediscover writable customer workspaces each round. System health uses
the same eligibility rule. Both Compose templates default to automatic scope
when neither ID setting exists. The installed production worker still uses
explicit IDs. Switch the binding once with a compatible approved release.
No access grants, schema changes or deployment.

## Production operations - 25 December 2026

The approved backup completed at 05:13 IST with verified remote readback,
two local and nine remote points retained and no health issues. The schedule
is unchanged. The cause of earlier evening timeouts remains open.
Only the monitoring container was recreated with the same image. The added
workspace has expired temporary access. The worker correctly refused writes
and will retry while configured. The three existing scopes were current.
The mail watchdog still flags a verification bounce. No access or mail
policy changed.

## Backup health evidence - 25 December 2026

The repository retention operator preserves the last applied rotation receipt
during dry runs. Dry runs still log their results. The separate installed
host operator needs the same change at release. A verified upload alone
does not complete rotation or establish restore readiness.

## Platform system health - 25 December 2026

Added eight read-only [console checks](../../../flows/platform-console.md#system-health),
worker receipts, aggregate queue counts and a host collection timer. Local
console and Chromium checks use synthetic data. The installed production
Compose overrides, systemd units and live evidence still need release
verification. No deployment, backup rotation or monitoring scope change.

## Standard ticket setup - 24 December 2026

The five checks cover lending setup. Standard tickets separately check the
selected licence and identify missing print details. The workspace name
remains the fallback. A missing printed address links to licence editing.

## New loan card contrast · 24 December 2026

Shared card surfaces, form labels and guidance now use explicit theme
colours. Chromium checks covered 34 visible elements at 390, 700 and
1280 px under light, dark and both system preferences. The owner confirmed
readability in Chrome and the VS Code browser. The original cause remains
unconfirmed.

## Statutory registers · 24 December 2026

[Form E staff guide](../../../flows/form-e-pledge-book.md) and
[assessment](../../../domain/pawn-mvp-statutory-traceability.md#owner-review--24-december-2026).
Reports lists Form E and the Form G completed-sale review only. Form E
supports paged viewing, scoped PDF and Excel, matching source supplements
and same-day pawner evidence before printing. Old books retain direct access.
Form G requires external signed records to complete missing particulars.
No cashbook, Form M, ticket wording or production changes.

## Standard integrated for practice · eee513e7

[Owner rehearsal, results and release gates](../../../implementation/standard-ticket-integration.md)
and [independent wording review](../../../implementation/standard-ticket-wording.md).
The four paper arrangements, reusable stationery, optional branding,
register restore and separate labels are available for local acceptance.
353 selected regression tests passed. Integrated owner review, physical
checks including JSK, wording and whole-host staging remain open.
Production activation stays blocked. No migration or deployment.

## Earlier ticket reliability and offline Standard prototype

[Findings and rollout gates](../../../implementation/standard-ticket-review.md)
and [printable examples](../../../product-review/printing/standard/index.html).
afda8b05 guards effective assignments and retirement. 9b0505d3 reduces
large-photo Linux process peak from 358 to 161 MiB in the isolated probe.
25957bf9 generates fictional bilingual pages offline. The 273 selected
Django tests and two prototype tests passed. Local JCL and JSK compatibility
replay passed. On 2026-12-24 the owner accepted the Standard checklist at
c96cb4c6 and the [reusable stationery architecture](../../../adr/2026-12-24-standard-ticket.md).
Independent wording approval, JSK hardware acceptance and full-host
capacity verification remain open. That checkpoint covered the offline prototype.
No activation, production changes or deployment.

## Loan ticket printing consolidation assessment

The [interactive owner review](../../../product-review/printing/consolidation-assessment.html)
assesses application revision `e4850e7e`. The physical JCL record is
`b33c62dd`. Product Design audit and fresh Chromium runs covered six
journeys on disposable fixtures. The selected 270 tests passed in 166.380 s.
The five-minute target still needs an unassisted owner trial. JSK physical
acceptance remains with the owner.

A separate isolated probe reproduced an incompatible default through
**Assign layout**. A preprinted signature design replaced a plain design
while paper remained plain and the next sample returned HTTP 409. Prefer
paired review pending a transactional fix. Four large-photo duplex renders
peaked at 524 MiB locally on Windows. Check worker memory under the 1 GB
Linux constraint before release. Retain the existing renderer and models.
No structural changes or live configuration writes were made.

### Printing implementation and acceptance

The [printing walkthrough](../../../product-review/printing/rokkad-ticket-printing-usability-review.html#p2)
now includes P2 at `7c97d6c1` and the compatibility regression at `a7ec6b30`.
The selected 269 tests passed, plus a separately run test for logo confirmation
on preprinted stock. Chromium checked the review, keyboard editing and the
offline walkthrough at desktop and phone widths. Download the
[fictional duplex test sheet](../../../product-review/printing/synthetic-duplex-a4.pdf)
for an orientation check. See the [stock and branding guide](../../../flows/document-printing-workflows.md#choose-by-what-is-already-on-the-sheet).
P2 adds opt-in logo snapshots to precision ticket drafts, frame diagnostics,
keyboard adjustments and a Tamil preview shortcut. Classic A4 and current
assignments are unchanged. No migration, deployment or production writes.

On 24 December the read-only metadata check covered all seven JCL and both
JSK registers. Each workspace used its existing default pair without overrides.
The comparison used local matching artwork, configuration metadata and
synthetic ticket data. The owner-supplied one-page front matched the artwork
bounds and number origins on both halves. This does not establish exact
private PDF equality or confirm the reverse wording.

| Effective design | Plain simplex | Plain duplex | Preprinted simplex | Preprinted duplex |
| --- | --- | --- | --- | --- |
| JCL | A4 (current) or A5 | A4 or A5 | Blocked | Blocked |
| JSK | Blocked | Blocked | A5 (current) or A4 with matching stock | Blocked |

Both scales were exercised for each composition and stock. Twelve of 32
cases rendered with matching preview and output pixels when the preview
notice was suppressed. The other 20 rejected incompatible signature,
business name or reverse settings. All four flip choices expanded this to
128 form submissions, including duplicate normalized simplex settings.
16 lacked required duplex guidance, 68 failed compatibility, 44 rendered
with unchanged pixels across accepted flip choices. Guidance cannot set the
driver. The JCL A4 duplex front matched simplex and both configured reverse
artwork streams were present. The existing simplex profile prints on sheets
with only the back preprinted. Both live profiles use actual size.

**Owner physical acceptance passed on 24 December 2026.** The owner
confirmed the full printer checklist for both JCL A4 paths in the local
Practice onboarding workspace using fictional previews. Front-only on
reverse-preprinted stock and duplex on blank paper passed, including
orientation and pairing after cutting, alignment, legibility and QR scanning.
This is owner-reported acceptance on the tested printer and stock. JSK A5
stationery, other printer models and regional-language samples still need
separate physical checks. No production settings changed. The private
reference and customer artwork remain outside Git.

### Previous printing checkpoint

The [printing acceptance walkthrough](../../../product-review/printing/rokkad-ticket-printing-usability-review.html)
covers the P0 and P1 implementation at `82ba6959` and retains the assessment
of `715e872e` committed at `f0415a28`. Open locally for the comparison and
embedded [plain A4](../../../product-review/printing/synthetic-plain-a4.pdf) and
[preprinted A5](../../../product-review/printing/synthetic-preprinted-a5.pdf) examples.
The 267 selected Django tests passed, plus the Chromium regression covering
three viewport and scripting combinations. Existing production metadata
informed synthetic references. No live settings, loan data or PDFs were
changed. Physical printer acceptance and exact private artwork parity remain
open. No migration or deployment. P2 was deferred at this checkpoint.

[Bulk Settlement](../../../flows/multiple-loan-release.md) is the current owner
entry for separate collections and an optional single payment. For 2 to 20
positive collections with same-day confirmed borrower returns, the group
saves atomically with shared reference, optional payer and individual
receipts. Separate payments and later pickups remain the default.
Staff and legacy closing routes remain available. Verified rollback,
retry, receipt PDFs and navigation in 85 Django tests, 72 JavaScript tests
and two Chromium scenarios. [Design review](../../../product-refinement/phase-1a/10-product-design-review.md#bulk-settlement)
includes phone and desktop evidence. The local practice app on port 8766
was checked without posting. No deployment.

Independent settlements now replaces a completed page with confirmed
collections, return and pickup counts, ticket links and a fresh start.
Partial saves keep unresolved tickets available. Reopening a fully closed
page shows the amounts at release, excluding earlier payments. Two focused
Django tests and two Chromium scenarios passed, including a simulated
rejection, retry and later pickup. See the [completion review](../../../product-refinement/phase-1a/10-product-design-review.md#settlement-completion).

Business Data Excel exports still use the restricted report worker for
a consistent snapshot. The status page checks every three seconds for
the first minute, then points to Recent requests. Manual refresh remains
available. The local practice web process on 8766 had no worker. Started
a companion worker for practice-onboarding only, polling every five seconds.
Restart it alongside the practice server after shutdown. The existing
request reached Ready. Verified a second export in Chromium and opened
the downloaded workbook with two loan rows. The targeted export/import
route test passed. Production worker availability was not checked.

Local owner follow-up on work/phase-1a-product-refinement (23 December).
Independent settlements again supports active multi-selection by ticket
or borrower alongside scanning and paste. Each ticket keeps its own
receipt and return decision. The loan list offers collateral label printing.
Edit hides Product and accepts omitted articles and corrected principal with
a reason and custody checks. Optional licence attachments no longer trigger
a missing-file warning on ordinary registrations. See the
[design review](../../../product-refinement/phase-1a/10-product-design-review.md#owner-follow-up).
Passed 95 focused loan tests, 122 licence and setup tests, 72 JavaScript
tests and two synthetic Chromium scenarios. Practice checks on port 8766
made no loan changes. These local edits postdate the v2 archive.
Physical printing and owner acceptance remain open.

After the v2 acceptance checkpoint, new licenses no longer request an upload and new rate quotes omit Reason / notes. License amendments still accept files. Renewal, verification, quote correction and withdrawal evidence rules are unchanged. On current-state new loans, Save Loan records the displayed net payout as paid without an extra checkbox. Payout permission and signed amount review remain required. The v2 archive predates these form changes.

Final acceptance v2 is ready for owner testing on the refinement branch. See the [Product Design review](../../../product-refinement/phase-1a/10-product-design-review.md). Individual partial-article release is deferred. New simple loans capture the workspace interest choice in agreed terms. Missing basis retains the existing reducing calculation. The original method keeps each opening item base until all principal is paid. No backfill. [Final evidence](../../../product-refinement/phase-1a/11-final-acceptance.md) includes the 1 GiB rehearsal and reconciliation. Local calculation, preference, ticket and recovery checks passed in focused runs. Chromium verified keyboard sorting and independent settlement in pages of 50. At application 53a8232e with tests through d2cd23f2, 3,869 distinct loan and portability tests passed across two groups after an interruption. Also passed 318 cross-application, 72 JavaScript and 20 browser and recovery checks. Remote CI, owner acceptance, hardware, legal and deployment gates remain open. The prior checkpoint follows.

[Phase 1A refinement](../../../product-refinement/phase-1a/STATUS.md) is ready for [local owner review](../../../product-refinement/phase-1a/01-implementation-summary.md) at application revision 32e1240a. The original audit remains the baseline. Release awaits agreement review, historical recovery checks, physical scanner and paper trials, and 1 GB staging verification.

### Phase 1A owner review

[Local audit](../../../product-review/phase-1a/00-executive-summary.md) at df62c73f
found missing collateral still valued in Live rate impact, a late pickup
warning and a signed report verification failure after synthetic restore.
Treat these as candidate release checks. Production was not tested.
No application changes were made in the review.

### Shared vault count in development

[Team count](../../../flows/physical-vault-count.md) adds optional named editors to one
owner-led count. [Decision](../../../adr/2026-12-22-shared-vault-count.md) covers the
frozen team, optional zones, blind packet pass, independent recounts and
owner-approved signed records. Apply Loans migrations 0141 and 0142 with
the application upgrade. Older completed sessions remain unsigned. The
existing printable guide describes the single-owner workflow.

Local PostgreSQL passed 49 checks covering collateral, concurrent scans,
access changes, blind counts, independent review, signed records, operational
notices and the independent settlement hold workflow. Node checks distinguished
a matching signed record from a changed copy. App boundaries, migration drift,
Ruff and current documentation links passed.
Two-device browser acceptance and deployment remain outstanding.

### Development environment

PR #83 merged the operations work at `4c2eadc9`. Development now uses the
[root checkout](plans/active.md) with a separate private recovery copy of
the drafts. The unused subscription limit parser had no remaining callers
after the move to the entitlement service. No limit, schema or deployed
application change is part of this housekeeping pass.

### Phase 1A operational baseline

The owner accepted Phase 1A as functionally closed and operationally stable
at current capacity on 22 December 2026. The deployed pawnlending baseline
remains `1a386950`. Routine monitoring continues. The
[future work register](../../../plans/future-work.md#phase-1a-follow-up) records the
deferred reviews and separate decision required for any downgrade.

The incident-window checks found no recorded issuance, payment, release,
renewal or custody changes in the examined intervals. They cannot prove the
absence of an uncommitted attempt. Reconcile any reported interruption
against the issued ticket, receipt and physical packet before attempting
another entry. Do not replay a payment or handover based on a timeout.

Both current media inventories matched every distinct registered reference.
Unclassified objects and historical recovery exceptions remain protected.
The immediate disk warning cleared after removing regenerable caches and
one superseded loaded image copy. The exact archive remains available.
A first rotation under the
[revised retention rule](../../../adr/2026-11-16-lean-four-hour-backups.md) passed.
The new dump and the point leaving the local pair passed full remote
verification. One covered local copy rotated out, with no net increase in
local dump count and no remote expiry.
The legacy host operator now streams verification and keeps its original
timer, health cadence and runtime paths. The application image did not change.
All 65 focused Linux backup tests passed, including the real age roundtrip,
tamper rejection and a simulated fortnight of rolling coverage.

All 54 isolated mail regressions passed, including expired deliveries. Recurring
mail timers ran successfully and expired requests were cancelled without
replay. This does not establish end-to-end mail delivery.

The historical dump backlog passed encrypted remote readback, decryption,
digest and catalogue checks. An isolated restore of one matching source
passed before releasing verified redundant local copies. The newest two
local dumps remain. The missing historical runtime archive was recovered
from an exact encrypted copy and verified against its existing receipt.
The representative 1 GB test is deferred. Keep the current server size and
keep detailed evidence outside the public repository.

### Phase 1 operational release

The [counter entry rule](../../../flows/unified-loan-recording.md#phase-1-counter-entry)
uses the pledge date for agreement, interest and one confirmed payout.
The creation timestamp remains independent. A delayed date previously selected
an earlier-agreement form requiring four opening fields. A separate invalid
monthly rate could also block saving. Both were reproduced with fictional
records. Current and delayed entries now share review, validation and activation.
Stale opening forms must be reopened. Imported balances are unchanged.

The combined [acceptance and cutover checklist](../../../plans/pawn-product-simplification.md#pilot-operational-release)
covers this change, the vault fix and independent settlements. Forty local
PostgreSQL and browser checks passed, including mobile, concurrency, packet
placement, renewal and owner-copy restore. No migration files changed.
[PR #82](https://github.com/rajeshr188/rokkad/pull/82) passed its earlier
gate at `af0edf13`. [Run 338](https://github.com/rajeshr188/rokkad/actions/runs/50982510799)
at `d01c6fd9` failed a JavaScript assertion expecting the retired opening
message. The revised check preserves the actual date, reviewed payout and
duplicate-submit protection. All 69 local JS checks passed.
[Run 339](https://github.com/rajeshr188/rokkad/actions/runs/50983519896)
at `704c832a` caught a test expecting a dated policy suggestion for a delayed
ordinary pledge. Both dates use the series default when blank. Regression
coverage also checks an explicit tenure and the dated compatibility path.

[Run 340](https://github.com/rajeshr188/rokkad/actions/runs/50986721918)
passed at `5a8168f1`. The merged tree matched.
[Run 341](https://github.com/rajeshr188/rokkad/actions/runs/50990746453)
passed on `1a386950`. Its tested runtime was deployed after authorization,
preflight and a verified encrypted database and media checkpoint. No schema
or numbering changes were applied.

An initial whole-table aggregation exhausted database memory during preflight.
PostgreSQL recovered automatically. Transaction impact at that instant could
not be established. Keep future inventory checks bounded. Fetch ordered row
digests in small batches, hash incrementally outside PostgreSQL and check
counts in the same read-only snapshot. Monitor memory during each pass.

The bounded comparisons matched financial and custody records, agreements,
ticket identities, document references, sequence positions and RLS. Restricted
access, payoff samples, static assets, all three application processes and HTTPS
passed. The archived runtime was retrieved, decrypted and loaded successfully.
Normal backup verification passed. Monitor storage headroom before staging
another release. Physical stock and printed output remain owner checks.

### Simplified release and bulk settlement

The [owner workflow](../../../flows/multiple-loan-release.md) adds independent current
settlements with per-ticket review, explicit interest differences and physical
return decisions. It reuses payment, interest confirmation and custody commands.
Each ticket commits independently. The combined payment and legacy paper limits
remain 20 and 50 respectively. Earlier returns with unknown amounts use the
existing closed-position admission and duplicate protection for missing tickets.
These changes shipped alongside the all-register vault correction.

Local PostgreSQL 16 and Chromium acceptance covers the larger selection,
interest decisions, date overrides, missing-packet blocking, physical location,
paid-held pickup, duplicate attempts, workbook preview and encrypted owner-copy
restore. The synthetic Windows test-client exercise used 200 one-item loans
and a tab-separated ticket, amount and date paste. First review took 0.41 s,
ten 20-row requests took 0.14 to 0.18 s each, maximum response 64,253 bytes.
Twenty sequential return requests took 1.71 s. Test process working set went
from 196 MiB after seeding to a 206 MiB peak. These exclude browser/network
latency and database memory. No production or Nanode capacity claim.

### Owner guidance

The [physical vault count guide](../../../flows/physical-vault-count.md) covers manual
entry, barcode and QR scanning, sealed packets, article checks and exceptions.
In the deployed release, Vault & Storage and the verification session link to
the [printable PDF](../../../../static/guides/rokkad-vault-count.pdf) in a new tab.
Update the PDF alongside the owner guide when the workflow changes.

The all-register count could fail when held collateral belonged to a cancelled
loan without a ticket. The failed session rolled back. The correction stores
an empty ticket snapshot and identifies the article for review. It leaves
the loan, original ticket and custody unchanged. Local PostgreSQL passed 50
tests covering verification, storage, access and owner copies.

### Phase 1 pilot deployment, 22 December 2026

[PR #81](https://github.com/rajeshr188/rokkad/pull/81) passed the
[corrected PR gate](https://github.com/rajeshr188/rokkad/actions/runs/50926880367)
at `131c4648`. The identical tree merged as `b33925a9` and passed the
[main gate](https://github.com/rajeshr188/rokkad/actions/runs/50951155133).
The owner authorized production deployment. The original CI archive was
retained. Its Linux manifest, image configuration and ordered layers passed
verification without a rebuild.

The first preflight media reader shared the live web memory limit. One
Gunicorn worker was killed and replaced. An interrupted request cannot
be ruled out. Use isolated containers for media reads and Django checks
on a small host. The new checkpoint passed encrypted database, referenced
media and receipt readback before migration. Portability 0036 and loans
0138-0140 applied. Existing business rows, agreements, ticket sequences,
custody, document references and isolation policies reconciled. All three
readers run the new image. Restricted payoff, vault totals, workspace
isolation, static assets and external HTTPS passed. The encrypted runtime
was recovered and verified. The normal post-deployment backup completed
with healthy local and remote evidence. All scheduled timers resumed.
No replacement reader restarted or reported an OOM kill through the
first backup cycle. Existing register activation, subscription
permissions and server capacity remain unchanged.

The [Phase 1 matrix](../../../plans/pawn-product-simplification.md#final-phase-1)
tracks packet handling, exchange and runtime acceptance. Owner checks cover
actual packets, scanners, printed labels and documents. Keep recovery
receipts and infrastructure details private.

### Final Phase 1 checkpoints

Storage and verification checkpoint 7199a641 passed 160 local PostgreSQL
tests. The [interoperability handover](../../../implementation/phase1-business-facts.md)
covers the Cloud and legacy extraction contract. The Excel, owner copy and
legacy suites passed 84 tests including shared fictional facts and duplicate
confirmation. The two runs overlap. Even an old direct upload now queues a
preview. Only an authorized confirmation can apply that saved file.

Nine owner-copy tests passed after a039e70d. The [capped workload](../../../plans/pawn-product-simplification.md#capped-workload-22-december)
covers authenticated counter and packet actions, Excel, owner restore,
independent database readback and resource limits. Hosted results are linked above.

[First integration run](https://github.com/rajeshr188/rokkad/actions/runs/50923867687)
at 92a9fb00 failed boundary and all three loan jobs on a stale test import
after storage permission consolidation. Portability, foundation, rates,
billing and Python quality passed. The correction moves the cached access
assertion to the shared owner permission test. Nine local access tests and
discovery of 3,227 loan tests passed. The corrected run passed.

### Earlier Business Data candidate

[DP1 and DP2](../../../adr/2026-12-21-business-data-ownership.md) bring owner copies
and named-column Excel exchange to the existing page and worker. The
[acceptance map](../../../plans/pawn-product-simplification.md#phase-1-business-ownership)
links the synthetic local tests. Migration 0036 extends receipt validation for
owner packages while retaining older origin checks. Keep the existing restricted
report worker and private storage. Monitor large uploads, storage and memory during the pilot.

Local PostgreSQL passed 129 tests across Excel, signed copies, older package
and setup contracts, snapshots, concurrency, tenancy and lifecycle. After
limiting repeatable-read snapshots to export jobs, the 12 affected copy and
Excel worker journeys passed again. The latter run overlaps the former.
Migration drift, Python checks, documentation links and app boundaries passed.
Hosted status belongs to the exact PR head.

The [Excel benchmark](../../../implementation/simple-business-xlsx-20261121.md#excel-export-benchmark)
covers both variants under a restricted role. Streaming XML and skipping
empty cells brought the combined synthetic export under 64 MiB expanded.
The existing report batches and transaction snapshot remain in effect.
The Excel, compact report, report job and closed admission suites passed
119 local PostgreSQL tests. The 49 Excel tests passed after the legacy
balance change, including one new comparison and overlapping prior coverage.
Three additional Excel checks passed for cancellation, release correction
and auction shortfall.

### Forward-only ticket activation

After deployment, the owner confirmed the business register boundaries
and cross-register evidence. Eligible series now use forward-only issuance
from 21 December 2026. A live issue advanced one counter during review.
Its saved ticket and origination record were verified before refreshing
that boundary. The existing service checked each review digest under
lock. No historical identities or dates changed. Separate read-only
checks confirmed the audit entries, next tickets and date bounds, rejection
of skipped numbers and earlier dates, and licence-wide printed uniqueness.
Existing locks and ceilings remain in effect. Keep register-specific
evidence in the private audit records.

### Phase 1 production pilot

[PR 80](https://github.com/rajeshr188/rokkad/pull/80) merged as
`b86a49aa` with the same tree as `2a6b06be`.
[Attempt one](https://github.com/rajeshr188/rokkad/actions/runs/50768579608/attempts/1)
passed the PDF regression but PostgreSQL deadlocked with autovacuum
during Khata recovery and corrected historical agreement exports.
Both modules passed locally (14 tests).
[Failed-job rerun](https://github.com/rajeshr188/rokkad/actions/runs/50768579608/attempts/2)
passed unchanged. The [main run](https://github.com/rajeshr188/rokkad/actions/runs/50775895775)
passed every selected job. The intermittent lock conflict remains recorded.

The original CI archive retained an OCI attestation alongside the runnable
image. The release verifier rejected that layout. For this release the
operator preserved the original archive and packaged only its existing
linux/amd64 manifest, config and ordered layers. Both local and production
verification passed without a rebuild or any change to the verifier.
Future releases should export the runnable platform separately from provenance.

The exact image passed a synthetic authenticated payment, ticket preview
and statement PDF check. Production moved to `b86a49aa` after readback of
a fresh encrypted database and private-media pair. Migrations 0135 through
0137 completed. Before and after comparisons matched the business tables,
issued identities, sequences, custody, saved terms, documents and isolation
policies. Restricted payoff and workspace checks passed. All three readers
use the release image. External verified HTTPS returned 200. The deployment itself did
not activate registers, change charging or reduce capacity. Keep private evidence
and recovery receipts outside Git.

The encrypted release image passed remote readback, decryption and
exact-image loading. The recovery record retained the existing database
restore, owner key custody and retention evidence. Only the verified runtime
ID changed. The normal post-release backup succeeded and backup health
returned OK. All scheduled timers resumed. No replacement reader restarted
or reported a memory kill during initial monitoring.

### Earlier consolidation history

The owner closed the consolidation implementation checkpoints. The
[Phase 1 roadmap](../../../plans/pawn-product-simplification.md#phase-1-product-completion-and-pilot-readiness)
tracks the new development baseline. [PR #79](https://github.com/rajeshr188/rokkad/pull/79)
merged as `5bff2af5` with a tree identical to `750de36d`.
[PR checks](https://github.com/rajeshr188/rokkad/actions/runs/50693893113)
and [main checks](https://github.com/rajeshr188/rokkad/actions/runs/50696029936)
passed with 5,093 Django executions each. Publication requires
manual dispatch. No release, private backup access or register activation.

Pilot checkpoints `04b72fe2` and `80461dda` add read-only inventory,
dated reconciliation, borrower statements, pickup progress and portfolio
metrics. The broader pilot regression passed 223 tests locally at
`80461dda`. See the roadmap for synthetic results and outstanding gates.
Representative migration and independent recovery passed on the isolated
host. The temporary environment was removed. Keep detailed evidence private.
The public-safe roadmap tracks remaining pilot acceptance. No live cutover.

### Phase 1 historical admission gate

At `7a500aaf`, 34 synthetic HTTP, custody, pickup and restricted-role tests
passed. Four of five authenticated Chromium cases passed. The desktop
historical entry and selected release case failed on Save Loan before the
ticket link appeared. The response reported missing saved terms for a
versionless agreement and required fields for a removed second item.
That failed run never reached release. The entry form allowed blank original
rules, while the product-free database constraint required complete rules.
The error summary separately listed fields on deleted collateral forms.

Migration 0137 preserves unavailable rules on earlier agreements by recording
the admission date. Existing records stay unchanged. The model and workbook
reject ambiguous inputs. Deleted items are omitted from the error summary.
The original recovery rehearsal covered 0135 and 0136 only. Require a
verified 0137 upgrade and forward recovery check before promotion. Keep
chronological activation separate.

The corrected local run passed all five authenticated Chromium journeys
and 161 PostgreSQL regressions covering financial behavior, custody,
workbook compatibility and RLS on separate fresh databases. The isolated
populated 0134 through 0137 test passed. A synthetic database and media
round trip matched 109 Loans tables and the verified file inventory,
including a partial receipt and an earlier agreement with unavailable
rules. The first round trip left a temporary file open on Windows.
Closing the fixture handle and repeating from fresh databases passed.
Discarded shared-database runs used an obsolete trigger definition and
overlapping resets. They are excluded from the acceptance results.
Django reported no migration drift. These are local results only.

[PR 80](https://github.com/rajeshr188/rokkad/pull/80) opened at
`beb82b22`. The [first quality job](https://github.com/rajeshr188/rokkad/actions/runs/50763300954/job/156647752330)
failed Black on 13 files. Formatting preserved all 13 syntax trees.
The local Ruff and Black check against main passed for the corrected
tree with an isolated cache. Require a green hosted result on the new head.

[Hosted Loans 1/3](https://github.com/rajeshr188/rokkad/actions/runs/50764481430/job/156652202574)
at `0c2071c8` failed one of 984 tests. The 22-column A4 party statement
split the BEHIND review status across lines. The PDF now repeats register
and ticket identity in a separate position review table. Events appear
once. CSV, XLSX and financial calculations are unchanged. The local
transaction review and export run passed 94 tests. Six focused checks
passed again after restricting padding changes to statements and adding
PDF identity, amount and event assertions. See the hosted results above.

### Pilot follow-up

Pilot commit `44a75825` passed the 60-test combined F12/F13 and reporting
group and the populated upgrade check. Migration 0136 allows unavailable historical net weight and purity.
Ordinary issue still requires both. Existing workbooks preserve blanks and
native recovery retains custody, receipts and unknowns. The current renewal
writer supports equal-principal refinancing after separate interest collection.
The [pilot matrix](../../../plans/pawn-product-simplification.md#pilot-acceptance-matrix)
records results. Routine current-state loan and collateral edits accept
an optional note while preserving automatic history and issued copies.
The verification screen separates held, unplaced and paid-but-held stock.
Exact ticket lookup and paged counts replace the workspace item dropdown.
Local PostgreSQL passed 26 collateral checks and the paid pickup scenario.
The 102-test lending, interest, payment and numbering group passed. Reusing
the base collateral fixture once per class retained all 26 tests (10.182s
before, 7.769s after on the same local keepdb, 7.394s reversed). Mutable
loan and item instances reload per test. No hosted timing claim.
Vault counts read five evidence fields in batches of 250 in one transaction.
Changed custody no longer defaults to the frozen box. The combined custody,
restricted-role RLS and paid pickup group passed 33 tests on local PostgreSQL.

The isolated small-host trial completed and its guest and temporary access
were removed. See the [operating limits](../../../plans/pawn-product-simplification.md#small-host-operating-limits)
for the failed two-worker load case and the one-worker candidate. The image
now accepts Gunicorn's standard worker count setting. No production change.

### Integration history

PR #79 reached
[green CI at 1bd2483b](https://github.com/rajeshr188/rokkad/actions/runs/50689079796)
with 5,091 Django executions. Review reproduced a legacy approval issuing
a chronological sibling's printed ticket. The fix shares licence claims
with the counter, corrections and historical admission. The revised head passed.
Final isolated PostgreSQL reruns passed 18 numbering and
correction, 53 workbook and setup, and 35 history and opening tests. Earlier
local runs exposed a missing borrower assignment, a source alias compatibility
regression and shared fixture contamination. The affected groups were rerun
separately after correction. No deployment, live correction or activation.

The [active work index](plans/active.md) identifies the worktrees and the
[consolidation roadmap](../../../plans/pawn-product-simplification.md) tracks the
remaining milestones. PR #76 merged at `d9916f39`. The follow-ups below are
local unless the entry explicitly identifies a production check.

Historical closed-loan principal corrections are being prepared from the
owner-confirmed legacy workbook issue amounts. The scoped correction preserves
the original admission and zero balance. Production application status is unverified.

Earlier release, recovery, and test evidence is preserved in the
[status at the merged baseline](https://github.com/rajeshr188/rokkad/blob/d9916f3902be4d279c909edf1ef076ec078c56d9/docs/STATUS.md). This page keeps the
follow-up evidence added since that revision.

## Continuous consolidation

PR #79 includes M1A through M5 and test consolidation. M1B adds migration 0135 for saved current terms.
M1C removes current catalogue seeding and automatic selection.
M2 shares entry guidance for one form.
M3 guards new chronological claims by licence.
M4 routes standalone exposure and delinquency to accepted positions.
M5 groups assessed exposure by licence and register.
The bd61ac22 hosted run exposed a stale preview mock and misencoded
draft labels. Both were corrected.
The corrected preview and 15 related checks passed locally before the
final integration run. No deployment or activation.
The [closure assessment](../../../plans/consolidation-closure-20261221.md) records the
integration gate, measured impact and remaining product gaps.
Closure checks now detect conflicting historical licence tickets, reconcile
accepted balances during native recovery, reject duplicate physical checks
and rank live LTV across comparable loans before pagination. At the integrated baseline, unknown net weight was blocked before 0136. No production
action. The earlier deployment discrepancy remains open.

## Milestone 1A - historical checkpoint

The [approved scope assessment](../../../plans/cloud-scope-assessment-20261221.md)
records the 21 December baseline. The Form E checkout separately reports
a 15 December release and historical principal corrections. That uncommitted
note is unverified. Reconcile release and audit evidence independently before
drawing conclusions or repeating any operation.

[New Workspace setup](../../../flows/loan-journey.md) now handles the existing
flexible version automatically when current lending is enabled. Ordinary
entry no longer selects a version in the form. Issue still requires the
protected compatibility reference. Settings reuse inherited values from
the same resolution. No schema, contractual calculation, numbering or
production changes.

Local verification on the milestone working tree based on 9e4bcb1b used
disposable PostgreSQL 16 and test settings. Overlapping batches passed
239 (payments, Business Data, reporting, documents, directory, setup,
concurrency and isolation), 56 (settings, roles, catalogue, onboarding
and interest), 49 (including four Chromium setup and counter journeys)
and two (nonflexible rejection and Chromium earlier entry). Current-state
origination passed 58 of 59 initially. The remaining test expected removed
setup text and passed separately after the assertion was updated. An earlier
177-test run overlapped edits and is excluded. Its 11 failures passed on
unchanged main-equivalent source. Model drift and formatting checks passed.
Hosted CI, restored cohort rehearsal and release verification remain open.

## Consolidation follow-up

The JCL restricted-role evidence audit found 26,649 imported closed loans
with a linked archive and a retained pawner name. Both the admission and
archive have no verified original principal for this cohort. Form E and the
closed-loan detail page can display the verified archived name without
changing the current Party record. Original principals remain pending
reconciliation against an authoritative source for the amount issued.

The 15 December restricted-role count found 30,230 eligible JCL Form E
pledges, split across two licences with 22,234 and 7,996 entries. The Excel
review now has its own bounded limit per licence. The detailed print report
retains its 10,000-entry limit. Workbook queries stream customer, collateral,
payment and balance rows in batches, and report consistency checks batch the
selected loan IDs.

The Business Data export now supports optional Form E review sheets in the
same workbook. Import reads the structured Business Data sheets and ignores
the Form E review sheets. Users need the ordinary Loans export permission to
request or download the combined workbook. This change is local.

The local Pledge Book Excel change uses the same recorded Form E particulars
as the detailed preview. It shows payment dates and amounts, article and
valuation evidence, redemption or sale details, and unresolved source gaps.
The workbook remains a review export. Earlier missing facts require paper-book
reconciliation. The change is pending integration and deployment.

The first PR #77 hosted run passed all three Loans batches, portability,
billing, rates and Workspace boundary checks. Python quality flagged six
files for Black formatting, and the foundation link check found a reference
to an archived directory. The follow-up applies the formatter and links to
the historical directory at the merged baseline.

At local revision `7defbad1`, the diff against the fetched PR #76 base touched
21 non-test application, template and static files with 187 insertions and
220 deletions. Documentation cleanup accounts for most of the overall line
reduction. The [active work index](plans/active.md) now identifies the actual
consolidation checkout and the protected local work elsewhere.

The [current implementation map](../../../architecture/current-implementation.md)
records the supported application boundaries, service entry points, and
compatibility paths still in use.

On 12 December 2026, all 231 tests in the combined local PostgreSQL run passed
on runtime revision `b19e3dc8`. The run covered Party access, numbering
concurrency, Monitoring invalidation and scheduling, closed-position batches,
lending defaults parity, origination, paper entry, directory and export,
and current loan position. Django reported no pending model-generated
migrations. The later full Loans suite on runtime `795f75c9` passed all
3,403 tests across three disposable PostgreSQL databases, using the same
class split as hosted CI. The batches passed 1,216, 1,106 and 1,081 tests.
Release acceptance remains open.

Local verification on the same runtime as `795f75c9` passed all 71 JavaScript
tests across the ten tracked test files, plus all 40 repository hygiene,
application boundary and CI selection, result and sharding tests. These checks
used no hosted CI or production services.

Five local Chromium journeys passed on runtime `795f75c9` across two runs.
Desktop and mobile first setup and desktop historical entry passed on the
initial run. Both ordinary counter journeys passed after their tests waited
for the borrower and collateral camera scripts to initialize before clicking.
An isolated render confirmed that Bootstrap's flex class can expose the
borrower camera controls before initialization. The markup now keeps the
visibility attribute on a separate wrapper. Both counter journeys and all
six customer-photo JavaScript tests passed with that fix applied. Django
reported no model-generated migration changes.

Current lending defaults and dated economic and metal-rate policies share
Workspace, licence and register validation. A valid register lookup joins
the licence and register in one query. Resolving each dated policy, or the
defaults at a fully converted scope, took two queries. All 54 focused
lending setup, economic policy and origination rate tests passed locally.

Two local PostgreSQL regressions verified the draft correction boundary.
Current lending Workspaces reject opening and submitting the legacy split
and replacement screens. The legacy split still supports preview,
confirmation and an exact HTTP retry where legacy origination is enabled.

The 12 December read-only production census found eight active Workspaces,
all using current lending, and no `DRAFT` or `APPROVED` loans in those
Workspaces. The query used the restricted runtime role and returned combined
counts. This clears the outstanding-draft check for the observed active
cohort. The switch-off configuration still exposes legacy origination, and
archived or suspended Workspaces were outside the census.

Updated valuation review uses the resolved policy terms for its comparison
and checks Workspace scope once before authorization and eligibility. All 13
valuation review tests passed locally, including stale confirmation, isolation,
rollback and concurrent approval.

Bulk closing uses selected loans' accepted balances before consulting the
Workspace rollout setting. Only the empty selection needs that setting for
its default. The local PostgreSQL closing regression passed for current,
legacy and mixed selections, including switch-off posting and retry.

Twenty local PostgreSQL tests passed for Workspace lifecycle and loan
continuity. In the new fictional archive and reactivation regression, an
archived Workspace could not open loan entry or post a payment. After
reactivation with current lending enabled for all Workspaces, entry opened,
the existing loan accepted payment, and a new loan received a distinct
number. The same run verified that existing current loans can be serviced
with the issuance switch off.

Thirteen deployment entry-point tests passed locally. Production settings
loading preserved explicit current-lending cohorts and defaulted to legacy
entry when the rollout configuration was absent. The release guide now
records the runtime configuration check for isolated recovery. Exact
checkpoint application configuration still needs rehearsal.

The backup publisher's fictional release checkpoint now has a regression
covering the configured lending cohort from running-container inspection
through recovery tar readback. It matched the runtime image identifier and
the packaged environment checksum. All 13 publisher tests passed in disposable
Linux with age 1.1.1, including the real encrypted tar roundtrip and rejection
of a wrong key and altered ciphertext. The test used fictional data.

The Loans template audit found live Khata receive and exchange screens whose
paths were built at runtime. Khata now names those templates and its standard
form directly at their selection points so caller searches can find them.
All 30 Khata workflow and collateral UI tests passed on local PostgreSQL.

The consolidation checkout incorporated 30 superseded documentation archive
removals from the earlier cleanup at `2bce2fe2`. Eleven candidates were
retained because this checkout still refers to them in maintained or archived
material. Removed documents remain available in Git history. Current links,
the preservation manifest and repository hygiene checks passed.

The retired collateral-intake workflow's unused template tag library and
upload helper were removed. The tracked caller search found no remaining
references. Django system checks passed against disposable PostgreSQL,
and Django loaded all 278 migration graph nodes.

Six unused Loans service package exports were removed after a caller search.
The implementation modules still expose the symbols, and Django startup
verified all 128 remaining package exports.

Four unused Party view authorization wrappers were removed. Django loaded the
URL configuration, all nine Party access tests passed, and the active
authorization code matched the previous revision.

Reviewed forward-cutoff and chronological backfill commands share one
authorization and locking preparation path. All 15 numbering tests passed
against disposable PostgreSQL, including stale review rejection, retained
ticket identity, paper reservations and simultaneous issuance.

The Monitoring policy and rate save receivers now invalidate snapshots
directly inside the source transaction. Signal registration, query predicates
and invalidation timing matched the prior revision. All 13 monitoring signal
and scheduling tests passed against disposable PostgreSQL.

Closed-position test modules now import fixture modules without collecting
their test classes a second time during direct module discovery. A comparison
of four related modules preserved all 106 distinct test IDs and reduced
collection from 201 occurrences to 106. The hosted Django plan still contains
the same 3,391 occurrences across 382 classes. Three focused PostgreSQL tests
passed for admission, batch resume and concurrent replay.

Combined draft payout review uses a single resolved quote for both the
displayed agreement and signed review. This removes the repeat reads of its
dated policy, metal rates and fees. Confirmation still rechecks the inputs
and original review fingerprint. All 50 origination-review, rate and
earlier-payout tests passed on disposable PostgreSQL.

Paper-entry defaults reuse the loan-date policy for the dated valuation
reference. A missing loan-date policy can still supply an entry-day
valuation reference separately, with the missing historical terms reported.
All 55 paper-entry, routine-entry and bronze-entry tests passed on disposable
PostgreSQL.

An itemized paper review reads setup terms once per distinct metal at the
item stage. The final document charge still uses the total principal, and a
missing rate on another metal still blocks routine review. All 74 routine,
multi-item and paper-entry tests passed against disposable PostgreSQL.

The Loans directory reuses the filter's rollout decision for its status chips
and reads Workspace write activity once per rendered response. Create,
collection and release controls still check their own action permissions.
All 63 directory, navigation, bulk action and export tests passed on
disposable PostgreSQL.

The directory page and Excel export now share the dated loan summary for
accepted balances. Both mark dates before the saved position unavailable.
The directory loads accepted balances with each page instead of querying a
second batch and still calculates older servicing balances on demand. All
40 directory-balance, export and navigation tests passed on PostgreSQL.

Loan summaries and operational positions share validation of the accepted
balance's Workspace, source and reporting date. A report date before the
stored position stays unavailable in both paths. All 23 current-position and
filtered directory export tests passed on PostgreSQL.

The 10 December production census found nine active pawn sequences eligible
for issuance, all using the existing counter. A 12 December read-only
lending census found nine active registers with complete calculation defaults
and at least one metal rate. Six avoided dated calculation and rate
queries. JSK2 inherits every effective setting from its current Workspace
record and queries empty licence and register scopes. Lakshmi's two
registers still use calculation and rate policies ending on 1 January 2030,
nine days before licence expiry. Eight registers use dated fee rows and
all nine use the product catalogue.
