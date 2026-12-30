---
status: active
owner: operations
updated: 2026-12-26
tags: [backups, recovery, r2]
---

# Encrypted off-server database recovery

This is a platform-operator workflow. It contains every Workspace and is never a
tenant-facing download, app endpoint or storage-billing feature. The
[decision](../adr/2026-10-10-independent-encrypted-database-backups.md) and
[ordered plan](../plans/backup-storage-and-evidence-efficiency.md) control activation.

The [accepted backup profile](../adr/2026-11-16-lean-four-hour-backups.md)
controls cadence and retention. The [installed baseline](../implementation/lean-cloud.md)
found only two scheduled runs daily and a failed publication. Verify the live
timer, service, host-specific paths and latest applied receipt before relying
on any schedule. Treat earlier hourly instructions and counts as history.

## Owner key custody

Use age X25519 keys. Generate the private identity outside production, Git and
OneDrive; store it in the owner's password manager and a second offline recovery
copy. Copy only the public `age1...` recipient to the uploader. Do not paste private
keys, passwords or S3 secret credentials into chat or commit them. Merely generating
the key does not establish two recoverable copies. Confirm actual custody before
using real database backups as an accepted disaster-recovery path.

For the prepared identity, open the protected file yourself, save its entire text
as a password-manager secure note, then reopen/check that note. Copy the file to
encrypted offline storage, check it, and disconnect/store that device safely.
Clear the clipboard afterward. A second folder on the same computer or OneDrive
does not establish an independent offline recovery copy. Confirm both actual copies.

## Host setup

The dedicated private Standard bucket is `rokkad-production-backups`. Keep public
access disabled and do not add a blanket expiry rule. Use an account token with
Object Read & Write scoped only to that bucket. The prepared production token is
restricted to 172.235.9.64/32 and 2600:3c08::2000:edff:fe68:163/128, the exact
production server IPv4/IPv6 addresses, and has no automatic expiry. Monitor failures
and rotate or revoke it when needed; a new recovery host needs a separately scoped
credential because it cannot use this IP-restricted token automatically.

Install age from the trusted OS package repository. The Python operator uses the
existing boto3 SDK and retention catalogue validator. Its root-owned 0600 config
is `/etc/rokkad/backup-r2.json`:

```json
{
  "bucket": "rokkad-production-backups",
  "endpoint": "https://ACCOUNT_ID.r2.cloudflarestorage.com",
  "access_key_id": "DEDICATED_BACKUP_ACCESS_KEY",
  "secret_access_key": "DEDICATED_BACKUP_SECRET",
  "recipient": "age1PUBLIC_RECIPIENT"
}
```

These placeholders are deliberately invalid. Install actual values through a
secure operator channel without logging them. Do not place backup credentials in
the web process or reuse media credentials. The uploader needs no private
decryption key.

Run `python3 scripts/publish_operational_backup.py` under the host operator account
only after configuration. The initial operator is installed/tested as an inactive
candidate until acceptance; merely existing in the checkout does not run it.

Following the 10 October recovery and owner custody acceptance, the
operational service uses `finish_off_server_backup.py --apply` as its completion hook.
Its root-only acceptance file binds the exact public recipient, recovered image
and selected policy. The default command without `--apply` validates a dry run;
it does not upload or delete. Replacing the image/key requires renewed acceptance.

Run `python3 scripts/preserve_backup_runtime.py` once per accepted release to
stream its exact image through gzip and age, verify downloaded ciphertext and
publish a separate `releases/v1/` completion. This artifact is excluded from ordinary
backup expiry. Actual decryption/loading must reproduce the exact compatible image
ID; do not infer independent recoverability from upload alone.

## What a completed upload means

The operator validates a fresh existing dump, sidecar/checksum and catalogue;
captures compatible deployment metadata/configuration; streams the package to age;
uploads a unique encrypted object; downloads and hashes it; and conditionally
publishes/readbacks a completion marker. Retries verify an existing completed
artifact without replacing it. Network, access, changed source or corrupt-byte
failures do not produce local completion or authorize expiry. Unfinished artifacts
may remain remote for separately scoped orphan review.

The encrypted tar includes database.dump, recovery.json, runtime.env,
production_settings.py, production-compose.yml and production-release.json.
Runtime credentials and configuration are encrypted inside the artifact; private
age identities and dedicated uploader credentials are excluded. Completion metadata
contains only identifiers/hashes/sizes, not customer rows or runtime secrets.

Upload verification proves the downloaded ciphertext matches. It does not prove
that a private key is recoverable, that a full database restore works, or that the
compatible runtime image survives host loss. Retention remains unchanged.

## Actual restore acceptance

1. Retrieve a completed marker and its exact artifact with a separately authorized
   recovery credential. Download and verify SHA-256 and size; do not rely on ETags.
2. Recover the private identity from the owner's chosen storage. Use it only in
   a protected operator-controlled environment. Decrypt the downloaded artifact;
   verify the package's dump checksum and deployment configuration hashes.
3. Establish a compatible runtime image/source recovery path independent of the
   failed server. An image ID alone is not an available image. Protect this release
   artifact separately from expiring database objects.
