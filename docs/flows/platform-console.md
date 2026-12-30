---
status: active
owner: project
updated: 2026-12-29
tags: [platform, operations, administration, fw-010]
related: [../architecture/control-plane-contracts.md, ../implementation/onboarding-monitoring.md, ../implementation/platform-mail.md]
---

# Platform administrator console

Open **Platform console** in the signed-in navigation, workspace-manager sidebar
or Django-admin header. Its canonical address is `/app/platform/`. The permanent
platform administrator uses the existing `admin@rokkad.com` sign-in. Workspace
Owner/Admin roles and ordinary Django staff status do not grant console access.

## System health

Open **System health** at `/app/platform/health/` outside any workspace.
Refresh reads the latest host snapshot. It never runs an operational command.
Only active platform administrators have access. Counts are platform totals.
The page shows pass times, pending work and problems, without log text,
recipient addresses, workspace IDs or backup paths.

- Loan monitoring compares the last completed pass with eligible, writable
  customer workspaces containing active loans. This checks coverage and pass errors, not individual loan accuracy.
- Reports combine Form E and portfolio jobs. Business exports count EXPORT
  jobs only. Both flag pending requests older than ten minutes and unexpired
  failures. A missing worker receipt cannot produce a healthy empty queue.
- Email uses the existing watchdog flags. WhatsApp receipts and storage inventory
  check scheduled execution. These checks cannot prove individual delivery.
- Backups require a successful service and the installed backup health check.
  Check the retention receipt and timeout history on failure. An upload alone
  cannot clear a failed rotation. Keep isolated restore drills separate.
- Root disk usage triggers attention at 80 percent or below 8 GiB free.

After four minutes without a collector update all checks become stale on refresh.
Individual freshness limits are 12 minutes for monitoring, four for reports,
15 for mail, five for WhatsApp, four hours for backups and 27 hours for inventory.
Use the verified generation timestamp for backup age. Upgrade the host check
and collector together. Earlier receipts without that timestamp require review.
For a portfolio pilot the monitoring limit uses the start of the completed scan.
The 12-minute warning leaves three minutes before the owner’s review limit.
The documented twice-daily backup timer cannot meet the four-hour target.
Align the backup timer and host health
checks together at an approved rollout. See the [baseline](../implementation/lean-cloud.md).

### Host setup for the next approved release

1. Compare the installed Compose overrides with the repository template.
   Enable `ROKKAD_HEALTH_RECEIPTS=1` on both repeating workers, run reports
   with `--all-workspaces` and mount only `/run/rokkad-health` read-only
   at the same path in web. Keep Docker access and private reports off web.
2. Install `scripts/collect_system_health.py` as a root-owned file under
   `/usr/local/lib/rokkad/` and both `deploy/systemd/rokkad-health.*` units
   under `/etc/systemd/system/`. Set `ROKKAD_OPERATOR_ROOT` in root-owned
   `/etc/rokkad/health.env` to the absolute directory containing the existing
   run-backup-ipv4 launcher and scripts/check_backup_health.py. Set
   `ROKKAD_MAIL_HEALTH` to the absolute watchdog state health.json path.
   Use paths only. The collector expects rokkad-production-monitoring-1 and
   rokkad-production-reports-1. It issues fixed read commands only.
3. Reload systemd, enable and start rokkad-health.timer, then start the
   oneshot service. Verify snapshot timestamps, coverage, queue totals,
   backup status and web mount after both workers complete a pass.
   Compare with service history before trusting the screen. Keep independent
   outage alerts because the console depends on web and database availability.
4. To roll back collection, stop and disable the timer and remove the worker
   flags and web mount on the next container recreation. No schema change.

### Bounded portfolio review rehearsal

Only on an approved isolated host. Leave the daily configuration in place
elsewhere. No pilot unit is installed by this change.

