---
status: active
owner: project
updated: 2026-10-20
tags: [ci, testing, performance]
---

# Measured CI improvements

The owner authorizes fixing the migration-test deadlock, profiling individual
loan tests, balancing independent CI jobs and lighter documentation-only checks.
The work uses an isolated checkout from maintained `main`. Production and the
dirty main checkout remain separate from this CI task.

## Measured baseline

[Release CI 39260813019](https://github.com/rajeshr188/rokkad/actions/runs/39260813019)
has seven parallel jobs. Its successful retry measures:

| Job | Elapsed |
| --- | --- |
| Python quality | 14 s |
| Foundation/image | 4 m 45 s |
| Rates | 5 m 45 s |
| Boundaries | 6 m |
| Billing | 10 m 13 s |
| Portability/WhatsApp | 13 m 41 s |
| Loans | 38 m 37 s |

The 2,933 loan tests take 2,079.607 seconds of execution, within a 2,171-second
test step. Dependencies take 13 seconds; owner-role/schema preparation takes 99
seconds. The earlier attempt completes all tests in 2,825.787 seconds but has
one migration-test deadlock, requiring the full loan-job retry. The 90-minute
loan job limit is an upper bound, not measured runtime.

## Reversal-DDL fixture

`CollateralCorrectionMigrationTests` keeps the existing forward/reverse row
preservation and retained-correction downgrade rejection assertions. It acquires
exclusive locks on the two tables whose triggers/indexes the rehearsal changes
before creating uncommitted fixture rows. This removes the lock-upgrade cycle
with autovacuum. Ordinary correction tests retain their usual fixture and locks.
Application migrations, production autovacuum, correction guards and restricted
adversarial DML remain unchanged. Pinned Black also normalizes the touched test
module; those formatting changes do not change application behavior.

## Profiling and acceptance

An initial complete run uses ordinary Django `--timing --durations=0` with verbose
test IDs. Those measurements will determine the loan split. Each split must have
its own PostgreSQL service/database, preserve all discovered test occurrences
and retain owner/runtime role checks and migrations. Timing data must never
select which tests are omitted.

Documentation-only selection must use a narrow safe allowlist, fail closed for
unknown paths or unavailable comparison history, and retain documentation/link/
archive checks. Manual release verification must always run full CI.

Observed independent-job elapsed-time and real documentation-path acceptance
are pending. No production release is part of this work.

## Whole-class partition and coverage audit

Read-only discovery finds the same 2,933 tests in 345 classes. Raw per-file
discovery initially overcounts cases imported into several modules; the audit
rejects it. The implementation starts with the actual whole-package Django suite
after Django's own deduplication and assigns each entire class once. It reloads
the complete class-label set and every proposed shard through ordinary Django
discovery, requiring exact test-ID occurrence counts. Class fixtures remain
within one process. Every CI shard repeats this audit before creating its fresh
test database. Missing, duplicated or undiscoverable cases fail the job.

Timing weights affect assignment only. New classes receive a per-test estimate
and are included automatically; unknown weights cannot omit tests. Three separate
GitHub jobs each retain owner-only migrations, restricted-runtime startup checks
and their own PostgreSQL service. This adds some database setup work while
reducing the longest sequential test run; elapsed time still needs measurement.

## Conservative documentation path

The lightweight path accepts only Markdown under `docs/implementation/`,
`docs/plans/` or `docs/archive/`, plus README, CONTRIBUTING, Status and Agent Memory.
Code, tests, dependencies, workflow files, application contracts, domain and
architecture documents, binary inputs and unknown paths retain full checks.
Manual dispatch always selects full checks. Missing history, invalid comparison
SHAs and empty diffs also select full checks. Renames are inspected as deletion
plus addition, so moving executable code into a prose path cannot hide it.

The lightweight job checks current links, preserved-document hashes, repository
hygiene and CI-selection/shard guard tests without PostgreSQL or application
dependency installation. Python quality remains active. A final CI result
requires success for every selected path and fails for unexpected skips or
failures. Existing GitHub protection settings are not changed.

## Local verification so far

All 21 collateral correction/recovery cases pass in 66.387 seconds. The dedicated
DDL case also passes with native exit-code capture (one test, 2.438 seconds).
The real three-way discovery/reload audit preserves all 2,933 cases. Before timing
weights, its test-count-only partition is 978 / 978 / 977; those counts do not
claim measured runtime balance. Sixteen pure CI/hygiene boundary tests pass,
including deterministic assignment across independent Python hash seeds. Twelve
scenarios execute the exact final workflow shell gate and reject failed,
cancelled or unexpectedly skipped required jobs. The full prose path passes
with Python site-packages disabled, proving it needs no application dependency
installation or database.

## Complete measured profile

[Profiling run 39303897771](https://github.com/rajeshr188/rokkad/actions/runs/39303897771)
passes all seven jobs on `1b10c47b4c8a8d82334aee16b470a391eaf1c1bc`.
All 2,933 tests pass, including the relocated reversal-DDL case. Execution takes
3,015.839 seconds; the recorded per-test durations cover 2,886.885 seconds, with
the remainder including class-level setup/teardown and runner overhead. The
recorded test-ID occurrence counts match actual Django discovery exactly.

The committed advisory profile contains all 345 class costs and this run/revision
provenance. Longest-first assignment yields 933 / 1,020 / 980 cases with estimated
test costs 962.303 / 962.302 / 962.302 seconds. Unequal case counts are deliberate:
measured work is balanced while each class remains intact. New classes use a
deterministic per-test estimate. Each job verifies coverage independently before
running. These are estimates; actual GitHub elapsed times remain the acceptance
measurement and include fresh schema/database setup.

The most expensive classes cover risk evidence database guards (191.917 seconds),
numbering concurrency (100.168 seconds) and monitoring migration/valuation guards
(roughly 94–96 seconds each). The split retains these real database checks.
