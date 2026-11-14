---
status: assessed
owner: project
updated: 2026-11-14
tags: [ci, profiling, migrations, fixtures, rls]
related: [container-and-ci.md, project-simplification-assessment-20261113.md]
---

# CI database and fixture setup profile

## Accepted final cut; CI phase closed (14 November)

PR #45 is merged at `64f01f12` after exact full PR acceptance. Main run
43584851168 also passes all eight database lanes and the final result. All 5,137
pre-product Django cases and ordinary test migrations remain. Shared preparation
and startup steps take 179 seconds on the PR versus 1,079 in the baseline: one
observed 15-minute reduction in summed runner time. Main records 171 seconds for
the same steps. Runner variation and billing
remain separate. The local 111-case empty-base rehearsal and exact discovery
audit are retained with the accepted implementation evidence.

This completes the selected CI optimization. Return to preserved loan-detail work;
no wider CI map, fixture, cache or shard change is selected by this report.

The remaining sections retain the pre-change profile and its original estimates.

The profiled cut is to keep base-schema migration/drift/startup validation in
the existing foundation lane, while retaining role provisioning and ordinary
Django test-database migrations in every selected lane. On the latest full main
run, the seven repeated copies represent about **15.5 summed runner-minutes**
after retaining their role provisioning. This is a measured opportunity, not an
implemented saving or a claim that wall-clock feedback becomes 15.5 minutes faster.

Profiling checkpoint `d6114499` changes documentation only and uses existing
hosted logs plus one disposable experiment. The subsequent bounded implementation
below applies that one candidate without changing suite selection, weights or
production. No further CI optimization is selected after its verified integration.

## Bounded implementation and stopping point

The existing `schema` step provisions the runtime role in every selected lane.
An explicit foundation flag now gates its owner migration/drift commands, and the
existing runtime/owner-startup step is foundation-only. All regression commands,
test migrations, RLS fixtures, shard/discovery logic and the result gate remain.
This removes seven repeated base-schema builds from the full eight-job plan;
normal initial test-schema builds remain eight. The smaller UI plan still retains
foundation; the prose-only plan still skips database jobs.

Four new database-free workflow guards bring selector/result/shard checks to 32.
They execute the actual Bash bodies across the matrix and reject preparation,
drift, runtime and incorrect owner-rejection failures. actionlint and preservation
checks verify unchanged test/runtime/image commands, triggers and permissions.
Empty-base discovery accounts for all 5,044 non-foundation cases with each lane's
existing CLI settings. All 3,205 Loans identities/classes/shards match their prior
coverage hash. An initial harness forced the wrong top-level setting and stopped
before execution; database-forbidden comparison isolates the 485/494 boundary
discovery difference, and the corrected harness preserves the real CLI's 494.

The corrected fresh-database rehearsal passes 111 existing cross-app cases,
including recurring-billing and portability concurrency plus Loans RLS. There are
no failures/errors/skips. Ordinary test migrations take 164.323 seconds and suite
execution 95.859 seconds locally. The base database remains at zero application
tables before and after; its test database is destroyed and the verified tmpfs
cluster removed. These local figures are not hosted performance predictions.

Use the local cross-app rehearsal and exact full PR/main runs as acceptance
evidence, not the projected budget above. After this single reviewed change is
integrated and recorded, close the CI phase and return to the preserved loan-detail
UI checkpoint. Wider maps, different shard counts, volume lanes, new caches and
further fixture refactors are outside this final cut.

## Evidence and measurement boundaries

Profiling starts from main `a1991bdb`. Accepted PR head `1c3d7f2d` and its main
merge `607093ef` have identical Git trees; `a1991bdb` adds only four prose changes.
The workflow uses Python 3.14, pinned Django 6.1.2 and PostgreSQL 16. All runs below
passed their full eight-job database matrix and final result.

