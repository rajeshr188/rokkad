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

Full profiling, independent-shard coverage and observed elapsed-time acceptance
are pending. No production release is part of this work.
