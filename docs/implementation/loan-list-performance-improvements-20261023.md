---
status: deployed
owner: project
updated: 2026-10-23
tags: [loans, directory, performance]
related:
  - loan-list-performance-review-20261023.md
  - ../domain/pawn-loan-financial-read-models.md
---

# Loan-list query improvements

The owner authorizes releasing the Active default, followed by the three
improvements from the [production review](loan-list-performance-review-20261023.md).
The separate `work/loan-list-performance-20261023` branch has one checkpoint per
improvement. Full CI passes and production acceptance is complete; see the
[release record](loan-list-production-release-20261023.md).

## Historical matching

Valid admission candidates and invalid legacy bindings are separate sets, allowing
anti-joins for the existing namespace/source-key checks. Invalid bindings remain
visible. A redundant closed-snapshot exclusion is removed: its validated matches
are already excluded by the main admission tests. An archive FK alone still cannot
establish admission. Latest snapshots, candidate bounds/fallback, composable
filters, ordering and complete exports keep their existing meanings.

All 33 directory/export regressions pass, including restricted-role isolation.
Same-snapshot read-only production comparisons retain exactly 15 / 4 / 0 pending
records for JCL / JSK / Lakshmi. One comparison changes the individual query from
4,170 -> 1,446 ms, 1,444 -> 129 ms and 1,335 -> 369 ms respectively. Times vary
with planning/server activity; JCL still does meaningful work in All statuses and
Closed. No persistent cache, schema/backfill or global PostgreSQL/JIT setting.

## Blocking setup readiness

The directory/new-loan banner uses `get_pawn_setup_requirements`: blocking licence,
usable loan number, economic policy, at least one metal-rate policy and active
product facts, stopping once a usable series is found. Normal policy resolvers
retain their effective-date, precedence and Workspace checks. The detailed setup
checklist retains quote, monitoring and release-number guidance. Both readers
share blocking step labels, messages and links. Final origination validation and
number reservation remain independent.

Existing draft/setup checks and five new readiness tests pass. The latter verify
blocking-result parity, missing-product denial, no unused guidance reads, unchanged
counters, foreign-context rejection and flat query growth with later series.
Fixture imports use module aliases to avoid duplicate discovery.

## Current-balance source batching

The page reuses `load_pawn_accrual_evidence` for events, collateral, snapshots,
accruals and allocation lines; policy/product relations also load together.
`get_servicing_position` passes this scoped evidence to the ordinary continuation
calculator, rejecting mixed prepared-input sources or another loan's evidence.
If batch preparation fails, ordinary per-row reads preserve valid results and
explicit unavailable amounts. Opening servicing retains its schedule/date and
reconciliation checks; remaining validation queries are not claimed constant for
every profile. No new arithmetic, financial posting or durable balance cache.

A restricted read-only same-snapshot comparison preserves balances, contracts,
amount bases and availability for all 75 displayed first-page active loans:

| Workspace | Original queries | Candidate queries | Original render | Candidate render |
|---|---:|---:|---:|---:|
| JCL | 484 | 69 | 801 ms | 174 ms |
| JSK | 471 | 69 | 685 ms | 148 ms |
| Lakshmi | 476 | 66 | 862 ms | 143 ms |

These pre-deployment comparisons measure isolated read-only view rendering,
excluding HTTP middleware, network and assets. They are individual samples.
Evidence is in
`.tmp/loan-list-performance-20261023/candidate-page-comparison.json`.

All 99 financial/readiness regressions pass in 119.700 seconds: direct/paper/import/
opening parity, existing servicing/balance/counter workflows, native query growth,
cross-loan evidence rejection, batch fallback and one unavailable row beside valid
rows. A new fixture's initial inheritance error is corrected before that passing
rerun. No migration, dependency, billing/access or notification activation change
is required.
