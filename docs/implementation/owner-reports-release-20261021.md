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
