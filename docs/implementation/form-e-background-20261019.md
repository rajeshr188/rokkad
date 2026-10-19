---
status: in-progress
owner: loans
updated: 2026-10-19
tags: [loans, form-e, reporting, release, performance]
related: [form-e-compact-20261019.md, ../adr/2026-10-19-background-current-form-e-reports.md]
---

# Large current Form E report release gate

The owner authorized publishing, checking, integrating and deploying the counter
workflow improvements. Candidate `9a01e763` was published and its application
image recovered locally and on the original server with exact code/digest checks.
Production has not been promoted. The empty production-schema rehearsal copies
DDL and migration metadata only, not customer rows. It verifies restricted-role
startup, model drift, upgrade/reversal/upgrade and identifies the scoped legacy
portability-function owner/read-grant alignment needed for migration and rollback.

## Actual synchronous HTTP evidence

The recovered candidate ran in isolated Linux containers with fictional data,
two ordinary synchronous Gunicorn workers, their unchanged 30-second timeout,
768 MiB web memory, a 1.4 CPU web cap and a separately capped PostgreSQL 16
container. A basic 10,000-loan cohort completed in about 15.2 seconds; two
concurrent complete requests took about 19.9 and 21.4 seconds. All 10,000 distinct
loan references are present. The output has 848 pages and about 4 MB. Container
peak memory was 472,977,408 bytes, with zero memory-limit/OOM events or worker
failures.

A second 10,000-loan cohort includes original identity/address snapshots for all
loans, 999 three-article loans, 500 loans with six repayments and 100 closure
events. Its cold request exceeded the worker timeout at about 31 seconds. Warm
concurrent requests completed in about 24.5 and 26.3 seconds with 1,631 pages
and about 5.7 MB each. These are fictional capacity fixtures, not customer data
or a guarantee for every possible history. The cold failure fails the reliability
gate despite subsequent warm success. No production or global timeout/JIT setting
was changed to obtain the measurements.

## Implemented fallback, released 19 October

Compact selections through 1,000 eligible loans remain immediate. Larger
selections, through the existing 10,000 bound, use a separate CSRF-protected
preparation POST. The existing preview remains GET-only; old large-download URLs
show the preparation option without creating work. Viewing entries redirects
to ordinary bookmarkable GET filters. The preparation page refreshes while
pending and exposes a verified private download when ready. The Form E page
links the requesting user's three recent unexpired reports.

`PledgeBookReportJob` retains normalized selection parameters, requesting actor,
request UUID, state, private artifact digest and expiry. Migration
`loans.0097_pledge_book_report_job` adds the directly Workspace-owned table,
forced RLS, idempotency/pending bounds and a retained-report downgrade guard.
The RLS and storage-reference registries classify the new table/file explicitly.
No financial, physical-book, existing issue, policy or staff role is amended.

The separate `prepare_pledge_book_reports` command requires explicit Workspace
IDs or explicit `--all-workspaces` admission; the latter enumerates control-plane
IDs and enters an ordinary RLS context for each. One pending report per Workspace
bounds demand. PostgreSQL session advisory claims prevent concurrent workers
rendering the same job and release on process death. An interrupted running job
fails visibly and its exact scoped staging key is cleaned. The worker requires
a direct PostgreSQL connection and rejects owner/bypass-role execution.

Fresh actor activity, Workspace lifecycle and export authority are checked before
and after generation/storage. Included source changes reject the result. Download
requires the same actor's current export authority and verifies scope and SHA-256.
The only reviewed read-only-subscription POST creates temporary export state;
physical-book issuance and loan writes retain their own gates.

Artifacts expire after 24 hours, with a one-hour cleanup grace for ready downloads.
Cleanup derives and validates the exact Workspace/UUID key. A corrupted pointer
is refused rather than read, written or deleted. Unrelated media and permanent
book artifacts are preserved. Request metadata remains after cleanup.

## Verification and release acceptance

The 116-case combined Form E/storage/registry/subscription regression passes.
A subsequent 41-case focused run passes, including real CSRF, restricted-role
artifact creation, active actor/lifecycle changes, read-only exports, corrupted
storage pointers, permission revocation, interruption, live-claim skipping,
expiry, integrity and adversarial cross-Workspace DML. The final 17-case report/command boundary run also passes, including actual retained-report downgrade rejection and explicit command scope validation. Import boundaries,
documentation links, Ruff and whitespace checks pass.

CI additionally caught a direct billing-model import in the new read-only test. It now uses the existing tenancy fixture facade; its two-case follow-up and the tracked import-boundary check pass. This is a test-only correction.

The required formatter also normalizes four touched Python files without additional behavior changes.

The full original loan job completed all 2,914 tests in about 52 minutes of test
execution (almost 58 minutes including setup), finding four failures and one
error missed by focused labels. The fixes retain the current entry/edit copy,
initialize the new LTV field in its unsupported-profile fixture, distinguish an
echoed search chip from a foreign loan result, and restore the existing translated
More filters label. Related checks also required explicit temporary-model
classification outside native recovery's canonical inventory. Permanent evidence
and the canonical archive schema remain covered; unknown models still fail closed.
The 63-case related recovery/origination/directory run passes, including those
five cases and the classification boundary. Two touched test files receive their
required formatter normalization.

Only the Loans CI job receives a 90-minute limit after the measured near-58-minute
job, retaining every test. The production 30-second web limit is unchanged.

All seven final-source CI jobs pass, including all 2,933 loan tests on retry.
The sole first-attempt error is a confirmed autovacuum/reversal-DDL deadlock in
an existing migration test; no application source changes or test skips are used
for the successful retry. Exact image/static/recovery, the fifth migration and
the bounded independent report worker are accepted. A history-rich fictional
10,000-loan report contains every reference in 1,631 pages (5,658,071 bytes).
Maximum measured HTTP latency is 1.594 seconds. Peak web/report memory is
364,138,496 / 246,943,744 bytes, with zero OOM events. Duplicate real-CSRF requests
produce one job; a terminated worker fails and cleans the interrupted request,
then a fresh request completes. Fictional business/evidence hashes are unchanged.
Normal browser login confirms automatic preparation-to-download refresh.

The exact application revision is integrated into remote `main` and deployed on
19 October at 15:11 UTC. Pre/post encrypted backups, 30 read-only screens in three
workspaces, all matching readers, HTTPS/static assets and paused financial/policy
parity pass. The dirty main checkout is preserved. Risk monitoring scheduling
and resource settings remain unchanged. See the
[release record](counter-workflow-release-20261019.md) for the image, schema,
recovery and production verification evidence.
