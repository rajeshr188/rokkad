---
status: accepted-local
owner: operations
updated: 2026-11-15
tags: [releases, recovery, cost, artifacts]
related: [2026-10-10-independent-encrypted-database-backups.md, ../flows/development-to-production.md]
---

# Promote verified artifacts and complete retention transitions

The owner authorizes workflow/server optimization during the quiet window before
16 November 08:30 IST. Keep single-host Compose, PostgreSQL, Caddy and R2. The
attached third-party blueprint is reference advice, not an adopted instruction.
No Kubernetes, new queue framework or managed database is needed for this change.

Use full committed revisions, build once outside production from `git archive`,
record source/image/archive identities and verify the same bytes after transport.
Image construction, CI, runtime/static/recovery acceptance and promotion remain
separate gates. Use the existing required CI selection with batched publication;
new operator boundary tests join the existing quality job, not a new hosted job.
Source refs, arbitrary dated checkouts and mutable image tags are not artifacts.

Version the operator backup generator and complete metadata atomically, retaining
the existing compressed custom-format dump and publisher/retention contract.
The host backup and app-runtime identities stay separate. Do not replace the
accepted hourly coverage with a nightly shell pipeline to claim a lower cost.
One parent holds the existing POSIX backup lock across all stages and forwards
its verified descriptor to child operators. This closes the observed race where
maintenance expiry obtained the lock between publication and retention. It
does not bypass locking or add a separate coordination service.

The owner explicitly approves preserving 59 uncovered older local snapshots in
the existing private R2 backup bucket. Protected archives retain the exact old
dump/checksum bytes, outside ordinary expiry. Remote ciphertext verification plus
local authenticated decryption/member SHA-256 verification must precede expiry
of the matching copies, under the existing backup lock and fresh metadata checks.
This is a one-time closure of the old transition, not an automated exemption from
matching coverage or a new backup framework. No private key enters production/R2.
Historical runtime compatibility is not rewritten as current compatibility.

Receipt matching runs in one bounded isolated sequential cycle with the same
three explicit scopes and command limit. Existing durable source transactions,
RLS and no-send behavior remain. Timeouts and non-overlap must preserve job
freshness; failure of one scope must not starve the others. Old timer templates
remain available for exact configuration rollback.

Production's live application source/schema is fixed through these operations.
The built accepted-main image is a candidate, not an implicit app release. Keep
runtime/DB/proxy volumes and all unique source/evidence protected. Resource caps,
storage comparisons and successful upload checks do not establish a smaller
host's performance or a new restore acceptance. See the execution record and
flow for completed checks and explicit remaining limits.
