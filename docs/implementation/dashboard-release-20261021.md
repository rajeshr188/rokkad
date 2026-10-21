---
status: released
owner: project
updated: 2026-10-22
tags: [dashboard, integration, release, performance]
related: [dashboard-task-views-20261021.md, loan-read-performance-20261021.md]
---

# Dashboard and financial-read integration

## Completed production release, 22 October

[PR #8](https://github.com/rajeshr188/rokkad/pull/8) is merged into main at
`bc6d74b3`; its tree exactly matches tested source `cdd39842e86e230904ad4ba990ad014dfd20a8cb`.
That application source is live as `rokkad:dashboard-production-20261022-cdd39842e86e`, image
`sha256:10c3f0ce56595a4d7ae598258ce3214bc5d34d409f901fcb248497bf62fb0433`. It includes Today, Business overview and Loan health,
native page-owned fragments and bounded risk worklists, plus the measured
financial-read improvements. The deployed closing fixes and merged printing
feature are retained; existing printing assignments are unchanged. Physical
stationery alignment remains a separate staff check. Unmerged root WhatsApp
privacy work is excluded.

[Exact-source CI](https://github.com/rajeshr188/rokkad/actions/runs/39692093838)
passes all eleven selected jobs, including 3,137 Loans tests.
All 2,059 runtime files match on web, monitoring and the independent report worker;
four scheduled readers use the matching image and all six timers are active.
Restricted startup, empty migration plan, encrypted exact-image recovery, nine
fictional desktop/tablet/mobile dashboard browser states, the closing journey,
three-Workspace read-only full/fragment/worklist checks, HTTPS and four hashed
assets pass. No startup errors are found.

Encrypted pre/post backups pass remote-download and existing retention checks;
the exact deployed image is encrypted and verified in private off-server storage
outside ordinary hourly expiry. Manual backup health returns OK. The maintenance
pause is 409.262 seconds. Canonical financial, custody,
policy, numbering and printing rows remain unchanged during the pause; all
15 financial/policy/grace samples match.
No migration, customer correction, financial post, test settlement or operator
message occurs. The predecessor remains available; no production database is
restored. Source-image, switch, recovery and aggregate acceptance proofs remain
in the matching private local/server release directories.

The earlier dated checkpoints below are preserved as history. Residual request/
concurrency work remains FW-030; JCL's two-second target and launch-scale worker
capacity are not established by this release. Large reports retain background
preparation. The following sections retain the original integration and acceptance history.

## Authorized merge and deployment, 22 October

The owner authorizes PR #8 integration and production deployment after full CI
passes at `44973447` (3,135 Loans tests and all eleven selected jobs). Main has
subsequently advanced to `811b6ed5`, including the now-deployed closing fixes.
Preserve those fixes and reconcile the three documentation-only conflicts
additively. No application merge conflict occurs. Repeat full combined-source CI
and build/source/static verification before promotion; retain a pinned rollback
image and encrypted recovery acceptance. Promote all existing readers together,
with restricted read-only dashboard/fragment/report acceptance across Workspaces.
No customer correction, financial post, printing-assignment change or outbound
message is authorized by this release. Physical printing alignment remains a
separate staff check; no unmerged WhatsApp/privacy code enters the candidate.

## Budget resolution and current-main reconciliation

The owner updates the Actions budget. Attempt 3 of run 39643459055 starts jobs
successfully against `17fa3ab8`, clearing the account-level block retained below.
While it runs, printing PR #5 merges into main at `005cb6e5`. Reconcile that main
revision before treating the dashboard candidate as ready for integration.

The merge preserves printing and dashboard code without application conflicts;
Status is resolved additively and Agent Memory combines both stable guides.
The dashboard diff retains its own scope; its runtime inherits the printing
feature now present on main. No schema action or customer write is performed by
this reconciliation. The earlier printing exclusion referred to its then-unmerged
feature branch and is superseded by this current-main baseline.

Fresh exact-source full CI and source/static image verification are required on
the combined head. The PR's latest checks and description record those results.
This does not establish physical printing/staff acceptance or authorize a
production switch. Retain original branches and image checkpoints for review.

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
All 203 cases pass in 474.191 seconds, including the offline 21-state browser case.
The exact dedicated database is removed after checking connections, with absence
verified. The latest exact-source CI and follow-up acceptance are tracked on
[PR #8](https://github.com/rajeshr188/rokkad/pull/8).
Production data is neither copied nor queried for this integration.

The current-main Node selection passes all 45 cases. Ruff/Black pass for all 19
changed Python files; supported-app boundaries pass for 1,329 tracked Python files,
and all 17 boundary/CI selection cases pass. Documentation, protected-output
hygiene and whitespace checks pass before this record is added.

The first application image from runtime checkpoint `2bc051f7` is
`sha256:d0b5e7ba0956eda181cde7b13cc3626b42f7bb1e30d39fb7806b632ff73e0559`.
All 2,036 runtime files match the candidate checkout; the non-root `app` user,
production static collection and three native fragment templates pass. The hashed
dashboard asset is `js/workspace-dashboard.39191222fb3b.js`. Verification containers
have networking disabled and use fictional settings, without database access.
Documentation-only checkpoint `b3ece110` retains that manifest. Subsequent journey
fixture updates also enter the image's source allowlist, so rebuild and verify a
new candidate for the final review head; its acceptance is recorded on PR #8.
Image acceptance is distinct
from production restricted-role startup and recovery, which remain release gates.

## Full-CI journey follow-up

The first broader CI run catches older operator-journey expectations that assume
every dashboard region is rendered together, plus one isolated counter-template
fixture without explicit task context. Update these fixtures for selected views;
retain all financial/lifecycle, pagination, Workspace and authorization checks.
Read-only members can still inspect Loan health without gaining administration.

The two updated live-browser cases pass in 33.667 seconds, exercising selected
views, period preservation, delayed loading, no-JavaScript paging, retry, rejected
HTML fragments and expired-login navigation. All four counter unit cases pass.
The intermediate 17-case operator run passes 16 cases; the remaining case uses
the old pagination-string assertion loaded before its correction. A fresh full
operator-module rerun and final full CI validate that correction. These follow-ups
change tests only, with no new application or financial behavior. Formatting of
the touched older browser/unit files is mechanical beyond these fixture changes.
The browser-only database is removed and absence verified; the dedicated Docker
database `test_rokkad_dashboard_boundary_20261021` is removed after the final checks,
with no active connections and absence verified.

The final full operator module passes **all 17 tests in 124.372 seconds**. Its
Windows wrapper cannot initially print a security-alert emoji after the successful
container run; the retained unittest log is verified and the display wrapper is
corrected without a test/product change. The earlier compiled pagination assertion
is superseded by this complete rerun. Both native dedicated databases and the exact
Docker test database are removed with absence verified.

The rebuilt runtime checkpoint is `c146c6d12ce7f9b3259b1b011455cd3cca4fce2d`, image
`sha256:d77bec75f979798efee894f447ae3f5d08f5028db5adca5f8f99f53fdccc3b7d`.
All 2,036 runtime files match, with the same non-root, offline static and native
partial checks passing. The documentation-only acceptance follow-up does not
alter this manifest. Final application deployment must still follow integration,
source-image binding, restricted startup and recovery gates.

## Hosted CI account blocker

GitHub refuses to start the corrected-head jobs in
[run 39642656407](https://github.com/rajeshr188/rokkad/actions/runs/39642656407):
account payments have failed or the spending limit needs attention in Billing &
plans. This is an account-level runner block, not a completed test result. Do not
treat the local acceptance or superseded hosted runs as full final-head CI.

The owner is asked to resolve the account issue. The PR remains a draft; after
resolution rerun full CI on its latest head, inspect every selected job and only
then continue review/integration. No billing setting is changed and no production
deployment, migration or financial action is performed by this preparation.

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