| Run | Context | Summed database-job time | Repeated base preparation/startup time, all eight jobs |
| --- | --- | ---: | ---: |
| [42451930545](https://github.com/rajeshr188/rokkad/actions/runs/42451930545) | Previous main, before fixture extraction | 127.12 min | 21.45 min |
| [43572185920](https://github.com/rajeshr188/rokkad/actions/runs/43572185920) | Accepted CI PR | 116.17 min | 19.07 min |
| [43576912206](https://github.com/rajeshr188/rokkad/actions/runs/43576912206) | Accepted main push | 111.32 min | 17.98 min |

Preparation/startup commands did not change between these runs. Their variation
demonstrates why neither the total improvement nor the portability timing change
can be attributed entirely to fixture extraction. These are elapsed observations,
not billing records or controlled benchmarks. Parallel job times are added here;
they are different from the time a person waits for the longest job.

### Latest main breakdown

All values below are seconds. Base preparation contains role provisioning, owner
migrations and migration-drift checking. Test-command time includes the reported
runner body; do not add those two columns together.

| Lane | Whole job | Base preparation | Startup gates | Test command | Runner body |
| --- | ---: | ---: | ---: | ---: | ---: |
| Foundation | 378 | 118 | 3 | 122 | 9.953 |
| Boundary | 545 | 157 | 5 | 337 | 181.236 |
| Billing | 531 | 108 | 3 | 379 | 262.272 |
| Rates | 289 | 123 | 4 | 120 | 7.135 |
| Portability/WhatsApp | 1,149 | 138 | 4 | 963 | 791.843 |
| Loans 1 | 1,169 | 121 | 4 | 996 | 878.105 |
| Loans 2 | 1,399 | 147 | 4 | 1,198 | 1,053.288 |
| Loans 3 | 1,219 | 136 | 4 | 1,025 | 887.484 |

Each lane currently migrates `rokkad_ci`, then Django creates/migrates a separate
`test_rokkad_ci`. That is sixteen initial schema builds across the full matrix,
before additional migration-specific regressions. Django documents the separate
[test database lifecycle](https://docs.djangoproject.com/en/6.1/topics/testing/overview/#the-test-database).
Keeping a database cannot avoid its initial build on a fresh CI service.

The seven non-foundation base-preparation steps total 930 seconds. Their startup
gates add 28 seconds. Log timestamps from step start to the role-ready marker
account for approximately 25 seconds that should remain. The candidate budget is
therefore about 933 seconds, or 15.5 runner-minutes. On the longest observed lane,
its removable prefix is roughly 145 seconds, not fifteen minutes of wall time.
Dependency validation and a changed full run are still required.

## Fixture timings need careful interpretation

The three Loans logs expose initial test-database setup separately:

| Latest main shard | Cases | Initial test DB setup | Runner body | Sum of per-case durations | Body outside per-case timer |
| --- | ---: | ---: | ---: | ---: | ---: |
| Loans 1 | 1,224 | 113.061 s | 878.105 s | 816.338 s | 61.767 s |
| Loans 2 | 1,081 | 138.830 s | 1,053.288 s | 1,004.669 s | 48.619 s |
| Loans 3 | 900 | 132.269 s | 887.484 s | 814.335 s | 73.149 s |

All 3,205 per-case timings and all 370 classes are accounted for in each of the
two accepted after-change runs; coverage hashes and class assignments match.
The committed timing profile covers 345 current classes. The 25 new classes
still execute through the existing fallback; they contain 185 cases and only
60.781 seconds of the latest 2,635.342 summed per-case seconds.

Per-case timing includes ordinary unittest `setUp`/`tearDown`, but Django's outer
`_pre_setup`/`_post_teardown` hooks wrap that call. Class fixtures and runner work
also sit outside that timer. The residual above is not a measured class-fixture
cost or automatically removable work. This is visible in the pinned
[Django test-case source](https://raw.githubusercontent.com/django/django/6.1.2/django/test/testcases.py).
Earlier timing notes that mention only class fixtures/runner overhead are
incomplete; Django's outer per-case hooks must also be considered.

The slowest shard changes from Loans 1 in the PR to Loans 2 on main despite the
same assignments. Do not replace weights from one noisy run. Several expensive
cases deliberately exercise populated migrations and graph restoration: numbering
94.210 s, monitoring valuation 91.068 s, monitoring defaults 81.221 s and lifecycle
80.216 s on main. Source inspection confirms real migration executors; their
financial/evidence/isolation checks are not redundant merely because they are slow.

## Empty-base experiment

A new loopback-only PostgreSQL 16 container used generated owner/runtime secrets,
1 GiB memory and tmpfs storage without persistent volumes. Only the existing
owner-only role-provisioning command ran against its base database. The runtime
login was verified as non-superuser, without database/role creation or BYPASSRLS.
Application tables in the base database stayed at **zero before and after**.

The exact ten-module Rates lane plus existing tenancy registry and deployment/
startup tests ran with ordinary `django_project.settings.test` migrations:
**60 passed, no failures/errors/skips**. Initial test-database setup took 140.914
seconds; runner execution took 20.134 seconds. The runner destroyed its test
database, and the ID/label-verified task container was removed. No shared local
database, synthetic Compose stack or production database was used.

This proves that one complete non-foundation lane and selected boundary guards
can run without the populated base schema. It does not prove all seven other
lanes or a changed hosted workflow. Restricted-role RLS tests remain in the Rates
selection. Detailed job snapshots, parsed timings, class observations, probe
labels/results and disposal receipts stay under ignored
`.tmp/ci-setup-profile-20261114/`; private fixture credentials stay excluded.

## Implementation contract and acceptance

1. Keep the existing `schema` step in every database lane and provision the
   restricted runtime role there. Inside that step, run the existing owner
   migration and drift commands only for foundation. This preserves the current
   `steps.schema.outcome` guards; putting a foundation-only condition on the
   entire step would accidentally skip the other suites.
2. Run the existing positive runtime startup and negative owner-startup check only
   in foundation. Retain its image build/static/runtime checks. Foundation remains
   mandatory in every database plan and its failure must fail the final result.
3. Keep every lane's normal test-database migrations, restricted-role fixtures,
   test labels, three Loans shards and complete discovery/reload audits unchanged.
   Validate all non-foundation package discovery against an empty base and exercise
   representative billing, portability and Loans isolation cases before publishing.
4. Check the actual workflow command/gate behavior for foundation, each other
   suite, role/migration/startup failure and docs-only skips. Then use one final
   full PR revision for hosted acceptance when publication is selected. Compare
   exact test identities and timings; do not declare the projected budget saved
   before the changed run passes.

Use the existing job and ordinary Django behavior. Do not add a schema-artifact
service, reuse PostgreSQL data directories between runners, disable migrations or
RLS, suppress migration regressions, increase shard count, or change server size
for this cut. Afterward, instrument one genuinely expensive fixture/migration
case at its full lifecycle if more profiling is needed.
