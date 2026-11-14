---
status: proposed
owner: project
updated: 2026-11-13
tags: [development, deployment, production, operations, plan]
related: [../implementation/release-process-assessment-20261113.md, ../implementation/development-workflow.md, active.md]
---

# Lean development and production procedure

Use small task branches, focused local validation, complete hosted integration
checks, one frozen release artifact, an isolated rehearsal and a short coordinated
production switch. Production should spend its resources serving customers and
running accepted background work. Build/test/rehearsal artifacts belong elsewhere.

This is the recommended future procedure following the
[13 November assessment](../implementation/release-process-assessment-20261113.md).
It refines the existing [development workflow proposal](../implementation/development-workflow.md).
It does not install automation, adopt repository settings, authorize deletion or
deploy current main. Existing domain, recovery and release-authorization contracts
continue to apply. No new application architecture is selected here.

The first LP-01 actions have since been approved and completed: the daily
inventory reader is isolated from the web container, and four verified local
recovery archive duplicates were expired. See the
[execution and acceptance record](../implementation/production-oom-and-cleanup-assessment-20261113.md).
Other cleanup, sizing and general automation remain separate work.

## Normal development path

1. Read Memory, Status and applicable domain/contracts. Identify the integration
   revision, production revision and observable acceptance criteria. Check existing
   worktrees before creating a clean task branch; use a separate worktree when
   needed, with its own disposable test DB and review port.
2. Implement one coherent change using existing Django patterns. Keep dependency
   upgrades and broad cleanup separate. Update the appropriate docs with the code.
3. Run focused local tests and relevant quality/browser checks. Financial,
   permission, lifecycle, migration and RLS changes retain their meaningful boundary
   tests. Do not run every suite repeatedly on slow local storage when hosted CI
   is the complete gate. Never test against ordinary business databases.
4. Open a scoped PR. Record behavior, checks, migrations, compatibility/recovery
   implications and relevant UI acceptance. Run the existing complete hosted
   selection at the final code revision. Keep conservative docs-only selection.
5. Review and merge only with a passing aggregate `CI result` on the applicable
   revision/base. Verify the merged source's checks before selecting it for release.
   Mark work **implemented**, **integrated** and **deployed** separately.

Use main as the integration branch and explicit commits as release sources. Retire
completed worktrees only after recovery checkpoints and ignored/untracked/process
inspection. Historical experiments remain preserved. Keep main deployable in small
slices, without requiring a new branching framework.

## Release classes and proportional checks

| Class | Minimum additional preparation | Recovery position |
| --- | --- | --- |
| Ordinary code/UI | Passing source CI, exact-image startup/dependency/static checks, affected synthetic journeys and production read-only smoke | Previous compatible image/config/static assets, tested against the unchanged schema and write contract |
| Schema/data/financial contract | All ordinary checks plus fresh schema, representative isolated upgrade, role/RLS checks, data/evidence invariants, lock/runtime estimate and explicit recovery rehearsal | Expand/contract when practical; otherwise controlled maintenance and a tested compatible recovery image or forward fix |
| Runtime dependency/base/host configuration | Clean install, advisories, Linux candidate startup and affected consumers; host changes need staged configuration and reboot/restart recovery where applicable | Independently recoverable previous compatible image/configuration; DB-version changes require their own recovery plan |
| Urgent production hotfix | Branch from the deployed source, bounded regression/boundary checks and exact-image verification; document any justified test reduction | Reconcile into main and active candidates after the authorized release |

Every release still verifies current backup/recovery compatibility, including the
existing acceptance renewal required when the image/key changes. Reuse dated proofs
only for unchanged components whose validity is demonstrated. A schema/data change
requires broader acceptance than an unchanged read-only template. Preserve current
deep release checks until an adopted replacement proves equivalent coverage.

The 13 November release included `accounts.0004` and `orgs.0014`; its
[completed cutover](../implementation/origination-production-cutover-20261113.md)
and [compatible recovery rehearsal](../implementation/origination-upgrade-recovery-rehearsal-20261113.md)
supersede the original next-release warning. Column removal and a no-op reverse
data migration mean that the 5 November rollback recipe cannot be copied unchanged.
Future releases must reassess compatibility against their own migration/write contract.

