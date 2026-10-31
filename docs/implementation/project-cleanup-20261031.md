---
status: in-progress
owner: project
updated: 2026-10-31
tags: [cleanup, repository, regression, preservation]
---

# Project cleanup, 31 October

The owner accepts the read-only review and its ordered implementation. The branch
`work/project-cleanup-20261031` starts from local main `3b2c5b6d` in a separate
worktree. The root project remains on main. No push, merge, deployment, provider
call or production-data change is included.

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
Status and active-plan bytes, rebased reading copies and SHA-256 identities.
Current documents distinguish local main, unmerged work and the last recorded
production release. Anchored incoming links are redirected to historical reading
copies; ordinary links still lead to current guidance. Retired Girvi guides keep
their existing content/paths with explicit retirement notices.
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

The initial local inventory reports 45 registered worktrees and 63 local branches;
28 additional clean worktrees have commits already in main. The ticket-designer
tree has untracked content, and the external Girvi worktree was not status-verified.
Clean/merged status alone does not classify ignored files or active server use.
Preserve all trees until an individual recovery/content/process review supports
retirement. The explicit FW-032/experience/preparation checkpoints remain unmerged.

## Acceptance

Baseline, documentation and runtime-removal results will be recorded separately.
No test is removed simply to make a cleanup pass. Full hosted CI and release
acceptance remain prerequisites to any later integration/deployment decision.
