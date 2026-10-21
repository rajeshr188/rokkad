---
status: locally-verified
owner: project
updated: 2026-10-21
tags: [dashboard, monitoring, operations, verification]
related: [../adr/2026-10-21-task-focused-workspace-dashboards.md, ../flows/business-dashboard.md, ../plans/dashboard-task-views-20261021.md]
---

# Dashboard task views

Implemented in the isolated `work/dashboard-views-20261021` checkout, based on
`2635d642`. The shared checkout's unrelated WhatsApp edits are preserved. There
was initially no commit, push, database migration or production deployment.
The owner now authorizes committing this verified checkpoint and integrating it
with the measured read-performance candidate against current main, followed by
combined regression checks, CI and coordinated release preparation. This does not
deploy production or establish staff visual acceptance.

## Result

One existing Workspace route provides Today, Business overview and Loan health.
Owner/Admin/platform override defaults to Business overview; other loan viewers
default to Today. Explicit view and old queue/fragment links retain their purpose.
Selection is URL state, not an authorization decision or new stored preference.

Only the selected view loads. Private fragments revalidate Workspace and loan
read authority; mismatched view/fragment requests fail. Full-page fallback,
periods, pagination and loan return context retain the selected task. The selected
fragment rejects unexpected HTML/login/billing responses and offers retry.

Today preserves existing search, actual-date activity and payment/draft/payout
queues. Business overview retains current portfolio and period issuance, adds
period repayment/release receipts using the existing component/reversal rules,
and links major exceptions to Loan health. Daily receipt arithmetic is shared,
not independently reimplemented. Period receipts add one fixed streamed query;
the existing query-bound test changes from 8/10 to 9/11, independently of loan count.

Loan health reuses saved assessments and their financial/coverage eligibility.
Disjoint DPD bands and known collateral shortfalls open matching worklists.
Freshness, valuation and represented-position issues have separate queues. Lists
are paginated at 25 loans and expose ordinary loan review, without new setup,
refresh, communication or financial-action authority. Product exposure uses the
existing assessed-product summary. No dashboard GET refreshes assessments or
creates loan activity. Administrative monitoring remains separately guarded.

The existing financial-health partial keeps its context contract. Visual review
catches an intermediate context-conversion error; the corrected context and an
explicit HTTP test verify the displayed amounts and coverage counts. Fictional
browser fixtures separately restore their supplied current snapshot after a source
event correctly invalidates it; application invalidation is unchanged.

## Verification

- Final affected Django run: **64 tests pass in 29.785 seconds**, exit 0. Covers
  view/role defaults, denial after grant removal, independent fragments, bounded
  worklists, exact DPD boundaries/shortfall populations, no-write reads, period
  dates/reversals, existing balances, restricted-role isolation, query bounds,
  saved evidence and monitoring presentation/time behavior.
- The offline browser case covers **21 states**: three views at 1365/1024/390,
  each full/deferred, plus failed-load recovery at each size. Only the selected
  fragment is requested; no horizontal document overflow, duplicate IDs or script
  errors. A fixture-only follow-up repeats the same 21 states with populated
  current risk; it passes in 4.602 seconds. Selections overlap, not 42 unique states.
  Desktop/phone captures are visually inspected under ignored
  `outputs/dashboard-task-views-20261021`.
- Complete CI Node selection: **42 checks pass**, including five new dashboard
  fragment, authentication-response and retry regressions. The new file is added
  to the existing CI command.
- **17 boundary/CI-selection tests pass**; supported-app import checks pass over
  1,304 tracked Python files. Django system/model drift, Ruff, Black, documentation,
  protected-output hygiene and whitespace checks pass.
- The exact dedicated local database `test_rokkad_dashboard_views_20261021` is
  removed after verifying it has no connections; absence is checked. Ordinary
  development and production databases remain unchanged.

Local Black temporary-cache writes need normal temporary-file access under the
Windows sandbox; the formatter completes with that scoped access. Browser traffic
is intercepted and all test data is fictional. No production queries are required.

## Native-partials follow-up

The owner authorizes the first recommended template improvement. The dashboard
page now owns native `queues`, `overview` and `health` definitions; full-page and
fragment responses render these same definitions. Existing larger section includes,
context contracts, allowlists, permissions, private responses and deferred behavior
are preserved. No financial calculation, query strategy or posting behavior changes.

All **29 selected Django tests pass in 13.769 seconds**, including the dashboard
HTTP/health cases, same-context markup parity, arbitrary-name rejection and the
offline 21-state browser case. Five dashboard Node checks, Ruff, Black, documentation
links, protected-output hygiene and whitespace checks pass. The exact dedicated
fictional database `test_rokkad_dashboard_partials_20261021` is removed after
checking for active connections; absence is verified.
The [developer convention](htmx-template-fragments.md) documents context, history,
authorization and performance boundaries. The independent measured read-performance
candidate is separate; native syntax alone carries no query-speed claim.

## Limits and release

Activity dates do not create historical portfolio snapshots. Imported openings do
not supply missing earlier receipts; paper entry time is not lending cycle time.
No regulatory NPL, profitability, margin, target or acquisition metric is invented.
Broader capacity claims and deferred staff roles remain outside scope. Exact-source
integration, release checks and production deployment remain subsequent work.
