---
status: in-review
owner: project
updated: 2026-10-21
tags: [dashboard, integration, release, performance]
related: [dashboard-task-views-20261021.md, loan-read-performance-20261021.md]
---

# Dashboard and financial-read integration

The owner authorizes the recommended sequence: review and commit the task-focused
dashboard, integrate the separately measured read improvements, run combined
regressions and CI, and prepare a coordinated release. Production deployment and
staff acceptance are separate. Printing and WhatsApp changes are excluded.

## Exact scope

The original dashboard checkpoint is `afa1a1b6` on
`work/dashboard-views-20261021`. The original performance checkpoint is `f822ad5f`
on `work/read-performance-20261021`. Both original branches are retained.
Integration uses `work/dashboard-release-20261021` from remote main `5b9d5ac6`.

Current-main reconciliation retains the released draft-update return navigation.
Dashboard period receipts share the existing daily receipt fold. Overview keeps
the performance candidate's complete event relation cache, loaded correction actor
and Workspace fields, and effective-date filtering of financial rows.

Health retains the performance candidate's single SQL statement and bounded
eligibility groups. Four disjoint DPD aggregates are combined only for the usable
financial population; they add no group dimensions or second SQL statement.
Boundary tests require one summary query and exact matching worklist counts.
Native page-owned partials retain their section includes, checked context,
allowlisted names, private responses, error/retry and full-page fallback.

No new database migration, financial writer, policy, permission, scheduled task
or persistent balance projection is introduced. Existing prepared-report workers,
current financial readers and saved risk assessment meanings remain intact.

## Verification

Combined database and offline browser acceptance uses a 203-case selection against
the exact isolated fictional database `test_rokkad_dashboard_release_20261021`.
At initial publication that run is in progress; its final result and the latest
exact-source CI are tracked on [PR #8](https://github.com/rajeshr188/rokkad/pull/8).
Production data is neither copied nor queried for this integration.

The current-main Node selection passes all 45 cases. Ruff/Black pass for all 19
changed Python files; supported-app boundaries pass for 1,329 tracked Python files,
and all 17 boundary/CI selection cases pass. Documentation, protected-output
hygiene and whitespace checks pass before this record is added.

The application image from runtime checkpoint `2bc051f7` is
`sha256:d0b5e7ba0956eda181cde7b13cc3626b42f7bb1e30d39fb7806b632ff73e0559`.
All 2,036 runtime files match the candidate checkout; the non-root `app` user,
production static collection and three native fragment templates pass. The hashed
dashboard asset is `js/workspace-dashboard.39191222fb3b.js`. Verification containers
have networking disabled and use fictional settings, without database access.
Later documentation-only commits do not change this runtime manifest or image
revision; recheck manifest equality before release. Image acceptance is distinct
from production restricted-role startup and recovery, which remain release gates.

The original same-snapshot timing/output comparisons remain evidence for the
performance checkpoint, not fresh production measurements of this integrated
candidate. JCL's two-second selector target and request concurrency remain
unproven. Full statement timings vary; large reports keep background delivery.

## Coordinated release preparation

The combined branch is published as draft PR #8 for full CI against main. Verify
the latest head and checks there before considering integration. The initial CI
run is [39638471189](https://github.com/rajeshr188/rokkad/actions/runs/39638471189);
later pushes supersede it. Do not infer that green CI deploys production or
establishes physical/staff acceptance. The final PR description records local
regression, image and test-database cleanup results without changing runtime code.

The runtime changes span the application, report readers and saved-health
consumer; deploy one matching application image to all existing web/scheduled
readers together. No schema action or new timer is expected. Retain the existing
encrypted pre-release checkpoint and image rollback path. Verify public startup,
static manifest, authenticated full/fragment navigation, existing report delivery
and ordinary loan reads under restricted runtime credentials. Do not use these
read checks to approve customer corrections or post financial activity.
