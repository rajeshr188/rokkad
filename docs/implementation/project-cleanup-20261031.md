---
status: verified-local
owner: project
updated: 2026-10-31
tags: [cleanup, repository, regression, preservation]
---

# Project cleanup, 31 October

The owner accepts the read-only review and its ordered implementation. The branch
`work/project-cleanup-20261031` starts from local main `3b2c5b6d` in a separate
worktree. The root project remains on main. The initial local verification includes no push, merge, deployment, provider
call or production-data change. Later owner-authorized publication is recorded below.

## Baseline and CI coverage

The initial audit passes 52 Node checks and 20 repository/CI guard tests, current
dependency pins and pip compatibility, supported-app boundaries, preserved archive
hashes and all 3,362 checked local documentation links.

The foundation matrix gains explicit existing test modules for account density,
storage inventory/cleanup, onboarding checklist/state, generic import boundaries
and current shell rendering. Existing Loans discovery/shard coverage and other
CI jobs remain intact. This is bounded coverage for the selected cleanup, not a
claim that every existing non-Loans test is selected by CI.

All 88 baseline checks pass (9.790s after unusually slow fresh schema setup), using
test settings and only the dedicated local `test_rokkad_cleanup_checks_20261031`
database. Earlier sandboxed starts were interrupted before a result and are not
counted as passing or failing. The direct local run logs its result under the
ignored `.tmp/project-cleanup-20261031/` task directory. CI coverage is committed
independently as `ca74c2d9`; no runtime code has changed at this checkpoint.

## Documentation preservation

The [snapshot](../archive/context/2026-10-31/INDEX.md) retains all previous memory,
Status, active-plan and roadmap bytes, rebased reading copies and SHA-256 identities.
Current documents distinguish local main, unmerged work and the last recorded
production release. Anchored incoming links are redirected to historical reading
copies; ordinary links still lead to current guidance. Retired Girvi guides keep
their existing content/paths with explicit retirement notices.
The old Accounting/DEA, Contact, Girvi and generic inventory domain guides are
also marked retired, with their original explanations preserved. The normative
control-plane guide explicitly labels its original audit table as historical
evidence; its current authority contracts are unchanged.
The obsolete Workspace-auth guide is marked superseded and points to the current
contracts, rather than claiming retired apps, schema deletion or hard_delete are
current capabilities. All 3,105 checked links across 899 documents and all 25
preserved originals/reading copies pass after reconciliation.

## Removal and retention boundaries

The [source-removal manifest](project-cleanup-20261031.removals.json) records the
exact 14 removed files, 96,109 bytes, source revision, hashes and fresh reference
checks. These are five unused Python utilities/decorator modules, the unregistered
duplicate permission-tag implementation, five disconnected JS/CSS assets and
three unused templates. The active pages permission library and camera/photo
implementations remain unchanged. No model or migration changes.
Stored document revisions use structured JSON and bound assets rendered through
ReportLab, rather than browser-script includes, so published layouts do not add
hidden consumers of the removed legacy JavaScript. Existing font/asset evidence
and all issued documents remain intact.

After removal all 88 Django checks pass again (8.912s), all 58 selected Node checks
pass, and the local application image builds successfully. The synthetic camera
script initially fails identically on unchanged main: set_content fires
DOMContentLoaded before injected scripts, so the collateral handler is never
initialized. The test-only checkpoint `ed8772ff` replays ordinary page-load
initialization without changing product code or assertions. All three browser
camera scenarios then pass, including capture/cancellation/race/upload fallback.
CI now includes the existing six customer-photo Node checks.

The old _base.html/tenant.html shells remain because historical navigation tests
still consume them; retiring those fixtures and retargeting their coverage belongs
in its own test-organization change. The three small private helpers remain to
avoid unrelated whole-file formatting of financial/control-plane services.
The intake migration compatibility helper and all fonts remain protected.
Intentional public re-exports, Django
discovery hooks, historical calculators, migrations, import formats, bookmark
redirects, current photos/fonts and financial evidence remain protected.
Dependency changes require separate installation/schema/image verification.

## Dependency verification

Only django-mptt and its now-orphaned django-js-asset dependency are removed.
The fresh reference audit finds MPTT only in app registration; no current model,
template tag, dynamic setting or migration uses it. The offline universal lock
keeps every surviving package version unchanged: 63 runtime pins remain.
The main project virtualenv is deliberately unchanged; it still serves main and
the preserved reviews. A clean image proves both retired distributions are absent
and verifies all 63 installed versions plus pip compatibility.

The no-MPTT image `5a90ae525f8a` passes fresh owner migrations, no schema drift,
restricted-runtime startup, rejection of owner-settings startup with tenancy.E020,
and compressed manifest collection (244 source files, 684 postprocessed outputs).
Actual native/imported detail and lifecycle-density pages pass all three browser
checks (97.796s). The first broader image attempt is interrupted after
the image's non-root user cannot create test media under /code; the corrected
test-only harness supplies a writable disposable filesystem. Product startup
continues to be checked under its normal non-root user; adversarial database tests
retain explicit restricted roles. No product guard or assertion is weakened.

