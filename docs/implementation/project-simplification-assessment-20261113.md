---
status: assessed
owner: project
updated: 2026-11-16
tags: [loans, simplification, mvp, ux, ci, deployment, maintenance]
---

# Make maintained Rokkad smaller and easier to operate

## Current setup-to-monitoring assessment (16 November)

The owner selected restoration of production loan behavior after rejecting the
origination redesign. The dated single-record direction below is historical and
superseded by the [restoration decision](../adr/2026-11-16-restore-production-loan-behavior.md).
The release remains held. The [current eight-stage assessment](setup-to-monitoring-simplification-assessment-20261116.md)
prioritizes unused onboarding work, duplicate navigation/checklists/rate writers
and unnecessary portfolio reads. It distinguishes evidence-backed removal from
optional features that still need a usage inventory. No further lifecycle rewrite
or application deletion is selected by this assessment.

## Current PawnLoan audit and verified local batch (15 November)

PR #46 is integrated at `5d88750b` with full PR/main acceptance. Its collateral
UI and generic Data tools removal are complete. The subsequent
[PawnLoan source audit and verified batch](pawn-lending-simplification-audit-20261114.md)
checks remaining engineering/architecture and operator complexity against current
code and delivered plans. All five approved cuts, immediate LTV correction and
display audit are now locally implemented and verified. The independently
accepted wheel-layer change saves 78.3 MiB in image size with package/startup/
static/document parity. Work stays local with publication and hosted CI held;
read the batch record for targeted checks and their limits before publication.
Earlier checkpoint paragraphs below retain their original delivery context.

The owner subsequently authorizes the [single Record loan increment](single-record-loan-action-20261115.md):
retire ordinary workflow selection and the approval-only web writer, use the
ticket date and one recording declaration, and preserve financial evidence and
legacy recovery. Its acceptance is separate from the five-cut batch above.

## Direction confirmed: simplify implementation as well as use (14 November)

The owner reviews the first UI slice and selects its PR/integration. The broader
goal also removes unnecessary engineering and architectural complexity: duplicate
entry points or representations, forwarding layers without a current boundary,
and redundant build/runtime machinery. This is incremental maintenance of the
existing application. Keep service authority, immutable evidence, compatibility
and recovery; merging files or hiding menus alone does not establish simplification.

For each proposed removal identify actual callers and the responsibility it owns,
the simpler existing replacement, behavior that must remain, and focused acceptance.
State code/operational benefits separately from measured server-memory/disk savings.
The subsequent CI-cost request selects one coherent final batch: retain reviewed
UI changes and the small Data tools retirement in PR #46. The UI-only run is
cancelled, not accepted. Finish local checks before the next push; avoid separate
PR/main cycles for these two related workflow cuts. CI optimization remains closed.

### Engineering candidates verified against current source

| Candidate | Finding and decision | Required proof |
| --- | --- | --- |
| Generic model Data tools | A second dynamic model import/export path: 274-line view module, 57-line forms module, five templates and a separate role-name export gate. Owner reports no known use and selects supported workflows. Remove this pipeline; retain old URL retirement notices. | Every alias denies model data and unsafe submissions; Party exports and reviewed import/recovery pass; no source replay or business-data deletion. |
| Wheel archive in runtime image | Initial audit found wheels retained in an earlier COPY layer. The next local PawnLoan batch now uses a temporary read-only BuildKit mount; image size falls by 78.3 MiB (16.2%). | All 64 package versions and static digest match; non-root guarded startup and nine document cases per image pass. Not deployed; no server-memory saving assumed. |
| Debug toolbar in runtime | Base settings installs it and runtime requirements pin it, although middleware is enabled in dev. Candidate for deliberate dev-only dependency/settings separation. | Production/test/migration/sandbox/dev imports, debug URLs and lock consistency without the production extra. |
| Small forwarding functions | A narrow AST scan finds fourteen syntactic candidates, including public compatibility readers, private rehearsal boundaries and transaction test seams. A forwarding body alone does not establish redundancy. | Actual caller/patch/API inventory and the same behavioral contract before any individual removal; no broad facade purge. |

The [Data tools ADR](../adr/2026-11-14-retire-generic-model-data-tools.md) records
the selected responsibility removal. Thin URL adapters, financial commands,
published profile versions and current Workspace/RLS authority remain purposeful
boundaries. This is a bounded source review, not proof that all other architecture
is necessary or that an unused-looking function is safe to delete.

### Local responsibility-removal checkpoint

