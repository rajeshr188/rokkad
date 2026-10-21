---
status: accepted
owner: loans
updated: 2026-10-21
tags: [loans, reports, workers, performance]
related: [2026-10-20-owner-operational-reports.md, 2026-10-19-background-current-form-e-reports.md]
---

# Prepare large monthly statements and portfolio summaries in the report worker

Production acceptance found that JCL's 29,477 ordinary loans exceed the existing
30-second web limit for a full monthly statement and portfolio summary. Sharing
the previous-month-end/current-month-opening calculation preserves exact source
parity but does not establish reliable synchronous capacity. The owner explicitly
chooses background preparation of the full monthly statement. Use the same
delivery boundary for the measured slow portfolio summary.

Keep selections through 1,000 ordinary loans immediate. Above that bound, a cheap
scope probe presents a CSRF-protected Prepare report action; GET never enqueues
work or calculates the full statement. Use the existing independent restricted
report command/process, without a new queue framework, pool, monitoring workload
or increased global web timeout. Each round processes at most one summary request
and one existing Form E request per explicitly selected Workspace, sequentially.

Add one narrow Loans-owned LoanReportJob table, with direct Workspace ownership,
forced RLS and registry coverage. It contains only temporary request metadata and
a small serialized summary, separate from Form E PDFs and permanent book evidence.
Allow one pending summary per Workspace, with actor/request UUID idempotency.
Reject owner/superuser database connections for processing. Session advisory claims
skip live processing and release on process death; a subsequent pass fails an
interrupted request rather than retrying it indefinitely.

Freeze the selected calendar month's end/cutoff when requesting, so a worker
crossing midnight cannot extend its reporting period. Calculate canonical source
readers inside one repeatable-read, read-only transaction. Publish in a separate
short transaction after rechecking the active requesting actor, Workspace access
and current lifecycle/commercial read policy. Retain unavailable-evidence warnings
and all-loan scope. Do not skip closed-source validation to improve timings.

Results are private to the requesting actor. Screens require data.view; downloads
additionally require report.export. Encode Decimal/date values explicitly, verify
a result checksum and reuse the exact prepared monthly result for CSV/XLSX/PDF,
preserving numeric amounts. Label records at preparation time, selected dates and
expiry; later activity requires a fresh preparation. Results expire after 24 hours
and the worker clears only the expired request's payload/checksum. No customer
files are created by this summary workflow.

These results never become an input to balances, repayments, corrections or risk.
Native loan recovery explicitly excludes this transient model while retaining its
unknown-model guard; ordinary full database backup retains its separate coverage.
Schema reversal refuses retained requests. Application rollback can retain the
additive table; compatible processing/expiry cleanup must resume before removing
it. Existing permanent Form E and all other export bounds remain unchanged.
