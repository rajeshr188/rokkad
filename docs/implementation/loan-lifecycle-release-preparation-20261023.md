---
status: awaiting-deployment-approval
owner: project
updated: 2026-10-23
tags: [loans, accounts, release, recovery, verification]
related:
  - loan-lifecycle-recovery-20261023.md
  - application-density-20261023.md
  - loan-list-production-release-20261023.md
  - ../adr/2026-10-23-mistaken-whole-closure-correction.md
  - ../adr/2026-10-23-personal-application-density.md
---

# Loan lifecycle integration and release preparation

## Expanded release with authorized staff completion

After reviewing and committing staff completion as `cf69a2f6`, and separately
approving the duplicate preparation cancellation, the owner authorizes its
documentation commit, PR/full CI/merge and an updated candidate build. Deployment
still requires separate explicit approval. This expanded candidate includes the
already merged lifecycle/density work plus permission-based combined completion
and clearer staged handoffs. Staff who already hold data view, approval and payout
grants can complete SIMPLE loans; applicable LTV-exception authority remains
separate. No role grants, memberships or Workspace workflow selections are changed.

The earlier `e903d5f2` image/static artifacts below remain a retained checkpoint.
They do not include staff completion and are not selected for the expanded release.
Bind the replacement image/static manifest to the new reviewed PR head and green
full CI before release. The three planned migrations and guarded rollback order
are unchanged; staff completion adds no migration. FW-032 and mandatory independent
approval remain deferred. D00062's actual correction still requires separate
review. The approved #59947 cancellation is complete, with its original closed
loan and financial/custody evidence retained; do not reapply it as a smoke test.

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
