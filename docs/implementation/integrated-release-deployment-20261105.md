---
status: deployed
owner: project
updated: 2026-11-05
tags: [release, production, loans, cleanup, backup]
related: [release-preparation-20261102.md]
---

# Integrated candidate deployment, 5 November

The owner reviews the isolated local application, requests the recommended
release sequence and explicitly approves the concrete deployment proposal with
"ok i approve". Approval covers the exact candidate, existing-recipient encrypted
image/runtime/sender-configuration preservation in the existing private R2 bucket
rokkad-production-backups under releases/v1/, verified pre/post PostgreSQL and
runtime-configuration backups under operational/v1/, coordinated maintenance,
application/reader/static cutover, verification and the retained-image rollback.
It does not authorize provider activation, new messages, financial corrections,
database restoration, migrations or additional artifact cleanup.

## Frozen source and acceptance

- Main: f5c09a1b6a77ad0377e76040d0185ae03d9082b0.
- Candidate source: ce1c552c59e864d2d160edebdf66135c340b2780.
- Approved host image: sha256:0556cb6cec012d669c5439fb9bde8eb54e4f932049b02a76f7e58803cb8f42ed.
- Rollback image: sha256:6e68a524941f90f1400f9aacdefba989bffad0919e18e323524a5e0e504c2418.
- All 2,129 packaged source files and the preserved image archive verify.
- Full CI 41415794915 has eleven successful jobs and no pending/failed jobs.
- Fresh restricted read-only acceptance passes 31 screens and 15 shared-snapshot
  financial/policy/access samples, with no pending migrations.
- All 90 protected configuration files and original reader identities match
  the prepared switch/rollback proof before approved recovery work begins.

This release contains full-closing completed-interest recognition, imported
closed-loan source readability and verified cleanup. The shared form guard,
shared-editor experiments and proposed RA rounding/valuation defaults remain
outside the deployed source.

## Recovery and capacity

The preflight reports 7.68 GiB free and a disk-only backup WARNING. Measured
streaming gzip image recovery plus two image staging copies, four current dump
sizes and 256 MiB working reserve leaves approximately 6.04 GiB above the 5 GiB
stop threshold. Capacity is rechecked before the actual maintenance window.

Prepared configuration publication, remote download and local decryption verify
all 200 members of the finalized package; its earlier revision remains preserved.
The actual installed configuration package verifies all 110 members after cutover.
Both use the existing recipient and approved private release prefix. No plaintext
configuration archive is written and no private key reaches the host.

The first encrypted image stream times out. Resumable SSH retains its partial
progress; an HTTPS attempt also resets. Smaller SSH chunks complete the download.
Local decryption and all 11 OCI blob hashes verify the exact host image, followed
by actual image loading and independent remote ciphertext download verification.
These transfer problems occur before maintenance and do not restart production.

## Completed cutover and acceptance

The pre-release backup completes before maintenance. Public writes close at
11:22:37 UTC; the approved image and static volume replace the existing web,
monitoring and reports readers, four scheduled mail bindings and existing sender
image pins. Existing host wrappers, runtime environment, recipients, permissions,
expired rollout dates and disabled customer/test gates retain their meaning.
Installed sender validation uses check-only commands and sends no messages.

Canonical comparisons pass across 104 tables during the pause, together with
15 financial samples. Restricted read-only acceptance passes 31 screens across
three Workspaces, including H02892's retained source details. No migration,
financial correction, source-data rewrite or database restore occurs. All three
actual readers verify all 2,129 packaged files, run with the restricted database
role and have zero restart counts. All five checked public static assets verify.

Public access reopens at 11:28:31 UTC (16:58:31 IST). Maintenance lasts 354.414
seconds. Original timers resume; the expired WhatsApp window is not extended.
HTTPS returns 200. The previous image and static volume remain the rollback path.

Actual-configuration recovery and the post-release encrypted operational backup
finish at 11:33:09 UTC (17:03:09 IST). Both pre/post cycles verify remote downloads
and existing retention evidence. The post backup is production-20261105T113010Z.dump;
its latest remote evidence is 11:31:37 UTC. Backup health returns WARNING solely
for disk space, approximately 7.67 GiB free. This is not a new database restore
drill; previously accepted database-recovery evidence remains distinct.

Private operational receipts remain under ignored
.tmp/integrated-deployment-20261105/ and the existing private host candidate
directory. No private configuration, credentials or customer exports are committed.
