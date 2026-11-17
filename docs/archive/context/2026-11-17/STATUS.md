---
status: archived
owner: project
updated: 2026-11-16
tags: [status, architecture]
---

> Historical snapshot captured 17 November 2026 before housekeeping.
> Dated approvals, release claims and proposed next steps are evidence only.
> Use [current Status](../../../STATUS.md) for present direction.

# Status

## Setup consolidation and quote-age investigation (16 November)

The owner authorizes the first three cuts in the
[setup-to-monitoring assessment](../../../implementation/setup-to-monitoring-simplification-assessment-20261116.md#authorized-local-delivery).
Removed the parallel general checklist/metrics/helper/task partial, unused event
count and duplicate licence navigation item. Business setup owns the live summary;
the dashboard keeps a lightweight permission-checked reminder and existing manual
complete/dismiss/reopen state. Borrower guidance and optional team links remain.
Basic setup/licence pages no longer load detailed portfolio diagnostics; Loan
health retains them. On the same fictional data, Business setup's selector falls
from 74 to 54 queries and drops the separate seven-query general checklist;
licence setup falls from 73 to 53. These are not production capacity measurements.

One form and atomic reviewed rate writer replace the duplicated register editor,
view/template path and paired-rate service. Retain a narrow old-field/signature
adapter for open forms and exact retries, with actor/scope/date audit, locks,
stale review rejection and rollback. Existing financial agreements and rows stay.
Quote age protects collateral buying-price evidence, independently of monthly
interest and monitoring freshness. Keep current owner limits and the seven-day
prospective fallback; paper recording preserves original facts. This is a date
check, not another job. Entry setup now explains its purpose and price confirmation.

Final local acceptance passes 480 tests in 210.341 seconds on a fresh exact
disposable database, including setup/dashboard, rate review/audit/atomicity/retry,
old signed forms, quote-age boundaries, origination, frozen agreements, monitoring,
permissions and RLS. Twenty-nine desktop/mobile/no-JavaScript browser checks pass
without page errors or horizontal overflow. Formatting, lint, app boundaries,
documentation and repository checks pass. The 34 focused cases overlap the final
sweep and are not added as unique coverage. Retain the initial stale-label failure
and reused-database fixture failures as diagnostic records; no financial guard was
weakened. The exact test database is retired. Review data/media remain on port 8003.
No schema, dependency, lifecycle, saved-setting, hosted CI or production change is
selected. The verified batch is committed locally only, not pushed/merged/deployed;
preview source snapshots are bound to that checkpoint. Keep one existing branch,
checkout and all recovery/history refs. Remote state remains cached. Next: review
the local screens, then select one publication batch and final-revision checks.

## Setup-to-monitoring removal assessment (16 November)

The owner requests an evaluation of unused/unnecessary setup and monitoring
complexity. The [source-backed assessment](../../../implementation/setup-to-monitoring-simplification-assessment-20261116.md)
reviews all eight stages at local `3bba4215`. It identifies an uncalled onboarding
helper, an unused onboarding event-count metric, duplicate licence navigation,
parallel live checklists and overlapping register-interest writers. A read-only
fictional-preview observation measures 53 versus 73 checklist queries without/with
portfolio diagnostics; this is not production capacity evidence. Basic setup
currently requests diagnostics even on steps where they are not displayed.

Recommend proven deletion, selective reads/checklist consolidation, then duplicate
rate-writer retirement. Extra products/calculation modes/scopes are usage-inventory
candidates, not proven globally unused. Preserve restored lifecycle, financial
history, RLS and release hold. This is an assessment/documentation checkpoint;
application code, saved settings and production are unchanged. Remote state is
cached. Keep one task branch and existing recovery/history; no push or hosted CI.
Next Git step after owner review: one scoped implementation checkpoint for the
selected removal batch, followed by batched publication/final-revision checks.

## Focused flexible-bullet setup improvements (16 November)

The owner authorizes improvements across all eight setup-to-monitoring stages
and confirms principal part-payments before final closure. The
[decision](../../../adr/2026-11-16-focused-flexible-loan-setup.md) reuses existing flexible
product, services and restored lifecycle. The release remains held; no production
configuration, financial policy, loan history, migration or package changes occur.

New Workspaces prepare one flexible DRAFT, with explicit activation retained.
Other active products stay visible; other retained versions remain in a disclosure.
The setup catalogue now counts related loans instead of prefetching all rows.
Getting started shows actual saved entry/workflow choices, with existing change
links. Optional WhatsApp is collapsed; access/owner/Workspace rules are unchanged.
Numbering guidance protects used ranges. Lending rules show essential fields
first, load saved values and disclose advanced overrides/errors; first-time setup
leads with its main form. Suggestions are explicitly unsaved, charges explicit,
and existing signed input/service contracts unchanged. Price pages distinguish
rupees/gram from monthly interest. Date/register-specific missing-rule guidance
and qualified readiness preserve final lending checks. Monitoring links target
the correct section, first setup opens and warning levels display as percentages.

Local acceptance passes 308 selected tests in 115.674 seconds, covering setup,
dated policies, product preparation/activation, restored origination, monitoring,
permissions and restricted-role RLS. Desktop/mobile and no-JavaScript browser
review passes 23 checks without page errors or horizontal overflow. Formatting,
lint, application boundaries, documentation and repository checks pass. The
initial sweep's stale assertions, immutable-version fixture and Hindi encoding
are corrected without weakening guards; overlapping runs are not added together.
The exact disposable test database is retired; fictional review loans and media
remain available on localhost port 8003. Source snapshots are sealed to the
scoped local checkpoint after final review. Remote integration information is
cached from the restoration fetch, not freshly queried during this task.
No push, hosted CI, image build or deployment is selected. Keep the current branch,
one root checkout and retained recovery/history refs. The checkpoint is committed
locally only, not pushed, merged or deployed. Next: review the concrete local setup
and choose one publication batch with required final-revision checks.


## Owner review: Workspace setup, policies and defaults (16 November)

The owner selects a refresher and first-principles review from Workspace creation
through recording and monitoring, so confusing choices can be identified before
changing the architecture again. Updated the existing
[business setup guide](../../../flows/business-setup.md) with eight stages, actual setup
responsibilities, current versus proposed defaults, source references and seven
concrete overlap/readiness gaps. Restored loan behavior at `361816de` stays the
baseline and the application release remains held. Runtime configuration, policy
values and production are unchanged; this is a documentation-only checkpoint.

Source review confirms creation seeds four DRAFT products but no confirmed
calculation/rate/monitoring policies. Suggested form defaults are not saved
configuration. General readiness can pass for one series/metal today, while a
particular selection/date lacks coverage. Getting started is navigation only;
saved entry intent and SIMPLE/EXTENDED workflow are separate settings. Complete
calculation-policy overrides differ from per-metal rate overrides, and current
monitoring has separate evidence/assessment coverage. No live Workspace policy
inventory or diagnosis of a specific reported failure is claimed here.

Next: owner identifies confusing stages and reviews vocabulary/default proposals;
then implement bounded setup improvements using existing services, retaining
Workspace permissions/RLS, dated agreements, existing overrides and recovery.
No automatic financial defaults/backfill, new engine, push, hosted CI or release
is selected by this checkpoint. Remote integration information remains from the
restoration fetch. Keep one task branch/checkout; publish a reviewed batch later.


## Current direction: restore production loan behavior; release held (16 November)

The owner selects restoration of production loan origination and lifecycle and
holds the pending application release. This supersedes the single-action,
unified-form, direct-state and series-first experiments below. The previous
22:00 IST approval is not authority to deploy the now-rejected candidate.
No fresh architecture rewrite is selected. See the
[restoration decision](../../../adr/2026-11-16-restore-production-loan-behavior.md) and
[scope and verification record](../../../implementation/production-loan-restoration-20261116.md).

Working locally on the existing follow-up branch, preserving checkpoint
`8a53e4a6`, the print-fix ref, release records, stashes and recovery checkout.
Fresh fetch confirms remote main remains `d1349fc8`; production source remains
last verified `22bf77a2`, not freshly queried during this local operation.
Restore production entry/configuration and approval/disbursal/reversal/renewal/
valuation semantics. Retain persisted-LTV completion, numeric display, ticket
fitting, shared collateral conversion, earlier-receipt disclosure, paginated
lending/monitoring setup, Data tools retirement, CI and operational improvements.
No schema/data rollback, image build, push, hosted CI or production mutation is
selected. The working source and fictional port-8003 preview restore production
behavior. Other running local apps retain their existing images. The final
expanded local sweep passes 788 tests in 608.533 seconds, including SIMPLE and
EXTENDED entry, paper/preparation recording, approval/disbursal, reversal, renewal,
permissions/RLS, concurrency/retry/rollback, issued documents, exact recovery and
historical migration checks. Twenty-one JavaScript checks and desktop/mobile/
no-JavaScript browser review pass. The first 723-case sweep identifies ten stale
fixture/assertion failures; retained setup/display assertions and existing scoped
redirect/missing converter fixtures are corrected, without changing financial
writers. Do not sum overlapping runs as unique coverage.

Source parity verifies 98 explicit selections and 16 unchanged independent files;
core financial writers match production syntax. No migration differs. Formatting,
lint, app boundaries, documentation links/archives and repository hygiene pass.
The exact disposable test DB is retired; preview loans/media and historical refs
remain. The restoration is saved as one scoped local checkpoint. It is not
pushed, merged or deployed; remote main still includes the rejected candidate.
The earlier series-first preview/results are superseded historical checkpoints.
Next: owner review of the restored journey, then select one publication batch and
its required exact-revision checks before choosing a new release. The complexity
review recommends tracing one concrete duplication after this baseline is stable,
not creating a fresh parallel lending engine.


## Owner rejects bulky form; series-first replacement verified locally (16 November)

The owner rejects the universal form and per-loan intent checkbox. The selected
[series-intent decision](../../../adr/2026-11-16-series-intent-focused-loan-entry.md) reuses
the existing preference table: declare new advances or existing paper recording
once per series in setup, then New loan opens the corresponding essential form.
An unset series prompts configuration; Workspace/licence defaults do not guess.
The normal Workspace slug entry, list and onboarding links use series selection.
The checkbox, competing number controls, sidebar and counter/navigation strip
are removed from the focused form; it does not load the mode-expansion script.
Old guarded source/archive URLs and existing loan evidence remain compatible.

The local fictional preview is available at
`http://127.0.0.1:8003/w/origination-review/loans/new/`: series 3 is configured for
new advances; series 4 for paper recording. The earlier bookmarked internal/create
URL remains a compatibility endpoint and is not this review entry. Existing local
apps, preview loans/media, print fix and release records are preserved. No image
build, migration, hosted CI, push, merge or production change occurs. Source stays
on the existing lifecycle follow-up branch; no extra worktree or branch is added.

Validation covers actual native recording/retry and paper admission, per-series
configuration authority, independent series choices, missing number refusal,
changed-intent rejection, existing agreement/counter preservation, legacy request
compatibility and Workspace-scoped routing. A stale historical-date native fixture
is correctly refused and corrected to use today and fresh quotes; no lending guard
is relaxed. A pre-existing closing-route assertion is updated to verify its
existing explicit scoped redirect and destination, without changing closing code.
The final local suite passes 92 PostgreSQL cases and 14 JavaScript cases. Desktop,
mobile and no-JavaScript series entry pass without page errors or overflow.
Browser review also checks live price/policy and paper-amount requests; the compact
appraisal field retains the existing readiness controller's label contract.
Formatting, lint, app boundaries, documentation links/archives and repository
hygiene pass. Function-level review confirms existing financial service behavior
is unchanged outside the two configured-series setup writers.
The task test DB is retired after validation; the guarded fictional preview stays
running for owner review. The previous checkbox checkpoint remains in Git history
as a rejected experiment, not the accepted product direction.

The separately accepted `d1349fc8` release artifact remains fixed. Earlier approval
does not approve this replacement, and the owner's rejection of the presentation
must be considered before promotion. Next: owner review of this concrete local
replacement, then one selected publication batch and exact-revision checks.

## Owner review: one number section and explicit paper intent (16 November)

The owner identifies unclear paper intent and competing generated/original-number
blocks. On the existing lifecycle follow-up branch, the
[shared editor follow-up](../../../implementation/unified-new-loan-entry-20261115.md#16-november-visible-paper-intent-and-one-number-section)
places both in one Loan number section with a visible "Record an existing paper
loan" choice. The enhanced form shows either the generated preview or required
original-number input. Paper expansion has an explicit heading and no competing
next-number display. Missing original numbers stay blank and fail source
validation; the explicit choice cannot silently record ordinary new lending.
Older source URLs/requests and their historical contracts remain compatible.

Browser review catches a pre-existing empty-customer edge case: a native empty
Select2 submits no `borrower`, so original expansion reached the older full source
form. The native date field now identifies that incomplete native editor, while
old `borrower_id`/`date` source forms retain their existing interpretation.
No service, financial writer, schema, Workspace setting or persistent mode is
added or changed. Existing creation identity, files and Record loan action remain.

Final local acceptance passes 51 PostgreSQL form/recording/retry/recovery cases,
six JavaScript cases, desktop/mobile browser checks and no-JavaScript keyboard
submission. Screenshots confirm one number section and no horizontal overflow.
The separate test database is retired; the fictional review app/database/media
remain available on `127.0.0.1:8003`, with exact task ownership retained. This
preview also retains committed PDF fix `2bc3e9af`; release/review records remain
on their separate refs. Current source changes are saved as a scoped local
checkpoint; publication/merge/deployment remain pending. No hosted CI or new image
build runs. Remote information remains from the earlier fetch; tonight's accepted
`d1349fc8` artifact is unchanged. Next Git step is owner review, then one selected
publication batch with required exact-revision checks.

## Local unpaid-valuation consolidation verified (16 November)

The owner selects the bounded follow-up on
`work/loan-lifecycle-followup-20261116`, retaining release-record branch `da54f471`
and tonight's separately approved `d1349fc8` artifact. Fresh fetch confirms main
unchanged; three stashes and the recovery checkout remain. No push, hosted CI or
production application change is part of this local batch.

The [new decision](../../../adr/2026-11-16-unpaid-valuation-returns-to-recording.md) changes
legacy unpaid valuation refresh from reopen/update/reapprove to numbered DRAFT,
then the existing Record loan review. It uses the existing return-to-draft audit
row as its retry receipt and recognizes applied old approval receipts. Old
snapshots/documents, exact recovery and compatibility services remain. Current
quote/policy/photo binding and independent operation/LTV grants are preserved;
resolved evidence is checked again after draft update. Saved LTV exception inputs
are carried through rather than omitted. The queue retains old rows but removes
its separate disbursal shortcut. The implementation is a local follow-up checkpoint;
it is not pushed, merged or included in tonight's release.

Real PostgreSQL validation passes 133 surrounding lifecycle/UI regressions. After
the final shared permission check, all 29 selected valuation/queue/authority tests
pass (these selections overlap; do not add them as unique coverage). Coverage
includes concurrent/repeated confirmation, current evidence changing mid-write,
failure rollback, restricted-role isolation, retained issued PDF bytes, independent
edit/approval/recording/LTV grants, saved exceptions, ordinary recording and old/new
completion receipts through exact archive recovery. An initial test fixture tried
to edit protected APPROVED facts; the database correctly refused it. The fixture
now uses the supported reopen/edit/approve sequence, without weakening the guard.
Pinned formatting, Ruff, documentation, hygiene and supported-app import-boundary
checks pass.
Static review finds no remaining direct non-test application caller of standalone
approval; supported compatibility APIs remain. Financial workflow, disbursal,
renewal, reversal and recovery modules, models/migrations and state vocabulary
are unchanged. The task's isolated tmpfs PostgreSQL container and synthetic
credentials are removed; existing databases and persistent volumes are untouched.
Next Git step is one later reviewed publication batch with required exact-revision
checks, rather than another hosted run during local consolidation.

## Release freeze permits continued local consolidation (16 November)

The owner corrects the blanket development pause: tonight's accepted artifact
remains fixed at `d1349fc8`, while follow-up loan simplification can progress
locally for a later batch. No new code is added to the approved release. Current
caller checks confirm live legacy valuation reopen/reapprove and web reopen/
disburse paths. The next recommended scope is their replacement/retirement design,
linked queue/action cleanup and semantic recovery compatibility. Do not delete
APPROVED or immutable agreement evidence solely because ordinary recording now
uses DRAFT -> ACTIVE. This check changes workflow guidance, not application code;
retain the release record and keep publication/CI batched.

## Final deployment approved for tonight, from 22:00 IST (16 November)

The owner explicitly approves the final production deployment **after closing on
16 November 2026, at or after 22:00 IST** (16:30 UTC). This authorization applies
to accepted source `d1349fc852ca2ed0106969009e045489ffe93889` and the exact artifact
in the [controlled release plan](../../../implementation/controlled-release-preparation-20261116.md),
including its reviewed backup, verification and rollback sequence. Do not ask for
the same deployment approval again. Refresh preflight and drift checks in the
approved window before switching the application.

The approval is recorded locally; no automatic deployment trigger is installed.
An active agent session is needed in the window to execute and verify the
controlled release. The application has not been deployed by this approval note.
Keep the existing release-preparation branch and batch documentation publication
with the eventual deployment receipt; no push or hosted CI is needed for this note.

## PR 48 merged; exact release candidate verified locally (16 November)

[PR 48](https://github.com/rajeshr188/rokkad/pull/48) passes its
[complete exact-revision workflow](https://github.com/rajeshr188/rokkad/actions/runs/43807047263)
and merges with history preserved at `d1349fc852ca2ed0106969009e045489ffe93889`.
Its tree exactly matches accepted head `b0f4a12f`. All eight database selections
pass, including 3,266 loan tests; their total is 5,197 test executions. Quality,
selection and the aggregate gate pass. Local main fast-forwards cleanly. The
[automatic main run](https://github.com/rajeshr188/rokkad/actions/runs/43809511060)
also passes every selected job and the aggregate gate, finishing at 11:12:35 IST.
Source acceptance is complete; final deployment authorization is recorded above.

The [controlled release preparation](../../../implementation/controlled-release-preparation-20261116.md)
builds this exact merged source once locally: config/loaded image `26bdff65bf2a`,
203,473,523-byte archive SHA-256 `4b040d25...`, complete graph/import verification.
Restricted/non-root startup, positive own/hidden foreign Workspace reads, static/
authenticated HTTP, direct recording/reversal/retry, original-event immutability,
issued-ticket byte preservation and owner-role refusal pass. All 64 package
versions match the earlier encrypted recovery rehearsal. A wrong asset name in
the first local probe is retained as a failed diagnostic; the corrected probe
passes on the same image/database without a rebuild. Exact task containers,
tmpfs database and four synthetic environment files are removed afterward.

The complete application release includes the earlier accepted PRs 46/47, not
just PR 48. No migration file differs from deployed `22bf77a2`; the candidate's
non-test image inputs equal the real `892379d5` recovery rehearsal. Fresh read-only
production preflight passes, with about 35 GiB free, healthy backup/HTTPS and
restricted DB role. Preserve actual port 8001, settings/static/network/job bindings
and the live DB/proxy despite rehearsal names. The existing runtime-bound backup
acceptance must be handled explicitly when the image changes.

Production application remains on `22bf77a2` / engine `e4b32e6f2ee0`. No application
promotion, financial write, provider send or new historical cleanup occurs.
The release record is retained on local branch
`work/controlled-release-preparation-20261116` for batched documentation publication
with the eventual deployment receipt, without another push/CI run now. The final
approved window is recorded above. Recovery
checkout, historical/release refs and all three stashes remain retained. The
fully merged task branch is retired locally/remotely with a remote SHA guard;
all its commits remain in main. The 11:13 IST read-only production refresh passes
with unchanged app identities, healthy backup/HTTPS and about 35 GiB free.

## PR 48: correct a dependency-sensitive test fixture (16 November)

[PR 48](https://github.com/rajeshr188/rokkad/pull/48) publishes the reviewed batch
at `c17ccd7f`. Its quality job passes formatting/pins, then fails because the
failed-publisher retention test imports the cloud SDK before reaching its mocked
failure. The lean quality environment intentionally lacks application packages;
the earlier local image contained them. This is a local validation gap, not a
production backup failure. Nothing is merged or application-deployed.

The correction gives this isolated failure-path test explicit fake SDK modules
and asserts that neither remote client/configuration nor retention starts. The
original error reproduces locally with all site packages disabled. After the
correction, all 94 operator cases run successfully in that same offline standard-
library environment (one age-binary skip); exact discovery passes all nine
retention cases. Ruff and pinned Black pass. No runtime code, dependencies or
CI scope change. Publish this scoped correction once; the existing concurrency
rule cancels the superseded run. Require passing checks on the corrected revision.

## Combined publication selected; final local review (16 November)

The owner selects review and publication of the current combined loan/operations
batch, exact-revision PR checks, then integration before another simplification
increment. Production application deployment still requires separate approval.
The branch is `work/pawn-simplification-batch-20261114`, based on freshly fetched
`main` / `5923d971`; the recovery checkout and three stashes remain retained.

Final caller review finds one obsolete correction-test setup: eligible reversal
already returns the loan to DRAFT, so a subsequent reopen is invalid. The setup
now asserts DRAFT while preserving all financial assertions. All 17 correction,
restricted-role and concurrency cases pass in a fresh task-owned tmpfs database.
Two backup tests receive pinned formatting; their shared fake-store import now
supports both qualified invocation and CI discovery. No runtime behavior, schema,
CI selection or production services change in these final review fixes.

The unpublished-history scan finds no strong private-key/token patterns;
generated/private artifact directories remain excluded. This is a scoped review,
not a guarantee that an automated pattern scan detects every possible secret.
The next Git step is the scoped final-review commit, then one PR revision and its
required checks. Hosted acceptance and deployment are not yet claimed.

Final local validation passes: Ruff, all 38 changed Python files under pinned
Black, dependency pins, 3,476 documentation links, 26 preserved originals,
repository hygiene, 1,417-file app boundaries, and 39 CI/hygiene/boundary helper
tests. The offline Linux operator suite reports 94 tests with one unavailable-age
skip; the separate real encrypted recovery rehearsal remains the crypto evidence.
All nine root-owned retention tests also pass under the exact CI discovery
invocation. The final-review tmpfs database/container and synthetic credentials
are removed; receipts remain in ignored task output.

## Release-tool gap closed; local promotion/recovery rehearsal passes (16 November)

The owner selects closing the image-archive verifier compatibility gap and a
local end-to-end release rehearsal before further app simplification. The verified
app increment is committed locally at `d1d4a808`. Artifact profile `/2` now binds
config/descriptor/ordered-layer hashes and records distinct engine IDs. When import
normalizes an index, its streamed export must match the original complete config
and ordered DiffIDs. Twenty-three local tests pass on Windows and native Linux;
the real streaming fallback also passes without another disk archive.

The [local release rehearsal](../../../implementation/release-workflow-rehearsal-20261116.md)
builds source `892379d5` once, config `70b3457b2cd1`, and verifies transported
SHA-256 `efd807f3...` before a fresh Docker import with the builder image absent.
Restricted/non-root startup, owner-role rejection, version-matched static/HTTP,
direct recording/reversal/retry and an encrypted independent database restore
pass; all 459 table/sequence entries match. Restricted HTTP verifies unchanged
issued-ticket retrieval after reversal and refusal to issue a new draft ticket.
Both accepted-main and actual deployed-source `22bf77a2` / `590239d22d9a` images
read the post-change synthetic data without a database rewind. All 64 package
versions match. The first old-image static probe requests a newer missing asset;
its retained diagnostic is superseded by a passing version-correct probe, not
relabelled green. No migration file differs from deployed `22bf77a2`.

An optional live image-export probe is rejected by automatic approval review for
possible data egress and is not run. Its safer metadata-only alternative passes:
production `e4b32e6f2ee0`, source `22bf77a2`, nine matching layer hashes, no server
export/load/files or service changes. This is not new raw production config
verification. The naturally scheduled 09:30 IST backup passes, next 13:30 IST;
current local/remote evidence matches, HTTPS 200 and no new web OOM kills.

The final committed tool revision `5be0c24f` also verifies the real canonical
archive in an offline standalone two-file Linux bundle: no checkout, Django or
application credentials. Production host metadata confirms Python 3.14.4 and
Docker 29.8.1 / API 1.56. The source syntax guard also covers Python 3.11.

Verified cleanup removes the labeled task-owned tmpfs PostgreSQL container and
its synthetic databases, private database credentials, and ten exact temporary
files including rehearsal credentials and duplicate/synthetic payloads
(417,388,746 bytes / 398.05 MiB). One canonical 203,469,501-byte candidate archive,
its image and aggregate/failure receipts remain. Pre-existing images, ordinary
development/production databases, volumes, recovery checkout and all three
stashes remain untouched. No hosted CI, push, PR or production app deployment
occurs. The next Git step is one reviewed publication batch with the required
exact-revision checks when selected, followed by separate release approval.

## Direct recording and reversal consolidation verified locally (16 November)

The owner selects the [bounded internal lifecycle batch](../../../adr/2026-11-16-direct-loan-recording-and-reversal.md).
New ordinary/earlier recording and renewal capture the same immutable agreement
without a persisted APPROVED stage, then finish DRAFT -> ACTIVE. Eligible native
payout reversal returns directly to numbered DRAFT with the same administrator,
reason and dependency checks; draft editing and recording retain their own grants.
Previously issued ticket bytes remain retrievable, but a draft cannot issue a new
ticket. APPROVED compatibility, old agreements/events and exact recovery remain;
there is no schema or historical-row removal.

The expanded disposable-PostgreSQL selection runs 225 tests: 224 pass and one
failure-injection test still targets the old orchestration call. Its corrected
rerun and additional staff/numbering/legacy-ticket checks all pass (15 tests,
zero skips). Four stale injection sites now target the shared financial writer;
their rollback assertions remain. The initial 58-test run also catches a repeated
approval guard regression; the corrected explicit DRAFT guard passes the final
selection. That initial run is not claimed wholly green. Populated old migration
rehearsal passes separately in that run.

Coverage includes direct and earlier payouts, exact active/reversed-draft recovery,
restricted-role correction and cross-link refusal, concurrent retries, equal-amount
attempts, renewal/opening/custody, servicing and permission boundaries. AST comparison
keeps the financial posting body exact except additive final audit metadata, and
agreement validation/capture exact after the state guard. Twelve model/recovery/
calculator-reader/draft/valuation source files remain unchanged. Django model drift,
Ruff, Black on 18 changed Python files, supported-app boundaries, documentation,
archive and hygiene checks pass. No schema migration is generated.

Retain the scoped local checkpoint on the existing branch after `77cdc498`, keeping
the fourteen prior local-only commits, recovery checkout and three stashes.
Remote-main state is cached. No push, PR, hosted CI or production app deployment.

## Lean four-hour backup routine live and verified (16 November)

The owner explicitly accepts about four hours of potential recent loan/payment
data loss after a server failure. The [new decision](../../../adr/2026-11-16-lean-four-hour-backups.md)
is installed from committed source `6eb22401`: one existing four-hour timer/pipeline,
gzip level 1 and low priority for the actual in-container dump client, two local
copies plus uncovered holds, all remote points within 24 hours and latest available
UTC-daily points for 30 days. The old local-only deletion CLI is retired. Linux
safety/locking/retention/health checks run 58 tests, with one age-tool integration
skipped; real encrypted archival verification passes separately. Source formatting
and checks pass. No hosted CI is run.

At **05:41:28 IST**, the controlled verification cycle passes in 131 seconds,
including full remote-byte checks before five older local copies expire. Two
local copies and all 50 completed remote points remain; zero remote points or
protected archives expire. The actual dump client is observed at nice level 10.
Six scheduled dumps replace 24 per day; this is 75% fewer jobs, not a measured
75% CPU reduction. The outer service limit still does not cap PostgreSQL work.
Both the backup and mail-watchdog timers are restored and active. The next
scheduled backup is **09:30 IST** (04:00 UTC), then every four hours.

At **05:45 IST**, post-checks pass: verified HTTPS 200, restricted read-only role
without superuser/RLS bypass, backup health OK, ten recent complete receipt cycles
and zero new web OOM kills. All five container identities, images, start times and
restart counts remain unchanged. Available disk is **35.03 GiB**. Application
source/image remain `22bf77a2` / `e4b32e6f2ee0`; accepted main `5923d971` is not deployed.
The known suppressed verification-email bounce still requires explicit source review.

The owner stops expanding historical archival. Closed custody preserves 26 old
DBs, ten checkpoints and all 84 archived journals; 16 checkpoint originals remain
intact. The 50-point encrypted recovery index passes full readback and owner-key /
member verification. Its completion is under
`releases/v1/protected-data-log-custody-20261116/recovery-index/complete.json`.
Fresh checks retain live/control/template DBs, all 119 other images, all 40 other
original large files and the final 13 November migration anchor. Net measured
gain from this batch is 11,820,437,504 bytes / 11.01 GiB; free disk is 34.07 GiB.
The temporary verification container/volume and 120 diagnostics are removed.
The archive operator has a deliberate new-capture hold; its next-item stop is
owner-directed, not a recovery failure. Do not resume it as routine backup work.

Keep the local checkpoints through `6eb22401` and this scoped outcome receipt,
recovery checkout and three stashes. Publication remains one selected batch later;
no push, PR, hosted CI or application deployment is performed. Remote-main
information remains cached.

## Data/log execution checkpoints before the owner-selected stop (16 November)

The owner explicitly approves scope `5e784204...`: 26 old DBs, 26 checkpoints,
84 archived journals, isolated owner-key recovery and conditional retirement /
1 GiB size-only journal policy. The encrypted password-free role/database
metadata capsule and schema-only pilot pass independent owner-key verification;
the pilot also matches complete restored/source schema, owners, grants, RLS,
table fingerprints and sequences. Its old DB is retired only after fresh checks,
a connection guard and source parity. Live application remains unchanged.
The generated-column COPY reader and connection-readiness pilot failures are
preserved; both stop before original data expiry, and corrected pilot passes.
Resumable per-item host/local receipts are under the dated data/log operation
folders. This is a historical execution checkpoint; the owner-selected stop above
supersedes continuation of remaining items. Do not repeat a recorded retirement.

At **03:26 IST**, five old database retirements pass. All 84 archived journals
pass encrypted full readback, local owner-key authentication and member hashes.
The approved native HUP reload installs the 1 GiB size-only cap with an 8 GiB
free-space reserve and existing syslog forwarding. Native retention expires 64
accepted archived files; both active inodes remain and a new log marker is read
back successfully. Journal allocation is 1,048,727,552 bytes; available disk is
28,079,403,008 bytes / 26.15 GiB. All five service identities remain unchanged.
Checkpoint/customer-data restore gates and final exclusion/health checks remain
in progress. This batch selects no existing R2 object for extra expiry; normal
hourly rotation continues. No app release is performed.

At **04:08 IST**, all 26 approved old database retirements pass full isolated
native recovery, schema/table/sequence comparisons and fresh guarded source
checks. Customer-data probes prove positive own-Workspace visibility as well as
cross-Workspace/no-context hiding. The first checkpoint also passes full restore,
independent original COPY/sequence comparison and TOC-owner checks; remaining
checkpoints continue sequentially. Production HTTPS 200, restricted role, backup
health OK, matching local/remote `20261115T220000Z`, ten recent receipt cycles,
unchanged services and zero new OOM kills pass. Available disk during staging is
34,566,963,200 bytes / 32.19 GiB. The native journal drop-in is now versioned with
LF checkout rules and its exact SHA-256 matches the installed server file.

The owner asks about R2 growth. Live listing at 02:45 IST totals 34.76 decimal GB:
13.31 GB operational, 8.61 GB from the 59 historical dumps and 12.84 GB protected
image/release/configuration packages. At that listing this batch contains only
its small pilot; later packets add protected custody. Hourly rotation works: the
latest cycle retains 50
remote points, six local copies and expires one old remote/local point each.
Protected archives deliberately bypass ordinary expiry and still need a finite
retirement review after dependencies close; preservation alone is not completed
end-to-end cleanup. At that checkpoint the hourly policy remains installed; the
four-hour acceptance above supersedes it. Protected R2 history is not expired.

## Data/log custody audit before owner approval (16 November)

The owner selects review of old databases, checkpoints and journals. Read-only
queries find ten customer-data copies, fifteen with empty core Workspace/Party/
Loan tables and one small schema-test cohort: 26 old DBs total 6.35 GiB. No sampled
connections, current reader references, prepared transactions, replication slots,
subscriptions, foreign tables, large objects or custom tablespaces are found.
All eleven schema-source suffixes resolve to retained Git commits. Preserve each
state; names and matching row counts do not establish duplication.

All 27 checkpoint hashes are distinct and TOCs readable. The final 13 November
quiesced dump has an exact protected R2 copy, freshly verified through full
ciphertext readback, but retains an operator reference and independent recovery
gate. Keep that local anchor. Propose the other 26 checkpoints (3.55 GiB), the 26
old DBs and 84 archived journal files for protected encrypted custody and
conditional retirement. All 84 archived journals pass native internal-consistency
checks; the first combined timeout is superseded by saved per-file passes, not
relabelled as a successful bulk run. Two active journals and text/auth/syslog
files remain outside archive selection. Size-only 1 GiB journal retention is a
proposal, not installed; current forwarding remains.

The [exact scope and execution gates](../../../plans/production-data-log-retirement-20261116.md)
are frozen privately with SHA-256
`5e784204546bc3ab99e31a9f493f3349475dc5080bfa066a180970b4b7b69c27`.
This new customer-data/security-log payload needs its own destination and
isolated-recovery approval; earlier runtime/59-snapshot permission is not extended.
No new customer payload is exported/uploaded, no DB or source file expires and
no logging policy changes during this audit. At 02:22 IST, HTTPS 200, restricted
read-only role, backup health OK, matching local/remote `20261115T200003Z`, eleven
recent receipt cycles, unchanged five services and zero new web OOM kills pass.
Available disk remains about 23.06 GiB; application stays `22bf77a2`/`e4b32e6f2ee0`.
Commit this scoped audit locally, retaining nine prior local commits, recovery
checkout and three stashes. No push, PR, merge, hosted CI, migration or deployment;
remote-main information is cached. Next publication remains one selected batch.

## Verified runtime retirement completed (16 November)

The owner approves the exact eighteen-file/twelve-image archival and local cleanup
scope by replying “ok” to the concrete request. Eighteen encrypted exports
(4,119,856,245 bytes) are preserved unchanged in private R2 with full readback
verification. The encrypted recovery index preserves original image aliases,
source/ref relationships, thirty independent decryption/layer/import proofs,
authorization and verifier code; local owner-key decryption verifies all eleven
members. The private key stays local. Fresh source/reference/mount/open-handle
and remote-custody checks pass before expiry.

At **01:49:48 IST**, exactly eighteen matching server files and twelve unused
images are removed, without force or parent pruning. Observed free-space gain is
**5,784,989,696 bytes / 5.39 GiB**, from 17.68 to **23.07 GiB available**. No R2
restore point is expired. Post-checks retain all **119 other original image IDs**,
all **50 non-runtime large files** with original inode/size/mtime, and all **28
database catalog identities**. All databases, volumes, original/import records,
source/build packages, checkpoints and journals stay outside cleanup. Seven
deep-layer images remain held; the observed 164-layer import failure and six
conservative exclusions are not rewritten as recovery acceptance.

At **01:50 IST**, public home/login and verified local HTTPS return 200, the
restricted read-only DB role passes, backup health is OK, local/remote
`20261115T200003Z` match, ten recent receipt cycles pass and web OOM kills remain
zero. All five fixed IDs/images/start times/restarts match the post-resize
baseline. Application remains `22bf77a2`/`e4b32e6f2ee0`; main `5923d971` is not
deployed. Cleanup performs no application release, migration or financial-data
mutation.

The [execution receipt](../../../plans/production-storage-retirement-20261115.md#approved-runtime-retirement-completed-16-november)
records the frozen scope/derived-plan hashes and protected recovery index. Private
resumable receipts/journal remain under `.tmp/production-retirement-audit-20261115/`
and the matching root-only server operation directory. Do not rerun expiry.
Next storage work is custody review for older databases/checkpoints and journals,
before any historical R2 expiry. The artifact tool's OCI-index/config equality
assumption remains a separate gate to close before future promotion.

Keep eight prior local commits (including verification checkpoint `8432edba`),
the clean recovery checkout and three stashes. Commit this scoped completion
receipt locally; no push, PR, merge, hosted CI or application deployment. Remote
main information remains cached. Bundle selected operator/docs work into one
reviewed publication later, with applicable exact-revision checks.

## Remaining storage retirement audited (15 November)

The owner accepts prioritizing remaining server cleanup before R2 history expiry.
The [read-only retirement plan](../../../plans/production-storage-retirement-20261115.md)
records 131 images: twelve container/configuration/recovery holds, nineteen
existing-archive review candidates and one hundred with unresolved independent
custody. The sixteen candidate Git commit identities remain reachable from local
refs; three other identities are documented source-overlay fingerprints. Archive
metadata alone is not decryption/image recovery acceptance. Shared-layer
accounting identifies about 1.04 GiB of individual unique candidate image data,
not the sum of displayed virtual sizes or a physical reclaim guarantee.

The bounded large-file list contains 27 checkpoints (3.81 GiB), eighteen encrypted
runtime exports (3.84 GiB), thirteen source/build packages (0.75 GiB) and ten
protected original/import JSONL files (0.76 GiB). Twenty-six older databases total
6.35 GiB; no sampled connection/current inspected binding is found. Twelve are
schema-named (0.32 GiB), which does not prove empty/synthetic data. Current hourly
backups cover only the live DB, so these copies require their own custody review.
Journal usage is about 3.9 GiB; a bounded cap is proposed after evidence retention.

No resources, R2 points, source evidence, roles, schemas or configuration are
changed. Available disk remains 17.67 GiB. Exact private manifests and their hash
are recorded in the plan; they are not blanket expiry authority. Keep recovery,
stashes, the six previous local commits and the existing clean task checkout.
Commit this scoped audit locally without push/hosted CI; remote main information
is cached. Next: independent verification and exact bounded retirement proposals,
then old-database/log custody, and only afterward selected R2 historical expiry.

## Shared 4 GB resize and overnight optimization accepted (15 November)

The owner explicitly approves the same-instance cold resize of `106198891` from
G7 Dedicated/$43 to shared `g6-standard-2`/$24, 4 GB RAM/two CPUs/80 GB, with no
disk resize. The account UI confirms the offer; public metadata also reports
the original G7 and selected shared plan available. Availability is not reserved.
Maintenance runs from **16:32:19 to 16:49:34 UTC / 22:02:19 to 22:19:34 IST**,
about 17 minutes 15 seconds. The original nine timers are paused/disabled for
reboot safety, writers drain, a fresh encrypted quiesced checkpoint is protected
in R2 and verified through local authenticated key decryption and dump/config
hashes, and PostgreSQL stops gracefully. Cloud Manager confirms the completed
resize, **Linode 4 GB, RUNNING**. Automatic disk resizing is off. The same IP,
container IDs/images/mounts/networks, database system identifier and migration
history are retained. No application release, schema change or financial test
transaction occurs; runtime stays at source `22bf77a2`/image `e4b32e6f2ee0`.

Restoration starts the same services in dependency order and verifies restricted
read-only DB identity/165 forced-RLS tables, upstream readiness and a fresh
completed off-server backup `20261115T164658Z` before reopening access. Original
proxy bytes and all nine timers are restored; the three old receipt timers stay
disabled. Public home/login HTTPS 200 and selected static-byte parity pass.
At 16:51 UTC, backup health is **OK**, six local snapshots remain and disk
availability is **17.67 GiB**. New web-cgroup OOM count is zero; the historical
four kills are retained in evidence, not erased by interpreting the reboot reset
as a fix. Two natural post-boot receipt cycles pass all scopes. A transient current-
image job exits zero and self-removes; only the five fixed services remain.

Initial 30-second samples during timer resumption retain at least 1.87 GiB
available RAM and 0–0.05% CPU steal, with a short full-CPU burst. They are not
representative daytime acceptance. The natural **17:00 UTC hourly backup** also
passes generation/publication/readback/retention in **142 seconds**, with service
memory peak 538,558,464 bytes. Concurrent-job samples retain at least 2.31 GiB
available host RAM, CPU steal 0.05–0.46% and CPU busy 81–88%; no synthetic workload
is added. At 17:03 UTC, local/remote point `20261115T170000Z` matches, backup
health is OK, ten recent natural receipt cycles pass and web OOM count stays zero.
Continue daytime observation before any further downsize; 2 GB/Nanode remain outside this operation. The existing
suppressed real mail bounce remains an explicit review item, without changing
suppression, cutoff, retry or send authority. Base compute falls **$43 to $24/month**
(about $19/44% saving before tax/add-ons), not a claim about the full invoice.
At 16:55 UTC, the mail diagnostic confirms only `recent_bounced`, zero due work
and zero queued source problems; this is the retained incident, not a new boot/
dispatch failure. Both accepted timers are active and the old receipt timers
remain disabled; all five fixed Docker automatic-restart counts remain zero.

Private phase drivers/evidence are in `.tmp/production-optimization-20261115/`;
the durable host operation record is `/var/lib/rokkad/operations/shared-resize-20261115`.
Use its phase/accepted files and the exact recorded timer/proxy/container bindings
for continuation or recovery; never rerun an earlier cutover/migration script.
The tested tooling/workflow checkpoint is local commit `5379043b`; retain the
completed operation receipt as the next scoped local documentation commit. No
push/PR/hosted CI. See the [assessment and procedure](../../../implementation/development-deployment-efficiency-20261115.md)
for exact cleanup, tests, limitations and the development-to-production flow.

## Pre-resize workflow/storage checkpoint (15 November)

The owner authorizes optimization before 16 November 08:30 IST and explicitly
approves encrypted rollback/configuration and 59 old backup archives to the
existing private R2 backup bucket, verification and exact redundant-copy expiry.
The [execution record](../../../implementation/development-deployment-efficiency-20261115.md)
supersedes preparation-only status: receipt isolation is installed and enabled;
real cancellation and supervised/natural cycles pass for all three scopes, with
the five fixed production services unchanged. Historical backup preservation and
exact copy expiry complete for all 59 snapshots and the separately approved 11
runtime copies, retaining every restore point off-host. Available disk rises to
17.66 GiB. The atomic single-lock backup pipeline is installed; supervised and
normal restored-timer cycles pass, backup health is OK, six recent local copies
remain and the web OOM count stays four. A cumulative current operator/unit
recovery supplement passes remote readback and local key/member verification.
The 77-case Linux operator selection passes with one age fixture integration
skip; real archive crypto passes separately. Build-once tooling and all four
future Compose profiles pass local checks; no application deployment/schema
change is selected. Signed-in Cloud Manager offers shared 4 GB/80 GB at $24;
the provider operation and post-boot acceptance are still pending.

Keep the existing branch, prior local commits, recovery, stashes and review data.
No push/PR/hosted CI or provider resize is performed. Do not treat this in-progress
record as completion of the overnight acceptance checks.

## Receipt isolation and shared resize prepared (15 November)

The owner selects preparation, diagnosis and backup/rollback checks. The
[reviewable operation plan](../../../implementation/receipt-isolation-and-shared-resize-preparation-20261115.md)
includes a local host runner and one replacement service/timer for the same
three receipt scopes. It initializes Django once and processes scopes sequentially
in a bounded disposable container outside web. Existing commands, authority,
receipt semantics and live image remain unchanged. Local boundary tests, live
metadata-only `--check` and temporary systemd unit syntax validation pass; no
new receipt cycle or runtime guard is executed on production by preparation.
Actual natural-cycle/cancellation/performance acceptance is still required.

Mail-health diagnosis confirms `recent_bounced` from a real account-verification
bounce on 14 November at 11:31:49 IST, with suppression already present. The two
older terminal records are suppressed simulator tests; no FAILED/UNKNOWN queue
delivery or sticky alert is found. Preserve the event, suppression and review
cutoff pending explicit source review/acknowledgement; no restart/retry/send or
mail-state change is performed.

Public Linode metadata reports shared 4 GB `g6-standard-2` available in Chennai
at $24/month base compute. Guest disks fit its nominal 80 GB allocation; actual
account allocation, totals and maintenance-window selection remain pending.
Fresh backup/recovery acceptance metadata matches the live image; disk-space
WARNING remains. Read-only checks do not constitute a new restore or fresh
remote-byte verification. No install, daemon reload, plan change or deployment.

Retain the preparation in one scoped local commit on the existing branch, with
all earlier checkpoints, recovery and stashes. No hosted CI/push/PR selected.
Next: review the bounded operator install scope and complete its recovery custody
and supervised acceptance before selecting a separately reviewed server resize.

## Read-only production capacity baseline completed (15 November)

The owner selects the recommended capacity assessment. The
[fresh baseline](../../../implementation/production-capacity-baseline-20261115.md)
finds 66.85 GiB disk used and 7.32 GiB available, with fresh backup completion
evidence and a disk-space WARNING. Four new web-worker OOM kills occurred since
the 13 November release. Three timed WhatsApp receipt processes execute together
inside web's 768 MiB budget; journal windows overlap both kill incidents. The
host sample does not show whole-host RAM exhaustion or active swap thrashing.
Prepare receipt isolation and preservation-led artifact cleanup before a smaller
memory/disk target. Shared 4 GB/$24 remains the first cost candidate, subject to
actual Chennai availability and performance/recovery preflight; no resize yet.

The five fixed service IDs/images/start times/restart counts remain unchanged;
web OOM count remains four through final verification. Live source is `22bf77a2`,
while repository main remains `5923d971` after fresh fetch. No application update,
provider action, test load, restart, configuration edit or customer-data write
was performed. The latest mail watchdog exits 1 and needs diagnosis before
cutover; the assessment does not claim all operational health is green.

Keep private operational collectors/evidence ignored and the reviewed summary
in one scoped local documentation commit on the existing task branch. Retain
the previous checkpoints, recovery and stashes. No hosted CI/push/PR is needed.
Next Git action: carry these local assessment records into the next selected
publication batch; prepare the bounded operations proposal before any live edit.

## Cost priority and APPROVED dependency audit (15 November)

The owner prioritizes reducing the supplied $43/month G7 Dedicated production
bill. The [updated capacity review](../../../implementation/production-capacity-review-20261113.md#15-november-cost-priority)
compares shared 4 GB ($24), shared 2 GB ($12) and Nanode ($5) base compute.
Assess shared 4 GB first, then the cheapest plan that passes measured memory,
disk, latency, backup and scheduled-work requirements. The 13 November capacity
observations are historical; no fresh server metrics or plan change occurred.
No application refactor is required before this capacity/cost assessment.

The approved [internal-state dependency audit](../../../implementation/approved-state-retirement-audit-20261115.md)
is complete. It identifies combined native recording, renewal, unpaid valuation
refresh, reversal, documents, immutable snapshots and native recovery contracts.
Recommend retaining the existing agreement store while considering direct
DRAFT-to-ACTIVE finalization in a later bounded batch. Reverse-to-draft changes
the editable-state boundary and remains a proposal for owner review. No runtime
implementation, migration, role change or production operation was performed.

Reuse the existing local task branch; retain its integration checkpoint and this
scoped audit/cost record locally without publication or hosted CI. Main remains
`5923d971`, freshly fetched and unchanged at task start. Keep recovery, stashes
and review data. Next Git action: include these local documentation checkpoints
in the next approved publication batch; do not recreate the retired remote branch
just to publish audit notes. The working checkout stays on the retained task branch
for local document review; the earlier return-to-main note describes that earlier
integration handoff.

## PR #47 integration checkpoint (15 November)

The owner selects merge and local reconciliation after final acceptance.
[PR #47](https://github.com/rajeshr188/rokkad/pull/47) is merged through ordinary
merge commit `5923d971baca8bfa030d25e08eece96e3984bf88`, preserving the scoped
task history. The accepted head is `9f56db6655adb7b4d645b866f08aeacc57a74d81`;
its [full PR run](https://github.com/rajeshr188/rokkad/actions/runs/43697688283)
passes all eight database jobs, quality and the aggregate gate. All 5,178 Django
cases pass without skips. The merge tree is byte-identical to that tested head.

Local main is fast-forwarded normally from `5d88750b` to `5923d971`, with no
reset, force pull or lost local changes. The automatic
[main-push validation](https://github.com/rajeshr188/rokkad/actions/runs/43699608799)
also passes on that exact merge, on attempt 1: all eight database jobs, quality
and the aggregate gate are green; 5,178 Django cases pass without skips. PR and
main acceptance are independently verified; neither is production deployment.

This documentation update is prepared on the existing task branch after a
normal fast-forward to the main merge. It will be retained as one scoped local
commit for the next approved publication batch, avoiding another result-only
source push/PR/hosted run. Return the checkout to clean main at handoff. The
local task ref must remain while it uniquely retains this documentation; do not
delete it merely because its earlier application commits are integrated.
After main acceptance, a fresh head/ancestry check confirms the old remote task
ref still points to accepted head `9f56db66`, has no unique history outside main,
and has no open PR. That remote ref is retired; the retained local ref has no
upstream and contains only this pending documentation above accepted main.
Next Git action: include this one local documentation commit in the next approved
publication batch before retiring its local ref. No application change remains
unmerged from this task.

Compatible recovery `7f0721aa`, all three original stashes and historical refs
are preserved. The existing synthetic review database/media and ignored local
evidence remain. Production is not deployed or mutated; the last verified local
review source is `d8ac7392`. No migration or preview rebuild is selected by this merge.
Full APPROVED/snapshot/schema retirement remains separate future work.

## PR #47 acceptance correction locally verified (15 November)

The batch is pushed as `d09316d2` in
[PR #47](https://github.com/rajeshr188/rokkad/pull/47). Its first full
[run](https://github.com/rajeshr188/rokkad/actions/runs/43693029040) finishes with
17 failing/erroring Django cases across boundary, foundation and three Loans
shards. Quality, billing, Rates and portability pass. The earlier scoped local
checks did not cover every affected acceptance helper; full acceptance remains
failed, and there is no merge or production deployment.

Boundary's three first-loan journeys still call the retired approval-only route.
Foundation's native browser fixture also ignores that route's non-mutating result,
then tries to close an unnumbered draft; the database correctly rejects it. Other
failures include retired context/display/default-entry expectations and monitoring
assertions still aimed at the lending section. Keep their financial/history/
permission assertions; update the journeys and explicit retained-state fixtures.

Three historical-entry failures expose an actual adapter regression: every paper
POST receives `routine_entry` and standing defaults, even an already-issued form
containing explicit original facts. Restrict translation/defaulting to expansion
from the native editor's `borrower` fields. Preserve original `borrower_id` forms
and their guarded review/admission contracts. Add preview/confirmation shape
regression coverage, and retain the existing exact history/renewal/proceeds tests.
The draft queue also renders a missing official number as None; use its existing
display reference and ordinary Record loan guidance.

Corrections are verified on the same branch for one scoped publication update.
The first unchanged 18-case reproduction matches CI's three failures and one
error. Native/imported/staff browser fixtures and source/setup checks pass in the
next selection, but an added draft-queue assertion exposes its missing reference;
that unsuccessful receipt is retained. The final selection executes 716 cases,
including the full foundation/boundary Django selections and affected Loans
groups: zero assertion failures, with 15 missing-Owner-role fixture errors in the
reused task database. All 15 are reconciled by an 18-case clean onboarding rerun
after the standard setup_permissions fixture seed, confined to the verified task
DB. Every one of the original 17 hosted failures/errors is separately matched to
a passing local case; the new original-form regression also passes. This is
reconciled scoped acceptance, not a clean complete-suite or hosted-run claim.

Native/imported/staff browser checks pass. Whole-candidate Ruff/Black passes for
50 Python files, supported-app boundaries and hygiene pass, and database-forbidden
collection verifies 3,247 Loans cases / 375 classes with complete three-shard
coverage. Required Black normalization of three legacy test files changes only
their intended helper/test ASTs; migration fixtures and financial assertions stay
intact. Private logs, the 17-case reconciliation and browser evidence remain in
local Temp. The task tmpfs database/container and its credentials are removed.

Next Git action: commit this scoped correction and push once to PR #47 for full
checks on the new revision. No old-revision manual rerun or intermediate push is
selected. Recovery, three stashes, the synthetic review DB/media and historical
refs are preserved. The existing local review service remains on `d8ac7392`;
this CI correction does not rebuild it or deploy production. Fresh integration
is checked again before publication; merge and deployment remain unselected.

## Final bundled publication checkpoint (15 November)

The owner selects the recommendation to stabilize the existing batch, preserve
one ordinary Record loan journey and the shared closing entry, and publish the
completed batch for required acceptance. Deeper APPROVED/snapshot/schema
retirement stays outside this candidate. This supersedes the publication hold
at the earlier local checkpoints below; merge and production deployment remain
separate, unselected operations.

A fresh origin fetch still finds main at `5d88750b`, an ancestor of the clean
task checkout before final test/documentation edits. The full local comparison
is reviewed, including creation identity, photo rollback, grants, dated original
facts, display precision, setup pagination and the independent image-layer cut.
No migration, dependency pin or financial-engine replacement is introduced.
Existing local review data, compatible recovery and three stashes are retained.

The final JavaScript gate exposes a stale test for the removed mode selector.
It now exercises optional Original loan details, retaining entered fields and
the exact photo input; blank details do not trigger a replacement. A submission
case also covers Record loan, repeat prevention, identity/photos and Back/keyboard
resubmission. Runtime source is unchanged by this final correction.

All 73 foundation JavaScript checks and 39 CI/result/shard/hygiene/boundary guard
tests pass. Whole-candidate Ruff/Black passes for 42 Python files, installed pins
match, all 3,381 documentation links and 26 preserved originals verify, and
supported-app boundaries/hygiene pass. Windows sandbox process restrictions stall
the first formatter attempts; only those identified task process trees are
stopped, then the same pinned check passes outside the sandbox with one worker.
The earlier 236 affected Django cases, 37 payment-boundary regressions and styled
local review evidence remain separate checks, not a complete-suite claim.

Next Git action at this checkpoint: commit only the final test/documentation
changes, push `work/pawn-simplification-batch-20261114` to the private
`rajeshr188/rokkad` repository and open one PR against main. The conservative
selector requires full acceptance: eight database jobs and browser checks.
No manual or intermediate CI dispatch is needed; the task-branch push is outside
the workflow's push allowlist and the PR starts its required run. Any later main
merge has its own automatic validation; one PR does not promise only one total
workflow run. Hosted outcomes belong in the PR/final handoff, without a result-only
source push that restarts acceptance.

## Lakshmi production free-access extension (15 November)

The owner requests continued free access through 1 December 2026. The existing
audited platform continuity service grants Lakshmi normal access until
2 December 2026 00:00 IST, including the whole requested final day. Restricted
production-runtime checks confirm writable access, the saved audit, and return
to read-only at the deadline under the current subscription policy. Subscription,
invoice/payment history and entitlements remain unchanged. This is an operational
access decision; no source release or deployment occurs.

At the owner's request, this operational record joins the existing local
simplification batch on `work/pawn-simplification-batch-20261114` as a scoped
documentation checkpoint. This records the separately completed operation; it
does not repeat a production change. Recovery remains retained. Publication and
hosted CI stay held; remote integration information remains cached.

## Approved local Pawn-lending simplification batch (14–15 November)

The integration baseline is `5d88750b`, matched against GitHub main at the audit
checkpoint; remote information is now cached.
PR #46 and its full PR/main checks are complete: 5,137 Django cases without skips
in each accepted run, with the task ref retired and original UI history retained.
No production operation followed. Recovery, historical refs and three stashes remain.

The owner reviewed the audit and approves the five recommended simplification
tasks. The [audit and verified local batch](../../../implementation/pawn-lending-simplification-audit-20261114.md)
reviews current entry, financial reads, payment, closing, corrections, setup,
monitoring, recovery and image boundaries. It distinguishes stale presentation
machinery, uncalled helper candidates, proven collateral mapping duplication,
mode-confusing repayment fields and unbounded setup histories from protected
financial/authority/evidence contracts. Current entry-flow guidance is corrected.

Work is local on `work/pawn-simplification-batch-20261114`, in the same checkout.

Local owner review is ready on 15 November at `http://localhost:8000` in the
existing `rokkad-dev` Compose environment. Its web image now records source `d8ac7392`;
the owner-only migration plan is empty. Existing database/media volumes remain.
The fictional `synthetic-development` Workspace now has supported lending setup
and sample ACTIVE loan `PL-A-00001`, recorded through the new action with one
payout. Password login, New loan, loan detail, payment entry, Lending terms and
Monitoring return HTTP 200; the submit script and journey image match source.
Existing local credentials remain in the ignored file identified in the
[development baseline](../../../implementation/development-baseline-20261114.md).
No production data, hosted CI, publication, main integration or deployment occurs.

The audit documentation at `6bf6f692` and verified LTV fix at `56cb723f` are
retained together. The decimal-display audit is locally verified: 19 display/
monitoring cases plus seven risk/live-HTML checks pass, and six before/after risk
examples preserve exact decisions and fingerprints. Current LTV uses at most two
percentage places, configured limits retain their source precision, and visible
money/weights/rates use appropriate existing formatters without rounding inputs
or immutable records. PS-01 is locally implemented and verified by 114 selected
cases: obsolete opposite-mode cache/translation and the unused register lookup
are removed; ordinary posted values/files and legacy presentation-only requests
remain supported. PS-02 retires only the three confirmed uncalled helpers; the
remaining module ASTs are exact and all 92 selected collection/servicing/numbering
cases pass, including concurrency and retained migration anchors.
PS-03 consolidates collateral conversion at the existing form boundary, with six
equivalent input corpora and 32 passing draft/split/renewal cases. Other form and
adapter behavior remains structurally exact after the expected wiring change.
PS-04 groups earlier-receipt details behind the existing payment choice, with
error/no-JS disclosure and enabled retained inputs. All 33 selected payment and
display cases pass; validation, unknown/zero distinctions and writers are unchanged.
PS-05 separates Lending terms and Monitoring presentation and builds only the
selected forms/histories. Four independent 20-row histories retain all records,
scope and legacy amendment links. All 58 selected setup cases and 28 onboarding/
access cases pass; the isolated onboarding rerun uses canonical role fixtures in
the disposable database. Command/review/authorization boundaries remain exact.
All five selected cuts are locally verified. Final agreement-source display polish
passes 47 review/display/LTV cases without changing signed source strings. Two
private HTTP checks also reproduce the original error and complete both exact
economic cases, including their distinct register/licence and numbering settings.
A restricted-role browser case passes desktop/mobile and mobile no-JS checks:
posted values/photos survive refresh; payment disclosures retain known zero and
have no overflow, JS error or extra financial rows from presentation actions.

The optional wheel-layer cut passes independent parity checks: all 64 installed
packages and 83-file static digest match; non-root guarded runtime startup and nine
document cases per image pass. Measured image size is 78.3 MiB (16.2%) smaller,
with eight instead of nine layers. This is not a server-memory or unique host-disk
saving claim. Comparison images use the earlier core snapshot; eventual release
must rebuild the committed final revision. Test-package/dev-toolbar removals stay
separate candidates. Final Ruff/Black, 36 local CI/boundary guards, dependency,
archive, hygiene, JS and document checks pass. Complete Loans discovery verifies
3,218 cases / 373 classes and three-shard coverage; those are not full-suite runs.
No push, PR, hosted CI, main merge or deployment is selected. Next Git action:
fresh fetch and complete batch review when publication is selected, then one PR
with required checks on the exact final revision. Remote information is cached.
The disposable task database/container, two comparison image tags and expired
task credentials are removed after acceptance; private evidence is retained.
The merged temporary fix ref is retired with its commit retained in this branch.
Recovery, historical refs and all three stashes remain. The previously excluded
Lakshmi access note is now included as an owner-requested documentation checkpoint.

Before PS-02/PS-03, the existing changed-file Black gate requires normalizing two
legacy modules (`pawn_interest` and renewal actions). Keep that formatting in a
separate local checkpoint; parsed ASTs are identical before/after in all seven
inspected upcoming source files, and Ruff/whitespace checks pass. It changes no
calculator, permission, lifecycle or posting behavior.

## Origination lifecycle proposal review (15 November)

The owner requests evaluation of a pasted Draft-to-Active proposal. The
[source-based review](../../../implementation/loan-origination-lifecycle-review-20261115.md)
recommends one ordinary Record loan commitment, while distinguishing routine
navigation from financial evidence and the full state machine. SIMPLE already
completes atomically; DISBURSED is an event, not a stored PawnLoan state. Native
approval-linked evidence, historical day precision, opening checkpoints, renewal
carry-forward, operational grants, custody and correction/recovery must survive.
Retiring APPROVED/EXTENDED needs a usage/pending-record inventory and an explicit
replacement for its state, numbering, permissions and reversal contracts.

That was the recommendation-only checkpoint. The owner subsequently clarifies
that Record loan is itself the payout declaration, with no second confirmation,
and authorizes careful local implementation. The
[decision](../../../adr/2026-11-15-single-record-loan-action.md) records retirement of the
ordinary workflow choice and approval-only HTTP writer while preserving financial
evidence and compatibility states. A read-only aggregate production inventory
finds all six Workspaces SIMPLE, no APPROVED loans, and only two unnumbered drafts
without approval/payout/official-document evidence. No live record is reclassified.
Current code and regression checks remain local on the same batch branch.
Publication, hosted CI, main integration and deployment remain held.

The [first increment is locally verified](../../../implementation/single-record-loan-action-20261115.md).
New entry and saved-draft review use Record loan with the loan date and no extra
payout checkbox/date. Ordinary mode selection and the approval-only HTTP writer
are retired. Existing grants, signed reviews, financial evidence and old
APPROVED recovery remain; no schema migration or customer reclassification occurs.
The affected selection passes 259 maintained cases and two private economic/
template checks, plus its separately reconciled real-browser case at desktop,
mobile and mobile no-JS. Another 64 setup/access/counter checks pass. Both exact
production economic cases also succeed through Record loan. Quality/36 guards,
dependency and documentation checks pass; database-forbidden discovery verifies
3,227 Loans cases / 373 classes with complete three-shard coverage. This is not a
full-suite or hosted acceptance claim. Disposable task databases/credentials are
removed; private receipts and recovery/history/stashes remain. This increment is
retained as a scoped local checkpoint; next is fresh fetch/full batch review when
publication is selected.

## Unified New loan after local review (15 November)

The owner requests the next simplification after seeing the remaining source-entry
split. The [decision](../../../adr/2026-11-15-unified-new-loan-original-details.md) and
[verified implementation](../../../implementation/unified-new-loan-entry-20261115.md)
replace Workspace entry-path selection with optional Original loan details in
New loan. Both current and original-record entry use Record loan and Save draft.
Current lending checks and actual source/history/cash-versus-proceeds validation
remain separate internal responsibilities; neither introduces another operator
approval/disbursal step. Old setting POSTs return 410 without writing. Retained
settings/packages, old signed forms and specialist recovery remain compatible.

Both new presentations share an actor/Workspace-bound creation UUID and existing
Workspace locking, preventing a second origin after a retry or source-detail
change. Saved original drafts retain their records/items/photos and revision
checks. Obsolete setup/navigation/conflict presentation is removed; New loan and
lending-term presentation no longer read the Workspace entry preference. The
handbook and generated diagram match the single action. No schema, grant, worker,
package, browser cache or customer-data conversion is added.

The final local selection passes 236 tests without failures/errors/skips. Two
real-browser cases additionally pass six current/original-record journeys across
desktop, mobile and mobile no-JS: one payout, retained facts/photos, no additional
payout checkbox/date, overflow or JS errors. Eleven financial/model/calculator/
reader files are byte-identical to the prior checkpoint; existing creation/photo
functions are AST-identical. Quality, 36 CI/boundary guards, dependency pins,
archive originals, hygiene and documentation links pass. Database-forbidden
collection verifies 3,243 Loans cases / 374 classes and complete three-shard
coverage; this does not claim full-suite execution. The repeated-save message
also describes an already saved draft accurately. The owner then requests tenure
collapsed by default: both entry presentations now show its value in a disclosure
summary, open it for field errors and retain enabled inputs. Six subsequent
database-forbidden template checks pass; paper calculation refresh preserves an
expanded tenure disclosure. This presentation follow-up changes no loan values.

This is the same local branch/checkout. Publication, hosted CI, main integration
and deployment remain held at that checkpoint, with remote information cached.
The initial unified-entry local review uses committed source `9106aa45`. That web
service is rebuilt at that exact revision, with an empty owner migration plan
and its synthetic database/media volumes retained. HTTP/static identity checks
pass; four additional read-only local browser checks confirm default-collapsed
tenure, manual expansion, enabled inputs and preserved expansion through source
recalculation at desktop/mobile. Six earlier template checks also verify errors
open tenure. The task-owned temporary database and credentials are removed;
private receipts remain. Recovery, historical refs and stashes remain retained.
Next Git action when publication is selected: fetch and review integration,
then prepare one final PR with exact-revision checks.

## Release-candidate local review pack (15 November)

The owner selects stabilization and the [fictional review pack](../../../implementation/local-release-review-pack-20261115.md),
with no new feature/architecture scope. Seven labelled records in the existing
Synthetic Development Workspace cover current lending with an LTV exception,
save/resume, a retained draft for owner interaction, original terms and imported
active/closed positions, including a cutover-date boundary. Existing three local
loans and their financial/collateral evidence are preserved. The ready imported
opening additionally preserves all nine previously existing loan rows. No
production data or media are used; private fixture receipts stay outside Git.

The review finds a real payment GET error at the date-only opening cutover.
Servicing correctly rejects that date, but the view adds an error to an unbound
form, which has no cleaned_data. The narrow fix renders the cause separately on
GET, retains bound POST errors and disables recording without a supported
balance. Cutover/accounting/authorization rules and schema are unchanged. All
37 selected payment regressions pass, including three new boundary HTTP cases.
Fix source `d8ac7392` is committed and running in the existing local review image.
The owner migration plan is empty; the runtime role remains restricted. Login and
13 detail/review/payment URLs pass HTTP checks, and 26 fully styled desktop/mobile
page checks pass without overflow or JS errors. The temporary regression database
and credentials are removed, while the fictional review pack remains. No financial
submission is made by the final browser audit. Whole-candidate quality passes for
42 Python files; collection verifies 3,246 Loans cases / 375 classes and complete
three-shard coverage, not full-suite execution. The eventual PR correctly selects
full CI with eight database jobs; none is dispatched.

A fresh origin fetch confirms main remains `5d88750b` and is an ancestor of the
task branch. No integration conflict or new remote commit is found. This is a
point-in-time read-only integration check, not PR/main acceptance. Publication,
hosted CI, merge and deployment remain held. The scoped fix/review checkpoint is retained locally. Next is the owner punch
list; next Git action after corrections is a final integration/diff review and
one publication revision when selected. Recovery and historical refs/stashes remain retained.

## Immediate LTV completion investigation (14 November)

The owner reports two JCL loans failing direct SIMPLE completion after an LTV
extension, while saving a draft and reviewing/disbursing works. Read-only
production inspection confirms both loans ACTIVE on source `22bf77a2` and retains
only allowlisted economic evidence privately outside OneDrive. Local HTTP tests
reproduce the exact policy-change error for both economic cases with `0.9`/`0.90`;
six-decimal submission and the draft/review path succeed. The new draft's in-memory
LTV scale differs from its fetched representation in two signed contract fields.

The minimal local correction refreshes the saved model before issuing its internal
review. No policy, permission, signed-review or financial safeguards are relaxed.
All 56 selected project cases and two separately rerun private acceptance checks
pass, including matching both retained frozen economic payloads after ID remapping.
Static/style/documentation checks pass; see the
[investigation and release boundary](../../../implementation/immediate-ltv-review-fix-20261114.md).
The fix is committed locally as `56cb723f` and included in
`work/pawn-simplification-batch-20261114` with audit `6bf6f692`; recovery and
historical work are preserved. Remote integration information is cached from
the previous verified main checkpoint. No push, hosted CI, main integration or
deployment is selected. The owner then selects a
display-precision audit followed by PS-01 through PS-05 from the existing
simplification assessment; image cleanup may join after independent acceptance.
Keep that work in one local batch and group publication/hosted checks later.

## Simplification batch publication checkpoint (14 November)

The owner reviews the loan-detail slice and confirms simplification includes
unnecessary engineering/architecture. UI PR #46 starts at `46b184c5`, preserving
original UI `f7c88771` and accepted main `64f01f12` through merge `a74ceeb1`.
After the owner asks to reduce CI costs, UI-only run 43587795363 is cancelled;
it is not passing hosted acceptance and is not used to authorize integration.
The completed generic Data tools removal is consolidated onto this same PR through
`619a6392` (formatter-only AST-preserving test checkpoint) and `a61c172c` (removal).
Its local successor ref is retired after a normal fast-forward; no second PR or
worktree is created. Keep recovery, historical progress and all three stashes held.
No production operation is selected. Use [PR #46](https://github.com/rajeshr188/rokkad/pull/46)
for final exact-revision hosted acceptance and integration state; this source
records the verified local checkpoint before the one combined publication.

The direction includes removing unnecessary engineering and architectural layers,
as well as simplifying use. Assess actual callers, responsibilities and retained
contracts before removing anything; choose one small cut with before/after proof.
Keep financial/audit, authorization, tenant isolation and recovery guarantees.
The owner confirms no known generic Data tools use and selects the supported
workflows. The [retirement decision](../../../adr/2026-11-14-retire-generic-model-data-tools.md)
removes the dynamic model pipeline and duplicate export permission mechanism.
Old aliases return retirement responses; unsafe methods do not read application
payloads or replay them. Party exports and reviewed import/recovery stay supported.
Read the existing simplification assessment for further findings. Runtime savings
are not inferred from removed lines; no new CI framework or wider rewrite is selected.

Local retirement acceptance passes all 87 affected checks without failures, errors
or skips: all seven old aliases, unsafe application-payload non-reading, CSRF,
revoked/mismatched/nonmember context, Party CSV/XLSX/export denials, reviewed import,
bundle history/recovery and route contracts. Normal migrations run in a disposable
restricted-role rehearsal; test DB and verified tmpfs container are removed. The
first run's test-double error and pre-existing missing history-index link are
retained under ignored `.tmp/generic-model-tools-retirement-20261114/`; baseline
main reproduces the link failure, and the unchanged assertion passes after repair.

Desktop/mobile retirement notices and their four supported links pass offline
checks and visual review. All seven previously reviewed UI blobs remain exact.
Python quality, app boundaries, links, archive/hygiene/whitespace and 32 existing
CI guards pass locally. Database-forbidden discovery covers all 3,206 current
Loans cases across 370 classes; the existing unchanged balancer assigns
971/1,069/1,166 cases, coverage SHA `ba3328926ca2a6fe4e5a33bfb4e6d7e0fd5b2f7afbfd252d12eb13742ee0829f`.
The new UI regression accounts for the extra case; no profile or shard algorithm
is changed. Local commits are consolidated on the existing PR branch. Final PR
and main acceptance are recorded in PR #46; this local record makes no claim that
the cancelled earlier run passed. Avoid a separate prose push solely to record
hosted results. A merge/pull is not deployment.

## CI phase closed; loan-detail review resumed (14 November)

[PR #45](https://github.com/rajeshr188/rokkad/pull/45) is integrated as `64f01f12`.
[Full PR run 43582877260](https://github.com/rajeshr188/rokkad/actions/runs/43582877260)
and [full main run 43584851168](https://github.com/rajeshr188/rokkad/actions/runs/43584851168)
pass on the accepted source. All eight database lanes retain their regression
commands and ordinary test migrations; only foundation builds/checks the base
schema and runs the runtime/owner/image gates. The PR's shared preparation/startup
steps take 179 seconds versus 1,079 in the recorded baseline: one observed
15-minute reduction in summed runner time, not an invoice or wall-clock guarantee.
Main records 171 seconds for the same steps.
The CI phase is complete; no further CI optimization is selected.

The integrated CI task branch is retired after exact-head/ancestor/open-PR checks.
The existing local UI branch resumes from preserved checkpoint `f7c88771` through
an ordinary merge of accepted main. Its seven product/test/browser source blobs
remain identical to that checkpoint; original history and its earlier acceptance
record below are preserved. No new worktree or UI branch is created. Recovery
`7f0721aa`, historical refs and all three stashes remain. No deployment occurs.

Fresh focused acceptance passes all 24 correction/recovery/native/imported layout
tests with no failures, errors or skips, using ordinary test migrations. The base
retains zero application tables and the task test database/container are removed.
Offline acceptance passes 12 desktop/mobile correction pages, four native invalid-
field focus cases and two revised-preview submissions, with no overflow, page
errors or live business posts. Fresh mobile form and desktop review captures are
visually inspected. A task-only offline helper initially lacks required synthetic
settings and is corrected before browser acceptance; application source is unchanged.
Ruff/Black, JavaScript syntax, current links, archives, hygiene and whitespace pass.

Evidence is retained under ignored `.tmp/loan-detail-review-20261114/` and
`outputs/loan-detail-review-20261114/`; existing preview services are not rebuilt.
The local handoff merge commits this closure and preserves both source histories.
UI work remains unpushed and unmerged to main; no deployment occurs. Next review
this product slice, then select one focused UI push/PR with exact-revision checks
before integration. Broader infrastructure/product work remains queued.

## Loan-detail/collateral correction polish verified locally (14 November)

This is the original pre-integration checkpoint; current Git and acceptance state
is recorded above. Its initial failed test result is retained as history.

The first [simplification slice](../../../implementation/project-simplification-assessment-20261113.md#first-delivery-checkpoint-14-november)
is implemented on `work/loan-detail-simplification-20261114`, based on pushed
documentation checkpoint `7feace0e` in the same checkout. No extra worktree is added.
Loan details expose clearer edit labels; description edits show compact expandable
measurements, changed-field review and the existing required reference/reason/
confirmation. Invalid fields reveal their disclosures, and confirmation returns
to the loan's collateral section. Services, money/custody rules and schema remain.

Initial scoped verification passes 23 of 24 tests, including existing detail
browser, migration/recovery, restricted-role and stale/retry cases. A UI-only
decimal initial-value comparison is fixed; both affected HTTP tests then pass.
Final browser acceptance passes 12 desktop/mobile pages, four native-validation
focus cases and two offline revised-preview submissions, without overflow or page
errors. Ruff/Black and JavaScript syntax checks pass; screenshots are synthetic.
The exact task-owned test container is removed, with no persistent test volume.
The initial failed run is retained, not relabelled green. See the checkpoint for
the exact evidence and limits.

Product work is local only; the earlier documentation branch remains pushed and
unmerged. No PR, hosted CI, merge, production change or rebuild of the existing
localhost preview occurs. Review the screenshots/changes, then explicitly select
publication/PR scope before integration. Orders 2-6 remain queued.

## Final bounded CI setup cut ready for validation (14 November)

The owner confirms one final CI change, then closure of this optimization phase
and return to preserved loan-detail work. The existing branch
`work/ci-setup-profile-20261114` contains profiling checkpoint `d6114499` and this
small implementation; no extra checkout or task branch is created. The selected
delivery scope is one completed PR against main in private `rajeshr188/rokkad`,
full PR/main validation, integration and guarded task-ref retirement. Production
deployment is not selected.

Every database lane still runs the existing owner-only role-provisioning command
in step `schema`. Only mandatory foundation runs the existing base migration,
drift, positive runtime and negative owner-startup checks. Its image/static/runtime
checks remain. All test commands, normal fresh test-database migrations, RLS
fixtures, discovery/shards, matrix plans, triggers, permissions, concurrency and
aggregate result are preserved. Initial schema builds fall from sixteen to nine
in the full eight-job plan; the 15.5 runner-minute opportunity is still a projection
until changed hosted timings are observed.

The 32 database-free selector/result/shard/workflow checks pass. They execute the
actual Bash preparation/startup bodies and reject role, migration, drift, runtime
and incorrect owner-rejection failures. actionlint and exact preservation checks
pass. Empty-base discovery matches all 5,044 non-foundation cases, including all
3,205 Loans identities, 370 classes and unchanged 1,224/1,081/900-case shards.
An initial rehearsal stopped because its harness forced the wrong top-level
discovery mode; a database-forbidden diagnostic isolates that difference and the
corrected harness follows each existing CLI. No workflow test label was changed.

The fresh-test-database rehearsal passes 111 existing Rates, tenancy, startup,
recurring-billing, portability/concurrency and Loans isolation cases, with no
failures/errors/skips. The base retains zero application tables, ordinary test
migrations run, and its test DB and verified tmpfs container are removed. Full
hosted acceptance is recorded in final delivery evidence/PR checks. Receipts stay under ignored
`.tmp/ci-schema-once-20261114/`. Keep the exact final revision fixed during hosted
validation. After passing integration, stop CI work and review local UI checkpoint
`f7c88771`; recovery `7f0721aa`, historical refs and all three stashes remain held.

## CI setup profile and empty-base rehearsal completed (14 November)

The [setup profile](../../../implementation/ci-setup-profile-20261114.md) uses existing
successful CI job metadata/logs, with no hosted dispatch. Current main is freshly
verified as `a1991bdb`. Work uses one local branch,
`work/ci-setup-profile-20261114`, in the existing checkout; separate UI `f7c88771`,
recovery `7f0721aa`, historical refs and three stashes remain preserved.

Each full run currently builds eight base schemas and eight initial Django test
schemas. On accepted main run 43576912206, repeated base preparation/startup takes
17.98 summed runner-minutes. Keeping full validation in mandatory foundation and
role provisioning everywhere makes about 15.5 runner-minutes a candidate for
removal. This is an opportunity, not implemented savings; wall-clock reduction
would be much smaller. All ordinary test migrations/RLS coverage must remain.

A new disposable, role-provisioned cluster keeps zero base application tables
while the complete Rates lane and registry/startup guards pass: 60 tests, no
failures/errors/skips, with normal test migrations. The test DB is destroyed and
the exact task container removed without persistent volumes. This does not yet
prove the other non-foundation lanes or a modified hosted workflow.

Both after-change runs account for all 3,205 timed Loans cases/370 classes. The
profile covers 345 classes; 25 fallback classes are included, not omitted. Timing
interpretation is clarified: Django outer per-case hooks as well as class fixtures
and runner work can fall outside unittest per-case durations. Do not blindly
replace weights or call that residual avoidable fixture cost.

Only documentation changes in this checkpoint. Workflow, gates, timing profile,
application code, existing databases and production remain unchanged by this work.
Evidence stays under ignored `.tmp/ci-setup-profile-20261114/`. Next implement the
small foundation-only base-schema cut on this same branch, validate the other
lanes and publish one reviewed final revision when selected; no new PR or hosted
CI is started for profiling.

## CI consolidation integrated and verified (14 November)

[PR #43](https://github.com/rajeshr188/rokkad/pull/43) is merged as `607093ef` using
a merge commit, preserving the individual documentation and CI commits. Its exact
head `1c3d7f2d` passed [full PR run 43572185920](https://github.com/rajeshr188/rokkad/actions/runs/43572185920)
on attempt 1: all eight database jobs, 5,137 Django cases, quality/CI guards and
the final result. All three Loans audits retain the same 3,205-case coverage hash.
GitHub's tested merge tree equals the published branch tree.

The owner's subsequent proceed authorizes this integration and normal local
fast-forward/retirement. Local main is fast-forwarded to `607093ef`.
This is the CI/source checkpoint; later prose-only merges can advance the Git
head without changing that source. Verify origin/main for the current Git head.
[Main push run 43576912206](https://github.com/rajeshr188/rokkad/actions/runs/43576912206)
also passes on attempt 1, including all eight database jobs, quality and the
final result. The merged source tree equals the accepted PR source tree. This
prose-only record uses the existing CI branch after the full main run finishes,
so it cannot cancel that full validation; no new branch/worktree is created.
No production deployment, migration, configuration or data operation occurs.

The documentation branch `docs/development-consolidation-20261114` is retired
locally/remotely after exact-head, ancestor and open-PR checks. Its `7feace0e`
history remains reachable from main. The integrated CI task ref is eligible for
retirement after this prose record lands. UI `f7c88771`, compatible recovery
`7f0721aa`, paused references and all three stashes remain. Only these two
completed task refs are retirement candidates; do not prune historical holds.
Receipts stay under ignored `.tmp/ci-integration-20261114/`.

The accepted PR's combined portability/WhatsApp job selects 950 cases versus
1,026 on previous main: 77 repeated executions removed plus one new guard. Its
job elapsed falls from 22:36 to 15:36 in this single uncontrolled comparison;
the eight database jobs sum to 116.17 minutes versus 127.12. These elapsed figures
are not invoices or guaranteed savings. Current Loans timings cover all 3,205
cases/370 classes and are preserved for later profiling; no timing profile,
volume lane or schema optimization is included in this integration.

## Combined CI publication prepared (14 November)

After the recommendation to review and publish one final CI revision for full
hosted validation, the owner says to proceed. The selected scope is the existing
`work/ci-fixture-deduplication-20261114` branch to private `rajeshr188/rokkad`, with
one PR against main and its normal full validation run. This advances the earlier
local-only CI checkpoint; it does not authorize merge, deployment or publication
of the separate UI branch.

Fresh GitHub reads confirm main remains `22bf77a2`, the documentation checkpoint
is already published at `7feace0e`, and no PR exists for this CI branch. The combined
diff includes that documentation consolidation plus fixture extraction and the
conservative selector. Private artifacts, environments, databases and media remain
excluded. One final head avoids separate CI runs for the stacked documentation
and CI commits. Exact remote-head/PR/run receipts belong in the task evidence;
preparation alone is not proof of publication or passing hosted checks.

## Conservative CI impact selection verified locally (14 November)

The [new checkpoint](../../../implementation/project-simplification-assessment-20261113.md#ci-impact-selection-checkpoint-14-november)
adds one narrow loan-detail presentation PR map after fixture commit `9015c1b2`,
on the same `work/ci-fixture-deduplication-20261114` branch. Five exact paths may
select six database jobs: foundation, boundary, portability and all three Loans
shards, with existing native/imported browser acceptance in foundation's test run.
Only billing and Rates are omitted. Code pushes/manual/unmapped/shared/financial/
migration/RLS changes retain all eight jobs; eligible prose stays database-free.
Manual or uncertain history also requires browser checks. Quality and CI guards
run independently of selection; the result gate rejects incomplete/invalid plans
and unsuccessful required jobs. Triggers, permissions and concurrency remain.

All 28 selector/result/shard guards pass without site packages. All 95 foundation
and browser cases pass, no skips, with ordinary migrations and existing restricted
role fixtures on a new isolated PostgreSQL 16 cluster. actionlint and explicit
Bash wiring checks pass; existing suite/schema/runtime/image commands remain.
The task-only tmpfs database container is removed, with no persistent volume.
Detailed receipts are ignored under `.tmp/ci-suite-selection-20261114/`.

This can reduce future eligible PR work but does not shorten the longest Loans
job or establish hosted-minute savings. The current CI diff itself selects full.
UI commit `f7c88771`, pushed docs `7feace0e`, recovery worktree, paused refs and
three stashes remain preserved. No new worktree, push, PR, hosted CI, merge,
runtime rebuild or production action occurs. Next review the combined local CI
checkpoints, then publish one final revision for full hosted acceptance only when
authorized. Broader path maps, file-volume separation and schema profiling remain
separate measured steps.

## CI fixture deduplication verified locally (14 November)

The [CI checkpoint](../../../implementation/project-simplification-assessment-20261113.md#ci-fixture-extraction-checkpoint-14-november)
extracts three fixture-only bases, retaining all defining parent scenarios and
nine child-specific cases. Exactly 77 repeated inherited cases are removed; one
new fast discovery guard makes actual portability selection **747 -> 671**. All
**3,205 Loans identities** remain, with exact class reload/shard coverage verified.
The [versioned map](../../../implementation/ci-fixture-scenario-map-20261114.json) records
each removed identity and its retained scenario. Existing test/helper bodies,
restricted roles, source contracts, runtime code, migrations and CI gates remain.

Baseline 144 tests pass in 213.252 seconds; the same affected group after extraction
has 67 tests and passes in 105.518 seconds, excluding schema setup. A further 37
cross-package/guard tests pass: 104 after-change tests, no failures or skips.
Ruff/Black pass. This single local warm-schema comparison is not a hosted-CI or
billing guarantee; the Loans critical path is unchanged. The exact task test
container is removed without leaving a persistent volume.

Work stays on `work/ci-fixture-deduplication-20261114` in the existing checkout.
Formatting is isolated at `a57d761e`; extraction is a separate scoped checkpoint.
UI commit `f7c88771` and pushed documentation `7feace0e` remain independently
preserved. No push, PR, hosted CI, merge, runtime rebuild or production operation
occurs. The subsequent checkpoint adds conservative suite-impact rules on the
same CI branch; full hosted validation remains required for future integration.

## CI fixture extraction baseline verified (14 November)

The owner prioritizes the next CI cut: extract fixture-only bases for four
portability subclasses. Work uses `work/ci-fixture-deduplication-20261114`, based
on documentation checkpoint `7feace0e` in the existing checkout. The completed UI
slice remains separately preserved as `f7c88771` on
`work/loan-detail-simplification-20261114`; it is not lost or included in this test task.
No new worktree, PR or hosted CI is created.

Fresh database-free discovery confirms 77 inherited scenarios with identical
test bodies, hooks, settings and class attributes, mapped to 58 retained defining
parent scenarios. Nine child-specific cases remain required. Portability discovery
selects 747 tests; Loans selects 3,205. Raw discovery counts are higher because
Django deduplicates imported aliases; do not describe those aliases as extra CI
executions. The unchanged 144-case affected group passes with no skips in 213.252
seconds excluding schema setup, using a new disposable PostgreSQL 16 test cluster.

Pinned formatting of the six extraction targets is isolated first. Whole-module
AST equality and Ruff checks prove this checkpoint changes formatting only.
Fixture extraction, final discovery mapping and after-execution evidence follow
as a separate scoped commit. No workflow gates, runtime code or production changes
are selected. Task evidence stays under ignored `.tmp/ci-fixture-deduplication-20261114/`.

## Branch-only publication approved; PR and CI held (14 November)

The owner explicitly approves pushing `docs/development-consolidation-20261114`
to private `rajeshr188/rokkad`, with **no PR or hosted CI yet**. This supersedes
the destination/scope hold below for that branch-only action. Before publication,
GitHub shows no open PR and zero workflow runs for the branch; the unchanged
push-trigger allowlist excludes it. Verify the exact remote head after pushing.
Local validation is complete and the root checkout is clean at its commit boundary.
The narrow CI change saves later eligible prose/index diffs; it is not integrated
into main and has no hosted acceptance yet. Do not open a PR, dispatch CI, merge
or deploy under this publication approval.

## Documentation-index CI cost improvement verified locally (14 November)

After the owner requests lower CI costs and authorizes proceeding, the existing
selector adds only `docs/README.md` to its prose allowlist. Routine status/plan/
implementation updates can include the navigation index without launching database
suites. The [CI guide](../../../implementation/container-and-ci.md) records the boundary.
Code, migrations, assets, dependencies, root agent instructions, architecture/domain
contracts, JSON/hash files and checkout attributes still select full CI. Guard
tests check mixed-path order and preserve missing-history/manual/rename behavior.

All 16 selector/shard/hygiene unit tests pass, as do documentation/archive/hygiene
checks and Ruff/Black. Two sandboxed formatting attempts stalled; the controlled
one-worker/task-cache run passes and all six identified stalled processes are
confirmed stopped. The working change is committed on the existing task branch.

Automatic approval review rejects publication again: it interprets the latest
"ok proceed" as local-CI authorization and requires explicit destination/scope
confirmation for the production/recovery documents. No external write succeeds.
The owner is offered a branch-only push to private `rajeshr188/rokkad` without
PR/CI, or push plus one full PR run. Do not retry via another write mechanism
without resolving that requirement. No hosted CI has started.

This preparation stays on `docs/development-consolidation-20261114`, with no new
worktree or production change. The current PR still requires a full run because
it changes CI logic and includes retained contract/attribute changes. Finish all
local checks and publish one final revision; the PR/check-run record is the hosted
acceptance source. A later merge to main also triggers CI under the current policy;
no automatic merge, skip marker or change to triggers/permissions is selected here.

## Documentation consolidated; fresh synthetic development ready (14 November)

The [local baseline record](../../../implementation/development-baseline-20261114.md)
accounts for all 58 previously pending documentation files in scoped commits on
`docs/development-consolidation-20261114`. The root is the task checkout; main stays
at `22bf77a2`, with the compatible recovery checkout retained. No extra worktree
is created. Handover checksums pass in Git and Windows through the scoped LF rule.

The new `rokkad-dev` Compose stack serves localhost:8000 with a fresh synthetic
database/media volume, owner-only migration and restricted runtime web identity.
Zero migrations remain; all 63 runtime pins match. Password login, Workspace
dashboard/setup/customer pages, static bytes and cross-Workspace RLS checks pass.
The old shared database, local originals, root media/staticfiles and production
are preserved. One exact duplicate image readback archive is expired after matching
its retained replacement and recovery manifest: 411.80 MiB logical bytes.

All work remains local pending publication approval and the owner's CI-cost
decision. Current selection would run the full hosted suite for this branch; the
last successful main run used about 128 summed job-minutes. No successful push,
PR, merge or deployment occurs. Keep one final PR revision when approved; consider
a separate narrowly tested docs-selection improvement before repeated small PRs.

## Workspace artifacts, development baseline and Git discipline (14 November)

Fresh read-only checks confirm local and remote main are `22bf77a2`; GitHub still
reports main unprotected. Two worktrees remain and installed runtime packages
match the exact lock. The checkout is not Git-clean: the retained release/audit
documentation and the new agent-workflow rules remain uncommitted. The owner now
requires agents to recommend commit/push/pull/PR/retirement at meaningful stages;
the active rules are in [AGENTS.md](../../../../AGENTS.md#git-workflow-and-working-set-discipline)
and [Contributing](../../../../CONTRIBUTING.md#git-checkpoints-for-every-task). This does not
configure remote enforcement or authorize an unrelated merge/deployment.

The default `django_project.settings.dev` local database has **118 pending
migrations**. The check used a database-enforced read-only transaction and a role
without superuser/BYPASSRLS. No migration or data change ran. This is the local
shared development database, not a production-health result or a survey of every
isolated rehearsal database. Prepare a current synthetic local baseline before
using that default for feature verification; preserve the old database meanwhile.

Metadata-only artifact review finds `output/pdf/` empty. `outputs/` mixes synthetic
screenshots/PDFs with retained customer/source admission packages, reconciliation,
provider/release evidence and many dated operator scripts. Partial passes expose
about 1.77-3.76 GiB depending on access, with protected source/private subtrees
omitted; these are not authoritative or comparable complete totals. `.tmp/` has
about 14 GiB visible and over 242,000 files, including many expanded source copies,
image/release artifacts and logs. Its protected subtrees also prevent a complete
total. Neither folder is a blanket deletion candidate. Original files were not
read for content, moved or removed by this inventory.

Local `media/` contains about 3.55 GiB of mixed retained originals and test/runtime
files; `backup/` contains three dumps/SQL files. Keep those and the verified
`.local-backups/` custody. `staticfiles/` is generated (~14 MiB) and includes assets
from retired dependencies; regenerate it with current source when establishing
the new local preview, preserving any actively mounted release-specific assets.

Next sequence: one docs-consolidation branch with scoped reviewed commits and a
single PR, then a fresh isolated synthetic DB/media/static preview using the
existing owner/runtime separation. Account explicitly for documentation not yet
selected for that PR. Further artifact retention can follow as named verified
batches; it is not a reason to postpone product work indefinitely. Detailed private
metadata is under ignored `.tmp/artifact-state-review-20261114/`.

## Worktree retirement and progress preservation completed (14 November)

The [execution record](../../../implementation/worktree-retirement-20261114.md) confirms
22 registered worktrees reduced to main and the compatible recovery checkout.
All 39 local branches and three stashes remain unchanged. Twenty linked checkouts
and 29 verified expanded recovery duplicates were retired: 189,034 files, with
about 3.08 GiB net logical reduction after the new recovery packet. Observed free
disk rose by about 373.62 MiB; logical size is not allocated disk reclaim.
Original root local files/status passed preservation checks before these doc updates.

The additional audit recovered all 33,912 Git objects in isolation and separately
snapshotted 55 uncommitted local files. Eleven commits without an active ref are
preserved: six old stash components, one exact main-equivalent documentation patch
and four historical variants whose main-subject matches need a supersession review.
The record names those variants so they do not disappear from future decisions.
No code merge, push, Git pruning, production operation or application change occurred.
Main is still `22bf77a2`; compatible recovery source remains `7f0721aa`.

## Local worktree retention assessed (13 November)

The [fresh worktree assessment](../../../implementation/worktree-retention-assessment-20261113.md)
finds 22 registered checkouts and 39 local branches. The 21 linked folders total
887.27 MiB / 80,001 files; the old consolidation recovery directory adds 3.71 GiB,
including 2.36 GiB of expanded retired folders. Three integrated cache-only
checkouts are the first retirement candidates (125.45 MiB); the completed
origination checkout needs media/review preservation first. Fourteen inactive
review/experiment folders can later be retired with refs/artifacts preserved.
Keep main/current compatible recovery source; preserve template-designer local
originals and the external refactor's seven tracked deletions before retirement.
The historical bundle's checksum/verification pass, but newer tips need a current
checkpoint. Active-use checks have explicit working-directory limits. No folder,
branch, artifact or process was removed, moved or stopped; production is unchanged.

## Product and delivery simplification assessment (13 November)

The [current assessment](../../../implementation/project-simplification-assessment-20261113.md)
recommends polishing existing loan details and common collateral-fact correction
first, then separating lending defaults/agreed terms/monitoring presentation.
No application, production data, service, CI workflow or worktree was changed.
Root main and production source remain `22bf77a2`; existing local edits persist.

Fresh read-only aggregates at 20:40 IST identify detailed storage inventory as
approximately 633 MiB / one-third of the 1.85 GiB production database. Current
completed hosted-job timings show a 26:03 longest Loans job and roughly 127 matrix
runner-minutes; dependency installs take about 20 seconds. Selective CI and
fixture extraction have more potential than caching alone. The report separates
safe presentation cuts from correction/retention contract changes and proposes
bounded inventory history, removal of the retained image wheel layer, and reliable
backup/release verification. These are recommendations, not performed pruning.
Keep existing financial/custody evidence, published recovery compatibility and
the current 4 GiB host. No additional CI runs, deployment or deletion were started.

## Origination simplification deployed to production (13 November)

Main `22bf77a2` is deployed as server image `e4b32e6f2ee0` on web, monitoring
and reports. Public routing reopened at 20:00:26 IST after approximately 49m56s
maintenance. The [deployment record](../../../implementation/origination-production-cutover-20261113.md)
documents verifier corrections and a slow retried storage upload that extended
the window. Both migrations applied once: four automatic defaults became SIMPLE
with audits, explicit choices persisted, and Guided/Compact storage was removed.
All 230 unaffected tables/preserved other columns, 15 financial samples and
RLS/policy/trigger checks pass. Existing subscription restrictions remain;
19 read-only screens render and two expected policy denials pass across three
Workspaces. No payout or financial/custody correction was made by deployment.

Final quiesced and post-release encrypted backups pass genuine remote verification;
both prepared and actual configuration packets pass local decryption. The
compatible recovery image passes actual migrated-schema startup/financial reads.
Public login/home and form-guard/static hashes pass; all eleven timers resumed,
PostgreSQL/proxy stayed in place, and all three new readers have zero restarts/OOM
kills. Keep the existing 4 GiB server. The normal resumed backup completed;
at 20:20 IST public HTTP remains 200 and backup health warns **only for disk**,
with about 7.23 GiB free. Its temporary overdue-publication alert cleared after
genuine completion. Investigate slow storage transport and measure a lean workload
before any separately reviewed cleanup/downsize.

Task transfer copies were removed after verified custody; historical backup,
database and image holds remain. An optional extra combined summary upload was
rejected by automatic approval review as a new unapproved metadata payload; it
did not run. Existing host/local release receipts are retained, and all approved
off-host recovery transfers are complete. Root main remains `22bf77a2`; prior
documentation changes/worktrees are preserved and no application code was changed
during this cutover.

## Earlier approved execution checkpoint (13 November)

The owner explicitly approved both the new derived-configuration transfer and
the [reviewed production cutover](../../../implementation/origination-production-cutover-20261113.md).
All 33 packet members pass encrypted remote readback/local decryption. Fresh
production configuration/service/capacity checks still match. The first
pre-maintenance backup started at 13:36:19 UTC with public access open.
Main remains `22bf77a2`; deployment completion, migration results and reopening
will be recorded only after their actual checks pass. Keep the 4 GiB server and
existing provider permissions. No additional approval of these same actions is
required.

## Earlier staging and approval checkpoint (13 November)

The [concrete production cutover plan](../../../implementation/origination-production-cutover-20261113.md)
records completed host staging. Main stays `22bf77a2`; live production stays
`0556cb6cec01`. Candidate server image `e4b32e6f2ee0` and compatible recovery
`280f1fa15c05` match the frozen source/configurations and ordered layers, each
with its own verified 921-file static set. An explicit Docker import bridge
retains every application blob and resolves the Desktop/server archive format
difference. Both complete reader-binding sets are prepared, with exact Compose
and sender-AST comparisons and offline maintenance syntax verification passing.
Read-only restricted-runtime/owner preflight confirms exactly accounts 0004 /
orgs 0014 and four eligible automatic defaults among six Workspaces.

At 18:55 IST, all five live services, 127 original configuration files and eleven
timers are unchanged; HTTPS is 200 and web OOM count remains 15. Backups are
current; health warns only for disk after staging. Free space is 7.495 GiB,
above the conservative 6.136 GiB cutover reserve. Exactly three task transfers
(453,313,185 bytes) and its unused duplicate import manifest were removed;
selected image/static holds and all historical recovery resources remain.

Automatic approval review rejected the additional derived-configuration upload
because earlier authorization covered the original snapshot. No upload occurred.
The reviewable 33-member encrypted packet needs explicit transfer approval;
then its custody verification must pass before the coordinated production
cutover. The plan separately requests the final quiesced/post-release backups,
two migrations, reader switch and verification/reopen. No migration, application
deployment, sender activation or server resize has occurred in staging.

## Release verification accepted; coordinated staging next (13 November)

The [release readiness record](../../../implementation/release-readiness-20261113.md)
tracks frozen recovery runtime `2964af5a` / `e88a1702536a`. Hosted follow-ups
align removed-density checks and an existing-main permission fixture with
intended SIMPLE defaults, without application behavior changes. Run
`43420268834` passed non-Loans application jobs but was cancelled after a complete
scan found two remaining Loans tests calling the removed density route. All
42 focused checks pass against the frozen image. Full hosted run `43423577870`
at `f6219ca0` passed every case except one obsolete caption assertion among
3,196 Loans occurrences. Main's one-line removal of that assertion is on
verification head `7f0721aa`, with complete-scenario hosted follow-up
`43428919977` now passed. The full run remains recorded as failed; accepted
coverage combines its other passing cases with the corrected scenario. An explicit tree
proof retains 3,439 unchanged blobs/modes, excluding only verification/status
files; application, migrations and artifacts are unchanged. Main is `22bf77a2`.

After explicit transfer approval, current live configuration/static recovery
passed: all 1,059 members (including 929 static files and bindings for 25 units)
verified through remote readback and local decryption. The approved 16:30 IST
encrypted real backup restored into disposable local PostgreSQL: all 234 tables,
2,046,039 rows and 225 sequences match, with restricted-role/Workspace checks
passing. Its customer-data volume/container/network were removed. No plaintext
customer dump/configuration was written into the repository. Final recovery
image `e88a1702536a` passes the repeated 11-check synthetic rehearsal; both final
921-file static sets pass frozen off-host recovery. Both final images also pass
independent remote readback, decryption, archive verification and local loading.
Task-created server transfer copies are removed. The complete evidence is
preserved/readback-verified in private release custody, ready for coordinated staging;
production application, schema and server size remain unchanged.

A final health check also found the scheduled 12:00 UTC backup's remote
stream-read failure. The existing service retry genuinely succeeded at 12:19,
and the failed snapshot's publication was separately recovered without changing
latest pointers or running expiry. Normal configured retention preserved all
uncovered history. Health returned to OK, HTTPS 200, free space 9.130 GiB and web
OOM count 15; all five live services and 127 configuration files stayed unchanged.
The following normal 13:00 UTC backup also completed; final 13:04 health is OK,
HTTPS 200, free space 9.118 GiB and OOM count still 15. Prepare the exact reader,
static, writer/timer-drain, migration and recovery bindings before seeking
production-switch approval. Keep the current server size.

## Approved inventory isolation and archive-copy expiry completed (13 November)

The [operations assessment and execution record](../../../implementation/production-oom-and-cleanup-assessment-20261113.md)
now records the approved service change and exact four-file expiry. Daily
storage inventory runs in a disposable container with a 512 MiB memory limit,
no additional swap and half a CPU, separate from the web cgroup. Actor 9,
runtime image/configuration and the timer remain unchanged. Cancellation and
the controlled real run pass; inventory run 49 completed successfully. The
helper, service, original service and timer are preserved in an encrypted
off-host recovery package, downloaded and decrypted with the existing key.

Only the four approved local duplicate recovery archives were removed,
recovering 2.1413 GiB. All five existing R2 recovery objects, the local manifest
and other siblings remain. Final free space is 9.098 GiB; backup health is OK
and public HTTPS returns 200. All five live service identities/start times are
unchanged; web OOM kills remain 15. Seven historical incidents remain
unattributed, so this is not complete OOM remediation or sizing acceptance.
No application release, database migration/drop, image/volume prune, retention
policy change or server resize occurred. Main remains `22bf77a2`.

The subsequent release verification above completes hosted recovery coverage,
off-host candidate/recovery custody and configuration/backup verification.
Coordinated staging and the concrete application-switch proposal are next.
Keep the current server size for that release.

## Earlier production roles, OOM and cleanup assessment (13 November)

The [follow-up assessment](../../../implementation/production-oom-and-cleanup-assessment-20261113.md)
corrects the earlier assumption about rehearsal-named containers: they are the
live PostgreSQL and HTTPS proxy and must remain protected. The shared cluster
contains the 1.840 GiB production database and 26 other copies totaling 6.346 GiB.
Eight of 15 web cgroup OOM kills overlapped the daily storage reconciliation,
which ran through `docker exec` inside the 768 MiB web budget;
seven incidents remained unattributed. The initial separate-runner proposal
passed local boundary and actual-configuration check-only validation before
the approved execution above.

The exact four-file local archive-copy expiry proposal identified about
2.1413 GiB. All local archives and all five retained R2 recovery objects were
freshly hash-verified; the small local manifest and remote objects would remain.
At assessment time free space was about 6.971 GiB and backup health warned only for disk.
The 59 uncovered local backup points remain protected. No service change,
archive expiry, database drop, image/volume prune or resize was performed during
that initial assessment; the separately approved execution is recorded above.

## Origination upgrade and recovery rehearsed (13 November)

The [isolated rehearsal](../../../implementation/origination-upgrade-recovery-rehearsal-20261113.md)
passed on PostgreSQL 16.15 with the production migration set and equivalent
schema definitions. Seven synthetic workflow cases verify accounts 0004 / orgs
0014; 230 unaffected tables remain unchanged. Original-image incompatibility,
exact baseline database recovery, restricted-role/RLS/immutability checks and
post-write recovery with a compatible image all pass. A real synthetic one-step
completion and retry preserve one payout and its photo bytes through fallback.
The read-only production scope check identifies four eligible rows out of six
Workspaces; no production state changed. The local compatibility source is
`653c93a4` on `work/release-recovery-compatibility-20261113`; main remains
`22bf77a2`. The two tested images are archived and load-verified locally; the
disposable database/media/network resources are removed. Full release CI,
off-host image/configuration custody, current backup acceptance and the
capacity/OOM preparation remain before production promotion. No deployment,
cleanup or resize was performed on production.

## Development and deployment procedure assessed (13 November)

The [process assessment](../../../implementation/release-process-assessment-20261113.md)
compares source, CI, release/recovery records and current primary guidance.
Fresh read-only GitHub checks confirm main `22bf77a2` is unprotected, the private
repository rulesets API reports a plan limitation, and main CI `42451930545`
passed with no retained workflow artifacts. Server capacity figures reuse the
existing 13 November snapshot; no new host inspection or mutation occurred.
The [lean future procedure](../../../plans/lean-development-production-20261113.md)
prioritizes capacity/OOM diagnosis, one preserved release artifact, complete
reader configuration, locked deployment helpers and inexpensive alerts/retention.
It explicitly flags accounts 0004 / orgs 0014 compatibility before promoting main.
This is a proposed implementation plan; no protection, automation, cleanup,
deployment or resize was applied. Existing uncommitted work remains preserved.

## Production and low-cost capacity checkpoint (13 November)

Fresh read-only check: public site HTTP 200; scheduled backup service exited
successfully at 05:01 UTC. Production remains on the 2 November image, while
`main` is `22bf77a2`. The host has 4 GiB RAM, 2 vCPUs and 79 GiB disk with
67 GiB used. The web container has 15 recorded cgroup OOM kills. Later endpoint
tracing confirms the 8.3 GiB rehearsal-named PostgreSQL volume serves production
and also contains old database copies. The $5 Nanode's 1 GiB RAM
and 25 GiB disk are not currently a safe direct target. No server state was
changed. The isolated local review is ready. Its first preview had stale
collected static files; after refreshing the ignored local collection, all 34
local assets referenced by New loan return HTTP 200. On 13 November, a headless
desktop/mobile browser walkthrough reviewed New loan, draft editing, loan list,
loan detail, repayment, and both current and already-completed close/release
paths without submitting a financial action. After the owner signed in,
Computer Use reviewed the live VS Code preview: New loan, loan detail, repayment
in both entry modes, the loan list and filters, current full release, and the
completed-settlement entry screen. It was styled at the preview-pane width with
no visible horizontal overflow. The headless captures used temporary local
copies of Bootstrap and Hyperscript because the sandbox blocks external CDN
requests; the application's own collected CSS loaded. External CDN availability
in ordinary browsers is not established. The review found a long entry form on
mobile, paper-specific repayment fields shown in both modes, and competing
status/evidence panels on loan detail.
The findings and next slice are recorded in the
[loan usability review](../../../implementation/loan-origination-servicing-usability-review-20261113.md).
See also the [capacity and deployment review](../../../implementation/production-capacity-review-20261113.md).

## Shared form submission feedback integrated (8 November)

PR #42 is integrated into main as `22bf77a2`. The shared browser guard covers
ordinary native POST and submitted HTMX writes, prevents repeat clicks while a
request is pending, preserves the selected submit action, and restores controls
after HTMX responses or browser back/forward navigation. Downloads and the
dedicated New loan draft controller opt out; the guided-import handler that
disabled submit controls before serialization was removed. The guard is UI
feedback only: server identities, replay checks, permissions and business rules
remain authoritative. Local checks passed (12 controller, 8 Chromium and 4 Django
template checks). Hosted PR CI `42449654996` and merged-main CI `42451930545` passed.
See the [implementation note](../../../implementation/form-submission-protection-20261108.md).

## Independent rebuild handovers prepared (8 November)

Separate Django web and standalone Kotlin/Compose Android prototype specifications
are prepared in [two handover packs](../../../plans/loan-rebuild-handover-20261108/README.md).
Both implementations are **not started**. These packs do not change maintained
Rokkad code, data, APIs or production and do not establish a replacement project.

## Portability redundancy audit completed (7 November)

The [audit](../../../architecture/data-portability-redundancy-audit-20261107.md) recommends
freezing discretionary expansion and simplifying the customer-facing generic
model-data surface, navigation and repeated fixtures. Implementation has not
started. Existing reviewed import admission, financial guards, formats, evidence
and recovery remain supported; no module, table, migration or format was selected
for deletion.

## Lakshmi trial access extension (7 November)

The recorded read-only production check confirms Workspace 3 access through
13 November 2026 at 03:22:24 IST (Audit 114629). The deadline and original
subscription, entitlements, events, invoices and payments were verified unchanged.
This is the latest recorded customer-access check, not a fresh host-health check.

## Production release and legacy preservation (5 November)

The latest recorded production deployment is source `f5c09a1b` / `ce1c552c`,
image `0556cb6cec01`, with rollback image `6e68a524941f`. The deployment record
documents three readers, no pending migrations, source/database/financial parity,
read-only screen acceptance, and verified pre/post operational backups. The
one-step origination and shared form guard merged after this release and are not
recorded as deployed. Last recorded backup health was a disk-space WARNING at
about 7.67 GiB free; current capacity has not been rechecked.

The separate legacy application has a verified offline restoration. Retirement
of legacy-specific Linode instance 55850632 remained pending in the 5 November
record; shared DNS/mail and unrelated instances remain preserved. See the
[deployment](../../../implementation/integrated-release-deployment-20261105.md) and
[legacy preservation](../../../implementation/legacy-offline-preservation-20261105.md)
records.

## Local repository reconciliation (8 November)

The root checkout is fast-forwarded to GitHub `main` at `22bf77a2`. Root-only
release and decision documentation has been restored from a named stash and is
still uncommitted for review; the original stash and a `.tmp` checkpoint remain.
The repository currently lists 21 worktrees, 38 local branch refs and 55 remote
branch refs. The root documentation work and two untracked template-designer paths
remain preserved. Git's ownership guard prevented reading status in one linked
checkout outside the repository folder.

## New loan duplicate-submit guards (7 November)

The routine New loan form locks after the browser accepts its first submit,
disables the action buttons, and announces progress with an accessible status
message. The signed submission identity remains available for a retry if the
response is lost. On the server, Workspace-level serialization and the unique
submission identity return the previously created loan on replay. The one-step
completion retry is now covered explicitly: replaying the same form identity
returns the same loan and leaves exactly one disbursal event. The browser suite
also verifies that a second submit is blocked and that the chosen action is
preserved. Six focused Django submission/recovery tests and seven browser
controller tests pass. Native form submission remains appropriate for the
multipart photo upload and existing redirect/recovery flow; HTMX is not needed
for duplicate protection or progress feedback.

## One-step owner origination (7 November)

The simple Workspace workflow now completes a new current loan from the New loan
form in one explicit action: save the agreement, record current approval and record
actual payout together. The operator enters the payment date and confirms the
borrower was actually paid. Save draft remains available. The separate workflow
keeps approval and payout in distinct stages. SIMPLE is now the default for new
workspaces; migration 0014 changes existing unrecorded EXTENDED defaults and adds
a system audit row for each change. Workspaces with a recorded workflow change are
preserved. Historical workflows did not audit an owner who selected EXTENDED while
EXTENDED was already the default, so that case cannot be distinguished from an
automatic default and follows the migration to SIMPLE. Owners can select separate
approval and payout afterward. Completed-payout admission remains a separate
actual-facts path and cannot create another payout through this action.
This page records current source/release distinctions and selected work. Complete
dated history and its exact originals are preserved in the
[31 October snapshot](../2026-10-31/INDEX.md).

## Origination screen simplification (7 November)

The interactive loan creation walkthrough identified unnecessary repeated rates,
an always-open borrower debt breakdown, repeated loan facts on review, and
borrower contact details shown inline. The Guided/Compact preference is now
removed across the application, including its account setting, shell controls,
saved profile field, and density styles. One consistent default presentation
applies across pages. Existing debt keeps its total and any completeness warning
visible while its breakdown is collapsed. Review keeps core agreement terms
visible and puts personal details, calculation evidence, term provenance, and the
repeated loan/collateral summary behind disclosures. Approval and payout actions
remain separate and unchanged. Migration 0004 removes the obsolete preference
column. Manual browser review of New loan and an existing saved agreement review
is complete on desktop and at a 390px mobile viewport. Mobile save/review actions
remain reachable, optional photo and item-rate controls are collapsed, and the
collateral fields fit in paired columns. The review's item-rate table is dense
and horizontally scrolls on mobile; a stacked item summary is a useful follow-up.
No blocking visual issue was found.
See the [Workspace entry-path plan](../../../plans/loan-entry-default-visibility-20261107.md).

The agreement review now uses stacked collateral rows below the Bootstrap medium
breakpoint, avoiding horizontal scrolling on phones. Each row shows the same
description, metal, quantity, net weight, principal and monthly rate as the
desktop table. This is presentation-only; financial data and payout actions are
unchanged. A fresh mobile visual check remains pending because the local preview
browser session needs sign-in.

The Workspace New loan path is summarized at the top of lending setup, with a
direct link from setup navigation for authorized owners. The New loan form no
longer repeats the default or links to its setting; the completed-payout form
uses a purpose-specific heading. The setting remains separate from actual
approval and payment evidence. Before this last presentation-only change,
focused verification passed 56 tests across lending setup, routine entry and
origination review. Those tests were not rerun for the latest template change.
The earlier port `8001` preview also served the old per-loan template, despite
the branch source being current. It has been restarted from this worktree with
test settings and `test_rokkad_shared_dev`. An authenticated read-only request to
the New loan page returned 200 with no Workspace payout row and no per-loan
`entry_selection`. The browser session required a sign-in at this checkpoint;
that is a historical local-preview observation, not a current production-health
check. PR #41 later integrated this source follow-up. The shared local development
database lacks `orgs_company.business_phone` and was not migrated.
After owner feedback, the New loan form no longer repeats the Workspace payout
default or links to its setting. The Workspace default remains in lending setup.
The completed-payout form has a distinct “Record completed payout” heading so
operators can recognize that path without a repeated status block. This preserves
the approved Workspace scope and does not add a per-loan selector.
The New loan series helper is shortened: the one-usable-series case now says
“Selected automatically; check it matches the loan date.” The fuller numbering
preview and reservation explanation remains behind Numbering details.
The completed-payout screen's long introductory instruction was also shortened;
section links and the review/save actions remain unchanged.
The preview server is running, but the existing browser session has expired and
the New loan route redirects to sign-in; the latest entry-heading change still
needs a local visual check after the owner signs in. No loan or Workspace data
was changed.

## Origination simplification integrated; Workspace entry-path follow-up (7 November)

The entry-path follow-up subsequently merged as PR #41 (`8aad3d19`); the current
integrated state is summarized below. The detailed results that follow record the
completed implementation and earlier review checkpoints.

The completed simplification was built in
`.worktrees/origination-simplification-20261105` from main `f5c09a1b` and merged
into main as `3ce25989` (PR #40) on 7 November after exact-head hosted CI passed.
At that checkpoint the follow-up was on `work/origination-entry-default-visibility-20261107`
in the same worktree. It merged as PR #41 into main at `8aad3d19` on 8 November.
The preserved historical origination, completion and
register-design branches remain separate. Initial source tracing confirms
canonical loan/item rows, shared draft revisions and transactional photo
persistence are already present. The first implementation
slice gives the existing effective paper-term reader structured agreement issue
codes and uses those codes for UI readiness; human-facing messages remain display
text. The shared photo compensation and collateral persistence helpers now have
public service names used by both preparation workflows, with behavior unchanged.
Routine completed-payout draft saving is moved into its existing web module,
separate from archive/correction dispatch, with behavior unchanged. Focused Django
tests now pass: 119 tests across paper-entry simplification, routine entry, saved
preparations, draft service and submission modules, using an isolated disposable
database. The interface increment gives both routine editor purposes common
customer, register, product, loan-date, tenure and Save/Review presentation while
retaining their underlying field names, authority checks and payout semantics.
Common actions are translated only for routine completed-payout preparation;
archive and origination-correction dispatch remain outside that mapping. Tenure
is not copied between prospective and actual-agreement modes; switching back to a
prospective form restores its dated setup default. The browser-controller suite,
Black, current-doc link checks, archive integrity and repository hygiene checks
also pass. The interpreter is the
shared root `.venv314`; `python` and `py` do not
discover it automatically from this worktree. See the
[origination plan](../../../plans/loan-origination-simplification-20261105.md).
The code, end-to-end workflow, documentation and UI cleanup are complete. At the
6-7 November local final review, all three Loans shards passed (3,200 tests),
along with focused origination (178), foundation (88), boundary (494), billing
(352), and rates (43) suites, plus 52 browser-controller tests. Documentation,
archive integrity, repository hygiene, dependency pins and the changed-file Ruff
check also passed. The app-boundary scanner passed for 1,399 tracked Python files,
and its four guard tests passed. The broad portability suite was stopped after
about 79 minutes without a summary; its first attempt used the wrong test-root
option, and the corrected attempt remained incomplete. Its isolated synthetic
volume test passed in 501 seconds: it writes and verifies 26,649 temporary JSON
chunks. The rest of the suite includes database-backed import, archive and
concurrency cases. Repository-wide Ruff/Black checks were also interrupted for
slow local I/O. Hosted runs 42326157422 and 42329829079 on PR #40 passed
dependency/quality, all three Loans shards, foundation, boundary, rates, billing,
portability and aggregate CI. Documentation checks were skipped because each run
included code changes. PR #40 merged into main on 7 November as 3ce25989.

The rendered UI review is complete: New loan, Edit draft and completed-payout
entry were captured from synthetic test fixtures at 1440px desktop and 390px
phone widths. Each document width matched its viewport; no horizontal overflow
appeared, and the Save/Review actions remained visible at the end of each flow.
No UI change was indicated. The isolated fixtures have no current Rates records
and use generated licence identifiers, so the unavailable-price warning and long
series label are test-data artifacts. Hosted verification is complete as
recorded below.

The active-plan checklist now marks the persistence, structured-readiness and
routine-orchestration slices complete. The canonical loan journey no longer
describes shared review as future work. The low-level shared persistence helpers
remain internal to their owning service module and are not exported by the Loans
service package facade. Final focused acceptance passed 178 Django tests across
nine origination/payout modules and 52 browser-controller tests. All three complete
Loans shards then passed locally (3,200 tests); foundation (88), boundary (494),
billing (352) and rates (43) suites passed. The corrected portability suite was
stopped after about 79 minutes without a result; its 26,649-file synthetic volume
case passed by itself in 501 seconds. The app-boundary scan passed for 1,399
tracked Python files and all four boundary guard tests passed. Repository-wide
Ruff/Black checks did not complete locally. Hosted runs 42326157422 and
42329829079 on PR #40 passed dependency/quality, all three Loans shards,
foundation, boundary, rates, billing, portability and aggregate CI. Documentation
checks were skipped because each run included code changes. PR #40 merged into
main on 7 November as 3ce25989.

The workflow chooser now starts with a route table for prospective lending,
already-completed payouts, saved drafts, retained native approvals with an earlier
payout, opening-position imports and complete-history imports. Completed source
agreements without retained Rokkad approval share one factual route regardless
of payout date; retained native approvals keep their specialist review. Detailed
authority and evidence rules remain in their canonical journey/import documents.
The historical recording view now delegates the routine new-entry writer/photo
selection to `web/recording_preparations.py`; archive, saved-preparation and
origination-correction dispatch remain separate. This is a routing-only
refactor. After it, 119 focused Django tests pass on unique disposable database
`test_rokkad_origination_flow_20261106_01` and all 5 browser-controller tests
pass. The complete change is integrated into main as 3ce25989; hosted CI passed
on exact PR head 8bff8b9f in run 42329829079.

The follow-up moves the New loan payout-history path to one Workspace-wide
default. Ordinary New loan screens no longer expose a per-loan path switch;
license and register scopes continue to govern numbering and economic terms.
Existing scoped entry preferences are consolidated only when they agree on one
effective Workspace path; mixed configurations stop the migration for explicit
resolution. The default remains a navigation choice, never payment evidence,
and does not change financial confirmation.

The merged follow-up uses one New loan payout-history route per Workspace.
Ordinary entry ignores stale per-loan route parameters. Existing scoped setup and
package data remain unchanged; until an owner saves a Workspace default, legacy
settings supply the path only when all active registers agree. Conflicting legacy
paths block ordinary creation and direct the owner to Workspace lending setup.
This changes no migration, approval, payout, numbering, terms, archive, or
correction command. PR #41's exact-head hosted checks passed in run
42445323370; merged-main checks passed in run 42447078453. The originating
worktree is clean but two commits behind current main.

## Release candidate verified; deployment awaits approval (2 November)

Code PRs36/37/38 are merged; the main project folder fast-forwards cleanly to
GitHub main 34bb81e6. PR38 head ce1c552c passes full hosted run 41415794915 and its
merge tree is identical. The register-lending design and earlier origination
experiments remain separate and paused/unmerged.

The [release preparation record](../../../implementation/release-preparation-20261102.md)
binds local image 88906372cbe1 and imported host image 0556cb6cec01 to the verified
archive, identical filesystem-layer digests/runtime configuration and all 2,129
packaged source hashes. All 63 runtime pins match without MPTT; no migrations are
pending. Local 81 and exact-image 141 selected checks, fresh schema, drift,
restricted startup, owner rejection, static preparation and local image recovery
pass. Staged production acceptance passes 31 read-only screens and 15 financial/
policy/grace samples on one shared snapshot. Counts are overlapping, not added.

The initially critical disk/backup state is resolved through two explicit owner
approvals: exactly 8 obsolete images removed without force/parent pruning, then
one existing age-encrypted operational backup to the private approved R2 prefix.
Current/rollback images, containers, volumes, media, source folders and retained
backups are not targeted by cleanup. Fresh production-20261102T091700Z.dump is
rehashed locally and its encrypted-download receipt verifies; health returns OK.
The release record retains the original hold, approval boundaries and proofs.

Candidate/rollback wiring is prepared, not installed. Production remains on
source ba2443cb/image 6e68a524941f; live reader identities/restarts are unchanged.
Deployment approval must include encrypted candidate/configuration preservation
to releases/v1/, normal pre/post operational backups, a brief coordinated
maintenance switch and read-only verification. No provider activation, message,
financial correction, migration or database restore is proposed.

## Authorized integration and release preparation (2 November)

The owner authorizes integrating the three completed changes, aligning local
main and verifying a release candidate, with explicit approval before deployment.
Baseline [PR 36](https://github.com/rajeshr188/rokkad/pull/36) merges as 7881e17e;
cleanup [PR 37](https://github.com/rajeshr188/rokkad/pull/37) is retargeted to main
and merges as 5d027bca. Both exact heads pass full hosted CI (41282205401 /
41282270734). The retargeted cleanup merge tree exactly equals its tested tree
3fe61bee; the baseline merge tree also equals its original tested head. No
assertion or required check is bypassed, and normal merge ancestry is preserved.

The closed-source display fix is merged through PR38 as 34bb81e6 after full CI. All 81 selected local
integration checks pass (closed reading, archive and owner reports), together with
Python quality, 719 current-document links and all 26 preserved originals/reading
copies. Counts from overlapping earlier runs are not added. Its two documentation
conflicts preserve this concise summary and all original historical snapshots.
The broader register-lending review at d0acf50d remains separate and paused,
as do FW-032 c80b0d22, experience experiment ffa1c2e8 and shared preparation
f881a6af. New RA rounding/valuation choices are not applied by this release.

Production remains source ba2443cb/image 6e68a524941f. A 2 November read-only check
confirms all three long-running readers use that image and the two inspected
source files match the accepted 27 October release. No restart, migration,
financial/custody change, provider activation or message is included in preparation.

## Closed imported-loan source details (2 November)

The owner authorizes the bounded H02892 readability correction. Isolated branch
`fix/closed-source-details-20261101` preserves fix 5601d9c2 and now incorporates
merged baseline/cleanup main 5d027bca.
The project folder remains on main, and the register-lending design remains
separate. No production record, setting, migration or deployment is changed.

The closed-position page now shows the retained source amount and inline
collateral description prominently, and normalized collateral when supplied.
Original principal remains unknown when the accepted position does not establish
it; a stored source amount is not promoted to original principal, present debt
or release cash. Source weights remain distinct from established measurements.
Loan, payment, release and setup fields remain expandable. An explicit ordered
section list avoids Django resolving the dictionary's items key as its iterator;
the existing source_groups mapping remains unchanged for archive consumers.

All eight new display regressions pass, with 52 total selected checks covering
both embedded and compact closed evidence, archive browsing/permissions,
restricted-role reading, unknown/zero facts, escaped text and unchanged source
exports. They use the dedicated disposable local test database
`test_rokkad_owner_report_ci_20261101` through test settings. The original viewer
fails six of the initial seven display checks; the fix resolves them without
rewriting stored evidence. Formatting preserves the exact changed-file ASTs.
Ruff/Black, 982 current-document links, 1,404 tracked-file app boundaries and
whitespace checks pass. The actual fictional Django page passes offline rendering
at 1280, 390 and 320 pixels before and after expanding source groups, with no
horizontal overflow or browser errors. Desktop/phone screenshots are visually
reviewed under ignored outputs/closed-source-details-20261102/. All traffic is
intercepted; unrelated external hyperscript is blocked, so this is closed-page
reading acceptance rather than shared-script acceptance. No application endpoint
or provider is called by browser checks.

Full hosted verification of integrated display-fix head ce1c552c passes in
run 41415794915, and PR38 is merged. Only the display fix and its acceptance documentation differ from
the merged baseline. Production promotion remains held for owner approval.

## Owner-report CI correction (1 November)

PRs #36 and #37 failed the same owner-report checks after the month rolled over.
The unchanged baseline reproduces all four failures on 1 November and passes all
16 OwnerReportTests under a 31 October clock. The fixture used today minus eight
days while assertions expected current-month activity. Calendar-month reporting
correctly excluded those October sources from November's daybook.

Baseline fix a6f96d4d pins the test clock before creating trial and history data.
All assertions, previous-month coverage, reporting selectors and financial rules
remain unchanged. All 29 owner-report module checks pass on the fixed baseline,
including a second run with an outer 1 January 2027 clock. Ruff/Black and its
current-document checks pass. Cleanup incorporates this fix without restoring
superseded status prose or changing preserved historical snapshots. Both exact-head hosted runs now pass. The merged cleanup also passes all 29 module
checks, Ruff/Black, its 721 current-document links and whitespace checks. Both PRs are now merged into main; neither is deployed.

## Local source and preserved work

- main is the integration/default branch. The clean root project matches GitHub
  after code integration at 34bb81e6; this release record is a separate docs PR.
- Baseline and cleanup histories remain preserved through normal merge commits.
  Original source acceptance and historical snapshots are unchanged.
- The unmerged register-lending review and earlier origination experiments retain
  their own branches. They are outside this release and are not production features.

## Last recorded production state

The 2 November read-only identity check is recorded above. The following records
retain the broader acceptance completed for that release.
The [27 October appearance release](../../../implementation/icons-color-mode-release-20261027.md)
records source ba2443cb/image 6e68a524941f with reader, financial/data parity,
read-only screens, recovery and backups accepted. The earlier
[Workspace WhatsApp release](../../../implementation/workspace-whatsapp-code-release-20261027.md)
includes its eight migrations and separate receive-only JCL connection.
The newer one-step origination and form guard are integrated in main but have not
been deployed. No deployment is authorized by this status note.

## Active cleanup

Follow the ordered [cleanup record](../../../implementation/project-cleanup-20261031.md).
The initial read-only audit passed 52 JavaScript checks, 20 repository/CI guard
tests, installed dependency pins/pip compatibility, 1,404-file app boundaries,
22 preserved originals and all 3,362 checked current-document links.
The expanded local baseline and each removal batch have separate results there;
counts from overlapping selections must not be added as distinct coverage.
No baseline or cleanup assertion failure may be hidden by deleting its test.
The baseline and post-removal selection both pass all 88 Django checks. Fourteen
verified unused source files are removed; 58 Node checks, three synthetic camera
browser scenarios and the local image build pass. The camera fixture's missing
initialization also reproduced on unchanged main and is corrected separately.
The separate dependency checkpoint 8a7a9052 removes MPTT and its orphaned helper
with all 63 surviving package versions unchanged. Complete CI discovery passes
all 3,188 Loans checks across three independent PostgreSQL shards; the separate
clean-image cleanup/isolation selection passes 140 checks. Fresh schema, no drift,
restricted startup, owner rejection and manifest collection also pass. The
metadata-only local retention review keeps all 46 worktrees and 64 branches.
Cleanup and its baseline are now merged as recorded above. Formatting-only
cdfd3e09 preserves the original settlement-preparation AST. The original
31 October snapshots and acceptance manifests remain unchanged.

## Outstanding acceptance and boundaries

- JCL Workspace WhatsApp: the latest recorded 28 October diagnostic confirms Meta
  sending-authorization rejection. Both attempts are consumed with no delivery,
  persistent gates stay empty, and the old 27-29 October window has expired.
  Complete [review preparation](../../../implementation/whatsapp-meta-review-preparation-20261028.md)
  and verify effective authorization before separately approved new live testing.
- Monthly billing/receipts: first payment and public activation are recorded;
  renewal/failure/settlement acceptance remains separate. Follow the
  [billing rollout](../../../plans/subscription-monetization-rollout.md).
- Surepass: attended sandbox/address-save and uncharged usage acceptance do not
  establish production, paid metering, durable delivery or commercial terms.
  Follow the [usage plan](../../../plans/workspace-identity-usage.md).
- D00062's historical mistaken closure/return discussion grants no new financial
  correction authority. RA00692 and approved duplicate draft #59947 are resolved.
- Monitoring capacity, regulatory/source-specific acceptance and physical printing
  remain in [future work](../../../plans/future-work.md). Do not reclassify those gates as
  dead code or resume owner-paused large load runs during cleanup.

Use [active work](plans/active.md) for the current sequence and
[agent memory](AGENT_MEMORY.md) for durable constraints. Prior implementation notes
remain evidence with their original source, date and acceptance limits.

The earlier Workspace-routing baseline is preserved in the
[9 September Status](../2026-09-09/STATUS.md) and
[9 September agent memory](../2026-09-09/AGENT_MEMORY.md).
