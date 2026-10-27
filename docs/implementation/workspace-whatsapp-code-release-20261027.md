---
status: deployed-code-only
owner: project
updated: 2026-10-27
tags: [whatsapp, workspace, deployment, migration, acceptance]
related: [workspace-whatsapp-release-preparation-20261027.md, workspace-whatsapp-acceptance-20261027.md, ../plans/workspace-whatsapp-cloud-integration-acceptance.md]
---

# Workspace WhatsApp workflows deployed; JCL connection remains pending

The owner approves encrypted image/configuration publication and the eight-migration
code-only release in `call_560628dce2c0401387a3b71f33e09b62`.
[PR 32](https://github.com/rajeshr188/rokkad/pull/32) merges as
`cdae10fc98684a3a89bc6cfe8014a1b5c55e71e6` after all eleven required hosted checks pass
at approved source `4d104935eb5eed17dfd4a94324708740152103d6`. The merge tree equals that exact
reviewed source. Production runs `sha256:39b4905fca1b781951f04b1870017a040f2bf3fe1f4165cd1d04efe3147f58bf`. Application acceptance completes
at 2026-10-27T08:30:59.881715+00:00; this record includes the post-release backup acceptance.

Optional business contact and distinct WhatsApp sender collection, pending setup
status, sender/callback checks, controlled connection-test workflow and customer
challenge/consent/STOP code are installed. Ordinary setup can continue while
WhatsApp is pending. These capabilities have separate activation gates: the
connection-test policy and customer challenge allowlist remain empty, JCL has no
integration credential, and general customer sending stays disabled. No SMS
provider or login workflow is activated.

## Verification

| Check | Observed result |
| --- | --- |
| Source/readers | 2,229 source hashes match each of web, monitoring and reports; four scheduled mail readers align with the same image. |
| Migrations/runtime | All eight additive owner migrations applied; no pending migration. Runtime remains NOSUPERUSER/NOBYPASSRLS and has no migration credentials. |
| Tenant isolation | Four new evidence tables retain forced RLS; 165 protected models are registered. |
| Existing data | 89 paused canonical tables preserve original columns/rows; 15 financial samples match. No database restore or schema reversal. |
| Screens | 30 loan, 10 billing and 12 WhatsApp screens plus six collection comparisons pass under restricted read-only access. |
| Installed senders | Existing setup/subscription workers pass check-only validation; no new source, test run or outgoing attempt is created by this release. |
| Recovery | Exact image recovery checks 31 OCI blobs. Refreshed prepared configuration verifies 105 members; actual deployed configuration verifies 104 members after decryption with the established key. |
| Backups | Pre/post operational backups, remote download and retention acceptance pass. Existing low-disk warning remains. |
| Public site | HTTPS 200 after a 377.048-second successful maintenance cutover. |

Encrypted artifacts use the existing private `rokkad-production-backups` bucket,
`releases/v1/` prefix and established recipient. No private key reaches the server;
no new key/custody task. Configuration recovery excludes migration-owner and new
JCL credentials, database contents and media. Operational database/media backups
remain the separate established backup workflow.

## Deployment prerequisite and rollback limits

The first maintenance attempt applies Orgs0012/0013 and Notify0004/0005, then
Notify0006 fails atomically because bootstrap-owned `platform_whatsapp_contact`
lacks REFERENCES for `rokkad_prod_owner`. Previous code/configuration and schedules
are restored with HTTPS200, preserving the additive schema and business data.
Only REFERENCES on that exact table is granted to the migration owner. Table
ownership and runtime privileges do not change. Check this prerequisite before
reproducing the migration in another environment; never widen runtime permissions.

The original schema-only rehearsal stripped ownership/ACLs and concealed that
prerequisite. The fresh successful rehearsal preserves production owners and
ACLs, copies no business rows, uses fictional fixtures, applies the remaining
migrations and validates candidate restricted startup, forced RLS and phone
revision behavior. Previous-image compatibility checks cover startup/read-only
behavior only. The old ORM cannot create a Workspace against the new required
Company columns without values; the scratch fixture exposed this limitation.
Do not treat the prior image as fully write-compatible. A future rollback must
keep affected creation workflows unavailable until a tested forward correction
or independently validated insert compatibility is installed.

Three superseded fictional rehearsal databases are archived, verified and retired
to meet the unchanged release free-space threshold. The latest successful
ownership-preserving rehearsal remains `rokkad_wa_schema_20261027_privileges2`.
Failed-attempt logs/proofs remain under `attempt-1-preserved`. No production
database, recovery backup or rollback image is deleted.

## Preserved owner rollout and next connection

Policy `owner-updates-20261027-v1` remains 27–29 October, 09:00–18:00 IST,
three total first attempts/day, two/contact and INR10/day reserved across the
existing setup/subscription senders. JCL retains pairing revision9, setup and
subscription choices true, service false and its earlier Read delivery history.
Other owner choices are untouched. Web dispatch remains false with no outbound
token. Service has no sending binding/timer. No backfill or automatic retry is added.

Fresh authenticated JCL setup GET confirms an empty credential form, callbacks off,
sender number not yet saved and the canonical callback
`https://rokkad.com/w/jcl/notifications/webhooks/whatsapp/cloud/`.
JCL's Meta phone asset ending2536 is Connected and initially has zero partners; its separate
messaging account `1845603269778871` is Approved, business Unverified and has no
payment method. Account approval is distinct from business verification/billing.

The owner then approves both limited partner grants in
`call_b018bbcbb4084e49bfefee5d17b4e58d`. Meta confirms Partner assigned for each,
and both Partners tabs show Rokkad with the exact partial permissions: phone asset
`1839207803762347` has Messages plus automatic Phone numbers (view only); messaging
account `1845603269778871` has Message templates (view only). JCL retains ownership.
Full access/manage remain off. No token or message is created. The existing Rokkad
WA Runtime still has only its original three platform assets; no JCL access is
assigned to it. The owner next approves the separate runtime and three limited
asset assignments in `call_6b3946b5ef424533958dad45eac91005`. Meta rejects the long
name, then creates **JCL WA Runtime**, ID `61596147831487`, Employee, owned by Rokkad.
Reloaded Assigned assets confirms exactly Rokkad Platform Develop app (automatic
View insights/Test app), JCL phone Messages/automatic read-only phone, and JCL
messaging-account read-only templates. No platform sender asset is selected.
The first tab detaches during picker loading; a fresh tab reopens the same created
identity without duplication, then the approved three-asset assignment succeeds.

A token wizard is now staged for Rokkad Platform, 60 days, only
`whatsapp_business_management` and `whatsapp_business_messaging`. Generate token
has not been clicked. It also installs the app for this system user. A one-use
encrypted browser handoff and CurrentUser DPAPI custody pass synthetic encryption
roundtrips under the intended Windows login; no secret/plaintext file or new
recovery-key custody is involved. Proposed token storage is a private Windows-local
file outside the repository. Generation/app installation/custody require separate
action-time approval. Subsequent JCL-specific credentials, current API-version validation,
sender/callback acceptance, genuine template approval and a separately authorised
one-run live test remain. Never reuse the platform sender's credential for JCL.
Tech Provider access verification and App Review remain separate external gates;
no App Review submission is made by this release.

The root checkout retains pre-existing work at `23db5061`; no reset/clean is run.
Merged application source is in the pinned acceptance worktree; this release
record uses the isolated documentation branch based on `cdae10fc`.

Private local evidence is `.tmp/workspace-whatsapp-release-20261027/`:
`deployment-complete.json`, `live-status.json`, `schema-rehearsal.json`,
`retry-permission.json`, `scratch-retirement.json`, `jcl-partner-grants.json`, `jcl-runtime-assets.json`, recovery receipts and the
JCL deployed-screen/partner-draft captures. No credentials or full personal
numbers enter repository documentation.
