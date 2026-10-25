---
status: complete-approved-scoped-cleanup
owner: operations
updated: 2026-10-24
tags: [backups, capacity, recovery, retention, fw-023]
related:
  - backup-mail-operations-review-20261024.md
  - rehearsal-recovery-20260930.md
  - rehearsal-retirement-20260930.md
  - ../plans/future-work.md
---

# Redundant unpacked recovery copies: approved cleanup

The owner reviewed what the two folders represent, then explicitly approved the
cleanup. Only the verified unpacked `baseline/` and `hosted/` copies are removed.
The five retained server/R2 recovery objects, parent-level evidence and production
application remain intact. The earlier proposal is preserved below as the
before-state; it is superseded by this execution result.

## Execution and independent acceptance: 24 October, 15:08 IST

Fresh full-byte R2 verification of all five objects completes at 15:05 IST.
The execution repeats all local archive hashes, complete file/archive comparisons,
reviewed inventory/identity checks and mount/process/service checks. An initial
one-off helper variable collision stops before audit creation or deletion; the
corrected helper has a separate authorization namespace and repeats every check.
No production code or configuration is changed to accommodate the helper.

Only after the fresh preflight passes, record authorization, exact private file
and directory manifests, retained sibling identities and remote proof outside the
targets. Directory-descriptor traversal checks every file identity before unlink;
new/replaced entries stop execution. Remove 58,776 baseline files and 59,054
hosted files, then their now-empty directories. No wildcard or parent removal is
used. The execution completes at 15:08:33 IST.

| Acceptance | Recorded result |
| --- | --- |
| Approved scope | Both unpacked directories absent; all 117,830 files covered by retained archives |
| Scope allocated bytes | 2,248,441,856, about 2.09 GiB |
| Free before / after execution | 8,041,402,368 / 10,289,831,936 bytes, about 7.49 / 9.58 GiB |
| Observed net free-space increase | 2,248,429,568 bytes, about 2.09 GiB; concurrent disk use/audit writes affect the point-in-time total |
| Retained local objects/evidence | All five archive/manifest objects and all other parent siblings unchanged |
| Production | Three readers retain exact images/start times; six timers active; public HTTPS returns 200 |
| Backup health | OK / exit 0, no issues; local completion 14:30 IST, remote-completion evidence 14:31 IST |
| Mail health | No flags; external heartbeat sent |

A separate read-only verification at **15:08:49 IST** confirms target absence,
private audit presence, every preserved sibling identity and all five freshly
rehashed local recovery objects. Readers/timers remain unchanged. The unchanged
backup checker again reports **OK**, with 10,289,602,560 bytes free, about
**9.58 GiB**. Its completion metadata check does not freshly rehash operational
database dumps, download those operational backup objects or prove a new restore.
The separate full-byte checks above concern the five rehearsal recovery objects.

Private server audit:
`/var/lib/rokkad/operations/rehearsal-unpacked-cleanup-20261024/`.
It preserves the authorization, preflight, private file/directory manifests,
retained sibling identities, fresh remote proof, flushed deletion audit and result.
Sanitized execution/independent evidence stays under ignored
`.tmp/ops-cleanup-20261024/`. No customer bodies/paths are exported from the
private per-file manifests into the synced repository.

The selected headroom-remediation slice is complete. FW-023's broader growth,
scheduling and alert-route choices remain future work. Backup retention, the 38
protected uncovered points, all five server/R2 recovery objects, other recovery
folders, application images/volumes and incident evidence are unchanged. No
application deployment, migration, service restart, financial/custody action or
customer communication is performed. The lifecycle/staff release remains held for
its separate explicit deployment approval.

## Earlier proposal: exact scope

The parent is
`/home/rokkad/deploy/cutover-20260924/rehearsal-recovery-20260930/`.
Remove only the two unpacked child directories below, after exact-scope approval
and a fresh identity/content/use preflight. Keep the parent and every other child.

| Child directory | Regular files | File content bytes | Allocated bytes, including directories |
| --- | ---: | ---: | ---: |
| `baseline/` | 58,776 | 930,595,331 | 1,122,861,056 |
| `hosted/` | 59,054 | 932,213,119 | 1,125,580,800 |
| Total | 117,830 | 1,862,808,450 | 2,248,441,856 |

