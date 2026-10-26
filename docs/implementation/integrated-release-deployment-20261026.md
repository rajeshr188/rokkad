---
status: deployed
owner: operations
updated: 2026-10-26
tags: [deployment, release, loans, subscriptions, party, whatsapp, recovery]
related: [integrated-release-preparation-20261026.md, whatsapp-setup-activation-20261026.md, subscription-journey-20261025.md, loan-lifecycle-release-preparation-20261023.md]
---

# Integrated release deployed, 26 October

The owner explicitly approves the prepared full-source release, its six migrations
and a maintenance pause. Production reopens at **07:07:02 IST on 26 October** after
**530.262 seconds (8 minutes 50 seconds)**. This ships the subscription journey
and the previously merged lifecycle/density/staff work. Identity schema is present
for source compatibility; sandbox, self-test and paid identity remain disabled.

## Accepted source and schema

| Binding | Accepted value |
| --- | --- |
| Reviewed application head | `b09f3fb438815cce73978c49a831c448f7290e68` |
| Main integration | PR 20, `3f32c80dba7c110bbbc23c11cecd5fd3b3f43a4f` |
| Full CI | [40232660337](https://github.com/rajeshr188/rokkad/actions/runs/40232660337), all eleven required checks pass |
| Running image | `rokkad:integration-release-20261026-b09f3fb43881` |
| Running image ID | `sha256:8d14e684b71430c073a45a2195603eb2335de878e5200708ec8ad6288539bc2e` |
| Static volume | `rokkad-integration-static-20261026-b09f3fb43881` |
| Canonical source files | 2,197, exact across the reviewed source, merged application and each running reader |

The separate owner-only process applies exactly:

- `accounts.0003_userprofile_ui_density`
- `loans.0101_mistaken_closure_evidence`
- `data_portability.0034_mistaken_closure_profile`
- `party.0004_sandbox_kyc_session`
- `party.0005_sandbox_self_test_consent`
- `party.0006_sandbox_kyc_usage`

The process uses ordinary Django `migrate --settings django_project.settings.migration`,
with an exact native plan check and no fake migrations. Web, monitoring, reports,
scheduled mail and the separate sender retain the restricted runtime role. New
Party tables have forced RLS, the expected runtime grants and an empty final
migration plan. No membership, Workspace workflow or billing policy is changed.

## Recovery proven before maintenance

The exact server image is encrypted, decrypted locally with the existing owner-held
key, checked through its complete image/blob graph and loaded back as the identical
image ID. The ciphertext is published and independently downloaded/hash-verified
in the existing private runtime-recovery store. The private key never goes to the
server; retained predecessor images and static volumes remain available.

A remotely verified encrypted production backup is actually restored into a new,
isolated local PostgreSQL 16 container. External integrations are disabled and no
port is published. The six owner-only migrations and model/schema check pass;
fingerprints across **225 existing tables** match before and after, excluding the
new density column. Every existing content-type/permission row also matches, with
only the expected **two new content types and eight permissions** added. The
temporary database/container/volume/network and protected plaintext temporary
files are removed after the successful check; encrypted recovery evidence remains.

Initial rehearsal-harness readiness/settings problems are corrected before any
production pause. The ownership check also identifies that a pre-created restore
target must reproduce production's database owner: **`rokkad_prod_owner`**, with
public schema owned by **`pg_database_owner`**. A bootstrap-owned target does not
reproduce that CREATE authority. The corrected final rehearsal uses the actual
ownership and non-secret role metadata; production ownership/grants are unchanged.

Two additional seven-member recovery packages preserve the exact sender and
compose/scheduled-mail bindings, including restore-ownership metadata. Both are
encrypted with the accepted recipient, published/downloaded/hash-verified and
decrypted locally only in memory. No plaintext configuration archive is written.
The actual live bindings match those recovered bytes. Stale schema-unchanged
compatibility metadata is replaced by this release's actual restore proof.

## Protected cutover and acceptance

The production proxy temporarily returns 503, the seven previously active timers
pause, scheduled work drains and monitoring/reports stop. A fresh full backup
completes before web stops and the owner-only migration begins. Existing source,
financial, custody, numbering, access, policy, pairing and attempt evidence is
compared while public writes and background work are closed.

Acceptance passes:

- **89 canonical tables** retain their paused row counts and fingerprints.
- **15 financial/policy/access samples** match through the canonical readers.
- **30 loan pages and 10 subscription/invoice pages**, across three Workspaces,
  render through the restricted role in database-enforced read-only transactions.
  Provider/cloud calls are blocked in that page acceptance process.
- The source check verifies all **2,197 files per reader**; web, monitoring and
  reports run the same accepted image with their existing environment, commands,
  user and resource limits. Four scheduled-mail readers use compatible image/static
  bindings and pass startup checks. Routine receipt policy is preserved.
- Public HTTPS and six hashed density/loan-entry/paper-entry/checkout/pairing
  assets match the deployed bytes. There are no startup tracebacks.
- A verified post-migration full backup completes before reopening. Its local
  snapshot is **07:04:13 IST**, with remote completion at **07:05:04 IST**; the
  pre-migration snapshot is **06:59:05 IST**, remotely completed at **06:59:57 IST**.

All seven previously active timers resume after acceptance. Final health at
**07:07:32 IST** has only the existing below-8-GiB warning, with
**6,651,949,056 bytes (6.19 GiB)** free, above the stop/publication reserve.
The ordinary accepted backup/retention policy runs; no ad hoc artifact cleanup
or production database restore occurs.

## WhatsApp and remaining boundaries

The sender's web-image check and worker invocation are rebound to the accepted
image. The actual credential-isolated sender passes read-only role/provider/template
validation without dispatch. Pairing and setup-only choices remain current at
revision 9; credential, configuration version, dated controls and history are
preserved. Web has no sending token and web dispatch remains off.

The permission remains **JCL setup only, 26 October 09:00–18:00 IST, one first attempt
and INR 10**, after a fresh owner-reviewed/confirmed request during that window.
The next check is **09:00 IST**. No future date, category, cohort or retry is added.
Activation/deployment creates no setup request or outgoing message.

D00062's actual correction still needs its separate graph review and confirmation.
No loan correction, payment, mandate, trial, extension, identity retrieval or
operator-created mail/WhatsApp message is used as a smoke test. Actual renewal,
failure/settlement acceptance, provider terms and durable paid-identity dispatch/
delivery remain separate work. Recovery after new immutable correction/identity
history must retain compatible schemas and repair forward; never erase later
legitimate work by restoring an earlier database.

Exact private execution and acceptance evidence is retained under ignored
`.tmp/integrated-deployment-20261026/` and the matching root-private host directory.
