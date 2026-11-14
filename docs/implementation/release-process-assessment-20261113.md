---
status: assessed
owner: project
updated: 2026-11-13
tags: [development, deployment, production, operations, review]
related: [development-workflow.md, production-capacity-review-20261113.md, ../plans/lean-development-production-20261113.md]
---

# Development and production procedure assessment

Rokkad has strong correctness and recovery safeguards, but its release procedure
still depends on substantial manual work and retains too much operational residue
on production. Keep the existing Django, Docker Compose, PostgreSQL and systemd
approach. The highest-value improvements are capacity recovery, one tested release
artifact, repeatable deployment configuration, enforced integration checks where
available, and inexpensive operational alerts.

The [future procedure and implementation sequence](../plans/lean-development-production-20261113.md)
turn these findings into bounded work. This assessment changes documentation only.

## Evidence and limits

Reviewed local source at `22bf77a2`, Dockerfile/Compose/startup settings, the complete
CI workflow, contribution/testing guidance, backup ADR and operational records,
the proposed October development workflow, and the November release records.
Existing uncommitted work is preserved.

Fresh read-only GitHub API checks on 13 November establish:

- [main](https://api.github.com/repos/rajeshr188/rokkad/branches/main) is
  `22bf77a2a74f19678ac2bfae3cb5eed896bbc922`, with `protected: false` and ordinary
  required-status enforcement off.
- The rulesets endpoint returns HTTP 403 with an instruction to upgrade to Pro
  or make the repository public. This establishes a feature/plan limitation,
  not an empty successfully inspected ruleset list. Keep the repository private.
- [Main CI 42451930545](https://github.com/rajeshr188/rokkad/actions/runs/42451930545)
  succeeded: eleven successful jobs and the correctly skipped docs-only job.
  It took 26 minutes 26 seconds from run creation to final update. The longest
  Loans shard took 26:03, another 19:30; portability took 22:36. The artifact API
  returns an empty list. This run was not restarted for this assessment.
- Listing workflows through the connector was unsupported. The checked-out
  `.github/workflows/` contains one workflow; that is the scope of the workflow audit.

Server figures come from the existing [13 November read-only capacity snapshot](production-capacity-review-20261113.md),
not a new SSH inspection during this task. That snapshot records HTTPS 200 and
backup-service success at 05:01 UTC, but no fresh remote-object hash or restore.
Actual host overrides, firewall/OS patch state, deployed log rotation, alert
coverage, media recovery coverage and current database patch version remain
verification items. Missing tracked settings do not prove missing host controls.

## Current path

1. Work is developed in task branches/worktrees, with focused local checks and
   owner browser review. Numerous preserved worktrees and local documentation
   coexist; source, local preview and deployed state require explicit identification.
2. Pull requests run Linux CI with Python 3.14, PostgreSQL 16, pinned Python
   requirements, fresh migrations, restricted-role checks, business suites and
   three complete Loans shards. The conservative docs-only path avoids DB suites.
3. Main is integrated separately from production. CI builds a disposable smoke
   image but does not publish/preserve it or set its revision build argument.
4. A release candidate is built separately from committed source. Operators bind
   source hashes, installed packages, archive hashes and host image identity;
   collect release-specific static assets; rehearse recovery and read-only business
   acceptance; prepare host reader/timer bindings; then present deployment scope.
5. After release authorization, encrypted image/configuration preservation and
   pre/post backups accompany a coordinated maintenance switch of web, monitoring,
   reports and scheduled readers. The old image/static assets remain available.
6. Dated prose and private receipts record acceptance. Cleanup is separately scoped
   to preserve recovery evidence. On 5 November, maintenance lasted 354 seconds.

Sources: [development workflow](development-workflow.md),
[CI](../../.github/workflows/workspace-checks.yml),
[preparation](release-preparation-20261102.md),
[completed deployment](integrated-release-deployment-20261105.md).

## Comparison with recommended practice

Priorities: P0 before reducing capacity or staging substantial new artifacts;
P1 in the next process-improvement slices; P2 after the path is repeatable.

| Area | Observed position and consequence | Lean improvement | Priority |
| --- | --- | --- | --- |
| Correctness and tenant isolation | Strong: owner-only migrations, restricted runtime, forced RLS checks, financial/replay tests and retained evidence | Preserve these gates and run them against the candidate; do not trade them for faster releases | Keep |
| Capacity | Snapshot: 67 GiB used on 79 GiB, 7.6 GiB free; 15 lifetime web cgroup OOM kills at a 768 MiB cap; heavy swap use | Verify safe archival candidates, recover space, correlate new OOM increments with routes/jobs and measure peaks before tuning | P0 |
| Production separation | Later endpoint tracing confirms the rehearsal-named PostgreSQL/proxy are live; 26 old database copies share that cluster | Preserve both services/volume; review individual copies and exact recovery holds before archival/retirement | P0 |
| Integration enforcement | CI passes, but main is unprotected; the October workflow is still proposed | Require aggregate `CI result` and PRs where the private-repo plan supports enforcement; otherwise record the procedural fallback honestly | P1 |
| Artifact promotion | CI discards its image; later candidates need separate build/source/host identity proofs; historical local/host IDs differed | Build a clean main release image once outside production, record OCI identity and verify that artifact through rehearsal/promotion | P1 |
| Configuration and reader coverage | Tracked production Compose describes web/migrate/monitoring; release records also coordinate reports, multiple mail readers and sender pins | Version sanitized definitions for every actual reader/unit/helper and record their hashes in one release manifest; keep secrets external | P1 |
| Cutover automation | Careful but manually assembled configuration, parity, backup, switch and rollback steps | Small fail-closed preflight/deploy/verify helpers, one host deployment lock, explicit compatibility decision and structured receipt | P1 |
| Health and alerting | Runtime/schema startup checks exist; no recurring healthcheck in tracked production Compose; backup diagnostic was installed as manual-only | Add cheap process/readiness checks, external availability plus backup/disk/OOM/worker-freshness alerts; audit existing mail heartbeat before reusing its pattern | P1 |
| Retention | 129 images, 21.56 GB Docker image accounting, about 4 GiB journal; historical recovery holds explain part of accumulation | Protected inventory and verified off-host release archives; bounded ordinary logs and named expiry decisions; preserve uncovered backups | P1 |
| Supply chain | Digest-pinned Python base, exact runtime/dev locks, non-root multistage build and contents-read CI already help; Actions use moving major tags; no advisory scan step in checked workflow | Workflow dependency lockfile where supported, otherwise verified full SHAs; scheduled/dependency-change Python and image advisory scans with reviewed dispositions | P1 |
| CI efficiency | Complete class-preserving Loans shards and docs-only selection already save work; latest shards differ materially in elapsed time | Refresh advisory weights only after repeat evidence; run focused checks locally and full hosted gates once per final source; preserve discovery completeness | P2 |
| Recovery objective | Encrypted hourly off-host dumps, downloaded-byte verification, independent key custody and isolated restores are documented | Agree maximum data loss/recovery time and schedule restore drills; measure against those objectives before considering PITR | P1 |
| Documentation | Valuable evidence is spread across dated notes, and historical approval/waiting sections coexist | One concise current procedure and machine-readable release receipt, with dated records retained as evidence | P1 |

The existing 8 GiB disk warning, 5 GiB stop and publication working-space formula
remain authoritative. Docker's reclaimable figure is not a deletion list or a
promise of physical space savings: layers and historical recovery references matter.

## Immediate next-release issue: migration compatibility

The deployed release record identifies source `ce1c552c` / integrated `f5c09a1b`
and host image `0556cb6cec01`. Current main includes these later migrations:

- [accounts 0004](../../accounts/migrations/0004_remove_userprofile_ui_density.py)
  removes the profile density constraint and column. The previous binary may
  still query that column. Retaining its image alone does not establish rollback.
- [orgs 0014](../../apps/orgs/migrations/0014_company_simple_loan_workflow_default.py)
  changes eligible Workspace workflow defaults and writes audit rows. Its data
  reverse is a no-op; reverse migration does not restore original selections.

Therefore the next promotion is a schema/data release, unlike the no-migration
5 November switch. Read the actual production migration plan and rehearse upgrade
and recovery with the chosen image. Treat forward recovery as the default until
a tested alternative exists. Prefer a separately tested compatibility image if
old-schema/new-schema operation is needed; do not rewrite already shared migration
history casually. Preserve original configuration/audit facts. Never restore a
pre-release database over subsequent customer writes as an automatic rollback.

## Smallest suitable production footprint

Retain one TLS proxy, the existing production database, one web service, the
existing bounded monitoring worker, and the accepted report/timer jobs. Run costly
report work with measured concurrency, retaining durable job behavior. Use one
application image for compatible readers and release-specific collected static
assets. Build, test, browser-render and restore-rehearse elsewhere. A short
coordinated maintenance window is a reasonable default on this small host.

A small registry can simplify image transport later; the existing encrypted OCI
archive path can first provide immutable promotion without another service. Keep
an independently recoverable image and encrypted configuration beyond registry
or CI retention. Do not install CI runners or leave full rehearsal environments
on production. Additional orchestration or a new task queue has no demonstrated
need in this assessment.

The 1 GiB target is not supported by current evidence. First explain OOM events,
remove separately approved residue, then measure the full accepted workload on a
candidate host. CPU count alone cannot determine Gunicorn workers or DB memory.
Check memory, swap, connections and request latency during overlapping backup,
report and daily monitoring work. Resource caps bound damage but can also kill
workers; a zero container restart count does not negate cgroup OOM kills.

## External guidance used

These are primary-source references checked on 13 November. The recommendations
above adapt them to Rokkad; they do not assert that a vendor requires this exact
workflow, sizing or retention policy.

- [Django 6.1 deployment checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/):
  deployed settings checks, HTTPS/secrets, static/media handling, backups and
  operational error reporting. Existing `prod_r2` enables HTTPS/secure cookies;
  commented lines in `prod.py` alone are not evidence of an insecure deployment.
- [Docker Compose production](https://docs.docker.com/compose/how-tos/production/):
  supports a single-server production setup with production-specific definitions.
- [Docker image digests](https://docs.docker.com/dhi/explore/security-concepts/digests/):
  immutable artifact references; tags alone can move.
- [Docker resource constraints](https://docs.docker.com/engine/containers/resource_constraints/):
  measure requirements, provide adequate capacity, and bound resource use.
- [Docker logging](https://docs.docker.com/engine/logging/configure/):
  default json-file logging has no rotation; local logging rotates. Host logging
  configuration must be inspected before concluding production has that default.
- [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use)
  and [workflow lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles):
  least privilege and dependency locking; full-SHA pinning is the fallback.
- [GitHub deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments):
  private-repository availability depends on plan; Pro alone does not provide
  every required-reviewer deployment protection available to public repositories.
- [PostgreSQL 16 backup approaches](https://www.postgresql.org/docs/16/backup.html):
  logical dumps, filesystem backups and continuous archiving have different
  tradeoffs. Hourly dumps cannot promise recovery of every committed transaction.

## Assessment completion

Completed source/document inspection, read-only GitHub verification and primary
guidance comparison. No deployment, production mutation, cleanup, provider call,
plan purchase, protection change or capacity test was performed. The linked plan
is ready to implement in small slices; its automation and targets are proposed,
not already installed controls.

Documentation validation passed: 3,235 local links in 944 documentation files,
all 26 preserved originals and associated reading copies, and scoped tracked-file
whitespace checks. Application tests were not rerun for this documentation change.
