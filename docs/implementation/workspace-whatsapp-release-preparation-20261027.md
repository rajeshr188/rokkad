---
status: completed
owner: project
updated: 2026-10-27
tags: [whatsapp, workspace, release, migration, readiness]
related: [workspace-whatsapp-acceptance-20261027.md, ../plans/workspace-whatsapp-cloud-integration-acceptance.md]
---

# Workspace WhatsApp code-only release preparation

The release is completed and accepted; the dated preparation checkpoints below
are historical. See the [actual deployment record](workspace-whatsapp-code-release-20261027.md)
for migrations, the corrected privilege prerequisite, recovery and remaining JCL gates.

The first maintenance attempt safely restores the previous application/configuration
and schedules after a migration-role permission failure; HTTPS is 200. Orgs0012/0013
and Notify0004/0005 remain applied. Notify0006 fails atomically on a foreign key to
bootstrap-owned `platform_whatsapp_contact`. A narrow REFERENCES grant to
`rokkad_prod_owner` corrects that prerequisite without changing ownership or runtime
privileges. No DB restore/schema reversal or new sending occurs. Failed-attempt
evidence is preserved. A fresh schema-only rehearsal preserves owners and ACLs;
the earlier no-owner/no-privileges rehearsal could not reveal this prerequisite.
The same approved code-only release will be retried after that verification and
refreshed encrypted preparation proof. Final acceptance remains pending.

The owner subsequently approves the exact encrypted artifacts/destination and
code-only deployment in `call_560628dce2c0401387a3b71f33e09b62`. Image publication
and remote download verification pass; all 105 prepared configuration members
decrypt and match. PR 32 merges as `cdae10fc98684a3a89bc6cfe8014a1b5c55e71e6`,
whose tree exactly equals approved head `4d104935`. The approved cutover is in
progress; final production acceptance is not yet claimed. The preparation and
earlier approval-gate descriptions below retain their dated checkpoints.

The owner requests proceeding in the recommended order: clear CI, prepare the
code-only release, then JCL-scoped connection and a separately controlled live
test. All eleven substantive hosted gates pass at PR 32 head
`4d104935eb5eed17dfd4a94324708740152103d6`; the documentation-only job is skipped.
The PR is draft and mergeable. Nothing is merged or deployed by this preparation.

| Check | Actual result |
| --- | --- |
| Candidate | Host image `sha256:39b4905fca1b781951f04b1870017a040f2bf3fe1f4165cd1d04efe3147f58bf`; 2,229 packaged files match committed source. |
| Baseline | All 2,209 files match web, monitoring and reports on `f3889dc1714f`; HTTPS 200, zero restarts, no pending baseline migrations. |
| Scope | 45 source/template/test files changed, eight additive owner migrations; dependencies, static assets, account code and platform-owner sender code unchanged. |
| Restricted preflight | Candidate loads its command/templates against production read-only, admits exactly eight pending migrations, and has an empty acceptance policy and empty customer challenge allowlist. |
| Schema rehearsal | Production schema and migration history copied to a separate scratch DB without business rows; fictional legacy records seeded. All eight owner migrations apply in 19.691 seconds. |
| Isolation/defaults | Four new tables have forced RLS and runtime grants. Existing legacy verified flags do not become channel proof. Number change-back requires fresh proof. |
| Rollback compatibility | Candidate and previous application both pass restricted startup on the updated scratch schema using native production settings. The live-only settings wrapper remains unchanged. |
| Recovery | Exact candidate image encrypts with the established recipient and recovers with all 31 OCI blobs verified. No runtime credentials, database or media are in the image; no private key reaches the host. Off-server publication is pending. |
| Controls | Existing owner rollout policy/mappings, JCL revision-9 pairing and setup/subscription choices remain unchanged. No customer, service or test sending is activated. |
| Prepared inputs | Candidate/rollback compose, three mail-reader overrides, health reader, setup/subscription image bindings and migration-aware cutover/verification probes are staged privately. |
| Backup health | Current local and off-server operational metadata is healthy apart from the existing low-disk warning; roughly 6 GiB free before candidate recovery staging. No new key or custody task. |

Private host directory:
`/home/rokkad/deploy/cutover-20260924/workspace-whatsapp-20261027-4d104935eb5e`.
Non-secret local evidence:
`.tmp/workspace-whatsapp-release-20261027/` (`candidate.json`, `host-staged.json`,
`schema-rehearsal.json`, `code-release-prepared.json`, `hosted-checks.json`,
`final-inputs.json`, `payload-and-destination-proof.json`, `recovery-39b4905fca1b.json`).

## Prepared cutover

Preserve protected live hashes and current owner policy again. Complete the
encrypted image/configuration backup verification and pre-release operational
backup. Merge only the exact reviewed PR head. Put the public site in maintenance,
pause/drain affected readers and timers, compare canonical original columns and
financial samples, and run ordinary Django migrations with the separate owner-only
settings. Web/workers retain their restricted role and no migration credentials.

Verify original rows/columns are unchanged, four evidence tables are empty,
restricted startup and read-only loan/billing/WhatsApp screens pass, then align
three application readers and four scheduled mail readers. Rebind existing owner
senders to the same image with policy/mappings unchanged. Their check-only
validation cannot send. Restore only the existing approved schedules after
acceptance, verify encrypted actual configuration recovery and run the post-release
backup. New test policy and customer challenge allowlist remain empty throughout.

On failure before public reopening, restore the prior code/configuration with
the additive schema retained. Do not reverse evidence migrations or restore over
new business transactions. The previous app/new-schema startup rehearsal passes.
No actual production rollback is claimed.

## Artifact-publication approval gate

Read-only inspection verifies the existing private Cloudflare R2 destination as
bucket `rokkad-production-backups`, prefix `releases/v1/`, with the established
encryption recipient. No new destination or key is proposed.

Automatic approval review rejects publication because trusted user content does
not explicitly authorize these specific artifacts at that destination. Local/host
image recovery proceeds only after payload verification, but no R2 publication
or configuration-backup upload occurs. Do not bypass the rejection.

The concrete request is to publish and download-verify (1) the encrypted exact
application image and (2) the encrypted release/rollback configuration, including
existing runtime settings and the existing platform sender credential, to that
same bucket/prefix using the established recipient. The configuration procedure
encrypts before upload and checks every member after local decryption. It excludes
migration-owner credentials, new JCL credentials, business database and media.
After this approval, continue the prepared code-only release. A new JCL Meta
grant/token and any live message still need their own concrete authorization;
older owner-message approvals cannot be reused.

## Rehearsal helper corrections

An initial helper stops at parsing before remote execution due to an overly broad
placeholder replacement. The next scratch-only attempt applies the migrations,
then the live-only settings wrapper correctly refuses its scratch database name.
The successful fresh rehearsal uses the unchanged native production settings
against a second, explicitly named scratch DB. No production protection is relaxed.
The first scratch DB and protected diagnostics are retained as evidence.