## Standard release sequence

1. **Freeze scope.** Choose the full main commit, included PRs and release class.
   Require its complete successful hosted gates. If source changes, create a new
   candidate. A source-only test result never proves a separately built artifact.
2. **Build outside production.** Build from clean committed source with
   `ROKKAD_REVISION` set. Produce one platform-specific OCI image and a safe release
   manifest. Keep its image/config/manifest digests distinct from archive-file
   hashes and engine-local IDs. Promote the same verified bytes.
3. **Verify the image.** Check installed pins, restricted-role startup, owner-role
   rejection, selected meaningful business tests and manifest static collection.
   Generate static assets once into a release-specific volume using that image;
   bind its content hash to the release and reuse it through promotion. Use dummy
   build/CI configuration, never production secrets inside the image.
4. **Rehearse away from production.** Exercise affected synthetic journeys,
   desktop/mobile UI where changed, and the real upgrade/recovery path when needed.
   An authorized production-copy restore stays isolated with outbound effects
   blocked. Record compatible image/schema/config and actual restore duration.
5. **Prepare the concrete switch.** Render all web, monitoring, reports, timer and
   sender bindings from versioned non-secret definitions. Prepare rollback inputs,
   stop/reopen criteria and recovery-image compatibility. Confirm backups,
   encrypted image/config custody, retained static assets and sufficient staging
   space. Finish this before the existing release-approval decision.
6. **Authorize the reviewed release.** Present commit/artifact identity, changes,
   migrations, estimated maintenance, backup/recovery plan and known limitations.
   Keep deployment separate from live financial repairs or provider activation.
   This is the existing final production decision, not repeated permission to
   perform routine implementation/preparation.
7. **Lock and preflight.** Take one host deployment lock. Reconfirm expected live
   identity, disk/publication reserve, backup health, schema and compatible readers;
   detect configuration drift. Abort before modifying anything if a prerequisite
   fails. Use one deployment at a time; do not cancel an in-progress cutover when
   a newer commit arrives.
8. **Quiesce writers.** Enter maintenance and drain requests. Pause/drain the
   affected background writers and timer launches, including any already-running
   jobs; account explicitly for inbound callbacks. Preserve provider retry/replay
   semantics. Verify the current backup, and for a recovery plan that requires a
   final pre-change point, complete that point after writers are quiesced and
   before migration. Do not rely on a moving-database snapshot for exact parity.
9. **Migrate once if required.** Use only the owner-only migration service and
   `python manage.py migrate --settings django_project.settings.migration --noinput`.
   Apply bounded lock/statement behavior according to the rehearsed operation.
   Record applied migrations; keep owner credentials out of all runtime readers.
10. **Switch and verify.** Start all required compatible readers with the selected
    image/config/static bindings. Verify identity, role/RLS, schema, readiness,
    public HTTPS/static assets, worker/report progress and affected read-only
    owner/staff journeys. Apply release-class data/evidence comparisons. Keep
    maintenance if acceptance fails. Do not trigger live money/messages as smoke tests.
11. **Reopen and observe.** Resume the original authorized schedules/scopes and
    customer access only after acceptance. Preserve disabled gates, expired windows,
    recipients and provider identities. Complete and verify the post-release
    operational backup. Observe errors, latency, OOM counters, backlog and backup
    health; a failed post-backup is an operational incident, not automatic restore.
12. **Record and retire.** Write one sanitized receipt and update Status with the
    actual deployed identity, migrations and outcome. Retain rollback and recovery
    holds. Preview named obsolete artifacts for later safe expiry; measure actual
    reclaimed disk after any separately authorized cleanup.

If the application fails before reopening, use only the tested recovery path.
If writes have resumed, preserve new customer activity: an old DB snapshot is
disaster recovery with potential data loss, not an ordinary application rollback.
Do not automatically reverse business defaults, erase audit rows or restore a DB.

## Minimal automation to implement