The expected filesystem reclaim is approximately **2.09 GiB**, rather than just
the sum of content lengths, because many small files occupy allocated blocks.
At 14:38 IST the host has 8,081,584,128 bytes free, about **7.53 GiB**. With no
other disk changes, reclaim would raise this to approximately **9.62 GiB**.
That is a point-in-time estimate, not a sustained-capacity guarantee. Preserve
the existing 8 GiB warning, 5 GiB stop and publication staging reserve.

## Fresh verification: 24 October, 14:38 IST

Both complete directory inventories match their corresponding retained archives:
all 117,830 regular files have the same SHA-256 and size as their archive members.
There are no extra current files, missing or mismatched members, unarchived
directories, symlinks, special entries or multiply linked regular files.
Archive members are unique, relative and confined to their expected scope.
File identities remain stable through comparison.

All five local recovery objects match their original recorded SHA-256 and size.
An independent stream of all five existing R2 objects also freshly matches those
hashes and sizes, using each object's observed ETag as a GET precondition. No
remote object is uploaded, overwritten or deleted, and no archive body or customer
file is copied to the synced local repository.

Current container mounts have no ancestor/descendant overlap with the targets.
The process cwd/root/open-file check finds no references inside either target;
effective Rokkad service definitions have no target references. This is a dated
observation; repeat the content/identity and active-use checks before deletion.
The first comparison probe stopped on systemd inspection of an uninstantiated
service template. The corrected complete run inspects effective definitions,
including templates, and passes; no mutation depended on the failed probe.

## Recovery retained

Keep these five objects both in the server parent and under the existing private
R2 prefix `recovery/rehearsal-retirement/20260930/22c54576e1d9d1ad/`
in `rokkad-production-media`:

| Object | Bytes | SHA-256 |
| --- | ---: | --- |
| `baseline-recovery.tar.gz` | 872,913,844 | `7781e9221f38c4a43a4e6a55ca7a66fe14bd2d5266dc319a93188440adfe86d8` |
| `hosted-recovery.tar.gz` | 874,503,471 | `36ad439016509dae28702187040ffa0058fc2fc961a57db180806cb176eaaf5d` |
| `recovery-runtime-images.tar.gz` | 533,922,263 | `5d30b69b631cd24a15d7b3a47407829ae905d2984d97f155253cc8f3968d3481` |
| `recovery-support.tar.gz` | 17,834,074 | `2b69e54acfac4bc03598fccc84066f2d2d10d663a519f26a04c0c003c08aef90` |
| `recovery-manifest.json` | 3,560 | `22c54576e1d9d1ad9200738842ddc73e347469656f7f138e8ab7aa77b5e11992` |

These retained objects total **2,299,177,212 bytes**. Their existing no-expiry
decision is unchanged. Keep all parent-level audit records, manifests, scripts,
package reports and retirement evidence too. In particular, retain the original
retirement audit and the verified server-side recovery packages required by the
[retirement record](rehearsal-retirement-20260930.md#retained-recovery-and-exclusions).

The two unpacked copies can be recreated by retrieving/verifying the matching
retained archive and extracting into a new private recovery directory. Extraction
does not restore a database or authorize restarting a historical application.
The original isolated database/media/application recovery exercise remains the
dated proof; this review verifies byte identity and retrievability, not a new
restore exercise. Its collation, external-provider and historical compatibility
limits remain in the [recovery record](rehearsal-recovery-20260930.md).
R2 remains independent of the Linode within the same account, not immutable or
a second-provider backup.

## Earlier proposal: execution boundary (satisfied above)

Approval should name only the two unpacked child directories. Before removing
anything, revalidate resolved paths, regular-file inventories, archive integrity,
independent recovery availability and active use. Abort on new or changed data,
path escapes, symlinks or references; preserve a private audit outside the targets.
Remove neither the parent nor a wildcard selection. Then remeasure actual disk
space and run the unchanged backup-health reader, verifying live readers/timers
remain unchanged. Do not claim the warning resolved until that check passes.

Exclude all operational backups, including the 38 uncovered protected points,
other release/loan-continuation folders, current/rollback/pending images, Docker
volumes, logs, secrets/configuration outside these verified unpacked copies,
production databases/media, retained archives and incident evidence. No retention
policy, automatic expiry, deployment, business/custody correction or message is
part of this proposal. Deleting unique recovery points or the retained packages
would require a different decision.

Sanitized local evidence remains under ignored `.tmp/ops-review-20261024/`:
`artifact-review.json`, `redundancy-metadata.json`, `unpacked-verification.json`
and `remote-archives-verification.json`. Customer paths/content remain on the
server; the local verification exports counts, aggregate identity hashes and
archive identities only.
