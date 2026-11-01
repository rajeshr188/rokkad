---
status: active
owner: project
updated: 2026-11-01
tags: [status, architecture]
---

# Status

This page records current source/release distinctions and selected work. Complete
dated history and its exact originals are preserved in the
[31 October snapshot](archive/context/2026-10-31/INDEX.md).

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
superseded status prose or changing preserved historical snapshots. Exact-head
hosted verification remains pending. The merged cleanup also passes all 29 module
checks, Ruff/Black, its 721 current-document links and whitespace checks. Neither
PR is merged into main or deployed.

## Local source and preserved work

- The main project folder is on main at 3b2c5b6d, clean at cleanup start. It includes
  the independently applied full-closing fix; its 74 selected main-specific checks
  passed before this cleanup. It is four commits ahead of the last fetched
  origin/main. The publication preflight fetch confirms the same remote baseline;
  no fresh production inspection is implied.
- work/project-cleanup-20261031 is isolated in its own worktree from that baseline.
  The owner authorizes regression coverage, documentation reconciliation, bounded
  unused-code removal, dependency review and separately reviewed local retention.
- FW-032 is committed at c80b0d22 on its separate branch. Broad experience experiment
  ffa1c2e8 and shared preparation f881a6af remain preserved and unmerged. Their local
  previews do not establish main or production behavior.
- The owner authorizes baseline and cleanup PR publication and hosted CI. Root
  main stays unchanged while these branches are reviewed. Obtain deployment
  approval after an exact candidate passes its release checks.
- On 1 November the owner explicitly approves publishing both review branches
  to github.com/rajeshr188/rokkad and opening PRs with hosted CI in the background.
  This resolves the initial publication-approval hold. Root main stays available
  for the next organization review; integration and deployment remain separate.

## Last recorded production state

These are dated release records, not a fresh 31 October production verification.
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
The cleanup is ready for branch review and hosted CI, with no main/production change.
GitHub main lacks the four existing local-main commits, so a separate baseline
review branch starts at 3b2c5b6d. Its formatting-only cdfd3e09 preserves the exact
settlement-preparation Python AST. Cleanup incorporates that review baseline,
retaining this current summary and the original 31 October historical snapshots.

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
