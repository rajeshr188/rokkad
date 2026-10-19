---
status: active
owner: project
updated: 2026-10-19
tags: [release, loans, origination, pledge-book]
---

# Counter-workflow release, 19 October 2026

Release application revision: `17df4ee292d908e2703ee1f8435215100679035f`.
Image: `rokkad:counter-release-20261019-17df4ee292d9`.
Image ID: `sha256:8f808e3b6b1e58d478d68992bb9129bf82b52ab7149f4b492e7d2cb7f8d5cb69`.

The owner authorized publishing, integrating into maintained `main`, and safely
deploying the committed counter-workflow improvements. The isolated release
branch preserves the dirty main checkout and its unrelated WhatsApp/documentation
work. Normal fast-forward integration preserves remote-main history.

## Included behavior

- Clearer routine direct/paper/draft entry and automatic advisory server-calculated
  amounts with explicit calculation/retry states.
- An audited, permission-controlled exception to a loan's lending LTV limit,
  frozen with approval evidence and represented in servicing bundle 9.
- Compact loan-directory rows, filters, balance controls and selection actions
  for closing handoff and collateral-label printing.
- Compact current Form E A4/A3 PDFs retaining every column. Existing permanent
  physical books, issued pages and saved reprints retain their workflow.
- Private temporary background preparation for compact selections above 1,000
  through 10,000 eligible loans; smaller selections remain immediate. The report
  worker is separate from risk monitoring and uses a restricted database role.

The named staff-role/combined-staff-origination extensions remain shelved as
FW-025/FW-026. Existing subscriptions, lending agreements, monitoring policies,
risk snapshot V13 and receive-only WhatsApp settings are preserved. No customer
loan correction, payout, release or message is part of the deployment.

## Accepted rehearsals

The exact image matches all 2,005 runtime source files. Dependencies are unchanged.
Six changed static assets and their hashed deployment paths are checked. The
approved encrypted application-only image recovery completes locally and reloads
the same image on its original server; no customer database/config/media is
downloaded for that check.

Five migrations cover the LTV permission/fields, expand default, servicing profile
and temporary report table. A production-DDL-only empty clone passes upgrade,
reverse, upgrade, restricted startup and model-drift checks. A scoped legacy
portability-function owner/read-grant alignment supports migration and reversal;
the function remains invoker-security. No customer rows are copied.

A history-rich fictional 10,000-loan PDF exceeds a 30-second cold synchronous
request, establishing the need for the agreed background fallback. Final exact
image acceptance uses two ordinary 30-second web workers at 768 MiB and a separate
512-MiB/0.5-CPU report worker. It verifies all 10,000 distinct loan references,
1,631 pages and a 5,658,071-byte PDF. Maximum measured HTTP latency is 1.594 seconds;
peak web/report memory is 364,138,496 / 246,943,744 bytes with no OOM events.
Duplicate preparation POSTs create one request. A terminated running job fails
visibly, cleans its scoped artifact and allows a fresh successful request.
Canonical fictional business/evidence hashes remain unchanged. A normal browser
login confirms automatic preparation-to-download refresh.

Focused checks include 116 broader Form E/storage/registry/subscription cases,
41 compact/report cases, 17 final command/report boundaries and 63 related
recovery/origination/directory regressions. The exact CI command runs all 37 Node
checks. All seven jobs in [exact-source CI run 39260813019](https://github.com/rajeshr188/rokkad/actions/runs/39260813019)
pass on the final application revision. The successful full loan-suite retry
completes all 2,933 tests in 2,079.607 seconds.

The first final-image CI attempt completes all 2,933 loan tests in 2,825.787
seconds, with zero assertion failures and one existing migration-test error:
PostgreSQL autovacuum of `loans_loanchangelog` deadlocks with reversal DDL inside
the fixture transaction. The server log identifies both statements. The entire
loan job is rerun on the same revision without changing or skipping tests;
the six other successful CI jobs remain part of the release gate.
The affected case is
`CollateralCorrectionTests.test_migration_preserves_existing_rows_and_retained_corrections_block_downgrade`.
Follow-up is to isolate its reversal-DDL rehearsal from the long fixture
transaction or establish deterministic lock ordering, preserving production
autovacuum and the downgrade guard.

## Promotion evidence

Remote `main` fast-forwards from `aab8b4d7cdca12e06cce1d97bd706f615bb8ce60`
to the accepted application revision. The dirty local main checkout remains at
its original head, with the same 16 dirty/untracked paths and identical file
hashes. No local reset, stash, branch rewrite or unrelated commit occurs.

Production reopens at **15:11 UTC on 19 October 2026**. Recorded guarded rollout
time is 309.206 seconds, about five minutes. The existing approved encrypted
R2 backup job succeeds before migration and after promotion, including actual
recovery acceptance, remote-download verification and existing retention checks.
Only the approved application-only recovery is downloaded to this computer;
customer database/config/media records remain off this computer.

All five expected migrations apply under the owner-only connection. Web,
monitoring and the independent report worker each match all 2,005 runtime source
files and retain the restricted runtime role. Four pinned scheduled readers use
the same image; all six existing timers resume. The new report worker has no
external port and remains capped at 512 MiB and 0.5 CPU. Existing web/monitoring
commands, environment, resource limits and protected configuration match their
predecessors. The previous image remains available.

Canonical business-row counts/hashes remain identical during the write pause.
Fifteen sampled financial, monitoring-policy and access/grace positions match
before/after migration across three workspaces. Thirty read-only screens,
collection parity, risk snapshot V13, HTTPS and six public hashed assets pass.
Startup errors: zero. Existing agreements, subscriptions and receive-only
WhatsApp settings are preserved. Operator financial posts, production loan
corrections and operator-created messages: zero. The production financial
database is never restored.

The post-release documentation commit records this acceptance; the deployed
application image remains the exact tested revision above. See the
[background report implementation](form-e-background-20261019.md),
[compact layout evidence](form-e-compact-20261019.md) and
[background report decision](../adr/2026-10-19-background-current-form-e-reports.md).