The generic pipeline's view/forms/five templates total 467 lines before this cut;
its retirement handler and notice total 44 afterward. Dynamic model enumeration,
resource factories, direct import, arbitrary field export and the parallel role-name
export gate are removed. Thin legacy URL adapters remain to deny obsolete actions
and explain supported destinations. This is a 423-line reduction within that
runtime pipeline, not an overall diff, RSS or disk-capacity measurement.

All 87 affected local checks pass after correcting a request test double and
restoring genuine archive index links; unchanged main reproduces the link defect.
The initial failed receipt is preserved. Party CSV/XLSX/filter/permission behavior
and reviewed import/bundle recovery pass; two notice layouts and four supported
links pass offline. Original loan-detail UI bytes and its 24-test acceptance remain
preserved. Existing quality/32 CI guards and database-forbidden complete Loans
discovery pass. Status records exact local/hosted acceptance and publication state.

At this earlier checkpoint, runtime dependencies, wheel layers, retention,
server artifacts and further facade changes remained candidates. The current
local batch above accepts only the independently verified wheel-layer cut.

## Final CI cut and return to product work (14 November)

The owner selects one bounded follow-up to the setup profile: keep role
provisioning and normal test migrations everywhere, with the repeated base-schema
migration/drift/runtime checks in mandatory foundation. Test commands, restricted
roles, full discovery, shards, triggers and final result remain. Local guards
exercise the actual workflow shell; empty-base discovery preserves all 5,044
non-foundation cases and the exact 3,205-case Loans hash. Read [Status](../STATUS.md)
and the [setup profile](ci-setup-profile-20261114.md) for rehearsal and hosted
acceptance evidence.

