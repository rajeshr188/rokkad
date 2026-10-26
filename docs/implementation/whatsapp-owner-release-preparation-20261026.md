---
status: deployed-approved-window-installed
owner: operations
updated: 2026-10-26
tags: [whatsapp, release, receipts, recovery, rollout]
related: [whatsapp-owner-experience-20261026.md, integrated-release-deployment-20261026.md, ../plans/whatsapp-existing-workspaces-rollout-20261026.md]
---

# WhatsApp owner-experience release preparation, 26 October

The owner requests proceeding from the merged implementation and audience plan.
Preparation completes at **12:38 IST on 26 October**. No production reader,
configuration, timer or sending permission changes. The application release and
the proposed future sending window are separately reviewable choices.

## Deployment completed

The owner approves deployment and the dated existing-Workspace setup rollout.
The application and receipt workers are live; the first sender check is
27 October 09:00 IST. See the [actual deployment and final acceptance](whatsapp-owner-release-deployment-20261026.md).
Preparation/implementation checkpoints below retain their original context.

## Exact application candidate

| Binding | Prepared value |
| --- | --- |
| Application source | `7db0982d6c1ffc32f9b37de04f2eebb675be5523`, containing PRs 23 and 24 |
| Accepted live/rollback image | `sha256:8d14e684b71430c073a45a2195603eb2335de878e5200708ec8ad6288539bc2e` |
| Staged host image | `sha256:7719ee8ea8153ae39a6a23fc8a6e7318d1ac14e65f8d44deb1f433a2b927a2a8` |
| Candidate tag | `rokkad:whatsapp-release-20261026-7db0982d6c1f` |
| Static volume | `rokkad-whatsapp-static-20261026-7db0982d6c1f` |
| Canonical source files | 2,200, all hash-verified in both independently built candidates |
| Changed packaged files | Seven, including tests; 12,889-byte source overlay |
| Overlay SHA-256 | `e1755692a3b51635363cf1f9a7b6e229be0cf0da89ffe1828e76a2be7e8e2351` |
| Migrations | None; restricted read-only production migration plan is empty |

The local image differs from the host image because their accepted base image
builds differ. Complete source manifests match. Dependency pins and base Dockerfile
are unchanged; both candidates pass package consistency. The focused runtime
changes are visible setup review/results and bounded no-send receipt matching.

