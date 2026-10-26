---
status: deployed
owner: project
updated: 2026-10-26
tags: [release, subscriptions, loans, party, whatsapp, recovery]
related: [worktree-checkpoint-20261025.md, loan-lifecycle-release-preparation-20261023.md, whatsapp-setup-activation-20261026.md, subscription-journey-20261025.md]
---

# Integrated release preparation, 26 October

## Deployment completed

The owner approves this exact six-migration scope and maintenance pause. It is
deployed at **07:07 IST on 26 October**, with recovery, source/schema/static,
financial/data parity, reader/sender and pre/post backup acceptance passed. See the
[actual deployment record](integrated-release-deployment-20261026.md). The
preparation checkpoints below retain the earlier baseline and reviewed procedure.

## Preparation scope

The owner authorizes completing PR 20 integration and preparing the remaining
production release separately. This packet proposes one complete integrated
application release, including the older merged lifecycle/density/staff work and
the new subscription journey. The identity sandbox schema is included for source
compatibility; its feature and self-test flags remain off, with no paid identity
activation. The required expanded-scope approval and deployment are now recorded above.

## Integration and source binding

Reviewed source `b09f3fb438815cce73978c49a831c448f7290e68` merges through
[PR 20](https://github.com/rajeshr188/rokkad/pull/20) as
`3f32c80dba7c110bbbc23c11cecd5fd3b3f43a4f`; local and remote main advance to that
merge. All eleven required checks pass on the exact reviewed head in
[full CI run 40232660337](https://github.com/rajeshr188/rokkad/actions/runs/40232660337),
including all 3,184 Loans cases, 987 portability/WhatsApp cases, 422 boundary cases,
352 billing/mail cases and 43 rates cases. Quality and foundation/image checks
also pass; the standalone documentation-only job is intentionally skipped by this
full selection. The previous accepted application checkpoint remains retained.

The offline candidate and separate host build verify **2,197 canonical files**
against the Git-exported manifest. The source overlay changes 224 packaged files
from the accepted performance base, including runtime and verification helpers.
There are no removed base files or changed dependency pins/base Dockerfile.
Both images pass installed-runtime lock verification and package consistency;
local and server image IDs differ because they use independently built base images.
Every canonical file in merged main also matches the reviewed manifest and both
staged candidates; the ignored release packet records that complete equivalence.

| Artifact | Exact identity |
| --- | --- |
| Reviewed source tree | `64c8220fe0ca2bfc6489ae46c286e9057a3db1a1` |
| Candidate tag | `rokkad:integration-release-20261026-b09f3fb43881` |
| Local image | `sha256:99e06dc08f1f00b0e7edb54f77c746b4fcdbce070dee0259108c69c11dce3c2a` |
| Server image | `sha256:8d14e684b71430c073a45a2195603eb2335de878e5200708ec8ad6288539bc2e` |
| Source-overlay SHA-256 | `4c66375f5c1bb254bd93d28ae3a7d9014d28722b25ba12bdb26e6eca64c4354c` |
| Source-overlay size | 564,539 bytes |
| Separate static volume | `rokkad-integration-static-20261026-b09f3fb43881` |

Ignored evidence is under `.tmp/integration-release-20261026/`, with corresponding
root-private staging under the existing production deployment directory. It
includes source hashes, local/host candidates, the actual pending migration plan,
catalog ownership, dependency acceptance and production baseline. No credentials,
customer exports or database dumps belong in these source artifacts.

## Six-migration scope

The staged image reads the actual production migration graph with a restricted
runtime connection and database-enforced read-only transaction. It sees exactly
the following six pending migrations, with no reverse step:

| App | Migration | Scope |
| --- | --- | --- |
| accounts | `0003_userprofile_ui_density` | Personal presentation preference |
| loans | `0101_mistaken_closure_evidence` | Immutable closure-correction evidence and guards |
| data_portability | `0034_mistaken_closure_profile` | Compatible servicing bundle and downgrade guard |
| party | `0004_sandbox_kyc_session` | Workspace-owned sandbox sessions, forced RLS and parent guard |
| party | `0005_sandbox_self_test_consent` | Explicit versioned self-test consent field |
| party | `0006_sandbox_kyc_usage` | Uncharged immutable retrieval observations and source guards |

The earlier three-migration lifecycle packet is historical preparation. Its
baseline and cutover scripts must not be reused unchanged. Adding Party migrations
is an explicit part of this proposed full-source release, not an extension of the
earlier deployment permission. A narrower release would require a separately
reviewed source manifest and migration plan.

Fresh catalog checks confirm the existing migrator's ownership of affected
Accounts/Loans tables and the portability guard function, public-schema CREATE,
and SELECT on the bootstrap-owned restore-batch table. That table is referenced,
not altered. The migrator remains the separate non-superuser/BYPASSRLS role;
preparation opens no owner connection. New Party objects require the same
owner-only migration process and existing runtime-grant/RLS contract. Recheck
actual ownership and privileges immediately before cutover.

## Pre-deployment baseline and WhatsApp dependency

The read-only baseline at **02:28 IST on 26 October** sees the live WhatsApp web
image `sha256:c89aebcb7f3be7992991c74199af3eee23fec0f4fc5b13d012c2a8ce795c1f72`.
Monitoring and reports retain
`sha256:fe27a69ed8adbbb9dafb01fe22e8b66992f7ff2fc44ed95ab21523f7039cfccc`.
All three container identities/start times remain unchanged throughout staging.
The new candidate runs only as temporary verification containers; no migration,
live reader/static binding or scheduled-reader change occurs.

The fresh scheduled-reader inventory also differs from the old lifecycle baseline:
platform-mail dispatch uses the paid-access image
`sha256:da861f15d22592a4e4d8dbaa88fe6db64524b40e6fd092fd9adabb250b7a249e`;
mail feedback, recovery and health retain the performance image above. All four
mail timers plus storage inventory and production backup are active, alongside
the separately dated WhatsApp timer. Preserve their actual configurations and
routine receipt policy when coordinating readers; no timer or binding is changed.

Production web has setup intake enabled, sending disabled and no sender token.
Identity sandbox and self-test are off. Candidate production-settings preflight
preserves those states and generates hashed density, loan-entry, paper-entry,
recurring-checkout and WhatsApp-pairing assets in its separate volume.

The separately deployed WhatsApp sender pins the current web image in
`setup_worker_host.py`, both when checking the live container and when starting
its restricted worker. A new web image therefore requires coordinated sender
rebinding, read-only sender validation and renewed encrypted sender-recovery
evidence. Preserve the exact credential isolation, pairing/configuration version,
JCL owner/cohort, setup-only purpose, one first attempt, INR 10 cap and
**26 October 09:00–18:00 IST** deadline. Pause the sender during cutover; do not
create or promote a request as a release test. After that window, the dated sender
must remain closed; an application release cannot authorize another day or cohort.

Backup health has current local/remote completion evidence and only the existing
below-8-GiB warning. Post-staging free space is **7,311,978,496 bytes (6.81 GiB)**.
The 5-GiB stop and staging reserve still apply. No artifact pruning is included.
The new candidate's full encrypted runtime recovery and renewed acceptance are
cutover prerequisites; staging does not replace those proofs or current backup
acceptance for the live WhatsApp image.

## Prepared cutover procedure, executed after approval

1. Revalidate the approved source/image/static identities, all six migrations,
   current readers/timers, capacity and actual DDL ownership. Complete exact-image
   encrypted recovery/download verification for the candidate and retained
   rollback images. Preserve current paid-access and WhatsApp configuration.
2. Pause public writes and drain financial, monitoring, report, scheduled-mail and
   WhatsApp work. Record the actual pre-cutover active states and canonical
   financial/custody/numbering/access/pairing/attempt fingerprints. Complete the
   established encrypted pre-migration full backup and remote verification.
3. Use only the existing owner-only migration process. Inspect
   `python manage.py migrate --plan --settings django_project.settings.migration`
   and stop unless it matches this exact six-migration set. Apply through the same
   settings; never supply owner credentials to web or workers, and never fake a
   migration.
4. Coordinate all long-running and scheduled application readers on the compatible
   candidate/static assets. Rebind the separate sender only within its retained
   dated permission. Verify restricted roles, forced RLS, runtime grants, complete
   migration state, schema/static startup and paused canonical parity.
5. Read the subscription/setup/invoice and loan entry/review/repayment/release
   screens under their existing Workspace authority. Preserve current payment
   agreements, access and team grants. Do not initiate a payment, trial, mandate,
   cancellation, receipt, identity retrieval, loan correction or message as a
   smoke test. Restore only previously active work after acceptance, respecting
   the WhatsApp deadline, then complete a verified post-release backup.

## Recovery limits and later work

Before reopening writes, a schema rollback requires an explicitly checked reverse
graph: Party 0006/0005/0004 only if both new tables are empty; portability 0034
before Loans 0101; Accounts 0003 before the old reader can create profiles. The
Accounts reversal discards density preferences. Validate the exact reverse plan
and all old readers before reopening; reverse-migration availability alone is not
permission to erase retained evidence.

After correction/bundle-10 evidence or sandbox session/usage history exists, keep
compatible schemas/readers and repair forward. Never drop immutable history or
restore an old database over later legitimate work as an ordinary app rollback.
D00062's correction retains its separate financial/custody review and explicit
confirmation. Paid identity still needs durable provider dispatch, delivery
evidence, provider terms and selected pricing/caps. Billing renewal/failure and
settlement acceptance and broader WhatsApp rollout remain separate work.
