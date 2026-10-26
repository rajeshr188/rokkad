---
status: deployed-in-integrated-release
owner: project
updated: 2026-10-26
tags: [loans, accounts, release, recovery, verification]
related:
  - loan-lifecycle-recovery-20261023.md
  - application-density-20261023.md
  - loan-list-production-release-20261023.md
  - ../adr/2026-10-23-mistaken-whole-closure-correction.md
  - ../adr/2026-10-23-personal-application-density.md
---

# Loan lifecycle integration and release preparation

## 26 October full-source release follow-up

The owner subsequently approves the explicit full-source scope and maintenance
pause. All six migrations and coordinated reader/static/sender bindings are
deployed at **07:07 IST**; the [actual deployment record](integrated-release-deployment-20261026.md)
owns recovery, backups and unchanged financial/source evidence. D00062 remains
outside this deployment. The paragraphs below retain earlier preparation states.

The [integrated release packet](integrated-release-preparation-20261026.md) stages
the accumulated source with an explicit six-migration proposal, including Party
0004–0006 while identity features remain off. Production now has paid-access and
WhatsApp overlays plus a separate dated sender pinned to its web image. The older
three-migration baseline/scripts below are retained evidence and cannot be used
unchanged. Expanded deployment approval, exact candidate recovery, fresh capacity/
backups and coordinated reader/sender acceptance remain required. No lifecycle
migration or customer correction is performed during this follow-up preparation.

## Expanded release with authorized staff completion

