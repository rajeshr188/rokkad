---
status: in-progress
owner: operations
updated: 2026-11-05
tags: [legacy, backup, restoration, offline, linode]
related: [../STATUS.md, linode-production-cutover.md]
---

# Legacy preservation and offline restoration

The owner requests complete preservation of `legacy.rokkad.com`, verified working
local restoration with outgoing actions disabled, then removal of only
legacy-specific paid Linode resources. Current Rokkad and shared services,
including mail and DNS, must survive. Nothing may be deleted before restoration.

## Source identity

The first live inspection reads the edge proxy's mounted Caddyfile at
`/home/rokkad/deploy/rehearsal/Caddyfile` in
`rokkad-hosted-rehearsal-proxy-1`. Its legacy handler targets
`https://172.232.126.126`, using TLS SNI `rokkad.com` and request Host
`legacy.rokkad.com`. Current Rokkad runs separately on `172.235.9.64`.
The legacy machine's cloud instance ID and DMI serial both identify **55850632**.

Legacy runs Ubuntu 23.10, PostgreSQL 15, Redis, nginx and Gunicorn. Code is in
`/root/app/rokkad`, the installed Python environment is `/root/app/.venv`, and
media/static are in `/var/www/rokkad/media` and `/var/www/rokkad/static`.
No mail server or second application appears among its running services and
listeners. This is not proof of account-level resource ownership.

## Completed source backup

Only legacy Gunicorn and its socket are quiesced for capture, then successfully
restarted. The source preservation directory is
`/root/legacy-preservation-20261105/`. Current production services are untouched.

- Complete custom-format archives and catalogues cover all five connectable
  databases: `postgres`, `rokkad`, `rokkaddb`, `rokkaddbv1`, and `template1`.
  Global roles/configuration are preserved separately.
- Exported repeatable-read snapshots bind each logical dump to deterministic
  complete-row SHA-256 hashes and counts for all **1,380 tables**. The main legacy
  database has 14 application schemas; older databases are also preserved.
- A separate physical cluster base backup with streamed WAL and its native
  manifest also preserves non-connectable `template0`.
- The full root filesystem archive is **4,229,480,427 bytes**, including deployed
  code, installed dependencies, media, static files, configuration, service units
  and existing host files. Package inventories are retained.
- Code, virtual environment, media, static files, nginx/PostgreSQL configuration
  and service units pass identical before/after file manifests.
- Root archive exclusions are volatile kernel/runtime/tmp paths, mount
  destinations, `lost+found`, the task's own archive directory, and live
  PostgreSQL files, which have independent consistent physical/logical backups.
  There are no separately attached persistent mounts. Snap package images are
  retained; tar reports four unsupported xattr reads on mounted Snap revision
  directories, with no application-file stability failures.

## Local restoration progress

Private artifacts are outside OneDrive at
`C:\Users\rajes\AppData\Local\RokkadLegacy\20261105\`, restricted to the owner
and SYSTEM. `preserved/` holds original backups, `runtime/` a separate offline
overlay and public assets, and `state/` local acceptance evidence. No credentials
or customer records belong in Git or this document.

All 20 payload artifacts (4,297,994,666 bytes) have downloaded with matching
source SHA-256 values. The original server manifest is also preserved byte for
byte and independently hash-verified. The root archive SHA-256 is
30e3c85da7dc7dd6636d801aa2d97df1a18e9cadd6cea97ed0e18ab51b268202.
Its captured OS/dependencies import as local image
sha256:a351f26bd844f0dd5e018dd1ffad70afabeabe57b74d0c3a7b0b5b04472ac290.
Partial downloads remain retained.

Thirteen CDN assets are vendored; all seven declared integrity checks pass.
The app runs from the captured OS/dependencies in Docker network mode `none`,
with a loopback-only HTTP bridge over Docker exec. Dummy mail, no scheduled
workers, local storage, Python provider/DNS blocking and browser external-action
blocking are installed. PostgreSQL pg_verifybackup passes. The local login page
and launch/stop shortcuts are stored in the private LocalAppData directory. The
bridge normalizes Chromium's `Origin: null` only for the local login POST; the
login still passes Django's CSRF token validation.

The first restore comparison matched all five databases, 1,380 tables, 509,364
rows and all 61,960 source file entries, including 37,293 media files. To support
offline use, only the two existing owners' local password hashes and sign-in
timestamps may differ. A field-level audit against the original custom-format
archive confirms there are no other changed rows or fields in that table. The
final attestation records this approved local-only difference separately; all
other 1,379 table hashes match exactly.

Authenticated HTTP checks pass for all three core workspaces (57 requests, nine
media samples, all vendored assets and four blocked provider routes). Browser
checks pass for all three workspaces with no page errors; six attempted Google
image requests are blocked by local CSP. Kernel egress and provider guards reject
external connections, and Django uses the dummy mail backend. Stop/start testing
preserves both local PostgreSQL and media volumes. The app is left running at
`http://127.0.0.1:8787`. A final read-only source freshness check matches all 1,380
tables and 61,960 files, with the original service unchanged. Desktop shortcuts
are available in `Desktop/Rokkad Legacy` for opening the local app and its
start/stop scripts. The large backup remains protected in LocalAppData instead
of the OneDrive-synced Desktop.

## Decommission gate

**No cloud resource is deleted yet.** Required evidence now passes: complete
download checksums, native PostgreSQL physical verification, all-table/all-file
parity with the documented local-owner credential delta, authenticated
application/media checks, blocked outgoing actions, and stop/start acceptance.
The final source freshness check passes. Retiring the verified legacy-only
instance 55850632 is the sole remaining cloud action; all shared services,
current Rokkad and unrelated instances remain preserved. No removal was
performed because the visible Cloud Manager session expired before the final
action-time confirmation screen could be opened. The owner will perform the
remaining Cloud Manager deletion manually.

Linode account-level access is not configured through the CLI. Initial browser
automation stopped because Chrome's URL could not be established reliably. The
owner subsequently signs in through a normal Chrome window; fresh native-window
observations permit read-only Cloud Manager inspection.

The account lists four instances. The only verified legacy deletion candidate is
`ubuntu-in-maa` **55850632**, a Nanode 1 GB in Chennai, with its 25,088 MB Ubuntu
disk and 512 MB swap disk. Cloud Manager independently confirms zero attached
volumes, no assigned firewall and disabled paid backups. Account resource views
show no custom owned images, volumes, NodeBalancers or reserved IPs; Object
Storage is not enabled. These observations do not authorize unrelated cleanup.

Preserve the other three instances: current Rokkad `rokkad-rls-prod` **106198891**,
`arya-skin` **103345746**, and `ubuntu-in-maa-jsk` **103089576**. Preserve all DNS
zones (`rokkad.com`, `jaishrikrishnajewellery.com`, `drnareshrathod.com`) and their
mail/current-application records. Other optional account services remain outside
the deletion scope unless exclusive legacy ownership is established. Inspection
alone is not a deletion receipt.

Operator scripts and initial private discovery receipts are under ignored
`.tmp/legacy-offline-20261105/`. Durable backup/runtime artifacts use the private
destination above. This isolated historical application does not reintroduce
retired modules or dependencies into current Rokkad.