Use a few ordinary scripts and existing Compose/systemd commands. Scripts should
fail closed, be rerunnable where appropriate, avoid printing secrets and generate
bounded receipts. The following names describe proposed interfaces, not existing
commands to execute today:

| Helper | Responsibility | Acceptance evidence |
| --- | --- | --- |
| Release builder | Clean source, revision label, one image/archive, dependency/static/config-definition identities and manifest | Candidate reload/promotion preserves identity; dirty or unknown source rejected |
| Deployment preflight | Read-only live identity, drift, disk/backup reserve, migration plan, protected artifacts and all reader definitions | Wrong host/release, stale backup, missing timer binding and inadequate space all refuse before mutation |
| Deployment driver | Host lock, reviewed maintenance/drain, one migration step, coordinated switch, acceptance gate and receipt | Concurrent run refused; interrupted phase can be diagnosed/resumed; failed checks leave access safely closed |
| Verification helper | Restricted role/schema, image/static identity, read-only journeys and worker health | Detect wrong image/static volume and stalled work; no provider or financial side effects |
| Retention preview | Reference/protection inventory, off-host coverage and an exact proposed removal list | Current/rollback/candidate/recovery holds and uncovered backups cannot enter the removal set |

The first artifact path can reuse encrypted OCI archives in the approved private
release store. A private registry is an optional transport improvement, selected
only after cost/access/recovery review; registry expiry must not remove the only
recoverable image. Build once does not require putting customer data into CI.

The sanitized release manifest should include full source SHA/tree, CI run/result,
platform, OCI identities/archive hash, runtime lock hash, migration leaf set,
release-specific static hash, public configuration-definition/unit/helper hashes,
all reader identities, compatible recovery release and acceptance references.
The post-deployment receipt adds actual installed identities, migration outcome,
backup verification references and maintenance/verification times. Credentials,
private environment files and customer samples stay in protected encrypted custody.

## Lean host and retention policy

- Keep the accepted production proxy, DB, web, bounded monitoring/report work and
  operational timers. Keep CI/build caches, browser tools and full rehearsal DBs
  off production. Preserve existing job durability and authorization while tuning.
- Inventory effective host configuration before editing the tracked template.
  Cover all readers, resource limits, stop/drain behavior, log rotation, health and
  timer concurrency. Audit privileged operator access, firewall/private DB binding,
  TLS renewal and OS/DB patch recovery as part of that baseline.
- Measure per-process/container peaks under ordinary requests, uploads, report
  work, backup and daily reassessment. Diagnose OOM increments before changing web
  concurrency or memory caps. Stagger avoidable heavy jobs after measuring them;
  retain backup freshness and work deadlines. Do not use swap as sustained capacity.
- Target current + one compatible rollback + at most one staged candidate locally,
  **plus every separately protected recovery/release hold**. This is a target for
  newly managed artifacts, not permission to delete existing history. Keep manifest
  references for timers, configuration and recovery points before expiry.
- Keep the accepted 24-hourly/30-daily remote and six-recent-plus-uncovered local
  backup policy. Resolve old uncovered points through verified custody decisions;
  do not shorten retention merely to fit a smaller machine.
- Bound routine container logs and journald after checking incident/audit retention
  and preserving required originals. Rehearse rotation for newly created containers;
  daemon defaults do not retroactively change existing container settings.
- Keep the current 8 GiB warning, 5 GiB stop and additional backup/release staging
  reserve. As a proposed steady-state goal, maintain at least 20% free disk as well
  as the larger working-space requirement; calculate from physical free bytes.
  Leave OS/page-cache/DB headroom. Do not assume nominal image sizes add up to reclaim.
- A smaller host must pass representative overlapping work without new OOM kills,
  sustained swap thrashing, missed work freshness or degraded request latency.
  Compare against a measured baseline and agreed service targets. Do not claim
  1 GiB or any exact worker count is sufficient before that evidence exists.

## Low-overhead operations

Add cheap liveness/readiness signals and reuse stdlib/systemd diagnostics where
possible. Frequent probes must not run migrations, full Django deployment checks,
portfolio calculations or provider calls. Liveness tests process responsiveness;
readiness adds a bounded restricted-DB check. Neither proves tenant permissions or
financial correctness. Expensive checks belong at startup/release and in CI.