Source acceptance remains the 250 WhatsApp tests, six offline browser states and
all eleven full-CI checks recorded on [PR 23](https://github.com/rajeshr188/rokkad/pull/23).
The candidate also passes database-enforced read-only production acceptance:
30 loan screens, 10 billing screens, the WhatsApp preferences/feedback templates,
six canonical collection comparisons and forced-RLS checks across three Workspaces.
Provider/cloud calls are blocked in page acceptance. Identity features stay off;
web has no sender token and dispatch stays disabled.

## Host inputs and recovery

Exact before/candidate compose, four scheduled-mail bindings, static binding and
today's sender rebind are prepared in a separate root-private staging directory.
The sender's image guard and worker image move together while preserving the
credential, pairing version, JCL-only purpose, today's dates and consumed limits.

The receipt service/timer templates pass actual-host `systemd-analyze verify`.
Instances for numeric Workspaces **1, 2 and 3** are prepared, not installed or
enabled. These workers record authenticated receipts from existing attempts;
they need no outbound token and cannot create or retry a message. Exact prepared
future sender units and their 27–29 October calendar also pass host verification.

The exact host image is encrypted with the accepted recipient, decrypted locally
with the owner-held key, checked through all 28 image blobs, transferred back and
loaded as the identical native host image ID. Temporary plaintext archives are
removed. Its encrypted artifact is published to the existing private recovery
store and independently downloaded/hash-verified. Retained rollback artifacts
and live backup acceptance remain unchanged.

A separate **25-member encrypted package** preserves current/rollback/candidate/
proposed compose, reader, sender, policy and unit inputs, including the protected
existing sender credential. Remote download and local in-memory decryption verify
every member; no private key reaches the host and no plaintext configuration
archive is written. Its ciphertext SHA-256 is
`1b4d1a5a51d2e55eb01ea86ed2254fab8221c03a257db512ad21e5327ef785ba`.

Current and proposed sender/template readiness each pass two provider **GET**
checks through the candidate with a read-only database connection and dispatch
blocked. There are no message POST requests. Twelve fictional offline wrapper
checks pass for dates, quiet hours, exact image/role/policy, validation mode and
token isolation. These are preparation proofs, not owner consent or activation.

The first staging helper references the wrong base manifest and stops safely;
that reference is corrected before successful staging. An initial recovery upload
times out and a Docker Desktop identity check is inconclusive. Final acceptance
uses verified-prefix transfer continuation and an actual exact host reload.
No failed preparation attempt switches a live reader.

## Reviewable deployment procedure

1. Recheck the exact source/image and unchanged live bindings, fresh backup health,
   disk reserve and empty migration plan. Obtain approval for this application
   release, its brief maintenance pause and receipt instances 1/2/3. The staged
   cutover helper requires a separate exact-source/image authorization record.
2. Pause public writes and the previously active work; drain web/background/mail/
   WhatsApp execution. Preserve canonical financial, access, pairing and attempt
   fingerprints. Complete the established encrypted pre-release backup and remote
   verification. No owner/migration credentials or schema operation is needed.
3. Switch compatible application/static/mail bindings and today's image-pinned
   sender together. Install the verified receipt templates. Check restricted
   startup, complete source hashes, canonical parity and read-only pages; validate
   the sender without dispatch. Preserve today's one-attempt/INR 10 permission.
4. Renew truthful exact-image/configuration backup evidence, preserving the prior
   actual database-restore proof and recording unchanged schema. Complete the
   verified post-release backup, reopen writes and restore previously active work.
   Enable the approved receipt instances only after acceptance.
5. On a failure before reopening, restore exact prior compose/static/mail/sender/
   proxy/acceptance inputs and remove only this release's exact new unit/drop-in
   files. Preserve the database and all immutable history; no database restore or
   schema reversal is an application rollback. A failure after reopening requires
   guarded forward recovery and fresh inspection.

The prepared application cutover does **not** install future sending controls.
Its disabled receipt workers are independent of sending permission. No payment,
trial, loan correction, identity lookup or new message is a deployment smoke test.

## Separate proposed sending decision

The [audience proposal](../plans/whatsapp-existing-workspaces-rollout-20261026.md)
now has exact staged controls, a bounded first-attempt wrapper, future compose and
timer inputs: **27–29 October, 09:00–18:00 IST; JCL/JSK/Lakshmi setup only; at most
three cohort first attempts/day, two/contact, INR 10/day**. They are unapproved and
uninstalled. The official October INR card is re-downloaded and unchanged; its
hash is `780d621cef69bd23b34bc30614a21587c7c530044dc26ae5455d0703407d012f`.
See [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing).
The maximum-category reservation remains INR 2.497100, separate from actual cost.

JCL's completed source is not resent. JSK needs its own setup opt-in; Lakshmi's
canonical owner needs pairing and setup opt-in. Only fresh owner-confirmed sources
inside an activated window qualify; test Workspaces, history replay and automatic
retries remain excluded. Audience selection alone did not approve these dates,
counts or spending. If approved later, install the exact recovered proposed inputs
after compatible release and recheck live bindings/owner choices; keep token and
pairing version unchanged. Subscription messaging remains a separate increment.

## Final preparation checkpoint

At **12:38:49 IST**, all three live image/container/start identities, seven timers,
compose/proxy/settings/mail/sender/credential/control hashes match their original
bindings. Receipt units are absent from `/etc/systemd/system`. JCL Delivery 3 is
still Read; all three existing deliveries and attempts remain. HTTPS is 200.
The 12:30 IST backup has remote completion at 12:31:38 IST. Backup health has only
the existing disk warning, with **6,616,608,768 bytes (6.16 GiB)** free, above the
5-GiB stop. No retention/pruning or production data change is part of preparation.

Ignored evidence and operational helpers are under
`.tmp/whatsapp-release-20261026/` and the matching root-private host directory.
The approval decisions are subsequently accepted and executed as linked above.