[PR #45](https://github.com/rajeshr188/rokkad/pull/45) is merged as `64f01f12`;
full PR and main runs each pass 5,137 Django cases without skips. Shared setup
steps take 179 seconds on the PR and 171 on main, versus 1,079 in the baseline;
these observations concern summed step time, not guaranteed workflow or invoice
savings. The CI optimization phase is closed and its task ref retired.
The existing local UI branch now includes accepted main while preserving all
seven original product/test/browser blobs from `f7c88771`. Its focused review
result and next Git step are recorded in [Status](../STATUS.md).
Further infrastructure/fixture work is not a prerequisite for product development;
this cut changes no running production service.

## Database/setup profiling checkpoint (14 November)

The [new setup profile](ci-setup-profile-20261114.md) separates repeated base
schema validation from required fresh test databases and test execution. Latest
main spends 17.98 summed runner-minutes in eight base preparation/startup copies;
about 15.5 minutes is a candidate cut if foundation retains full validation and
all lanes retain role provisioning and ordinary test migrations.

A new empty-base cluster passes the complete Rates lane plus registry/startup
guards: 60 existing tests, no skips, ordinary migrations and restricted-role
fixtures. The base retains zero application tables, and all task DB storage is
removed. This is local rehearsal, not acceptance of every other lane or a changed
workflow. Fresh Loans durations cover 3,205 cases/370 classes, with Django outer
hooks distinguished from per-case timers. No implementation/profile change or
hosted dispatch occurs; the small next cut and its validation contract are
documented on one existing checkout/task branch.

## CI integration checkpoint (14 November)

The documentation and CI stack is merged through
[PR #43](https://github.com/rajeshr188/rokkad/pull/43) as `607093ef`, preserving the
scoped commits. Exact head `1c3d7f2d` passes
[full PR validation](https://github.com/rajeshr188/rokkad/actions/runs/43572185920)
on attempt 1: all eight database jobs, quality/CI guards and final result. The
database jobs run 5,137 Django cases, including all 3,205 Loans cases across
1,224/1,081/900-case shards. The combined portability/WhatsApp job falls from
1,026 to 950 cases, matching the net 76-case reduction proved below.

| Single hosted observation | Previous main run 42451930545 | PR run 43572185920 |
| --- | ---: | ---: |
| Portability/WhatsApp job elapsed | 22:36 | 15:36 |
| Summed eight database-job elapsed | 127.12 min | 116.17 min |

This is an uncontrolled comparison, not a price calculation or repeatable saving.
The first reduced UI map was verified by guard tests and local native/imported
browser acceptance; this implementation diff correctly exercises full hosted
coverage. The 3,205 per-test Loans timings are retained locally for later
profiling; they omit class-fixture/schema costs and are not a replacement profile.
Read [Status](../STATUS.md) for main's normal push validation and final integration
state. Prose bookkeeping waits for that full run before publishing, avoiding
cancellation or another database run. Production and the separate UI checkpoint
are unchanged. Broader maps, volume-lane separation and schema/fixture profiling
remain future slices.

## CI impact-selection checkpoint (14 November)

The next local checkpoint extends the existing selector on
`work/ci-fixture-deduplication-20261114`, after fixture commit `9015c1b2`.
It adds one deliberately narrow map: PRs limited to five exact loan-detail
presentation files, optionally with eligible prose, retain foundation, boundary,
portability and all three Loans shards. Only billing and Rates are omitted:
**six database jobs instead of eight**. Existing native/imported browser cases
join foundation's ordinary test command, sharing its database setup. See the
[CI guide](container-and-ci.md#ci) for exact paths and event rules.

All code pushes, manual runs and unmapped/shared/financial/migration/RLS changes
retain the full eight-job matrix. Manual or uncertain-history runs include browser
checks. Prose-only PR/push selection stays cheap. The current CI edits themselves
select full; the separate UI branch also contains unmapped changes and cannot be
described as eligible for the reduced plan. No new trigger, schedule or CI dispatch
is added. Python quality and selection/result/shard guards always run; the final
aggregate rejects invalid/incomplete plans or skipped/failed required jobs.

Local evidence: 28 database-free guard tests pass, including actual Git merge-base,
rename and output-to-gate cases. All 95 foundation plus native/imported browser
tests pass, without skips, against an isolated disposable PostgreSQL 16 cluster
with ordinary migrations and existing role fixtures. Workflow validation uses
official checksum-verified actionlint 1.7.11, plus Bash syntax/argument checks:
existing foundation labels, every other suite command, schema/runtime/image
checks, triggers, permissions and concurrency are preserved. The task container
is removed with no persistent volume. Receipts stay under ignored
`.tmp/ci-suite-selection-20261114/`.

This is a local implementation checkpoint, not hosted-CI acceptance or a measured
cost saving. It does not shorten the Loans critical path. Broader application maps,
the file-volume lane and schema setup profiling remain separate future work.
Publication, PR, hosted CI, merge and deployment remain held; keep this as a scoped
local commit on the existing CI branch, preserving UI and documentation checkpoints.

## CI fixture extraction checkpoint (14 November)

The owner prioritizes CI cost before further UI work. The first product slice is
separately preserved at local UI commit `f7c88771`; this test-only change uses
`work/ci-fixture-deduplication-20261114`, based on documentation checkpoint `7feace0e`.
No extra worktree, PR, hosted CI, integration or deployment is created.

Three fixture-only bases retain the existing setup/helpers. Original parent test
suites remain, and four children inherit fixtures instead of their parent's tests:

| Child | Repeated cases removed | Child-specific cases retained |
| --- | ---: | ---: |
| `DelegatedHistoryTests` | 19 | 3 |
| `DelegatedLegacyTests` | 20 | 1 |
| `BusinessPackageCommandTests` | 19 | 3 |
| `ExchangeSnapshotTests` | 19 | 2 |
| Total | 77 | 9 |

All 58 defining parent scenarios remain. Whole-module AST equality verifies the
separate formatting checkpoint `a57d761e`; structural verification then preserves
all 68 existing test-method bodies and ten helper bodies in the six touched files.
The [versioned identity map](ci-fixture-scenario-map-20261114.json) names all 77
removed inherited identities and their retained scenarios. One fast discovery
guard prevents fixture reuse from reintroducing inherited scenario execution.

| Local evidence | Before | After |
| --- | ---: | ---: |
| Actual Django portability selection | 747 | 671 |
| Loans test identities | 3,205 | 3,205 |
| Matched affected parent/child group | 144 | 67 |
| Matched-group execution, excluding schema setup | 213.252 s | 105.518 s |

The net portability reduction is 76 executions: 77 repeats removed plus one new
guard. Raw loader occurrences fall from 808 to 694, but 38 of that reduction were
already deduplicated by Django and are not additional CI savings. The actual Loans
shard helper reloads/assigns all unchanged 3,205 identities across three shards.
Remaining scenario bodies, setup/teardown hooks and configuration are preserved;
the audit accounts for existing import-time random test IDs/temporary media paths.

The baseline 144 cases, after-extraction 67 cases and 37 cross-package/guard cases
all pass without failures or skips. After-extraction verification includes all
affected parent/child scenarios, `LoanHistoryV2Tests`, `ApprovedBundleTests` and the
new guard: 104 tests. Existing restricted-role fixtures remain unchanged. No
assertion, financial/custody rule, migration, workflow gate or selector is removed.

This is one local comparison; the after run reuses the isolated schema and cache/
ordering effects are not controlled. It does not prove a percentage saving in
Linux CI, billing, the entire portability job or the unchanged Loans critical path.
The exact task-owned PostgreSQL container is removed; its tmpfs storage leaves no
persistent test volume. Detailed discovery, source-equivalence, scenario and timing
receipts remain in ignored `.tmp/ci-fixture-deduplication-20261114/`.

The following checkpoint adds narrow presentation-suite selection locally.
Broader application maps, dedicated file-volume testing and schema setup
optimization remain future slices. Full hosted acceptance on the reviewed CI
revision is still pending; PR/hosted-CI authorization remains held.

## First delivery checkpoint: 14 November

Order 1 is implemented and locally reviewed on
`work/loan-detail-simplification-20261114`, based on the preserved documentation
checkpoint `7feace0e`. The existing checkout is reused; the pushed documentation
branch and compatible recovery checkout remain intact. Product changes are local,
with no PR, hosted CI, integration or deployment.

- Loan details use clearer collateral/edit labels. The existing correction form
  leads with description; recorded measurements remain compact and expandable.
- Review leads with changed values and the relevant consequence, reference and
  reason. Editing remains available in a disclosure. Confirmation returns to the
  same loan's collateral section. Required evidence and confirmation are retained.
- Changed/error measurement fields open automatically. A page-specific native
  validation handler reveals invalid fields through nested disclosures. All
  existing POST fields and signed review/request identifiers remain present.
- Correction services, calculations, authorization, database guards, models,
  migrations, financial evidence and custody rules are unchanged.

Initial focused verification runs 24 tests: 23 pass, including migration/recovery,
restricted-role, stale/retry and both existing loan-detail browser checks. One new
UI assertion exposes decimal-string initial values being counted as changed.
After correcting form typing, both affected HTTP tests pass in a fresh disposable
schema. This is combined scoped evidence, not a claim that the initial run was green.
Final offline browser acceptance covers 12 desktop/mobile form/review/error pages,
four native validation/focus cases and two revised-preview submissions, with no
page errors or horizontal overflow. All application requests are intercepted.

Synthetic screenshots/HTML and private task receipts remain under ignored
`outputs/loan-detail-simplification-20261114/` and the corresponding dated `.tmp/`
folder. The existing localhost Compose preview is not rebuilt; captures show the
new branch. The verified task-owned PostgreSQL test container is stopped and
removed after acceptance; its tmpfs database leaves no persistent volume.
The browser helper's broader textual diff is pinned formatting; AST comparison
proves its only semantic change is the intended edit-link label expectation.

Orders 2-6 below remain recommendations. Keep the existing no-PR/no-hosted-CI
constraint, and review this product slice before selecting the next presentation cut.

## Original assessment and recommendation

The next product change should make **loan details and ordinary corrections**
easier to use. Keep the existing application and financial commands. Stop adding
discretionary capabilities while simplifying the core journey: find customer,
record loan, receive payment, close/return collateral, correct a mistake, print.
An MVP can present these few tasks while retaining the history needed by existing
customers. A smaller menu alone does not reduce database, image or CI cost.

This assessment separates four problems: operator effort, engineering complexity,
recurring operational data, and release/test execution. They need different cuts.
Do not turn this into another broad rewrite or a prerequisite infrastructure project
before delivering a visible screen improvement.

## Evidence and limits

Reviewed root main `22bf77a2`, current local documentation, constitutional and
correction ADRs, entry/setup/correction templates and services, CI selectors and
workflow, Dockerfile, storage inventory/cleanup, and the completed release receipts.
Existing dirty documentation and worktrees are preserved. Production remains on
the released source; this task changes documentation only.

Fresh read-only production aggregates at **15:10 UTC / 20:40 IST** establish table
sizes, loan-state counts and image history. Transactions explicitly used READ ONLY
with a 15-second statement timeout; no customer rows/configuration were exported.
The 11:00 UTC restored-snapshot fingerprint metadata supplies historical exact row
counts. Catalog row estimates and current exact state counts are distinguished.
Completed GitHub job metadata supplies actual step durations; no CI was started.
There was no new browser session or workload benchmark in this assessment. Screen
recommendations combine current source with the same-commit
[desktop/mobile usability review](loan-origination-servicing-usability-review-20261113.md).

Read-only measurement scripts and aggregate receipts are ignored under
`.tmp/simplification-assessment-20261113/`. They are measurement aids, not a new
production subsystem. Findings below are recommendations, not completed fixes.

## Measured weight

| Area | Observed evidence | Implication |
| --- | --- | --- |
| Maintenance | 49m56s public maintenance; post-release backup ran 14:02:41–14:28:16 UTC | About half the window was backup publication, not application startup or DDL |
| CI critical path | Main run 42451930545: longest Loans job 26:03; portability 22:36 | Every small application edit currently pays for broad suites |
| CI work | Eight matrix jobs total approximately 127.1 runner-minutes, excluding selector/quality/result jobs | Parallelism shortens waiting but does not remove executed work; this is not a billing calculation |
| Production database | 1,990,024,215 bytes, approximately 1.85 GiB | Measure retained operational metadata before deleting loan history |
| Storage inventory | 663,642,112 bytes including indexes, approximately 633 MiB / 33.3% of DB; 49 inventory runs | Largest single relation is repeated object inventory, not the loan table |
| Inventory rows | 1,410,171 of 2,046,039 rows in the 11:00 UTC snapshot, approximately 69%; fresh catalog estimate 1,441,585 | Row share is much larger than byte share; do not confuse the two |
| Loan state | 6,282 ACTIVE, 41,162 CLOSED, 12 CANCELLED, 2 DRAFT | Existing historical customers are a real compatibility requirement; these counts do not establish usage of each advanced feature |
| Runtime image | Docker reports 1,158,884,771 bytes; history includes an 82.2 MB wheel-copy layer, 336 MB installed-dependency layer and 50 MB application-copy layer | There is a concrete removable build artifact; engine size accounting is not simply the sum of history display sizes |
| Tracked source | 873 runtime Python files / about 146k lines; 442 templates; 218 migration files; 477 test files / about 130k lines | Maintenance scope is substantial; size alone does not identify safe deletions |
| Documentation | 1,250 tracked files / about 19.2 MB / 346k lines, including historical material | Current guidance needs a much smaller reading path; this is not the main release-time cause |

Tracked-source counts group files by path/name and include package initializers;
they are approximate scope measurements, not complexity scores. Local venvs,
worktrees and ignored archives are excluded. The Docker allowlist already excludes
most documentation and local artifacts. Tests inside allowed application paths are
still candidates for explicit runtime exclusion, after checking runtime imports.

## 1. Reduce what the operator must understand

### Loan details: a task screen before an evidence screen

The current detail template can present balances/terms, source provenance,
monitoring/valuation, finalized accruals, notices, renewals, corrections, audit,
documents and business events. Some content is already conditional or collapsed;
the presence of a source section does not prove every user sees it expanded.
The existing browser review nevertheless found repeated summaries and excessive
vertical reading on common paths.

Keep loan/customer identity, current amount due, collateral summary, and the
available next action prominent. Put **Receive payment**, **Close loan** and
contextual **Edit details** links where the user needs them. Show one clear blocking
message with a next step when an action is unavailable. Keep genuine blockers
visible; move explanatory provenance, old accrual detail, superseded versions and
complete audit evidence behind an existing history/details disclosure.

Use a small, consistent vocabulary: customer, register, loan date, principal,
monthly interest, amount paid to customer, amount due, and collateral. Explain
specialist terms at the point of use. An opening balance with missing earlier
history needs an honest label, but the user need not learn wire-profile names,
signed-token terminology or source-fingerprint mechanics.

### Editing after payout: simplify by impact

The existing system already distinguishes these operations. Reuse it:

| Operator intention | Appropriate interaction | What remains protected |
| --- | --- | --- |
| Correct an unconfirmed draft | Edit the same draft | Draft revision, numbering and permissions |
| Fix an existing collateral description | Small contextual edit and changed-field review | Item identity, before/after audit, current authorization and stale/retry guards; no debt or custody change |
| Correct selected borrower or collateral measurements | Focused existing correction, with relevant consequence | Borrower identity is not merely a text typo; measurements may invalidate appraisal applicability |
| Correct original principal, rate or date | Existing agreement correction, concise impact preview, explicit confirmation | Prior agreement, receipt amounts/dates, compensation/recalculation, no fictional new cash |
| Record a real later payment, extra advance, exchange or return | The corresponding business action | Actual money/custody facts and dependent agreements |
| Incomplete-history opening balance or linked funding/renewal/auction case | Existing capability-specific review and concrete reconciliation guidance | Missing history is not invented; unsupported graphs remain held |

Today, even a description correction presents six ordinary item fields plus a
required supporting reference, reason, preview and explicit confirmation. The
template repeats general cautions before the before/after table. These are current
product/service requirements, not proof that a law mandates this exact interaction.
The collateral service already distinguishes description from valuation changes.

**First product slice:** polish the existing contextual links and collateral
description correction. Keep unchanged item facts compact, edit the selected fact,
show only the changed values and relevant consequence in review, and shorten repeated
instructional copy. Retain the existing required reference/reason and confirmation
in this first slice. Do not invent a supporting reference. A later proposal to relax
these requirements for a description-only typo must explicitly review the service
contract and accepted ADR; it is not a cosmetic change.

Do not add another correction chooser page. The
[accepted fact-correction ADR](../adr/2026-10-15-shared-loan-fact-corrections.md)
already replaced that extra page with contextual navigation. A clearer Edit label
can expose existing commands without adding a routing framework or intermediate step.

### Terms, setup and monitoring: separate the jobs

The code already has distinct economic, fee and monitoring policies and retained
loan terms. Much of the remaining confusion is presentation. The economics page
still combines current lending terms, scoped overrides, calculation setup, fees,
monitoring amendments and several histories.

Present three clear destinations using existing writers:

1. **Lending defaults** in owner/admin setup: future-loan interest, tenure,
   deductions and supported calculation settings. Start with effective values for
   the chosen register/date; make overrides and version history secondary.
2. **This loan's agreed terms** in entry/detail: a short summary of the actual
   agreement and net payout. Changing setup must not rewrite saved agreements.
3. **Monitoring settings** in a separate setup destination: warnings, valuation
   basis and evidence freshness. Explain their relationship to current risk there,
   rather than making New loan an administration screen.

Keep entry-path defaults in Workspace/licence/register setup as already agreed.
Do not bring back a routine per-loan path question, Guided/Compact choice or large
Workspace-path banner. Pending payout still requires genuine current authority and
actual payout; already-paid entry records past facts without another payment or
fabricated approval. Incomplete-history admission remains distinct.

Some older domain/flow documents still describe the earlier per-entry question.
Refresh those current explanatory paragraphs against the released implementation;
retain dated implementation notes as history. Do not change policy precedence,
effective-date rules or product capabilities merely to reduce page count.

### Other small, visible improvements

The existing usability review identifies a useful follow-on: receiving money now
still exposes labels and fields intended for a previously completed paper receipt.
Show mode-appropriate dates/labels and disclose optional book references/fees only
when relevant. Preserve actual effective dates and existing confirmation commands.
Then reduce duplicate close-loan summaries and improve narrow-screen action/tab
affordances. These are bounded screen changes, not new loan models.

## 2. Make CI selective without losing the safety boundary

[Main CI](https://github.com/rajeshr188/rokkad/actions/runs/42451930545) step timings:

| Job | Total | Dependency install/check | Owner-schema provision/check | Main regression step |
| --- | --- | --- | --- | --- |
| Loans 1 | 26:03 | 0:21 | 2:50 | 22:18 |
| Loans 2 | 19:30 | 0:21 | 2:10 | 16:23 |
| Loans 3 | 24:25 | 0:20 | 2:34 | 21:03 |
| Portability | 22:36 | 0:20 | 2:30 | 19:17 |
| Foundation | 7:24 | 0:19 | 2:26 | 2:29, plus 1:15 image build |

The workflow already has pip caching, cancellation of superseded runs, a docs-only
selection and a final result job. Do not propose these as missing. The limitation
is that the selector only distinguishes allowed prose changes from everything else;
all application changes select all eight suites. Loan shards use measured class
weights, but current timing imbalance is about 6.5 minutes. More paid shards alone
will not reduce the underlying work.

Recommended sequence:

1. During local iteration run affected tests and boundary checks. Run the existing
   full gate once on a coherent reviewed candidate; avoid pushing caption-only
   iterations solely to discover predictable local failures. Current workflow
   requirements remain until a replacement is tested.
2. Extract fixture-only bases for the four portability subclasses identified in the
   [existing audit](../architecture/data-portability-redundancy-audit-20261107.md).
   Fresh AST inspection still finds 19 + 20 + 19 + 19 inherited parent test methods,
   with no child method overrides or class decorators. This revalidates **77 candidates**,
   not a proof that all current behavior is redundant. Recheck imported fixtures,
   class attributes, discovery and scenario identity before removing repeated runs.
   Keep every defining parent scenario and every child-specific scenario.
3. Extend the existing selector with a small conservative impact map. Always run
   fast quality and relevant authorization/retry/isolation checks. Narrow UI work
   needs its relevant view/browser tests. Shared services, models, migrations,
   settings, RLS, financial calculations or unknown paths select broader/full suites.
   Maintain the final result job and tests of selection failure/fallback behavior.
4. Keep a full regression run for release candidates and periodic complete coverage.
   Separate the tagged 26,649-file volume exercise from ordinary UI feedback, while
   running it on exchange/manifest changes and the complete scheduled/release gate.
   Do not claim it dominates the 19:17 portability step without per-test timing.
5. Profile repeated DB setup and fixture construction. Every matrix job applies
   owner migrations, and Django test commands then create/migrate a test database.
   Preserve migration and restricted-role startup coverage, potentially in one
   authoritative schema job rather than duplicating all checks in every shard.
   Do not globally disable migrations or RLS to get a faster green result.

The volume case creates and verifies 26,649 synthetic JSON chunk files and a bounded
manifest. It does not restore 26,649 real loans or exercise a complete financial
recovery. Keep small corruption/path/hash/count tests in the fast lane. Filesystem
volume belongs in its own measured lane; Windows/OneDrive timings are not Linux CI
timings. Django's [test database behavior](https://docs.djangoproject.com/en/6.0/topics/testing/overview/)
also means `--keepdb` is not an automatic fresh-runner optimization.

Use the existing aggregate result check rather than top-level path-skipping required
workflows; GitHub documents how skipped required workflows can remain pending in
[required-check guidance](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks).
Actual branch protection/plan availability is a separate known limitation; a green
aggregate is not proof that GitHub currently enforces it.

## 3. Prune recurring operational weight first

### Bound detailed storage-inventory history

`storage_inventory.py` stores another StorageInventoryObject row for every listed
object on each run. Inventory currently occupies about 342 MiB of table/TOAST and
291 MiB of indexes. No detailed-row expiry is apparent in that writer. This is a
stronger cleanup target than deleting immutable loan events or source documents.

Keep run totals, coverage and dated Workspace usage. Retain detailed rows for a
short explicit operational window plus runs referenced by unfinished cleanup or
incident reviews. Review the cleanup journal/recovery receipts before expiring any
bound object rows. WorkspaceStorageUsage protects its parent run, so deleting whole
runs is not an appropriate first shortcut. Prefer bounded batches of old detailed
rows, dry-run counts/bytes, and explicit pins over a new event-storage framework.

A retention period must be selected from actual review/recovery needs; this report
does not authorize deletion or invent a regulatory retention term. Removing rows
does not immediately return all relation space to the host filesystem; measure
reuse, future dump size and any separately planned compaction. Preserve referenced
media and customer evidence. This is inventory-metadata pruning, not photo deletion.

### Remove image artifacts, then evaluate dependencies

At the audit baseline, the Dockerfile copies wheels into a final-image layer and deletes them in the next
installation layer. That leaves the earlier approximately 82.2 MB layer in image
history. A temporary read-only BuildKit mount from the builder can install the same
pinned wheels without retaining their copy. Docker recommends temporary mounts for
such build inputs in its [build guidance](https://docs.docker.com/build/building/best-practices/)
and [cache optimization guide](https://docs.docker.com/build/cache/optimize/).
Verify installed package parity, non-root startup and static/document generation.
The measured layer is an opportunity, not a promise of equal unique host-disk savings.
The 15 November local comparison now verifies the mount, 82,078,400-byte image-size
reduction and parity; see the current batch record above. Production is unchanged.

Future candidates require separate dependency review: maintained browser
acceptance still imports journey fixtures, so test-package exclusion is not
selected in this batch. Dev-only debug-toolbar separation must validate
all settings modules before dependency removal. PyMuPDF and ReportLab have real
document consumers; do not assume interchangeable roles. XLS/ODS/XLSX support and
Party exports also have real consumers. Remove dependencies only with a usage and
supported-format decision. Pandas and retired accounting apps are already removed;
do not count them as future savings.

### Retire duplicate customer surfaces, not recovery compatibility

The prior portability audit's generic **Data tools** entry still exists alongside
reviewed transfer/import flows. It has different permission and export-field
behavior. Check operator usage, then retire arbitrary model-data operations across
all route aliases, reject old POSTs before parsing, and direct users to existing
supported tasks. Hiding the menu is insufficient. Preserve Party list exports and
their shared dependencies. Do not broaden portability while undertaking this cut.

Advanced funding, auctions, bulk import, layout editing and historical admission
can move out of the everyday work area. No feature/table is declared unused merely
because it is advanced. Establish current dependency/usage evidence before removal.
Published portability profiles, migrations and retained source evidence are not
ordinary dead code; removing them can break recovery of existing customers.

## 4. Make the release path proportional to the change

The [actual cutover](origination-production-cutover-20261113.md) involved schema
incompatibility, Workspace default changes, recovery preparation and full parity
checks. The two migrations completed quickly. Several verification assumptions
failed first: reader permissions, unordered aggregate output, expected subscription
denials and environment-array order. These were harness issues, not demonstrated
corruption. Turn the corrected checks into tested, reusable verification.

The largest delay was a 271 MB post-release encrypted backup upload: slow transfer,
EOF/restart and a caller timeout while the service continued. Investigate transport
with a synthetic payload outside maintenance, resumable/multipart behavior where
supported, explicit progress and consistent timeouts. Do not assume database size,
CPU or image bulk alone explains it. Keep genuine backup/hash/recovery acceptance;
do not relabel an unfinished upload successful to shorten the window.

Build one revision-labelled candidate from committed source, retain its accepted
artifact/digest, and promote that artifact. Reuse stable reader/worker/timer
configuration instead of preparing many dated bindings each time. Preserve the
currently approved off-host recovery path; new registries/buckets are not implicit.

Define an ordinary code/UI release using schema-compatible image rollback, current
backup health, staged assets, coordinated reader switch and focused smoke checks.
Reserve full real-snapshot recovery and broad migration parity for changes that
need them. Keep a final consistent recovery point where required; do not move its
upload after reopening without an explicit recovery/RPO decision. Never restore an
old DB over newer customer writes as an automatic image rollback.

For future destructive schema changes use compatible expand/contract releases so
old/new code can coexist through a measured rollback window. The already-applied
ui_density/default migrations must not be rewritten. A future short ordinary
maintenance target is **five minutes**, and narrow-change CI feedback **under ten
minutes**; these are proposed acceptance budgets, not results or guarantees.

## 5. Reduce scope and documentation overhead

Keep one current product direction and a short active queue. STATUS should state
what is deployed, what is being reviewed, and the next action. Move superseded
execution checkpoints to existing release records/archive with pointers after
preserving their decisions. The active plan currently repeats preparation,
approval and deployed states; its headings mark history, but reading them still
costs attention. The documentation index also gives independent rebuild handovers
prominent placement despite maintained Rokkad being the current target.

Keep ADRs for durable architecture decisions, flow guides for operators, and
release receipts for proof. Do not write a new multi-document ceremony for every
label adjustment. Consolidating navigation is useful; deleting historical contracts
or rewriting evidence is not necessary to obtain that benefit.

## Ordered delivery and acceptance

| Order | Small deliverable | Completion evidence |
| --- | --- | --- |
| 1 | Existing loan detail/collateral-description correction polish | Active paid loan on desktop/mobile: edit the intended fact, concise changed-field review, return to same loan; audit preserved, no cash/custody mutation, stale/unauthorized/retry cases still rejected or idempotent |
| 2 | Separate lending defaults, loan terms and monitoring presentation | Routine entry shows agreement facts; owner settings have clear destinations; saved terms and scope/date resolution unchanged |
| 3 | Fixture-only extraction, then conservative CI impact selection | Before/after scenario/discovery map, affected suites pass, full run on reviewed head; selector fails broad for unknown/shared changes and aggregate reports honestly |
| 4 | Inventory detailed-row retention design and dry run; image wheel-layer fix | Exact protected/purgeable counts, cleanup dependency coverage, no deletion yet; measured image/package/runtime parity for build change |
| 5 | Backup transport and reusable release-verifier hardening | Synthetic transfer/retry acceptance, corrected verifier fixtures, timed compatible release rehearsal; no weaker backup acceptance |
| 6 | Retire proven duplicate surfaces and obsolete server artifacts | Caller/alias inventory, preserved supported exports/contracts, individually recoverable artifact list, measured unique capacity gain |

Operational disk reserve remains a parallel priority: the last release health check
had about 7.23 GiB free and an existing disk warning. Do not wait for product polish
if reserve approaches the established stop threshold. Use the existing protected
inventory; a generic Docker prune is not the cleanup plan.

Keep the 4 GiB host until peak web + PostgreSQL + background jobs + backup/import/
document workload is measured. Image/disk reductions do not prove a 1 GiB Nanode
can sustain the service. A smaller supported deployment may need fewer resident
processes and serialized bounded jobs; that requires a separate tested capacity
slice, not a production downsize from idle readings.

The first visible deliverable should be order 1. Its scope deliberately avoids
models, migrations, calculation changes, a new correction engine, deployment or
deletion. Subsequent cuts remove measured work and stored metadata rather than
making correctness depend on staff remembering more instructions.