1. Give the resident explicit non-pilot IDs or stop it on a dedicated
   rehearsal book. Never use eligible discovery alongside the pilot.
   Reuse the restricted Compose monitoring service, limits and environment.
   Use one systemd oneshot named `rokkad-portfolio-review.service` and
   its matching timer, every five minutes by wall clock, persistent across
   reboot. Use a single foreground invocation, without detached startup
   or overlapping retries. Set a finite timeout above the measured
   exceptional drainage time and verify that stopping removes the actual
   container before retrying. Keep systemd failure and host outage alerts.
2. Bind an operator-created private directory writable by the restricted
   container user to `/var/lib/rokkad-review` in that invocation only.
   Keep `ROKKAD_HEALTH_RECEIPTS=1`. Use the pinned image and
   `python manage.py reassess_pawn_loans --review-portfolio --workspace-id ID`.
   List all explicit pilot IDs in one invocation. The successful write
   atomically replaces `last.json`. Missing write access fails the run.
   Keep this directory out of the web and backup publication mounts.
3. In the collector's root-owned health.env only, set
   `ROKKAD_REVIEW_RECEIPT` to the absolute **host** path of last.json.
   This tells the collector to expect the pilot even if it never starts.
   Without it the existing resident check applies. Verify a first completed
   run before relying on coverage. Raw Workspace IDs stay off the console.
4. Verify disabled timer, SIGTERM, service failure, missing or mismatched
   receipt, overlapping daily scopes and a skipped start. A completed
   result must match the service finish within 60 seconds. With no run in
   progress the previous start becomes overdue after 360 seconds. A running
   unit cannot renew that evidence. Beyond 900 seconds from the previous
   observation it fails the coverage check. The normal 720-second stale
   warning can appear earlier. Sampling adds collector delay. Missing
   scope discovery, malformed evidence and failed probes cannot be green.
   Preserve unit logs for past gaps even after the next success.
5. On interruption check for a surviving process and repeat the whole
   review promptly. Inspect errors and skipped claims. For reversal stop
   and disable the pilot, confirm exit, restore daily scope and remove
   the pilot path from health.env. Verify the next collection, daily
   reconciliation and work identities. Retain the last receipt privately.

## Daily journey

1. Review the overview: all workspaces, operationally active workspaces, suspended
   workspaces, trials ending within seven days, missing subscription records and
   invitation-email outcomes needing review. Counts include tests and historical
   mail problems; they are not paying-customer or infrastructure-health metrics.
2. Open **Workspaces**. Search by name, slug or owner email, optionally narrowing
   lifecycle and review focus. Results paginate at 25. The system public placeholder
   is excluded; archived, suspended and deletion-pending metadata remains visible.
3. Open a workspace to read its current access explanation. Operational lifecycle,
   recorded subscription and effective access are separate. An active workspace can
   be read-only; a missing subscription can coexist with a dated administrator grant.
   Current access always comes from the existing `workspace_activity` policy.
4. Use **Overview**, **Invitations** and **Access history** tabs to inspect owner
   verification, membership count, invitation/mail outcomes and recent administrator
   decisions. Invitation acceptance does not establish current membership; delivered
   mail does not establish that the recipient opened it. Invitations paginate at ten.
5. Follow the existing management link when action is necessary. For active
   workspaces, settings, team, billing and access-extension links retain their
   destination permissions, explicit Workspace context and audit behavior. Archived
   workspaces link to the existing restore list through `/app/workspaces/archived/`.
   Active workspaces offer **Review suspension**; suspended workspaces offer
   **Review restoration**. Deletion-pending workspaces retain the restriction and
   audit link. Never edit lifecycle directly in Django admin to bypass the existing
   reasoned transition service.
6. Return and refresh to verify a change. Use **Onboarding report** for the existing
   account/trial/team evidence report and **Operator guide** for in-app instructions.

## Boundaries

