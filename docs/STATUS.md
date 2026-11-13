---
status: active
owner: project
updated: 2026-11-13
tags: [status, architecture]
---

# Status

## Compatible recovery release source (13 November)

This branch is based on deployed source `ce1c552c`, with compatibility for main's
accounts 0004 / orgs 0014 schema and workflow defaults. It is a separate recovery
release source, not a feature for integration into main. The synthetic upgrade,
post-write fallback, photo preservation, RLS and exact pre-release restore
rehearsal passed for `653c93a4`. This follow-up only aligns the hosted test list
and appearance acceptance with the removed Guided/Compact preference; no
application or lending behavior changes. Hosted acceptance and off-host image
custody remain required. No production application deployment is authorized here.

Hosted run `43418380882` identified a permission-test fixture that implicitly
expected the former EXTENDED default. It now explicitly starts EXTENDED before
attempting forbidden SIMPLE changes, matching main's fixture and preserving
the assertion that blocked setup requests cannot change the saved workflow.

The complete density-reference scan also identified two Loans UX tests that
called the removed preference route. Their verification now matches main's
single-view and viewer-denial checks while preserving the recovery source's
earlier entry/review flow. Only verification/documentation files change after
`2964af5a`; the already-rehearsed runtime artifact remains frozen and any final
acceptance must explicitly prove that source difference contains no application
or migration change. Never relabel the frozen image as a later source build.
All 42 focused verification checks now pass against frozen image `e88a1702536a`
using the corrected verification modules and an isolated synthetic database.
Both frozen images and their matching static sets pass independent off-host
download/decryption/hash verification; complete hosted acceptance remains.

Full validation run `43423577870` passed all suites except one obsolete caption
assertion among 1,020 tests in Loans shard 2. The frozen SIMPLE workflow correctly
offers the owner "Review and disburse". Main already removes the obsolete
"Review loan" caption assertion from this draft-only scenario; the same one-line
correction retains every draft, photograph, permission and no-posting assertion.
A fixed, explicitly manual recovery follow-up runs the complete affected test
with normal schema/runtime checks; its result has a distinct targeted name.
Ordinary PR/push/default manual CI retains all eight application jobs. Acceptance
must combine the unchanged-runtime full-run evidence with this corrected test;
do not describe the original failed full run as successful.

This page records current source/release distinctions and selected work. Complete
dated history and its exact originals are preserved in the
[31 October snapshot](archive/context/2026-10-31/INDEX.md).

## Authorized integration and release preparation (2 November)

The owner authorizes integrating the three completed changes, aligning local
main and verifying a release candidate, with explicit approval before deployment.
Baseline [PR 36](https://github.com/rajeshr188/rokkad/pull/36) merges as 7881e17e;
cleanup [PR 37](https://github.com/rajeshr188/rokkad/pull/37) is retargeted to main
and merges as 5d027bca. Both exact heads pass full hosted CI (41282205401 /
41282270734). The retargeted cleanup merge tree exactly equals its tested tree
3fe61bee; the baseline merge tree also equals its original tested head. No
assertion or required check is bypassed, and normal merge ancestry is preserved.

The closed-source display fix is integrated with that baseline on its own branch
for publication, full CI and subsequent authorized merge. All 81 selected local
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

Full hosted verification of this integrated display-fix head is tracked by its
PR checks. Only the display fix and its acceptance documentation differ from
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

- main is the integration/default branch. The root project stays on main; it
  will fast-forward to the final integrated remote result after the display PR.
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
