---
status: completed
owner: project
updated: 2026-10-22
tags: [plans, dashboard, operations, risk]
related: [../adr/2026-10-21-task-focused-workspace-dashboards.md, ../flows/business-dashboard.md]
---

# Dashboard task views

Production release is complete at `cdd39842`. The earlier local checkpoints below
retain their original evidence; physical printing alignment and wider capacity
measurements remain separate. No financial records are changed by the release.

The owner approves the recommended sequence. Work is isolated in
`work/dashboard-views-20261021` from committed checkout `2635d642`; unrelated dirty
WhatsApp work remains outside this change.

| Step | Scope | Status |
| --- | --- | --- |
| DV-01 | Three task views, existing-role defaults, navigation and authorization | Complete locally |
| DV-02 | Risk-to-worklist links, bounded read-only lists and return context | Complete locally |
| DV-03 | Actual-date receipts, DPD denominators, coverage and financial labels | Complete locally |
| DV-04 | Regression, isolation/no-write and desktop/phone checks | 64 Django tests, 42 Node checks, 17 boundary/CI checks and 21 browser states pass |
| DV-05 | Native owner-page fragments, parity tests and developer convention | Complete locally; 29 selected Django tests including browser acceptance pass |
| DV-06 | Commit, current-main/performance integration, regression, CI and production release | Complete, 22 October; PR #8 merged; exact CI, recovery, coordinated readers and pre/post backups pass; see the [release record](../implementation/dashboard-release-20261021.md) |

See the [implementation and acceptance](../implementation/dashboard-task-views-20261021.md).
The dedicated test database is removed and absence verified. No live data changes.

Margin, regulatory NPL, historical migration and sales conversion need agreed
definitions and additional reliable source data. Do not add placeholder cards.
FW-004, FW-025 and FW-026 remain deferred. Production deployment, staff visual
acceptance remain separate. The owner next authorizes committing the verified
dashboard checkpoint, integrating with current main and the measured performance
candidate, rerunning checks and preparing CI/release.

The native-partials follow-up keeps section includes and calculations intact.
The combined candidate integrates `work/read-performance-20261021` against current
main. Broader lazy loading remains measurement-driven after that combined release;
do not add overlapping optimizations based only on template syntax.
