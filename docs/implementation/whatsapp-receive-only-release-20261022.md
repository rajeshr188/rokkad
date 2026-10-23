---
status: deployed-receive-only-verified
owner: project
updated: 2026-10-22
tags: [whatsapp, release, migration, recovery]
related:
  - whatsapp-pr12-technical-review-20261022.md
---

# WhatsApp receive-only release: 22 October

This record owns the receive-only code release and its dated acceptance. The owner
subsequently approves separate operator custody and one live JCL setup attempt;
that attempt is accepted by Meta's API and then fails delivery with 131042.
General sending remains off. The separate role/custody and nonzero attempt count
are recorded in the [later pilot record](whatsapp-jcl-live-pilot-20261022.md), not
inferred from this release's migration-only approval.

The owner says “proceed” after the recommendation to merge PR 12 and perform a
receive-only rollout. This authorizes that release, not outbound activation,
privacy-maintenance provisioning or a real send.

[PR #12](https://github.com/rajeshr188/rokkad/pull/12) is merged at
`b043c27c465926035a77424d31529e12301ca9d0`. Its Git tree
`f6444ee0cb3fc93cbe2a998c7a122bb87d1f1575` equals reviewed head
`d7f07e8c0f4caf7cc2868398e86a6df21fd12389`, which passed all eleven selected
[CI checks](https://github.com/rajeshr188/rokkad/actions/runs/39738314982).
Maintained main is fast-forwarded; unrelated root/review work is preserved.

The explicitly approved retry completes on 22 October at 14:08 IST. Migration
0005 and existing runtime-grant alignment succeed under the actual schema owner.
The temporary credential file is removed, all readers switch to the verified
image, public HTTPS reopens and six original timers resume. The second write
pause is 475.635 seconds. Canonical business rows are unchanged during the pause;
financial/policy parity passes for three Workspaces and 15 samples. No financial
posts, loan corrections or WhatsApp intents are created by the release.

[Merged-main CI](https://github.com/rajeshr188/rokkad/actions/runs/39743143847)
passes all eleven selected checks at `b043c27c`. The live restricted read-only
WhatsApp check passes: forced RLS, one seeded lineage, no privacy actions/outbox
events, no maintenance role, unchanged legacy table ownership, no pending
migration and a private owner-preferences GET with revision form/no-store headers.
Inbound remains enabled; intent creation/dispatch are false and the token absent.
Final acceptance passes at 14:13 IST. All three readers verify the exact 2,067
files, four scheduled readers are aligned and six timers are active. Thirty
read-only screens, closing/dashboard checks and four hashed public static assets
pass, with zero startup errors. Both pre- and post-release backup cycles pass
their existing remote download and retention checks. These are normal release
backup cycles, not a new customer-database restore rehearsal. The final JCL
readback retains pairing revision 4/setup-only choices and zero setup requests,
deliveries or attempts. Sending remains disabled and the credential file absent.
Final nonsecret acceptance is retained at
`.tmp/whatsapp-receive-only-20261022/acceptance.json`; previous image, volumes,
encrypted recovery artifact and failed-attempt evidence are preserved.
The following attempt/rollback sections retain the earlier evidence and are
superseded by this successful deployment.

## Prepared and verified

Server image `rokkad:whatsapp-receive-only-20261022-b043c27c4659`, ID
`sha256:785d06e8e83cd16ef98f060ed4bf54661f6018ecf94cc5ecb743c77d8a184fec`,
contains all 2,067 reviewed packaged files. It uses the cached current runtime
without dependency downloads. All three live readers matched the previous
2,059-file dashboard baseline before preparation. The expected pending plan is
only `platform_whatsapp.0005_privacy_recovery`.

The application-only encrypted recovery artifact is downloaded, decrypted
locally, checked against all source files and loaded back on the server. Its
archive digests and indexed image ID pass. No database or private configuration
is downloaded for that image verification; the private backup key stays local.
Static assets are collected in a separate candidate volume. Current credentials,
sender binding and outbound configuration remain unchanged.

Release evidence and prepared helpers are retained in the original workspace at
`.tmp/whatsapp-receive-only-20261022`, and on the existing server under
`/home/rokkad/deploy/cutover-20260924/whatsapp-receive-only-20261022`.

## Attempt and rollback

The maintenance window stops external writes and drains the existing readers.
The normal pre-release backup cycle succeeds, including its existing remote
readback/retention checks. Business-record fingerprints and financial/policy
samples are captured before migration.

The configured migration login is `rokkad_prod_owner`, while the older WhatsApp
delivery table belongs to `rokkad_bootstrap`. Preflight checked the pending plan
but missed this ownership mismatch. The first `ADD COLUMN` fails with “must be
owner of table platform_whatsapp_delivery”; the atomic migration rolls back.
Read-only checks confirm no migration 0005 record, no `redacted_at` column and no
PrivacyAction table. Business-record fingerprints still match. No production
table ownership or role membership is changed to work around the mismatch.

Automatic approval review rejects retrieving the existing database-owner password
from the database container: the rollout approval did not specifically authorize
that credential source. The proposed recovery command does not execute. No such
password is retrieved and no temporary owner-connection file is created. No
alternative credential or indirect privilege workaround is attempted.

The previous application, original routing and all scheduled readers are restored.
The rollback succeeds, then a final status-writing call fails because its imported
helper lacks `datetime`. A separate read-only verification confirms the restored
state and corrects only that status record. This bookkeeping error does not undo
the completed rollback or require another service restart.

Verified rollback acceptance:

- Public HTTPS returns 200; the three original readers run the original image
  with unchanged environments, and all six original timers are active.
- JCL retains verified pairing revision 4, current sender binding and setup-only
  choices; no setup request, delivery or attempt exists.
- Intent creation and dispatch are false; the outbound token is absent.
- Migration 0005 remains unapplied. No customer database is restored, financial
  correction performed, message sent or privacy-maintenance credential installed.

## Explicitly approved retry

The owner answers "Approve one-time schema-owner use" to the exact question for
using the existing database-owner credential from the database container, limited
to migration 0005 and aligning existing restricted runtime grants, then completing
the prepared receive-only rollout. The credential-source question is resolved.
The credential has broad database authority. The proposed use keeps it on the
server in a root-private temporary file and removes that file after use. It does
not grant new user role memberships or change ownership of legacy tables.

The first attempt's server evidence is copied to private `failed-attempt-1`
before retry preparation. The container config uses `POSTGRES_PASSWORD_FILE`,
not a password environment variable. The first approved preflight assumes the
latter and stops before reading a credential or changing production. Reading
only the configured source metadata identifies the existing container secret
file. The corrected approved preflight authenticates as the actual delivery-table
owner in a read-only transaction, validates migration-record privileges and the
single expected pending migration, then removes its temporary credential file.
The password value is never printed or transferred off the server.

Source, pairing, configuration and reader preflight pass again. The new full-cycle
retry is prepared with fresh switch proofs and will take a fresh backup before
migration. It reuses the verified application/static/recovery artifacts; it does
not repeat recovery drills. The ordinary runtime environment remains unchanged.

Do not execute `prepare_resume.py`: the old resume design assumes writers remain stopped; after this
successful rollback it is stale and must not be executed directly. Any approved
retry must preserve the failed attempt's evidence, revalidate the live baseline,
take a fresh release backup and coordinate a new maintenance window. The staged
application image remains valid; repeated recovery drills are unnecessary.
Outbound activation and the dated one-attempt/INR 10 pilot remain separate.