Console browsing is GET-only; deliberate lifecycle changes use reviewed POSTs.
Both require an active platform superuser,
global request context and no active database Workspace context. Responses disable
caching. It reads control-plane metadata and does not query borrower records, loan
balances or private media. Invitation keys, delivery keys and arbitrary audit JSON
are not displayed. Every workspace-management link continues to act as the actual
signed-in operator; no impersonation, new roles or permission grants are introduced.

The directory evaluates canonical access only for its current page, rather than
loading all workspaces or duplicating billing policy in SQL/templates. Review counts
are database aggregates/existence checks. Invitation membership lookups are batched
and case-insensitive. Mail review signals include failed, unknown, bounced,
complained and suppressed invitation deliveries; account and receipt failures remain
in their existing operator procedures. Refresh the page for a new snapshot.

## Delivery and follow-up

FW-010 now covers oversight, discovery, links to established workflows and guided
suspension/restoration. Delegated support roles, a comprehensive operator action
matrix, ownership recovery screens, support tickets and storage/billing management
remain separate work. Existing advanced-admin capabilities are not certified as safe
service-backed workflows merely because the console links to Django admin.

Validation: 16 focused console, onboarding-report and canonical-route tests passed
with restricted-role boundary checks. Coverage includes non-admin/inactive/context
denial, GET-only/no-store responses, read-only queries, lifecycle/grace/extension
semantics, filtering, pagination, bounded queries, invitation expiry and secret
exclusion. Desktop and 390px mobile browser review used fictional, transaction-local
data; search and tabs passed with no document-level horizontal overflow.

Deployed on 29 September as `rokkad:platform-console-20260929-980dd0c5cfe5`.
Nine production pages rendered inside restricted READ ONLY transactions, ordinary
users were denied, and source/configuration checks passed. Live trials and mail
remain enabled; paid checkout/recurring remain disabled. Only the web image changed.
Private server release evidence and rollback files are under
`/home/rokkad/deploy/cutover-20260924/platform-console-20260929/`.

## Suspend or restore a workspace

1. Open the workspace overview and choose **Review suspension** (active) or
   **Review restoration** (suspended).
2. Check its name, slug and owner. Suspension blocks business screens for everyone,
   including the owner, while retaining existing records. Established recovery
   permissions remain available; suspension is not deletion or cancellation of billing.
3. For restoration, read **If restored now**. This is the normal access policy
   evaluated as though operational suspension were removed. An expired trial may
   therefore return to read-only access; a still-valid extension continues for its
   remaining period. Missing commercial setup can remain recovery-only.
4. Enter an operational reason without borrower details or secrets, type the exact
   workspace slug, acknowledge the impact and confirm. Cancel makes no change.
5. Verify the new lifecycle/current-access summary. **Access history** separately
   shows the latest ten lifecycle changes and ten subscription access decisions,
   with actor, time and reason. The audit link provides older records.

Reviews expire after 15 minutes. Changed details require a fresh confirmation;
the reason is preserved but acknowledgement and typed confirmation are cleared.
Repeated successful submissions cannot repeat a transition. Neither action sends
email, extends trials, grants paid access, changes subscription dates or mutates
loan/payment/media records. Subscription access can naturally change after review
as its own expiry dates pass; the current summary remains authoritative.

Implementation: `platform_lifecycle` checks global active-superuser authority,
locks the target and delegates to the existing atomic lifecycle/audit service.
There is no migration, new role, new permission or impersonation capability.

Lifecycle increment deployed on 29 September as
`rokkad:platform-lifecycle-20260929-d1caed09cb6d`. Thirty-seven focused console and
lifecycle tests passed, including restricted-role authorization, CSRF, changed/
expired/tampered/replayed confirmation, unchanged subscription evidence and audit
rollback. Fictional desktop/mobile review and 15 restricted READ ONLY production
page renders passed. Seven source hashes, preserved configuration, anonymous HTTPS
and mail health passed. No real workspace lifecycle was changed for verification.
Release/backup/rollback evidence remains private on the server under
`/home/rokkad/deploy/cutover-20260924/platform-lifecycle-20260929/`.
