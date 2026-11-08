---
status: active
owner: project
updated: 2026-11-07
tags: [status, architecture]
---

# Status

## Shared form submission feedback (8 November)

An isolated follow-up from integrated main `8aad3d19` adds a shared browser guard
for ordinary native POST and submitted HTMX writes. It prevents repeat clicks
while a request is pending, preserves the selected submit action, and restores
controls after HTMX responses or browser back/forward navigation. Downloads and
the dedicated New loan draft controller opt out; the guided-import handler that
disabled submit controls before serialization is removed. This guard is UI
feedback only: server identities, replay checks, permissions and business rules
remain authoritative. Focused local verification and hosted CI are pending on
`work/form-submit-guard-20261108`; see the [implementation note](implementation/form-submission-protection-20261108.md).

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
[31 October snapshot](archive/context/2026-10-31/INDEX.md).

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
See the [Workspace entry-path plan](plans/loan-entry-default-visibility-20261107.md).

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
`entry_selection`. The browser still needs a sign-in and refresh for visual
review. The shared local development database lacks `orgs_company.business_phone`
and was not migrated.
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

The completed simplification was built in
`.worktrees/origination-simplification-20261105` from main `f5c09a1b` and merged
into main as `3ce25989` (PR #40) on 7 November after exact-head hosted CI passed.
The active follow-up is on `work/origination-entry-default-visibility-20261107`
in the same worktree. The preserved historical origination, completion and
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
[origination plan](plans/loan-origination-simplification-20261105.md).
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

The active follow-up now uses one New loan payout-history route per Workspace.
Ordinary entry ignores stale per-loan route parameters. Existing scoped setup and
package data remain unchanged; until an owner saves a Workspace default, legacy
settings supply the path only when all active registers agree. Conflicting legacy
paths block ordinary creation and direct the owner to Workspace lending setup.
This changes no migration, approval, payout, numbering, terms, archive, or
correction command. Live browser review of the updated setting and entry card
remains before this slice is complete.

## Release candidate verified; deployment awaits approval (2 November)

Code PRs36/37/38 are merged; the main project folder fast-forwards cleanly to
GitHub main 34bb81e6. PR38 head ce1c552c passes full hosted run 41415794915 and its
merge tree is identical. The register-lending design and earlier origination
experiments remain separate and paused/unmerged.

The [release preparation record](implementation/release-preparation-20261102.md)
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
The [27 October appearance release](implementation/icons-color-mode-release-20261027.md)
records source ba2443cb/image 6e68a524941f with reader, financial/data parity,
read-only screens, recovery and backups accepted. The earlier
[Workspace WhatsApp release](implementation/workspace-whatsapp-code-release-20261027.md)
includes its eight migrations and separate receive-only JCL connection.
The local full-closing fix and unmerged origination work have not been deployed.

## Active cleanup

Follow the ordered [cleanup record](implementation/project-cleanup-20261031.md).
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
  Complete [review preparation](implementation/whatsapp-meta-review-preparation-20261028.md)
  and verify effective authorization before separately approved new live testing.
- Monthly billing/receipts: first payment and public activation are recorded;
  renewal/failure/settlement acceptance remains separate. Follow the
  [billing rollout](plans/subscription-monetization-rollout.md).
- Surepass: attended sandbox/address-save and uncharged usage acceptance do not
  establish production, paid metering, durable delivery or commercial terms.
  Follow the [usage plan](plans/workspace-identity-usage.md).
- D00062's historical mistaken closure/return discussion grants no new financial
  correction authority. RA00692 and approved duplicate draft #59947 are resolved.
- Monitoring capacity, regulatory/source-specific acceptance and physical printing
  remain in [future work](plans/future-work.md). Do not reclassify those gates as
  dead code or resume owner-paused large load runs during cleanup.

Use [active work](plans/active.md) for the current sequence and
[agent memory](AGENT_MEMORY.md) for durable constraints. Prior implementation notes
remain evidence with their original source, date and acceptance limits.