[PR 18](https://github.com/rajeshr188/rokkad/pull/18) merges at `d5b64aeba2aed30e417e5c8bab19287cb234c2e4`
from reviewed head `dd72eabbeae49e32d7793864092e82c5f73400de`. It retains implementation
`cf69a2f6`, separate cancellation/investigation documentation `151a472f` and the
inherited handoff-heading regression correction on the reviewed head.
All eleven required checks pass in [full CI 39960598559](https://github.com/rajeshr188/rokkad/actions/runs/39960598559).
This includes all 3,184 Loans tests and 975 portability/WhatsApp cases.
All 2,085 packaged canonical runtime files match the tested head, merged main and
candidate; 66 differ from the accepted performance base. The 121 selected local
checks and nine browser screens at 1,365/1,024/390 pixels cover staff authority,
handoffs, exactly-once payout and rollback. Source/dependency verification,
restricted production-settings startup, no migration drift and hashed static
collection also pass against the isolated review copy. The inherited draft-heading
assertion is updated to the accepted handoff panel and explicitly checks that
draft editing posts nothing; its 12-case focused recheck passes. The first full
run's sole failure and original image remain retained checkpoints; the cited green
run and selected replacement image bind the corrected source.

The expanded candidate includes the already merged lifecycle/density work plus
permission-based combined completion and clearer staged handoffs. Staff who
already hold data view, approval and payout grants can complete SIMPLE loans;
applicable LTV-exception authority remains separate. No role grants, memberships
or Workspace workflow selections change. Staff completion adds no migration.

The selected replacement artifacts are:

- Image: `rokkad:staff-completion-release-v2-20261023-dd72eabbeae4`
- Server image ID: `sha256:47d41c329d87bf1c50ed47bd6cee4a525154cb7b7251b546110f1111b965a502`
- Isolated static volume: `rokkad-staff-completion-static-20261023-dd72eabbeae4`
- Source archive SHA-256: `31cd358f330478fb52d0a58ca311b269e60260575d35ed19690c76a63d61bf53`

The source manifest, complete file hashes, CI acceptance, image/static checks and
release packet are retained under ignored `.tmp/staff-completion-release-v2-20261023/`.
The earlier `e903d5f2` lifecycle-only artifacts below remain a historical checkpoint
and are not selected for this expanded release. The local staff preview remains
at `http://127.0.0.1:8003/w/jcl-13/loans/internal/create/?entry=direct`.

Database-enforced read-only candidate preflight sees exactly Accounts 0003,
Loans 0101 and data_portability 0034. Read-only catalog checks confirm affected
DDL ownership and the existing owner-only migrator's required privileges without
opening an owner connection. All three live readers retain the accepted
performance image, identities and start times; the four scheduled reader image
bindings and six active timers also match that baseline. No migration, live
binding change or service switch occurs. Recorded staging free space is
7.718 GiB, above the 5 GiB stop and staging reserve but below the existing 8 GiB
warning; fresh capacity and backup acceptance remain cutover requirements.

Deployment remains subject to explicit owner approval, then the protected release
procedure below. The three planned migrations and guarded rollback order are
unchanged. FW-032 and mandatory independent approval remain deferred. D00062's
actual correction requires separate review after deployment acceptance. The
approved #59947 cancellation is complete and its original closed-loan graph is
unchanged; do not reapply it as a smoke test. No other customer correction or
message is performed during this release preparation.

## Earlier lifecycle-only preparation checkpoint

The owner approves committing the remaining operational documentation separately,
integrating onto current main, running full CI, reviewing the integrated app and
preparing a production release. Deployment and D00062's actual correction remain
separate actions. The latest instruction authorizes merging and explicitly
requires approval before deployment. PR 16 is now merged; deployment remains
unapproved. This record does not grant messaging or credential access.

## Integrated source

[PR 16](https://github.com/rajeshr188/rokkad/pull/16) merges at `ec9a1e36` from
base `02bd0056` and reviewed head `e903d5f2`. Its five separate commits retain the implementation, loan-list acceptance
documentation and WhatsApp/operational history. The original branch remains intact.
Integration preserves main's completed-payout preparation, stable draft/item/photo
identity, agreement-only review, repayment purpose, larger report delivery,
monitoring and Active-default/list performance work.

Current main already assigns FW-029 to larger owner-report exports and FW-030 to
dashboard reads. Application density is registered as FW-031; FW-029 remains its
historical local checkpoint alias. This changes neither the approved scope nor
the existing report work's identifier.

Main has Loans migrations through 0100. The correction migration is therefore
0101, after 0100, and the transfer migration depends on that exact name. There is
one migration graph, with no replacement/fake application of the old checkpoint's
0098 correction migration.

| App | New migration | Effect |
|---|---|---|
| accounts | 0003_userprofile_ui_density | Personal default-Guided preference and allowed-value constraint |
| loans | 0101_mistaken_closure_evidence | Immutable correction graph/audit guards and request uniqueness |
| data_portability | 0034_mistaken_closure_profile | Admit servicing bundle 10; refuse unsafe downgrade |

The local candidate is bound to the reviewed Git source and its complete file
manifest. All 2,084 canonical runtime files match Git bytes; 57 differ from the
previously accepted performance image, including the updated settlement regression
test. The build uses the cached verified base with no network and no production
environment. Dependency verification passes. Exact source/image/archive hashes
are retained in `candidate.json`, `final-source-equivalence.json` and
`release-packet.json` under the ignored task directory.

The same reviewed source is staged on the production host in image
`rokkad:loan-lifecycle-guidance-20261023-e903d5f20118`, image ID
`sha256:d0bc57503daa2e9408ede4533bb4e2b8bfcd69f7e052e7f33da4582d41d759be`.
Its isolated static volume is
`rokkad-loan-lifecycle-static-20261023-e903d5f20118`; source archive SHA-256 is
`134a78107d2d406670e2c25e0288f583efb7d45bfdf06a9a8434636fdf9270b7`.
All 2,084 canonical runtime files match the reviewed source and merged application.
An isolated read-only candidate sees exactly the three pending migrations above.
No migration or service switch is performed; the three live readers retain their
previous image, identities and start times.

Read-only catalog checks verify the configured `rokkad_prod_owner` owns the
affected DDL tables and `portability_loan_restore_guard`, has schema CREATE and
the required SELECT privilege, and is NOSUPERUSER/BYPASSRLS. The bootstrap-owned
`data_portability_loanrestorebatch` is referenced rather than altered by 0034;
no new bootstrap credential or grant is needed. No owner connection is opened.
Recorded free space is 7.785 GiB; fresh backup, parity and capacity checks remain
required at cutover under the existing 8 GiB warning, 5 GiB stop and staging
reserve gates.

## Verification and local review

Local Python quality, supported-app boundaries, current documentation links,
22 preserved originals and repository hygiene pass. The fresh disposable test
database and the separate restored review copy apply the integrated migration
graph successfully. Original loan identity/state, event payload and numbering
fingerprints in the review copy remain equal across migration.

Integrated review is at
`http://127.0.0.1:8002/w/jcl-13/loans/internal/create/?entry=direct`.
The existing local review username/password is retained, without recording its
password in documentation. The old port-8000 checkout remains a historical review.
The new database is `rokkad_lifecycle_integrated_review_20261023`; its source is a
read-only development snapshot, not a production restore. It has isolated cookies,
cache and media; mail is captured and payments/WhatsApp are disabled. No workers
start. Fictional entry configuration and an audited, temporary local access
decision make New loan usable without posting a loan.

Real HTTP checks under a restricted non-superuser/non-BYPASSRLS connection confirm
dashboard, loan directory and both entry modes return 200. A CSRF-protected
density save persists into an independent session. The check restores the prior
preference and removes its temporary sessions. Logs and the source manifest are
ignored artifacts under `.tmp/lifecycle-integration-20261023/` in the root checkout.
All **130 selected acceptance tests** and **39 preparation/directory regressions**
pass on integrated source. The browser acceptance covers 14 fictional screens at
1,365/1,024/390 pixels, including retained text/photos, errors, visible financial
facts, disclosure keyboard access and failed preference saves. Desktop review and
phone entry/correction screenshots are visually inspected. An initial regression
invocation included a nonexistent module name; the corrected complete 39-test run
passes without an application change. One additional later-handover correction
case passes transfer, re-export and exact Workspace recovery, comparing retained
rows/files/schema/guard fingerprints. The disposable test database is removed and
its absence verified in the PostgreSQL catalog. Earlier checkpoint counts are
not integrated-suite claims. Fourteen settlement and thirteen native-handover
regression cases also pass, giving 197 selected local case executions. All eleven
required checks on reviewed head `e903d5f2` pass in
[run 39936726843](https://github.com/rajeshr188/rokkad/actions/runs/39936726843),
including all 3,173 Loans tests and 975 portability/WhatsApp cases. Merged
application files match that tested head and the staged candidate exactly.

The initial full integration run detects two old error-message expectations across
inherited settlement and later-handover regressions. Updated assertions check the
false-closure/actual-payment distinction, linked closure/handover review and
unchanged CLOSED state, custody, events and settled debt after refusal. The
application recovery behavior is unchanged; receipt/origination expectations
still check their separate supported history-correction guidance. The candidate
is rebuilt after this packaged test changes; the latest-head full CI passes.

The local candidate also passes restricted production-settings startup, a complete
migration graph, no model drift and hashed static collection against the isolated
review copy. Container input carries only its restricted local connection and
fictional integration settings, without an owner connection. Expected isolated
settings warnings about captured mail and the absent HTTPS proxy are retained;
this is not production proxy/TLS acceptance.

## Production release procedure

The last accepted production record is the image at source `5ec176e2`, merged as
`02bd0056`: three long-running readers, four scheduled readers and six timers.
These are recorded baseline facts, not a fresh production inventory. Release
preflight must re-read the actual target and stop if this baseline has changed.

1. Bind the reviewed PR head/merge to the passing CI and every packaged candidate
   file. Retain the old image, configuration, source manifest and static assets.
   Verify free space against the existing backup/release gates. No dependency,
   outbound setting, billing policy or trial decision change belongs to this release.
2. Confirm actual affected-table ownership for `accounts_userprofile`,
   `loans_loanchangelog`, `loans_pawnloanevent`, `loans_pawnloanrelease`,
   `loans_pawnloanreleasereversal`, `loans_pawncollateralcustodyevent`,
   `loans_pawncollateralitem`, `loans_pawnloanreleaseitem` and the portability
   tables referenced by migration 0034. A configured migration login is insufficient
   if it does not own the affected tables. Do not repurpose the earlier one-time
   WhatsApp schema-owner credential approval.
3. Pause public writes, stop all financial/report/monitoring writers and scheduled
   readers, and record timer/container state. Obtain a fresh pre-migration full
   backup plus media/config/application recovery metadata through the established
   encrypted remote-download/verification procedure. Record canonical financial,
   custody, numbering, access, pairing and message-attempt fingerprints while paused.
4. In the separately provisioned owner-only migration process, inspect the plan.
   Expect precisely the three migrations above; stop on any additional pending
   migration, branch conflict or unexpected owner. Run:

   ```text
   python manage.py migrate --plan --settings django_project.settings.migration
   python manage.py migrate --settings django_project.settings.migration
   ```

   Web, workers and scheduled readers retain restricted runtime credentials.
   No owner credential is added to their environment or baked into the image.
5. Collect and verify candidate static assets, start all compatible readers and
   check restricted-role startup, a complete migration graph, forced RLS and tenant
   boundaries. Compare paused canonical rows and sampled balances, dates, custody,
   policies, numbering and effective access with preflight. Retain Active default,
   explicit All/Drafts/Closed scope, pending payout preparation and source documents.
6. Read the actual loan entry/review/correction/repayment/release/handover screens
   across JCL, JSK and Lakshmi. Verify density changes only presentation. Do not
   create real loans, send messages, preview/post D00062's correction, or change
   existing custody assertions as a deployment smoke test. Reopen writes and
   restore only the previously active timers after acceptance. Complete a verified
   post-release backup and retain the acceptance/rollback evidence.

## Rollback and later customer correction

Before any new correction evidence or bundle-10 restore exists, a rollback can
pause writers, verify the guards' empty-evidence conditions, reverse portability
0034 before Loans 0101, reverse Accounts 0003, and restore the prior compatible
application/static files. Accounts 0003 must be reversed before starting the old
reader: its model cannot provide the new non-null column when creating profiles,
and the Python default is not a database default. This schema rollback discards
saved personal density choices. Validate old-reader startup, schema compatibility
and profile creation before reopening writes. Never use fake migrations.

After a mistaken-closure correction or bundle-10 restore exists, both reverse SQL
guards intentionally refuse downgrade. Keep a reader that understands the retained
evidence and repair forward. Restoring a pre-release database is a whole-system
recovery operation that could lose later legitimate work; it is not an ordinary
application rollback. Retain original correction/audit evidence throughout.

After deployment acceptance, review D00062 separately using the owner's facts:
no settlement money was received and the ring stayed in the vault. Recheck the
current graph and supported calculation, present the dated financial/custody
compensation and linked evidence, then obtain the specific live correction
confirmation. RA00692 is already corrected and active. No other loan is repaired
by inference from the former form defaults.