The direct multi-label invocation discovers 1,943 combined tests and is not
complete-suite evidence. The existing explicit-top-level CI runner instead proves
3,188 Loans test occurrences and exact class reload/assignment coverage. Its three
independent PostgreSQL shards plan 1,106 / 1,020 / 1,062 occurrences with the same
coverage hash aec084506925026c302561c2f4ef0b38331a23dd6df23a18f15520f992534dd0.
All three shards pass: 1,106 checks in 1,947.622s, 1,020 in 2,045.640s and 1,062
in 2,020.681s. Their exact complete-suite total is 3,188 with no failures or skips.
The separate clean-image cleanup/control-plane/RLS selection passes all 140 checks
(30.536s). Earlier interrupted direct attempts are not counted as acceptance.
Dependency removal is committed separately as `8a7a9052` after these results.
The [acceptance record](project-cleanup-20261031.acceptance.json) binds test plans,
results, the image and surviving dependency pins to that code revision.

All four new exact document originals also match pre-cleanup source 3b2c5b6d
under checkout line endings. The later roadmap snapshot raises archive coverage
to 26 originals; the final scan passes 3,129 current-document links across 900 files.

## Local retention review

The [metadata-only retention summary](project-cleanup-20261031.retention.json)
updates the initial audit: 46 registered worktrees and 64 local branches now include
the cleanup tree/branch. Three trees have changes (including this active cleanup),
and 16 contain ignored non-cache files. Twenty-one clean merged source trees have
no such content, but active-process and independently verified recovery-bundle
acceptance remain necessary before retirement. The external Girvi status is now
read with an exact command-local safe.directory setting, never a global override.
Detailed path/count/reason inventory stays in the ignored local task directory;
customer/export/backup contents are not opened to classify them.

Retain all branches, worktrees, historical mixed artifacts, media and recovery material.
No disk-space savings are claimed from this review. It does not reopen production
retention or the previously completed unpacked-rehearsal cleanup. The explicit
FW-032/experience/preparation checkpoints and their review servers remain intact.

## Acceptance

The full Loans suite, 140 additional Django checks, 58 Node checks, 20 repository/CI
guard checks, four documentation-contract checks, three camera browser scenarios
and three real-page browser methods pass. Selections overlap and are not summed
as unique coverage. Python quality, current links, source boundaries, dependency
pins and preserved originals pass. No test is removed to make cleanup pass.

Local artifact provenance is explicit: logs/helpers live in the ignored dated task
directory; browser captures are fictional; the review images contain source and
pinned packages; the Windows database test_rokkad_cleanup_checks_20261031 is an
isolated test fixture. The four labeled Docker PostgreSQL instances and their
automatic throwaway volumes/network are task-only scratch resources, not business
databases or recovery copies. All four scratch instances and the task network were
removed after the final run; older recovery artifacts and review servers remain intact.

All changes are local to the cleanup branch. The root main checkout stays clean
at 3b2c5b6d; preserved FW-032, experience and preparation branches retain their
original tips. Full hosted CI and release acceptance remain prerequisites to a
later integration/deployment decision. No push, merge or deployment is performed.

## PR preparation, 1 November

The owner authorizes the next review/publication/hosted-CI step. A fresh fetch
confirms GitHub main is still behind local main by four commits. The existing
full-closing fix and operational records therefore receive a separate baseline
PR from review/main-baseline-20261031, with cleanup reviewed on top of that branch.
The root main checkout and preserved experiment branches remain unchanged.

The baseline quality preflight catches a pre-existing Black failure in
settlement_preparation.py. Formatting-only cdfd3e09 preserves its exact Python
AST compared with 3b2c5b6d; cleanup incorporates that baseline without a new
financial behavior change. The documentation conflict retains the concise current
Status plus the publication authorization; all original chronology stays in the
checksum-bound snapshots. Initial local acceptance remains bound to code revision
8a7a9052; hosted CI will verify the exact published branch heads. No production
deployment, provider call or business-data write is included.

Publication is held before any push: automatic approval review rejects git push
to origin because it requires explicit confirmation of the external destination
and branch publication. The target is github.com/rajeshr188/rokkad; the two planned
branches are review/main-baseline-20261031 and work/project-cleanup-20261031.
That rejected attempt creates no PR or hosted run. The final quality comparison against
origin/main passes Ruff and Black for all seven changed Python files; 3,129 local
links and all 26 preserved originals/reading copies also pass.

On 1 November the owner explicitly confirms publication of both named branches
to github.com/rajeshr188/rokkad and authorizes their PRs and hosted CI. The initial
approval hold is resolved. CI can run in the background while the root checkout
stays on unchanged main for the next project-organization review. No merge or
production deployment is included in this publication step.