Start with external HTTPS availability, backup freshness/publication failure,
disk reserve, new OOM events, error/latency changes, and oldest due monitoring/report
work. Audit the existing mail watchdog/heartbeat and use an approved alert channel
with deduplication and recovery signals. A Docker healthcheck alone does not
restart an unhealthy container; define operator/escalation behavior explicitly.

Suggested operating cadence, pending adoption:

| Cadence | Work |
| --- | --- |
| Every release | Artifact/reader/schema/static checks, compatible recovery acceptance, pre/post backups and scoped smoke |
| Automatically at low frequency | Availability, capacity, backup and worker-progress diagnostics with actionable alerts |
| Weekly | Review named residue/holds, storage growth, failed jobs, CI balance and outstanding advisories |
| Monthly and after material recovery changes | Isolated downloaded/decrypted restore with compatible app, RLS/business/media-reference checks and elapsed-time measurement |
| Dependency/base changes and scheduled weekly scan | Python plus OS/image advisories; fix or record scoped expiring dispositions, without adding compilers/scanners to production |

Agree a recovery-point objective (acceptable lost activity) and recovery-time
objective (time to usable service). Hourly backups and a 120-minute freshness
alarm do not guarantee one-hour maximum loss. Keep dumps while they meet the
agreed objectives; assess WAL/PITR separately if smaller loss is required.
Verify media-original recoverability as well as DB references and configuration.

## Ordered implementation slices

Owners below are roles for assignment; estimates are planning ranges, excluding
waiting for owner decisions, large transfers and discovered application fixes.

| Order | Slice / owner | Deliverable and completion gate | Estimate |
| --- | --- | --- | --- |
| 1 | LP-01 capacity and recovery / operator | Fresh non-secret inventory; verified current backup/recovery; exact archival/retirement proposal for rehearsal/residue; scoped approved cleanup and remeasurement; diagnose OOM cause or retain adequate capacity | 1-2 days |
| 2 | LP-02 common workflow / maintainer + owner | Concise PR/release checklist; explicit roles; aggregate CI required where plan supports it. Current private repo reports a plan limitation: evaluate private-repo protection availability/cost; until then maintain a documented PR/exact-CI manual gate | Half day |
| 3 | LP-03 artifact and configuration / maintainer | Reusable clean build, preserved candidate, manifest and sanitized definitions covering every actual reader/unit/helper. Rehearsal and production consume identical artifact/static identities; secrets stay separate | 1-2 days |
| 4 | LP-04 deployment driver / maintainer + operator | Locked preflight/switch/verify with rehearsed abort/recovery and interruption cases. Current-main migration compatibility decided explicitly before any promotion | 1-2 days |
| 5 | LP-05 operations and lifecycle / operator | Capacity/backup/OOM/progress alerts, bounded logs, protected retention preview, restore cadence and measured recovery objectives | 1-2 days |
| 6 | LP-06 optimize and consider resizing / maintainer + owner | Updated CI timing weights only if useful; measured job scheduling/concurrency; separate candidate-host capacity acceptance and cost decision | After LP-01 through LP-05 |

LP-02 and source-only LP-03 work can progress while capacity custody is resolved;
host staging/deletion remains dependent on LP-01. Security advisory/workflow locking
fits LP-03. GitHub currently recommends workflow dependency lockfiles; use verified
full-SHA pins if that feature is unsuitable, rather than leave mutable tags.
Private deployment-environment reviewer protections have separate plan restrictions;
do not assume a Pro purchase enables them. Keep the concrete operator approval
path where required and preserve repository privacy.

Success means a routine release can be prepared and repeated from committed
definitions with one clear production decision, one artifact, one coordinated
switch, an explicit compatible recovery path and bounded server residue. Track
release preparation time, maintenance duration, failed promotions, recovery time,
free-space growth and OOM/worker-health trends. Establish their baseline during
the first implementation; do not promise reduced downtime or a smaller server
from this documentation review alone.
