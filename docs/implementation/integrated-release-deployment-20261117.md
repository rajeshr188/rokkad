---
status: deployed-accepted
owner: project
updated: 2026-11-17
tags: [release, production, recovery, loans]
related: [pending-release-review-20261117.md, ../STATUS.md, ../plans/active.md]
---

# Integrated release deployment, 17 November 2026

The owner explicitly moved the approved maintenance window forward and requested
immediate promotion. Accepted source `f5e98bd95c5ccaceec3b3ef538f66d37211b4f86`
is deployed on all three production readers from target engine image
`e52c137086c25e3de8cbeed1eca20719e0e754e72584de7e37ab28e39c13488f`.
Integrated main `5201b757` has the same source tree. No migration, media-namespace,
provider, billing or customer-data operation is part of this release.

## Promotion and recovery

The 08:58 UTC preflight verifies old production source `22bf77a2`, exact reader
identity, HTTPS 200, backup health OK, a restricted non-superuser/non-BYPASSRLS
role, 165 forced-RLS tables and 34.0 GiB free. PR workflow `44025378150` and main
workflow `44028747657` already pass for the accepted tree.

Five affected mail/receipt timers pause; their in-flight feedback and receipt jobs
finish successfully. Backup/storage timers and elapsed WhatsApp setup/subscription
timers retain their states. Web, monitoring and reports then stop cleanly while the
database and HTTPS proxy remain installed and unchanged.

The first quiesced database dump passes its catalogue but cannot publish because
the off-server operator deliberately requires a running accepted web runtime. A
brief old-web restart makes that dump predate the runtime, so publication refuses
again. Both failures preserve the local dumps and prohibit expiry. The corrected
sequence uses the normal PostgreSQL consistent-snapshot pipeline with all scheduled
writers paused. Point `20261117T090439Z` is encrypted, uploaded, downloaded in full,
hash-verified and retained before the switch. The proxy remains running; no proxy
configuration or TLS change occurs.

The exact prepared Compose file replaces the live file atomically. It changes only
the three image bindings and the existing static-volume alias. Docker starts only
web, monitoring and reports with `--no-deps`, `--no-build` and `--pull=never`.
All three start at 09:08 UTC with zero restarts. The prior Compose, production
ledger, backup acceptance, old image/static binding and compatible recovery image
remain preserved as exact rollback evidence. Rollback never rewinds the database.

The new runtime's sanitized recovery binding records fresh archive import, target
layer/config identity, restricted startup, encrypted independent restore, 459
matching table/sequence fingerprints, 64 equal packages and 929 verified static
files. It contains no credential-file paths or hashes. Backup acceptance binds to
the new runtime while retaining all prior database/schema/provider evidence.
Post-switch point `20261117T091107Z` is then encrypted, remotely read back and
accepted. Backup health returns to OK.

## Production acceptance

- Source label is exactly `f5e98bd9`; all readers use engine `e52c137086c2` and
  static volume `rokkad-release-f5e98bd95c5c-static` through read-only mounts.
- HTTPS returns 200. Public `loan-entry.js` bytes match the selected web static
  volume exactly; the proxy still has no file-server route.
- The runtime database role remains non-superuser/non-BYPASSRLS and read-only in
  the acceptance probe; all 165 RLS tables remain forced. Pending migrations: zero.
- Web, monitoring and reports have zero restarts and zero OOM kills. Available
  space after post-switch backup is about 33.6 GiB, above the 8 GiB reserve.
- Dispatch, feedback, recovery and WhatsApp receipt catch-up cycles finish
  successfully after timer restoration. Backup/storage and elapsed timers keep
  their original states.
- Mail health returns to its known pre-release failed state for the suppressed
  verification bounce. The deployment does not clear, replay or reclassify it.

The server release ledger now names the deployed source, image, static tree,
pre/post backup points and rollback image. Production acceptance completes at
09:14 UTC / 14:44 IST. Keep the current rollback/recovery anchors through the next
bounded cleanup and observation checkpoint.
