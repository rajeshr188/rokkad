---
status: accepted
owner: project
updated: 2026-12-21
tags: [portability, phase-1, business-data]
---

# Owner business copies and Excel exchange

The owner approved one Business Data facility for ordinary current lending.
The [workbook contract](../implementation/simple-business-xlsx-20261121.md)
covers data entry and readable extracts. The original Excel import is still
available for a prepared workspace. An owner restoring an entire business
starts with an empty, writable workspace under the same Cloud account, with
no staff, logo, customers or lending setup. No licence, series, product or
numbering setting should be entered first.

## Owner journey

1. For Excel, export a workbook to see the headers. Keep identifiers as text,
   especially ticket numbers. Preview the rows and confirm that same upload.
2. For a full copy, choose a separate password, prepare the copy and download
   it from recent requests within 24 hours. Keep the password separately.
   An expired trial in read-only mode still permits the owner's export.
3. In the destination select the copy and supply its password. Preview runs
   the restore under the restricted role, checks the result and rolls back.
   Review the counts before confirming. The worker rechecks access, source
   digest and emptiness, then commits atomically with an immutable receipt.
   A failed, expired or already consumed preview cannot authorize another import.
4. Inspect balances, custody and original documents before resuming work.
   A restored register keeps its real numbering state. Never issue against
   two live copies of the same book. Moving operations remains an owner decision.

## Exchange meaning

Cloud package version 6 is the first Cloud encoding of these business facts.
The [common facts reader](../implementation/phase1-business-facts.md) maps Cloud and legacy records. Android should map its IDs and units explicitly.
They must preserve evidence beyond the readable subset or identify a gap.

| Fact | Shared interpretation |
| --- | --- |
| Identity | Source namespace, record kind and stable source key. Local database keys are scoped to the source. Public UUIDs can be remapped on copy. Preserve printed ticket text, licence, series, cutoff, skipped slots, retained aliases and outside-series decisions. |
| Agreement | Capture agreed loan and item terms, historical mappings where present, and all recorded corrections. A missing rule or measurement stays unknown. Never reconstruct from today's defaults. |
| Financial facts | ISO business dates, offset-aware event times, exact decimal strings for Cloud database amounts and rates. A paise-based adapter converts exactly at 100 paise per INR. Keep grams, purity percent and monthly rate units explicit. Preserve zero separately from null. |
| Servicing | Keep accepted balances and their dates, principal allocations, voids, payout evidence, both sides of renewals and actual cash movements separate. |
| Physical evidence | Preserve items, custody events, locations, observations, resolutions, releases and original attachment bytes. A paid loan can remain physically held. |
| Scope | Owner-controlled business data only. Accounts, passwords, grants, billing, portal access, delivery queues, import staging, report jobs and platform configuration do not transfer. |

## Implementation and limits

The [package](../../apps/tenant_apps/data_portability/owner_copy.py) uses the
existing Loans inventory, servicing reference mappings, presentation service,
reviewed register evidence, report worker and package receipts. Only Cloud-signed
copies may use this path. Earlier package profiles keep their origin checks.
No database trigger or RLS policy is disabled. Restore allocates new technical
keys and may consume internal sequence IDs during preview. Business counters
come from the copy. The source remains unchanged.

The worker reads ordered rows in batches and stages a ZIP on temporary disk.
The ZIP contains manifest.json, per-record-type UTF-8 JSON Lines and media
members with SHA-256 references. The encrypted envelope uses a random salt,
scrypt and AES-256-GCM. The job holds only a wrapped, per-copy derived key
while needed. Download and worker access are checked again for the requesting
owner. Preserve Cloud signing key continuity across rotation for restore.
Use the [offline reader](../../apps/tenant_apps/data_portability/read_business_copy.py)
with Python 3.14 and cryptography to access files independently of Cloud.

```text
python read_business_copy.py my-business.rokkad private-copy.zip
```

The reader prompts for the password and creates a new unencrypted file after
authentication. Protect that ZIP like the original records. The offline reader
does not attest Cloud provenance. Cloud independently checks its signature
before parsing any rows.

Keep one report worker on a small host. The current copy limits are 1 GiB,
250,000 rows, 50,000 loans, 20,000 files, 32 MiB per file and 4 MiB per row.
Allow scratch space for the archive, staged bytes and restored media plus
PostgreSQL WAL. At most two available copy requests per workspace are retained.
The worker deletes expired jobs and files. Database rollback cannot undo an
abrupt process death during external storage writes. Inspect unattached files
through existing storage controls before removing anything. Verify proxy body
limits, worker timeouts, scratch space and actual peak memory before rollout.

Infrastructure recovery still requires the protected database, private media,
runtime and operating configuration. This owner copy is never a server restore.
Retain older import reviews, package readers and source evidence. Cross-platform
adapters, older event variants and production-size timings require independent
evidence before claiming support.
