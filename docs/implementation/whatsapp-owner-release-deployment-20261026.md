---
status: deployed-approved-window-installed
owner: operations
updated: 2026-10-26
tags: [whatsapp, deployment, receipts, rollout, recovery]
related: [whatsapp-owner-release-preparation-20261026.md, whatsapp-owner-experience-20261026.md, ../plans/whatsapp-existing-workspaces-rollout-20261026.md]
---

# Owner WhatsApp release and approved existing-Workspace window

The owner selects **Deploy and approve dated rollout** after reviewing PR 25.
The application release reopens at **12:58:05 IST on 26 October**. The approved
future setup controls reopen at **13:13:00 IST**; final live and recovery acceptance
passes at **13:19 IST**. The dated sender's first check is **27 October, 09:00 IST**.
No new setup source, outgoing message or attempt is created by these operations.

## Accepted application and receipt processing

| Binding | Accepted value |
| --- | --- |
| Application source | `7db0982d6c1ffc32f9b37de04f2eebb675be5523` |
| Running image | `sha256:7719ee8ea8153ae39a6a23fc8a6e7318d1ac14e65f8d44deb1f433a2b927a2a8` |
| Image tag | `rokkad:whatsapp-release-20261026-7db0982d6c1f` |
| Static volume | `rokkad-whatsapp-static-20261026-7db0982d6c1f` |
| Canonical packaged files | 2,200 per reader, all verified |
| Migrations | None; restricted startup and empty migration plan pass |
| Previous image retained | `sha256:8d14e684b71430c073a45a2195603eb2335de878e5200708ec8ad6288539bc2e` |

Visible setup review/results and the native confirmation feedback are live.
The three long-running readers and four scheduled-mail readers use compatible
image/static bindings. Restricted database roles, commands, resource limits,
mail policy and independent financial/access truth are preserved.

The verified `rokkad-whatsapp-receipts@.service` and timer are installed, with
instances **1, 2 and 3 enabled**. All three actual services complete successfully.
Each checks at most 100 matching deliveries per run within one explicit Workspace.
It has no outbound token, provider IO, source creation, claim recovery or retry.
Receipt processing continues independently of sending dates and current consent.

## Approved sending controls, installed before their start

| Control | Active dated configuration |
| --- | --- |
| Policy version | `existing-setup-first-attempt-20261027-v1` |
| Dates and hours | 27–29 October 2026, 09:00–18:00 IST each day |
| Exact cohort | JCL: Workspace 1 / owner 1; JSK: Workspace 2 / owner 1; Lakshmi: Workspace 3 / owner 4 |
| Purpose | Requested setup guidance only, using the existing approved English setup template |
| Daily ceilings | Three cohort first attempts, two per contact, INR 10 conservative reservation cap |
| Source | Genuine current pairing, separate Workspace setup consent and fresh owner review/confirmation within the activated window |
| Replays and failures | No capture promotion, historical backfill, manufactured re-pairing or automatic retry |
| Deadline | No catch-up or automatic extension beyond 29 October at 18:00 IST |

The installed timer reports **27 October 03:30 UTC / 09:00 IST** as its next run.
The ordinary sender invoked on 26 October returns `window_open=false`, zero
provider requests and zero dispatches. All ten operational timers are active.
No future BudgetDay is created. Today's consumed row remains one reservation of
**INR 2.497100**, separate from actual provider charges; its fingerprint/counters
and all earlier attempts remain intact.

Web still holds no sender token and dispatch stays off. The separate sender uses
the existing protected credential and configuration version
`setup-20261026-token-rotation-1`. Pairing remains revision 9 for the JCL/JSK owner;
changing cohort/dates does not require another pairing. Subscription choices are
false for all three business targets; subscription/service/borrower sending is
not activated by this setup scope.

## Owner readiness at final acceptance

| Workspace | Current state | Next ordinary owner action |
| --- | --- | --- |
| JCL | Setup opted in; Delivery 3 remains Read; three historical deliveries/attempts retained | Continue through the received link. No repeat message or artificial re-pairing. |
| JSK | Same verified revision-9 owner pairing; setup choice false; no delivery/attempt | Save JSK setup opt-in. From 27 October 09:00 IST, prepare, review and confirm a fresh guidance request if wanted. |
| Lakshmi | Canonical owner has no pairing or setup consent; no delivery/attempt | That owner signs in, pairs their own number and saves setup opt-in. Confirm a fresh request only during the approved window. |

The ordinary account page is `https://rokkad.com/app/account/whatsapp/`.
Do not confirm an unsent preview before the approved start as a substitute for a
fresh in-window request. Test Workspaces remain outside the named cohort.

## Deployment, safeguards and recovery

The application pause lasts **549.734 seconds**. Its checks preserve 89 canonical
table fingerprints and 15 financial/policy samples; 30 loan and ten billing screens
pass restricted read-only acceptance. No schema or owner-credential operation is
performed. The established pre-release snapshot is 12:49:41 IST, remotely verified
at 12:50:36; the post-release snapshot is 12:54:51, remotely verified at 12:55:58.

The first dated-control attempt stops on an environment guard: background readers
did not previously have a pilot variable. Exact prior application/sender bindings
are restored at **13:02:25 IST**, without database restore or schema reversal.
The guard is corrected to permit only the approved pilot input to be added or
replaced, with every other rendered service setting equal. A fresh backup after
that runtime restart restores the existing backup-freshness gate while the site
is open. The successful retry has **198.238 seconds** of maintenance and preserves
the same 89 table fingerprints. The final snapshot is **13:13:00 IST**, remotely
verified at **13:14:38 IST**.

Actual service validation also aligns `ReadWritePaths` with the new dated sender
directory; all other unit bytes remain unchanged. A temporary runtime override
runs the **actual hardened service** with `--check`, retaining its credential and
filesystem restrictions. It passes with no message POST. The exact temporary
override is removed and ordinary ExecStart restored. This supplements syntax and
transient-process checks; those alone did not prove the unit's writable path.

The exact image recovery proof and reviewed 25-member preparation/rollback package
remain retained. A new **15-member active-configuration package** includes the
actual compose/mail/receipt/sender units, corrected sandbox, policy, authorization,
restore ownership and existing credential. Remote download and local in-memory
decryption verify every member. Policy/script/timer/credential bytes match the
reviewed inputs; the service differs only by its verified writable-directory fix.
The active ciphertext SHA-256 is
`c96db513fbf9dcbe8af5ea7d3e41a12027f842a4be89855b2cc1b3d9b4dd8527`.
The private key never reaches the host and no plaintext configuration archive is
written. Backup acceptance points to the verified actual binding/recovery proof.

Final acceptance checks HTTPS 200, six public hashed assets, both owner account
pages, the three running readers with zero restart/startup errors, current pairing,
consent/history, all receipt services and the closed-today sender guard. Identity
features remain off. Backup health has only the existing disk warning, with
**6,602,027,008 bytes (6.15 GiB)** free. Existing backup retention runs normally;
there is no ad hoc pruning, customer database restore or business smoke-test action.

Ignored receipts are under `.tmp/whatsapp-release-20261026/`; host application
and active-window evidence are in the matching release and
`whatsapp-existing-rollout-20261027` root-private directories.
