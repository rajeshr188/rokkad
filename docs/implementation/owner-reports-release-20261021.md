---
status: in-progress
owner: project
updated: 2026-10-21
tags: [release, loans, reports, monitoring, origination]
---

# Owner reports and loan-workflow release, 21 October 2026

The owner authorizes integration, full checks, push and safe production deployment.
The isolated release branch starts at maintained main `25c330ab` and applies only
the three approved Loans checkpoints: `bdc1420f`, `2430c9d5` and `5bbabd37`.
Their unrelated committed WhatsApp ancestors and dirty root checkout are excluded.
The separate ticket-printing PR remains outside this release unless it reaches
main before final integration, in which case combined acceptance must be repeated.

Integration retains all future-work entries, including deferred FW-027/FW-028,
without activating their proposals. Original worktrees and checkpoints remain.

## Release scope and gates

- Unified ordinary preparation, explicit actual-payout confirmation and concise
  entry/review presentation, retaining immutable agreement and financial commands.
- Canonical Portfolio summary, bounded monitoring reads, due-work hints and capped
  failed-assessment retries, preserving currentness, risk V13 and source checks.
- Seven owner decision reports and existing permission-controlled downloads.
- Owner-only additive Loans 0098/0099 migrations. Completed-payout preparations
  prevent destructive downgrade; rollback should retain additive schema.

Require full exact-revision CI, integrated localhost report checks, exact-image
source/static verification, schema-only upgrade/reverse/upgrade and restricted
startup. Apply the established encrypted backup/recovery, coordinated reader
switch, read-only financial/policy/access parity and HTTPS checks. Existing
backup-transfer and encrypted application-recovery approvals retain their scopes;
customer database/config/media must not be downloaded to this computer.

Production preflight confirms all three readers on `17df4ee2`, Loans through 0097,
no restarts and 6.156 GiB available. No production write has occurred at this stage.
Integration, CI, recovery and deployment results will be recorded after completion.

## Production acceptance held; background delivery authorized

The final 95cffc41 source passes all eleven selected CI jobs, including 3,026 Loans
tests, and PR #6 merges it into main. Exact-image recovery, schema-only migration
rehearsal and local HTTP checks pass. Two guarded switch attempts return to the
previous application: the first catches an unstaged backup helper before migration;
the second applies additive 0098/0099 and passes canonical financial hashes,
fifteen financial/policy/access samples and thirty existing-screen checks, but
rejects the full monthly statement's latency before reopening public traffic.
The backup helper is now a pre-maintenance existence/compile check. All three
readers and six timers return to the previous 17df4ee2 application; the compatible
additive schema remains applied. No financial data is restored or corrected.

JCL has 29,477 ordinary loans. Its monthly statement takes 35.666 seconds in the
bounded acceptance container and 37.778 seconds at actual uncapped web CPU
settings, exceeding the existing 30-second limit. Profiling identifies repeated
canonical source validation/materialization, not merely SQL time. A single-pass
month-window optimization shares the previous-month-end/current-month-opening
calculation. Its full result, details and warnings match the baseline exactly for
all three production Workspaces in one read-only repeatable-read snapshot.
Timings vary and remain above the web limit; this does not establish synchronous
capacity. JCL's all-loan summary also takes 71.468 seconds in a later read-only
check. Its broad cash-daybook scope correctly refuses more than 10,000 source
events; that acceptance case must verify the disclosed limit and narrower filters.

The owner chooses background full monthly preparation. Large monthly statements
and the measured slow summary now target the existing report worker with private,
expiring temporary results, a frozen monthly cutoff and a read-only consistent
source transaction. New Loans 0100 adds only the RLS-isolated request/result table.
All 73 targeted report/worker/recovery cases pass. They cover canonical output,
numeric/date serialization, private actor binding, separate export grants, current
access rechecks before publication/download, frozen cutoff, expiry, corrupted
results, idempotency, interrupted/live claims, read-only subscriptions, CSRF,
restricted-role DML and retained-request downgrade protection. Native loan
recovery excludes both temporary report models while keeping its unknown-model
guard. Python quality, boundaries, hygiene and 2,818 current documentation links
pass. The extension still needs exact-image migration/HTTP/worker-resource and
complete CI acceptance before another cutover; no new production release is
claimed.

The b6450d16 application passes exact-image source verification, encrypted local
application recovery/reload and an empty production-schema 0099-to-0100
upgrade/reverse/upgrade rehearsal with restricted startup and no model drift.
Seven authenticated localhost report pages, 21 downloads, six existing entry/
asset checks, the CSRF-protected background request/private-result/three-download
flow and six desktop/mobile preparation/status/result layouts pass.

Read-only production source/serialization probes complete all six full monthly/
summary calculations at the existing report-worker limits (0.5 CPU, 512 MiB).
Monthly times are JCL 136.529, JSK 20.725 and Lakshmi 51.840 seconds; summary times
are 117.382, 21.675 and 54.333 seconds respectively. Peak RSS across the process
is 300,344 KiB (293.3 MiB), with exact typed serialization round trips. These
measurements justify asynchronous delivery, not a synchronous SLA. No customer
rows or individual amounts leave the server.

Full CI catches two registry assertions still expecting 157 models. The added
temporary table correctly makes 158; the tests now also explicitly require its
registry/RLS membership. All five complete registry cases pass with the actual
forced-RLS metadata check retained. Application financial/reporting code is
unchanged by this test correction; complete CI is repeated before promotion.
Migration parity admits only the new model's four ordinary Django permission
definitions and preserves all existing permission and Workspace-grant rows.

The first full CI run finds one failure in the 1,010-case second Loans shard:
an older screen test assumes every report accepts 18 July. Current collateral
coverage intentionally rejects historical dates. Its screen regression now checks
today's supported view and explicitly rejects yesterday, preserving the report's
boundary. The third shard finds four older UI expectations: two previous labels
and two draft-edit submissions without the required revision token. These tests
now follow the current editor while retaining number/identity, stale-review and
special-authority assertions. No application calculation, concurrency, permission
or currentness rule is relaxed. All 155 complete affected screen/report/export,
draft-submission, LTV and older-register cases pass locally. The first CI run
finishes with exactly these five failures; its other suites pass. A fresh full
final-revision CI run precedes release.

See [report verification](owner-operational-reports-20261020.md),
[origination](unified-loan-entry-ui-20261020.md),
[monitoring](monitoring-scheduling-20261020.md) and the
[previous release](counter-workflow-release-20261019.md).
