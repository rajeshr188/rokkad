---
status: verified-local
owner: loans
updated: 2026-10-21
tags: [dashboard, reports, performance]
---

# Dashboard and report read performance

The owner authorizes the recommended measurement-first improvements. Work is
isolated on `work/read-performance-20261021` from maintained main `5b9d5ac6`.
Unrelated root WhatsApp/privacy work and the separate printing PR remain intact.
The owner authorizes committing this verified slice locally. The work includes
read-only production diagnosis; no push or deployment occurs.

## Baseline and measurement boundary

A separate process uses the exact deployed `c1ae606e` application and restricted
NOSUPERUSER/NOBYPASSRLS role, read-only volume mounts and a repeatable-read,
read-only database transaction. Statement timeout is 12 seconds; diagnostic
processes have an overall timeout. No customer records or individual amounts
leave the server. Only aggregate counts/timings, function profiles and equality
hashes are returned. The diagnostic process uses the web's uncapped CPU setting
and 768 MiB memory limit; it is not an HTTP, concurrency or browser benchmark.

Fresh baseline:

| Workspace | Active / closed loans | Overview seconds / queries | Queues seconds / queries |
| --- | --- | --- | --- |
| JCL | 2,778 / 26,714 | 6.694 / 2,396 | 2.024 / 13 |
| JSK | 1,634 / 3,999 | 4.754 / 2,193 | 1.354 / 13 |
| Lakshmi | 2,420 / 9,145 | 5.423 / 2,103 | 3.628 / 13 |

Daily activity takes 0.008–0.009 seconds and three queries. It is not the measured
bottleneck. Separate cProfile runs add significant overhead and are used for
attribution only. Overview's `to_attr` event collection is invisible to the
opening-correction reader's ordinary relation-cache check, producing individual
queries. Corrected openings also need loaded `workspace_id` and `created_by_id`.
Native monthly tranches build repayment/closure QuerySets even when a loaded
evidence bundle subsequently replaces them; query counts alone miss that cost.

An initial same-snapshot comparison with the relation fix, equivalent compiled
control-character validation and removal of unused QuerySet construction gives:

| Workspace | Overview before → after | Queries before → after | Queues before → after |
| --- | --- | --- | --- |
| JCL | 7.623 → 3.346 s | 2,396 → 19 | 2.213 → 1.461 s |
| JSK | 5.367 → 3.142 s | 2,193 → 14 | 1.158 → 1.232 s |
| Lakshmi | 5.663 → 2.937 s | 2,103 → 17 | 3.497 → 1.678 s |

Every queue ID/date/amount/note and complete overview result matches within the
same source snapshot. Single-probe durations vary with host load and warming;
these establish elimination of repeated work, not a latency SLA.

A separate saved-health EXPLAIN probe has no JIT block and costs below the JIT
threshold. Disabling JIT only in the diagnostic transaction produces variable
times, not a consistent improvement. No application/database setting changes.

## Implementation and acceptance

- Overview reuses the complete ordinary event relation cache in bounded batches;
  today's fold still excludes future financial rows and validates corrections.
- Opening text validation uses an equivalent ASCII-control regex, retaining
  nonblank, type, length and Unicode behavior.
- Monthly statements validate one loan's opening once per operation and reuse
  it across adjacent reporting dates through the canonical balance calculation.
- Tranche readers build ORM queries only when loaded evidence is unavailable.
- Saved-health grouping shares the existing eligibility predicates in one SQL
  statement; bounded groups preserve exact numeric sums and incomplete states.

The final same-snapshot dashboard comparison preserves complete overview output
and every queue ID/date/amount/note:

| Workspace | Overview before → after | Queries before → after | Queues before → after |
| --- | --- | --- | --- |
| JCL | 9.309 → 3.972 s | 2,396 → 19 | 3.545 → 1.853 s |
| JSK | 5.021 → 1.768 s | 2,193 → 14 | 1.406 → 1.500 s |
| Lakshmi | 5.292 → 1.965 s | 2,100 → 17 | 3.341 → 1.702 s |

Normal business activity changes cohorts between probes; each comparison uses
one consistent source snapshot. Baseline/candidate durations are observations,
not an unconditional improvement claim for every section or workload.