4. Restore into a new explicitly named isolated database; refuse any existing
   production or rehearsal target. Provision the required owner/runtime roles and
   grants on a new cluster before restore. Use owner-only schema setup and then run startup,
   readers and adversarial isolation checks with the restricted runtime role.
5. Compare snapshot table/source fingerprints, native balances and representative
   ordinary/source screens. Verify the 39,196 closed positions and 19 held claims
   when this snapshot contains the accepted conversion. Preserve media references;
   database backups do not copy R2 photo contents.
6. Keep outbound payments/messages disabled. Record only aggregate acceptance and
   source hashes; keep customer rows, raw logs and temporary private identity on the
   protected operator side. Remove temporary private-key copies after the test.

Platform WhatsApp has a separate
[privacy-decision recovery design](../plans/platform-whatsapp-privacy-recovery-20261020.md).
Independent stop/removal replay and restored-enrollment invalidation are implemented
locally and pass an isolated fictional snapshot/restore rehearsal; see the
[verification record](../implementation/platform-whatsapp-privacy-recovery-20261020.md).
Production custody, deployment and recovery acceptance remain separate. An old
snapshot's pairing/preferences are not current permission to send. Keep WhatsApp
outbound disabled; database/image restoration never lifts the deployment hold.
The locally prepared operator publisher can recover encrypted artifacts against
an independently held latest receipt. Recover that receipt through separate
custody, verify the exact lineage/sequence/remote bytes, then restore only to absent
artifact paths before database replay. A matching older receipt/pair does not
prove freshness. Real remote storage and new-host verification remain pending;
see the [attended procedure](../implementation/platform-whatsapp-privacy-recovery-20261020.md#attended-off-server-publication-prepared-on-21-october).

The 10 October test restores a new database on the existing PostgreSQL 16 cluster.
Its isolated settings retain an exact target guard, normal non-root app user and
restricted database role; static assets are regenerated into the isolated directory.
All snapshot rows, closed/held cohorts and native/isolation readers pass. The
private key stays on Windows while decrypted bytes stream through SSH. The exact
independent image also decrypts/loads successfully. See the
[acceptance record](../implementation/encrypted-backup-recovery-20261010.md).
This is not an acceptance of new-host role provisioning or managed PostgreSQL.

The October full-cycle test used an earlier retention profile. Current policy
protects the latest three verified remote points and the last verified point
on each of the last seven UTC dates, counting overlap once. Keep two recent
local copies and every additional copy lacking verified retained coverage.
A failed cycle cannot authorize deletion. Never use the uploader alone for
expiry. The completion operator hashes actual remote bytes for local-expiry
candidates and rechecks all evidence before deletion. Protect release images,
deployment/rehearsal checkpoints, other recipients and incomplete/orphan objects.

Check `rokkad-production-backup.service` result/journal and the private
`backups/off-server/retention-last.json` report for freshness, low space and failures.
Missing remote access, failed publication, corruption, stale evidence or a changed
image/key fails the service and stops expiry. Do not silently fall back to the old
local-only expiry policy. Continue periodic operator recovery checks and arrange
capacity when the guarded free-space headroom is insufficient.

Current scope uses full dumps. It does not provide continuous WAL/PITR, automated
database failover or a managed database. Evaluate those separately where needed.

## Read-only operator health check

Run a reviewed repository copy on the backup host as the authorized operator:
`python3 scripts/check_backup_health.py`. The command is available locally for
review; it is not installed as a production schedule or alert sender.

Its JSON result and exit status are **0 OK**, **1 WARNING**, **2 CRITICAL**.
The candidate warns when the verified generation exceeds four hours.
Five hours remains the critical freshness threshold.
It warns below the existing 8 GiB threshold, and reports critical at/below the
5 GiB dump cutoff or below the existing publisher's staging reserve. It also
checks the backup unit's result, five-hour evidence freshness, matching latest
local/published identities, a backup after the current application restart and
recorded recovery acceptance for the running image.
A new local point waiting for publication is warning-only for up to 15 minutes
while the unit is activating and the previous remote point is still fresh.
Missing/invalid evidence and incompatible recovery acceptance are critical.
Concurrent evidence changes require another read.

Read `applied_remote_point.generated_at` and `age_seconds` for the source
dump identified by the last applied retention receipt. The
`over_four_hours` flag turns true above 14,400 seconds, including during
publication. It prevents an OK result in the candidate. Treat a missing
point as unknown. Check the overall status independently. A fresh age
alone cannot clear a failed unit or failed recovery acceptance.

The check timestamp `latest_remote_evidence_at` can be newer than the data.
A newer local dump cannot reset the remote age. An attended publication
that skips retention can have a separate, newer verified marker. Confirm
its generation and readback through the publication evidence before
counting it. Never invoke expiry to update a receipt.

This reads only small metadata files and file sizes. It neither rehashes database
dumps nor contacts R2 or decrypts/restores anything; OK means the existing recorded
checks are current, not that recovery was independently re-proven just now.
Investigate the unit journal and established completion/recovery workflow when
critical. Low space calls for a reviewed capacity/artifact plan, never broad prune
or expiry of uncovered old points. External alert routing and scheduling remain
separate. See [verification and issue codes](../implementation/backup-health-20261021.md).