A separate final-source process mounts only the six runtime changes read-only
over the deployed image. All six source hashes match the local files. Three
samples per section produce these selector medians:

| Workspace | Overview | Queues | Saved health |
| --- | --- | --- | --- |
| JCL | 2.952 s | 2.897 s | 0.733 s |
| JSK | 1.873 s | 1.056 s | 0.480 s |
| Lakshmi | 1.986 s | 1.728 s | 0.631 s |

JCL's final overview ranges from 2.171–3.872 seconds (1.165–1.961 process-CPU
seconds, 1.007–1.848 SQL-execute seconds); queues range from 2.318–2.920 seconds.
Earlier first samples are much slower, including a 9.507-second overview with
2.156 process-CPU seconds and 4.706 SQL-execute seconds. Retain cold and variable
results rather than selecting the fastest warm sample. The two-second target is
not met reliably in JCL, and concurrent/request-level capacity remains unproven.

Full monthly output, details and warnings also match in a separate repeatable-read
comparison:

| Workspace | Baseline → candidate | Queries before → after |
| --- | --- | --- |
| JCL | 91.265 → 76.620 s | 308 → 308 |
| JSK | 16.595 → 11.490 s | 69 → 69 |
| Lakshmi | 44.229 → 52.566 s | 134 → 133 |

Some dashboard diagnostic work overlaps that comparison, so it establishes exact
output parity and bounded memory, not an isolated speedup for every Workspace.
Peak process RSS is 300,720 KiB (293.7 MiB). Historical cohort loading remains
expensive and all large statements keep the background-delivery boundary. The
subsequent input change only freezes the original loan/Workspace IDs for rebinding
rejection; it does not alter dated arithmetic or source selection.

All 293 broader servicing/report-worker tests pass in 503.473 seconds. The final
85 focused tests pass in 20.941 seconds, including the three later identity/JSON
cases (296 distinct cases across the two runs). Coverage includes canonical
balance/settlement parity, restricted-role isolation, corrected checkpoint actor
fields, malformed/future evidence, unknown earlier history, date-specific errors,
worker expiry/access/recovery and fixed query budgets. The broader unittest log
ends in OK; its Windows terminal wrapper initially cannot print a security-alert
emoji. The wrapper is corrected without product changes and the final focused
command exits successfully. No test databases run concurrently.

Ruff, direct Black API checks, supported-app boundaries, repository hygiene and
documentation links pass. Black also formats the touched older Python files,
especially `opening_validation.py`; that mechanical diff does not represent
additional financial rules. No model, migration, policy, permission or UI change
is required. Implementation follows the
[read-reuse decision](../adr/2026-10-21-bounded-financial-read-reuse.md).

## Performance discipline and next gate

The regression suite protects bounded query growth using imported and corrected fixtures, not just
ordinary disbursals. Modern monthly queue query bounds remain 13; health remains
one SQL statement and at most 256 status/Boolean groups. Overview database reads
grow with batches rather than imported loan count; valid identity-correction
chains can still require their canonical review reads.

The operational target for representative current portfolios is a repeated
selector median below two seconds per financial section, while initial dashboard
navigation stays independent. This is an investigation target, not a claimed
production SLA. Record SQL execution separately from ORM/JSON/Python time and
validate exact outputs before accepting any timing improvement.

This completes the narrow measurement/read-reuse slice, not the whole read-side
programme. [FW-030](../plans/future-work.md#fw-030-dashboardreport-read-efficiency)
retains the remaining request/concurrency measurements and conditional projection
work. Counter work still folds all current obligations before slicing its display;
this release does not claim database pagination of canonical due queues.

Larger statements/summary jobs retain their existing worker/resource/expiry
boundary. A persistent balance or due-queue projection is conditional on residual
measured need; it is not implemented or implicitly supplied by report output.
Any subsequent projection must be rebuildable and source-versioned, invalidate
on source corrections/reversals/backdating and date changes, preserve unavailable
evidence, and pass restricted-role isolation plus canonical reconciliation.

Private diagnostic helpers/results remain ignored under
`.tmp/read-performance-20261021`; server evidence stays in the matching private
deployment-root directory. No financial posting, customer correction, migration,
new worker, notification or production process replacement is performed.
