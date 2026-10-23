---
status: active
owner: project
updated: 2026-10-23
tags: [status, architecture]
---

# Status

## Staff completion merged; expanded candidate verified (23 October)

[PR 18](https://github.com/rajeshr188/rokkad/pull/18) merges at `d5b64aeb` from
reviewed head `dd72eabb`, preserving separate implementation `cf69a2f6` and
investigation/cancellation documentation `151a472f` commits, followed by the
inherited handoff-heading regression correction on the reviewed head. All eleven
required checks pass in [full CI 39960598559](https://github.com/rajeshr188/rokkad/actions/runs/39960598559).
The run passes 3,184 Loans tests and 975 portability/WhatsApp cases.
Merged application bytes match the tested head and expanded candidate exactly.

The replacement image and isolated static volume are staged and verified, with
all 2,085 canonical runtime files matching Git, restricted production-settings
startup, no model drift, hashed assets and exactly the three planned migrations.
Staff completion adds no migration or grant changes. The three live readers,
four scheduled image bindings and six active timers retain their current release.
No migration, reader switch or further customer correction is performed.
See the [expanded release manifest and deployment hold](implementation/loan-lifecycle-release-preparation-20261023.md#expanded-release-with-authorized-staff-completion).

Deployment awaits explicit owner approval, followed by fresh backup/capacity,
paused parity and coordinated migration/reader acceptance. FW-032 and enforced
independent approval remain deferred. #59947's separately approved cancellation
is complete; D00062 remains a separate review after deployment acceptance.

## Staff-completion full-CI heading regression corrected (23 October)

PR 18's first full run finds one inherited draft-screen assertion expecting the
generic "Recommended next step" heading. The accepted handoff presentation now
uses "Draft — awaiting approval" in that same panel. Update the assertion and
explicitly verify editing still leaves an unnumbered DRAFT with no approval,
payout or financial event. No application behavior changes. A fresh full-CI run
and replacement candidate are required before merge/release acceptance; the
already staged `151a472f` image remains an unaccepted checkpoint. Deployment is
still held for explicit owner approval.

## Staff completion PR and updated candidate preparation authorized (23 October)

After accepting the duplicate cancellation, the owner authorizes committing its
documentation separately, pushing the staff-completion branch, opening a PR,
running full CI, merging after acceptance and rebuilding/verifying the combined
release candidate. Deployment remains subject to separate explicit approval.
The candidate must include the prior merged lifecycle/density work and staff
completion `cf69a2f6`; the earlier staged lifecycle-only image is a retained
checkpoint, not the candidate for this expanded release. Staff completion adds
no migrations to the existing Accounts 0003 / Loans 0101 / data_portability 0034
release plan. FW-032 and mandatory independent approval remain deferred. The
completed #59947 cancellation authorizes no other customer-record correction.

## Approved duplicate draft cancellation completed (23 October)

The owner explicitly approves cancelling only Lakshmi Draft #59947 with reason
"Duplicate of D02055; no second payout." The deployed ordinary cancellation
service changes it from DRAFT to CANCELLED at 18:06 IST, appending audit row 8589
under the authorized Workspace owner account. A locked comparison against the
reviewed source graph verifies no intervening changes before the operation.
The draft keeps its unallocated number, preparation, item and prior audit history.
No approval, payout, financial event or custody movement is added.

An independent database-enforced read-only connection verifies the committed
result and exact after-fingerprint. D02055 remains CLOSED with its entire saved
loan, financial, release and related evidence graph unchanged. See the
[completed correction record](implementation/loan-draft-duplicate-review-20261023.md).
This approval covers the named customer-record correction only. At this
cancellation checkpoint PR/full CI/merge and deployment remain held; the later
integration authorization and outcome are recorded above. Deployment still
requires separate explicit approval.
The earlier pending-correction paragraphs below are historical checkpoints.

## Staff changes committed; duplicate-draft investigation (23 October)

The owner authorizes step 1 only before discussing deletion/cancellation and the
Lakshmi duplicate. Staff completion/handoffs, their tests and the FW-032 future
record are committed as `cf69a2f6` on `work/staff-loan-completion-20261023`.
The working tree is clean immediately after that commit; the investigation notes
below are a subsequent documentation update. No PR, full CI, merge or deployment
is performed for this increment.

A restricted, database-enforced read-only source check finds that D02055 closed
before separate Draft #59947 was created. The new preparation initially proposed
D02056; its proposed number was later edited to D02055 while the source reference
remained D02056. It has no posted financial history or official number. The owner
confirms no second payout and an unwanted duplicate. The proposed remedy is
audited cancellation of 59947 while retaining the original closed loan; the
production correction remains pending specific instruction. The fictional
rehearsal passes, including the exact proposed-number/different-source-reference
collision, protected hard deletion, audited cancellation and unchanged original
closed-loan evidence. A fresh read-only production preflight verifies eligibility,
authority and no collateral-history dependencies. The disposable test database is
removed afterward. See the [timeline, root-cause limits and deletion recommendation](implementation/loan-draft-duplicate-review-20261023.md).

## Single-click New loan completion deferred (23 October)

After reviewing combined completion's separate Review loan and Confirm payout
actions, the owner asks to capture same-screen, single-final-click completion as
[FW-032](plans/future-work.md#fw-032-single-click-new-loan-completion). The proposal
keeps the existing SIMPLE/EXTENDED choices, same-screen human review and explicit
actual-payment confirmation, Save draft, operation permissions, atomic completion
and duplicate/retry protection. It is recorded only and remains unscheduled.
The current FW-026 implementation and its 121 selected checks remain the next
review/commit/CI integration increment. No new code or production action is added.
Deployment still requires explicit owner approval and an updated release candidate.

## Authorized staff loan completion implementation (23 October)

The owner explicitly resumes the smaller FW-026 increment after reviewing the
two existing Workspace flows. SIMPLE combined completion now uses data view,
approval and payout grants, plus LTV-exception authority when needed, across the
screen, POST and locked service. Workflow selection and role management retain
their owner controls. Existing role grants and Workspace workflow choices are
unchanged; already authorized staff gain the combined action when released.
EXTENDED retains independent stage permissions and allows the same authorized
person or staff handoffs. Ordinary unposted drafts and approved loans show the
next responsibility even to readers who cannot perform it.

All 121 selected checks pass, including the eleven new permission/lifecycle
tests, existing origination/preparation/LTV regressions, exact-recovery coverage
and nine fictional screens at 1,365/1,024/390 pixels. The final eleven staff tests
also pass after consolidating the stage/next-action panel. Browser checks verify
role-appropriate actions, visible financial facts, no page errors, duplicate IDs
or horizontal page overflow; phone combined review and desktop handoff images are
visually inspected. Python quality, app boundaries, current docs, preserved
archives and repository hygiene pass. The dedicated disposable test database is
removed after verification. No new schema migration, financial state or workflow engine is
introduced. Named roles and optional mandatory independent approval remain
deferred. See the [decision](adr/2026-10-23-authorized-staff-loan-completion.md).
Local review runs at `http://127.0.0.1:8003/w/jcl-13/loans/setup/workflow/`, using
the existing copied review login and migrated isolated review database. Real HTTP
checks return 200 for workflow settings and New loan through the restricted
runtime role; the temporary verification session is removed. The existing
port-8002 review remains its prior merged-code checkpoint.
Production deployment still requires owner approval. The previously staged image
does not include this increment and must be rebuilt and verified before any
combined release. No production role/workflow or customer record is changed.

## Lifecycle changes merged; deployment approval pending (23 October)

The owner authorizes merging and explicitly requires approval before deployment.
[PR 16](https://github.com/rajeshr188/rokkad/pull/16) is merged into main at
`ec9a1e36`, retaining all five reviewed commits. Its application files match
reviewed head `e903d5f2` and the staged candidate exactly. All eleven required
checks pass in [run 39936726843](https://github.com/rajeshr188/rokkad/actions/runs/39936726843),
including 3,173 Loans tests and 975 portability/WhatsApp cases. The 197 selected
local cases and 14-screen responsive browser review also pass.

The source-verified server image and isolated static assets are prepared.
Read-only candidate preflight sees precisely Accounts 0003, Loans 0101 and
data_portability 0034 pending; actual DDL ownership and migration-role privileges
are verified without opening an owner connection. Live readers retain the prior
image and start times. No migration, service switch, customer correction or
message is performed. Deployment awaits explicit owner approval and fresh
backup/parity/capacity gates. D00062's actual correction remains a separate review
after release; RA00692 is already active. See the updated
[release procedure](implementation/loan-lifecycle-release-preparation-20261023.md).
Earlier checkpoints below retain their original sequence.

## Lifecycle integration and release candidate prepared (23 October)

The owner accepts the recommended order: commit the remaining operational
documentation separately, integrate lifecycle/application density (now FW-031)
onto current main, run full CI and review the integrated app, then prepare the
production migration/backup/rollback plan. D00062's live correction remains a separate reviewed action after
release. The documentation checkpoint records historical operations only; it
does not activate messaging, renew access or change production.

The clean integration on main `02bd0056` is in
[draft PR 16](https://github.com/rajeshr188/rokkad/pull/16), preserving current-main
payout preparation, stable draft/photo identity, report delivery and Active/list
performance. Application density is FW-031 because main already uses FW-029 for
larger report exports. Loans correction migration is 0101 after main's 0100;
Accounts 0003 and data_portability 0034 retain their names.

All 130 selected acceptance tests, 39 preparation/directory regressions and the
additional later-handover transfer/re-export/exact-recovery case pass.
The browser runs cover 14 fictional screens at desktop/tablet/phone widths;
desktop review and phone entry/correction screenshots are inspected. Local image
`81f7498e` verifies 2,084 packaged source files, restricted production-settings
startup, no migration drift and hashed static assets against the isolated review
copy. Original loan/event/numbering fingerprints remain unchanged by migration.
The integrated review is at `http://127.0.0.1:8002`, using the existing local
review login. Real HTTP checks verify both entry modes and CSRF preference saving
across sessions. Quality, boundaries, current docs and preserved archives pass.
Full CI acceptance is tracked against the latest head in
[PR 16 checks](https://github.com/rajeshr188/rokkad/pull/16/checks); a passing complete
run is required before release. The disposable test database is removed and its
catalog absence verified. Production release and D00062 correction remain unperformed.
See the [candidate, migration and rollback preparation](implementation/loan-lifecycle-release-preparation-20261023.md).

The first complete integration run finds two old message assertions across
inherited settlement and later-handover regressions. The assertions now check
bounded closure guidance and linked closure/handover review, and confirm that
rejected generic reversal preserves CLOSED state, customer custody, event count
and zero settled debt. The handover case also retains financial event fingerprints.
Other receipt/origination recovery expectations remain.
This is a test-only alignment; the application behavior is unchanged. Complete
latest-head CI remains the acceptance gate; superseded failed/cancelled runs are
retained as evidence.

## FW-031 application density implementation (23 October)

After accepting the local lifecycle/New loan review, the owner resumes FW-031
and requests one combined commit. Guided / Compact is now a personal account
preference, shared across Workspaces and devices. The switch appears in the
authenticated Workspace/account shells; My account provides its ordinary form.
Compact reduces spacing and collapses optional explanations in final review,
corrections, repayment, release and handover. The same inputs/files, amounts,
warnings, evidence and confirmations remain. Paper review transaction amounts
are always visible. The earlier browser-local entry-only preference is retired.

Accounts migration 0003 adds the enum and constraint. It has been applied only to
the isolated review copy and disposable test database. No production change is
authorized here. The final 77-test acceptance run and two additional transfer/
re-export/exact-recovery cases pass. Browser checks cover 14 actual fictional
screens at desktop/tablet/phone widths, preserving values/photos, financial facts,
keyboard disclosure and failed-save recovery. A real restricted-runtime local
HTTP check verifies CSRF saving and persistence across independent sessions.
The existing local review login is unchanged. See the
[implementation and verification record](implementation/application-density-20261023.md).

## Loan lifecycle recovery implemented locally (23 October)

The entry-only density statements below describe the first accepted increment;
the FW-031 checkpoint above supersedes that presentation scope.

The owner authorizes implementation after the visual review. Local changes align
reversal readiness with release/custody checks, route unfinished payout correction
to the retained native review, separate original/later handover evidence and add
the bounded mistaken-whole-closure review/command. Native, opening and recorded
debt continue from their saved terms; paired recognition, obligations and custody
are compensated atomically, without new cash or an invented return/storage slot.
The original evidence and independent batch neighbours remain unchanged. See the
[implementation and verification record](implementation/loan-lifecycle-recovery-20261023.md).

New loan entry offers Guided / Compact on the same form, with a user-keyed
browser preference. Fields, photos, amounts, warnings and permissions remain.
Final review and other screens retain one presentation. The stale journey guide
is updated. Loans 0101/data_portability 0034 protect new evidence and admit
servicing bundle 10; deployment needs compatible readers and owner-only migrations.
No production migration, deployment or live customer correction occurs here.

The 115-test acceptance and 51-test correction regression runs pass, with focused
transfer/re-export/exact-recovery and restricted-role evidence checks. Browser
checks exercise actual entry/edit/errors/review/setup at three widths, retain
values/photos and restore the choice on reload; no page errors or overflow.
Ruff/Black, boundaries, migration drift, documentation links and preserved
originals are checked separately. This is selected verification, not a full Loans
suite or physical/production acceptance. Existing unrelated changes are preserved.
The named disposable test database is removed afterward; its absence is verified
in the PostgreSQL catalog.

A restricted-runtime, database-enforced READ ONLY source check confirms D00062's
opening-review/2 aggregate rule, false-handover graph and three independently
evidenced batch members. It does not simulate/post a correction or calculate a
real corrected balance. The production loan remains CLOSED and untouched.

The owner subsequently defers broader Guided / Compact coverage to future work:
origination including final review, and possible correction/servicing/release/
handover coverage with an application-wide preference. This is
[FW-031](plans/future-work.md#fw-031-broader-guided--compact-experience); the current
implementation still changes density only on New loan entry.

Local browser review is now running at `http://127.0.0.1:8000` from the current
checkout, using the separate `rokkad_lifecycle_review_20261023` database and a
restricted runtime role. A read-only development snapshot was restored there;
owner-only migrations preserve original loan/event/numbering fingerprints.
The copied jcl-13 Workspace has an audited 14-day local access extension and
clearly fictional entry configuration. Authenticated dashboard and New loan
requests return 200 with the Guided / Compact controls and script present.
Shared development and production are unchanged. Restart instructions are in the
[implementation record](implementation/loan-lifecycle-recovery-20261023.md#local-browser-review).
The owner subsequently needs local login recovery: only the copied workspace
owner's password is reset, and ordinary CSRF-protected password login reaches
New loan successfully. The loopback HTTP profile explicitly disables Secure
cookie flags; CSRF protection remains enabled. Credentials are not stored in
tracked documentation or changed in shared development/production.

## Guided and Compact origination preview (23 October)

Historical preview checkpoint; the local implementation checkpoint above
supersedes the pending-review wording below.

The owner likes the proposed compact entry for regular users and asks to retain
explanatory entry for newcomers. The revised design uses one shared form with a
visible Guided / Compact switch beside the heading: Guided initially, Compact
by personal choice, remembered per user and reversible. Account age does not
automatically determine experience. Both presentations retain corrected recovery
guidance, mandatory facts, warnings and full final review. The
[consolidation plan](plans/loan-lifecycle-consolidation-20261023.md) records this
presentation preference; no parallel financial workflow is proposed. The focused
conversation preview simulates this choice. Application implementation and
production corrections remain pending the requested review.

The owner's explicit clarification limits this preference to the **New loan
entry screen only**. Final review, corrections, servicing, release and handover
keep one consistent presentation; no app-wide density preference is proposed.
The focused prototype passes 16 responsive/theme views and nine interaction
checks, including input/photo retention, unchanged final review and preference
restoration, with no page errors. Desktop and phone renders are inspected.

## Loan consolidation before/after preview prepared (23 October)

The owner's next proceed advances the review recommendations into concrete
before/after examples and the [proposed correction scope](plans/loan-lifecycle-consolidation-20261023.md).
Five inspectable comparison screens cover ordinary entry, original amount
correction, unfinished payout recovery, mistaken closure/handover and current
release evidence. Current is a reconstruction, Proposed is a local design
simulation. No preview button changes application or customer records.
The D00062-shaped review requires explicit non-receipt/custody/item facts and
keeps confirmation unavailable until exact dated interest is calculated; no real
current balance is invented. Missing-price and linked-renewal examples retain
visible errors/holds. The proposed contract addresses dates, original versus
remaining principal, interest recognition, independent/shared batches, storage,
immutable evidence, recovery/export and rollback. Origin coverage remains a
profile-specific implementation/release gate, not a source-conversion shortcut.
The final local comparison passes 40 responsive view checks across five screens,
two variants and four widths, plus nine interaction checks, with no page errors;
desktop/full-phone renders are inspected. These are prototype checks, not tests
of the unimplemented financial correction. The requested visual review precedes
application implementation and live repair.

## Loan lifecycle consistency review ready for scope discussion (23 October)

The owner chooses lifecycle analysis before consolidation, followed by agreement
on findings/scope, before/after review and then implementation. The
[review and lifecycle matrix](implementation/loan-lifecycle-consistency-review-20261023.md)
records seven findings: optimistic reversal preflight, missing mistaken
closure/later-handover recovery, recorded whole-closure cancellation limits,
unfinished-payout guidance, conflicting current handover presentation,
independent-versus-combined batch correction and stale lifecycle guidance.
Existing retained-native earlier-payout recovery is confirmed; a new generic
native recovery mechanism is not justified by the incident alone. Intentional
partial-release, evidence, chronology and connected-history restrictions remain.

All 49 selected local checks pass, including four fictional diagnostics that
reproduce the inconsistencies and 45 existing lifecycle tests; diagnostic passes
do not mean defects are fixed. The named disposable local test database is
destroyed afterward. No application change or new production test/correction is
performed. The owner reports RA00692 active. For D00062 the owner confirms no
settlement cash and no physical return; the 21 October handover record arose
from a default-change-related adjustment, not proof of movement. Its production
record remains untouched. Findings/scope discussion is the next step; feature
implementation and presentation cleanup await the requested previews/review.

## Production loan-list improvements accepted (23 October)

Active is the default in all Workspaces; explicit All statuses, Drafts, Closed,
search, export and return navigation preserve their selected scope. PR 13 merged
at `fcc14572`; performance PR 14 merged at `02bd0056`, with all eleven required
checks passing for each exact reviewed source tree.

Production runs source `5ec176e2` on all three readers, with 2,070 packaged files
verified per reader and four compatible scheduled readers. Six timers are active.
Pre/post backups, remote download verification, encrypted application-image
recovery, thirty screens, public HTTPS, static and startup checks pass. Canonical
business rows, 131 displayed balances and 15 financial/policy/access samples stay
equal across the image-only switch. Trial extensions and configuration are
preserved. No migration, financial post, customer correction or message sending.

Historical matching retains exact pending IDs; readiness reads blocking facts;
optional balances reuse existing batch accrual evidence with per-row validation
and explicit unknown results. The 33 directory/export and final 99 financial/
readiness suites pass. Same-snapshot first-page query counts fall JCL 484 -> 69,
JSK 471 -> 69 and Lakshmi 476 -> 66, with identical financial facts for all 75
rows. The additional oldest-page comparison preserves all 56 rows; opening
validation queries remain. Timings cover isolated views, excluding middleware,
network and assets. See the [release and acceptance record](implementation/loan-list-production-release-20261023.md).

The owner requests a separate loan-list documentation commit after the lifecycle/
FW-029 commit `b355661c`. This records the existing investigation and accepted
release; it performs no additional rollout. Unrelated WhatsApp work is preserved.

## Active-default implementation checkpoint (23 October)

The owner requests Active loans as the default after the production performance
review. The isolated `work/loan-list-active-default-20261023` branch on deployed
main `b043c27c` implements this without an extra redirect. Missing status selects
Active and skips historical admission checks; explicit `state=` retains All
statuses across paging, exports, filter-chip removal and validated return links.
Drafts/Closed remain available; source-only bookmarks keep their scope. Clear all
returns to Active. All **142 affected checks** pass: the 141-case directory/export/
draft/navigation suite and the additional admitted closed-position list/export
case. Black, Ruff, application boundaries, documentation links and whitespace
checks pass. This checkpoint is now merged and deployed as recorded above.

## Production loan-list slowdown identified (23 October)

Restricted-runtime read-only profiling confirms default all-status directory
rendering at 2.57–2.85 s for JCL, 1.38 s for JSK and 1.93 s for Lakshmi, versus
0.17–0.19 s for Active views with balances off. The dominant cost is one historical
admission/exclusion query before pagination, not borrower/collateral hydration.
JCL scans 26,664 archive snapshots to retain 15 pending source records; the plan
includes 26,649 internal loan lookups and significant JIT compilation. A
transaction-local JIT-off comparison preserves exact result IDs but remains slow;
no persistent setting changes. Optional current balances separately show roughly
15 extra queries per active displayed loan (106 -> 482 queries for 25 rows).
Full-page setup readiness also repeats per-series policy reads.

The [review](implementation/loan-list-performance-review-20261023.md) records the
measurements, limitations and recommended order: historical query, lightweight
directory readiness, then batched financial reads. These measure rendered views,
excluding HTTP middleware/network/assets. No business writes, application fix or
deployment. Evidence: `.tmp/loan-list-profile-20261023/`.

## Production trial-access extensions renewed (23 October)

The owner requests verification and renewal of expired production extensions for
JCL, JSK and Lakshmi Pawn Broker. At 05:46 IST, restricted-runtime read-only checks
confirm all three latest full-access decisions expired on 22 October at
23:39:08 IST and effective access is read-only. Matching the previous seven-day
extension, new audited decisions **4 / 5 / 6** restore full access through
**29 October 2026 at 23:39:08 IST**, preserving the original fractional seconds.
The deployed `record_access_decision` service records these atomically under the
existing active platform administrator (9), with audit records
114175 / 114176 / 114177. Independent read-only verification at 05:47 IST confirms
the committed latest decisions and full access for all three Workspaces.

Original Subscription, entitlement, SubscriptionEvent, Invoice and Payment rows
remain exact; original trial dates are preserved. Exact expiry-boundary checks
return to the ordinary read-only policy. No code, schema, payment, notification or
global grace-policy change. Evidence: `.tmp/workspace-trials-20261023/`.

## Live pilot attempted: Meta billing eligibility blocks delivery (22 October)

The owner approves the exact operator setup/procedure. The separate restricted
privacy role and root-only key/storage configuration are installed; the temporary
owner connection is removed. The real production journal is published/read back
at sequence 1, with an owner-only Drive receipt independently downloaded, hash/MAC
verified and acknowledged in protected custody. The attended support/retention
procedure is adopted; no real removal, fixed deletion promise or automated monitor
is activated. Existing platform operator ID 9 performs journal operations; JCL
owner ID 1 remains the message actor/recipient. No account permission changes.

At 15:04 IST, one fresh JCL setup source is dispatched through the deployed native
restricted-role services. Meta returns HTTP 200 and a real message ID, then the
authenticated callback reports **failed, error 131042** (billing/payment eligibility).
Exactly one attempt/reservation remains consumed, INR 2.497100 under the INR 10 cap;
there is no retry. Owner history displays Delivery failed and the JCL setup link
opens correctly. Actual phone delivery/read/STOP acceptance remains unmet.

The exact Meta account still shows INR 999.99 prepaid funds, but its messaging
summary says No payment method found. Read-only health is LIMITED for pending
display-name/business verification; WABA/app are AVAILABLE. The precise reason
for 131042 remains unresolved; do not blame optional GST fields or infer success
from account funding/health. Billing settings remain unchanged.
The 15:09 closing export finds no new withdrawals; sequence 1/independent custody
remain current and remote verification passes. Permanent web/worker switches are
off, token absent, and all three readers retain their IDs/start times. Resolve
Meta eligibility before a separately dated fresh-source pilot. See the
[actual pilot record](implementation/whatsapp-jcl-live-pilot-20261022.md).

The owner confirms non-receipt. Follow-up billing inspection finds that this
account's only Add payment method option is UPI and advances to an Add funds
amount form; it is closed without input/payment. The generic missing-method
label therefore does not establish that another top-up or card is required.
The owner explicitly approves the prepared support request and displayed Beta
testing/AI terms. A 930-character version is submitted through Meta's Help form;
Meta asks for additional details, with no case number or human escalation yet.
A clarification is prepared about the existing account/payment linkage, funded
balance, failed Utility attempt and pending verification. Automatic approval
review initially rejects its submission as additional sensitive disclosure beyond
the approved text. The owner then explicitly approves that exact follow-up;
submission succeeds. Meta classifies it as Failed payment and asks for an asset;
the matching Rokkad Business Manager portfolio is selected. The final Get help
result offers only a generic Facebook Help Center link and satisfaction survey,
with no chat, ticket submission or case number. This route does not establish a
support case, human escalation or correction. The official Direct Support link
is unavailable for the session. No payment, migration or WhatsApp retry occurs;
sending stays off and the one-attempt allowance is not reset.

The separate developer-support route is then checked in the signed-in browser.
Engineering > unexpected error > WhatsApp Business API ends at documentation;
answering No offers no escalation. The separate Report a Bug tool says No access.
Opening My Apps redirects to **Account confirmation needed**, citing unusual
developer-account activity. Confirm Account opens a Facebook Security check
requiring an SMS login code to the owner's existing number ending 6981. The
checkpoint is retained for owner completion; no SMS code is requested or entered
by the agent. Restore developer-account access before reassessing the bug/support
route. This access restriction is not proof of the cause of message error 131042.

### Earlier preparation checkpoint

The owner asks about pairing, then directs proceeding with the next practical
milestone: one setup-help message to the paired JCL owner. Fresh restricted
read-only checks at 14:40 IST preserve revision 4/setup-only consent and zero
requests/deliveries/attempts. The authenticated owner page confirms the paired
number ending 6981 and displays a setup review without confirming a source.
An exact Meta GET at 14:42 reconfirms the approved unchanged setup template;
billing still shows INR 999.99 available. Today's official rate-card download
matches the previously verified 1 October artifact. Exact JCL-only/setup-only
one-attempt/INR 10 controls for 22 October, 09:00–18:00 IST, pass read-only
validation against deployed code at 14:46. There is no existing budget day.

The remaining operator credential/key installation and manual policy adoption
are prepared in the [live-pilot procedure](implementation/whatsapp-jcl-live-pilot-20261022.md).
The separate privacy role and operator directories remain absent, with no privacy
events. A specific approval asks to use the existing database-container owner
credential once for the reviewed restricted-role provisioning, install existing
accepted key/bucket credentials in root-only operator paths, initialize/publish
the real lineage with independent Drive receipt custody, and adopt the attended
support/retention procedure. The completed migration-only approval is not reused.
No source, sending attempt, production setting or new credential is created.
Further recovery drills are outside this work. If the dated window expires,
do not send or silently extend it. Evidence: `.tmp/whatsapp-live-pilot-20261022`.

## Live: WhatsApp receive-only release (22 October)

The approved retry succeeds at 14:08 IST on merged `b043c27c`. Migration 0005 is
applied through the actual schema owner, existing runtime grants are aligned and
the temporary owner-connection file is removed. All three live readers verify
2,067 files on the candidate image; four scheduled readers are aligned and six
timers are restored. Financial/policy parity passes for three Workspaces and 15
samples, with canonical business rows unchanged during the write pause. Public
HTTPS is open. Merged-main CI also passes all eleven selected checks at
[run 39743143847](https://github.com/rajeshr188/rokkad/actions/runs/39743143847).
The restricted live WhatsApp check passes forced RLS, seeded lineage, private
owner-preferences GET and no pending migration; the privacy-maintenance role is
absent. Intent creation/dispatch remain false and the outbound token absent.
Final acceptance passes at 14:13 IST: 30 read-only screens, four hashed static
assets, no startup errors, unchanged JCL pairing revision 4/setup-only choices,
zero setup requests/deliveries/attempts and successful pre/post backup cycles
with remote download verification and retention checks. The previous image and
all failed-attempt evidence are retained. See the
[release record](implementation/whatsapp-receive-only-release-20261022.md).
Earlier rollback/pending-approval states below are historical.

The owner now explicitly approves one-time use of the existing schema-owner
credential from the database container. The corrected read-only preflight
authenticates the actual table owner via its configured password secret file,
validates the single pending migration and removes the temporary private
credential file. Source/pairing/reader checks pass again and the full-cycle
receive-only retry starts with a fresh maintenance/backup gate. The failed first
attempt's evidence is retained. Sending remains disabled; the old stopped-writer
resume helper is not used. The earlier pending-approval state below is resolved.

PR #12 is merged at `b043c27c`, with source identical to the reviewed green-CI
head. The receive-only attempt reaches its verified backup/business-state gate,
then migration 0005 fails on its first DDL: configured `rokkad_prod_owner` does
not own the older WhatsApp delivery table (`rokkad_bootstrap` does). The migration
rolls back fully. Automatic approval review rejects use of the database container's
owner password because that credential source needs explicit approval; no such
password is retrieved or used. The old application/routing, all three readers and
six timers are restored and HTTPS returns 200. JCL's pairing and setup-only choices
are unchanged, with zero requests/deliveries/attempts. Migration 0005 remains
unapplied and sending remains disabled. A specific credential-source approval
question is pending. See the [release/rollback record](implementation/whatsapp-receive-only-release-20261022.md).

The owner's next “proceed” authorizes the recommended merge and receive-only
rollout. PR #12 is merged at `b043c27c`; its source tree exactly matches reviewed
`d7f07e8c` and the passing PR CI. The receive-only release is being prepared under
`.tmp/whatsapp-receive-only-20261022`. All three live readers match the prior
2,059-file baseline; the candidate verifies 2,067 files, and restricted read-only
preflight shows only migration 0005 pending. JCL pairing revision 4 and setup-only
consent remain intact, with zero requests/deliveries/attempts. No credential or
outbound activation is authorized: intent creation and dispatch remain false,
and the outbound token remains absent. Prior draft/hold statements below describe
the earlier checkpoint. Sending remains held.

The owner asks the agent to perform the technical review. Review of exact PR
head `d7f07e8c` finds no additional blocking defect across pairing/consent,
privacy/journal recovery, SQL/RLS/role boundaries, dispatch/receipt behavior and
the release procedure. Existing exact-source CI remains green. The code is ready
for a merge decision and separately approved receive-only rollout; PR #12 remains
draft and unmerged, with deployment and sending held. See the
[technical review](implementation/whatsapp-pr12-technical-review-20261022.md).

Following the owner's direction to focus on usable integration, the isolated
`work/whatsapp-jcl-pilot-20261022` branch starts from reviewed `6ee656a4` on main
`2339cc9a`. A full local source image is built with seven focused native pilot-flow
tests. Live read-only checks reconfirm JCL's active owner, current pairing,
setup-only consent and zero setup requests/deliveries/attempts. The exact Meta
setup template remains APPROVED. The seven final native-pilot cases and 110
existing regressions pass on byte-identical application code: 117 distinct checks
across targeted runs. An intermediate STOP test assertion error is corrected and
rerun without an application change. Source manifest, disabled outbound settings,
dependencies, Django and schema checks pass. No further recovery drill or
production change is part of this work.
The candidate's short gate list separates source review/CI and receive-only
deployment from operational policy and a later dated one-attempt/INR 10 send.
The clean isolated branch is checkpointed at `2ec35f8a`, above reviewed
`62fe8d24`/`6ee656a4`. Its manifest-bound local image remains staged and the
temporary fictional test app/database are stopped with evidence retained. Exact
private-repository publication/draft-PR/CI approval is granted. The exact three
commits are pushed to [draft PR #12](https://github.com/rajeshr188/rokkad/pull/12),
targeting unchanged main `2339cc9a`. [Exact-source CI](https://github.com/rajeshr188/rokkad/actions/runs/39735482984)
at `2ec35f8a` finds one concurrent cancellation error among 974 WhatsApp/portability
cases. The correction `d7f07e8c` rejects committed removal under the scope locks
before reading apply's post-commit journal/checkpoint publication. A deterministic
test covers the real partial-publication interval. The draft PR is updated and
[fresh exact-source CI](https://github.com/rajeshr188/rokkad/actions/runs/39738314982)
passes all eleven selected checks on exact head `d7f07e8c`: 975 WhatsApp/portability
cases, 3,137 Loans cases across three shards (1,121 / 1,001 / 1,015), quality,
foundation, boundary, billing and rates, including the aggregate result. PR #12
remains draft, mergeable and unmerged. All 42 local privacy/pilot cases pass;
the exact clean-commit image also passes both cancellation regressions and all
seven pilot cases (nine total). All 2,067 packaged files match `d7f07e8c`;
image `sha256:2c56003466a383a15f59835e73170ccf300e7b4a114504b1d24bb3be2160a303`
is staged locally with outbound switches off and token absent. Source, dependency,
Django and schema checks pass. The earlier staged image predates this correction
and is superseded for release. Temporary test apps/database are stopped again,
with all containers, volumes and evidence retained.
No merge, deployment or sending occurs.
See the [pilot release candidate](implementation/whatsapp-jcl-pilot-release-20261022.md).


## Local: batch current-balance source reads (23 October)

Optional page balances reuse the existing batch accrual-evidence reader and
canonical servicing calculations. Policy/product relations load together; each
row retains its own validation/error result, with ordinary per-row fallback if
batch preparation fails. All 99 financial/readiness regressions pass in 119.700 s,
including direct/paper/import/opening parity, flat native query growth, cross-loan
evidence rejection, failed-batch fallback and unknown-row handling. An initial
fixture inheritance error is corrected before the successful rerun.

A restricted read-only same-snapshot production comparison preserves all 75
displayed loans' balances/contracts/bases. Query counts drop JCL 484 -> 69,
JSK 471 -> 69 and Lakshmi 476 -> 66; sampled render times drop approximately
0.7-0.9 s -> 0.14-0.17 s. These are isolated candidate-process measurements,
excluding HTTP middleware/network/assets; live readers are unchanged. Opening
servicing keeps its existing schedule/date validations. No financial posts,
persistent cache, schema change or new balance arithmetic.

## Local: lightweight directory setup readiness (23 October)

The banner now reads only blocking licence, numbering, economic-policy/metal-rate
and product facts, stopping once a usable series is found. Detailed setup pages
retain quote, monitoring and release-number guidance. Both readers share the same
blocking step presentation and normal policy resolvers. Existing draft/setup
regressions and five new readiness checks pass, including exact blocking-result parity, missing product,
no unused guidance calls, unchanged counters, foreign Workspace rejection and
flat query growth when later series are added. This is a separate local follow-up;
Active-default release CI is still running.

## Local: historical directory matching optimized (23 October)

The historical query now separates valid admission candidates from invalid legacy
bindings, enabling set-based anti-joins. A redundant closed-snapshot pre-exclusion
is removed; it repeated the same exact namespace/key checks. Invalid bindings,
latest snapshots, complete candidate scope and composable filters remain intact.
All 33 directory/export regressions pass, including the new mixed valid/invalid
candidate test and restricted-role isolation. Read-only production comparisons
retain exactly 15 / 4 / 0 pending records for JCL / JSK / Lakshmi, with lower query
times. No schema, durable cache, source admission or financial mutation.
Active-default release PR 13 is independently running full CI; this follow-up
is separate from that release. Readiness and balance-query work follows.

## Local: Active is the default loan-list view (23 October)

The owner requests Active loans as the default after production profiling finds
historical admission checks dominate the combined directory. The isolated
`work/loan-list-active-default-20261023` branch defaults missing status to Active,
avoiding historical checks on ordinary entry. All statuses is explicit `state=`;
quick views, filter-chip removal, pagination, exports and counter return links
retain that choice. Source-only bookmarks remain usable without a status.
Search and export follow the selected status; Clear all returns to Active.
See the [performance review](implementation/loan-list-performance-review-20261023.md).
All **142 affected checks** pass: 141 directory/export/draft/navigation checks in
128.998 s and the admitted closed-position list/export case in 1.653 s. Black,
Ruff, application boundaries, documentation links and whitespace checks pass.
The owner authorizes release on 23 October. Publication, exact-source CI and the
ordinary image-only production rollout are being prepared. No migration is needed;
production still runs the preceding image until release acceptance completes.

## Draft PR: focused JCL WhatsApp pilot release (22 October)

The owner approved private publication and CI. The three reviewed commits through
`2ec35f8a` are published as [draft PR #12](https://github.com/rajeshr188/rokkad/pull/12)
against main `2339cc9a`. The first full CI run finds one error among 974
WhatsApp/portability tests: cancellation reads the journal during apply's
post-commit checkpoint publication. Cancellation now rejects the committed
database action before that read, under the existing scope locks. A deterministic
regression exercises the exact partial-publication interval. Local privacy/pilot
verification and fresh exact-source CI qualify this correction; the initial
candidate image below predates it. No merge, deployment or sending is authorized.

The pilot branch starts from reviewed `6ee656a4` on current main `2339cc9a`,
retaining deployed dashboards, closing and printing. A complete frozen local image
is built; its 2,067 application files match the recorded manifest. The seven new
fictional tests exercise native setup creation and real pilot gates, exact
template parameters, one-attempt/INR 10 capacity, STOP and failure/replay controls.
All seven final native-pilot cases pass, alongside 110 existing regressions on
byte-identical application source: 117 distinct selected checks across the runs.
The sole intermediate STOP test assertion error is corrected and rerun; no
application fix is needed. Exact-image/schema/dependency and source checks pass.
Read-only live checks confirm JCL's existing setup-only pairing is eligible, no
setup/delivery/attempt has occurred and outgoing flags/token remain off/absent.
Meta freshly confirms the exact setup template is APPROVED. No further recovery
drills are part of this task. Source CI/review, operational policy adoption,
receive-only deployment approval and later dated pilot/send approval remain the
specific gates; no production setting is changed. See the
[candidate and three gates](implementation/whatsapp-jcl-pilot-release-20261022.md).

## Locally verified: WhatsApp privacy checkpoint and current-main integration (22 October)

The 24 remaining root files are preserved in an exact-byte verified snapshot and
checkpoint `2676f2af`; the root checkout is clean. The separate review branch
starts from current main `2339cc9a`, retaining the deployed dashboards, printing
and closing. Its pairing/replay prerequisite is included. A clean maintained
main checkout is available; older review trees and private recovery artifacts
remain intact. Feature checkpoint `62fe8d24` passes 220 WhatsApp tests; the final
registry catalogue update passes all five metadata/forced-RLS checks. Publication
tests and a fresh fictional restore/replay also pass.
The older 43-file origination and 29-file closing reviews are also preserved in
verified local commits and exact-byte archives. GitHub publication/CI awaits
explicit source-transfer approval. Production privacy migration/provisioning,
policy adoption and all sending holds remain.
See the [review record](implementation/whatsapp-privacy-review-20261022.md).

## Deployed: task dashboards and measured financial reads (22 October)

[PR #8](https://github.com/rajeshr188/rokkad/pull/8) is merged into main at
`bc6d74b3`; its tree exactly matches tested source `cdd39842e86e230904ad4ba990ad014dfd20a8cb`.
That application source is live as `rokkad:dashboard-production-20261022-cdd39842e86e`, image
`sha256:10c3f0ce56595a4d7ae598258ce3214bc5d34d409f901fcb248497bf62fb0433`. It includes Today, Business overview and Loan health,
native page-owned fragments and bounded risk worklists, plus the measured
financial-read improvements. The deployed closing fixes and merged printing
feature are retained; existing printing assignments are unchanged. Physical
stationery alignment remains a separate staff check. Unmerged root WhatsApp
privacy work is excluded.

[Exact-source CI](https://github.com/rajeshr188/rokkad/actions/runs/39692093838)
passes all eleven selected jobs, including 3,137 Loans tests.
All 2,059 runtime files match on web, monitoring and the independent report worker;
four scheduled readers use the matching image and all six timers are active.
Restricted startup, empty migration plan, encrypted exact-image recovery, nine
fictional desktop/tablet/mobile dashboard browser states, the closing journey,
three-Workspace read-only full/fragment/worklist checks, HTTPS and four hashed
assets pass. No startup errors are found.

Encrypted pre/post backups pass remote-download and existing retention checks;
the exact deployed image is encrypted and verified in private off-server storage
outside ordinary hourly expiry. Manual backup health returns OK. The maintenance
pause is 409.262 seconds. Canonical financial, custody,
policy, numbering and printing rows remain unchanged during the pause; all
15 financial/policy/grace samples match.
No migration, customer correction, financial post, test settlement or operator
message occurs. The predecessor remains available; no production database is
restored. Source-image, switch, recovery and aggregate acceptance proofs remain
in the matching private local/server release directories.

The earlier dated checkpoints below are preserved as history. Residual request/
concurrency work remains FW-030; JCL's two-second target and launch-scale worker
capacity are not established by this release. Large reports retain background
preparation. See the [release record](implementation/dashboard-release-20261021.md).

## Authorized release: dashboard and current-main integration (22 October)

The owner authorizes merging PR #8 and deploying to production. The earlier
combined-head CI at `44973447` passes all eleven selected jobs, including 3,135
Loans tests. Main subsequently advances to `811b6ed5`, retaining the deployed
closing fixes at `08f558b5`. Reconcile that baseline before merging: only Agent
Memory, Status and future-work prose conflict; application changes merge cleanly.
Fresh combined-source CI, image identity, restricted startup, backup/recovery and
coordinated reader acceptance remain required before the production switch.
Existing printing assignments remain unchanged; physical alignment acceptance is
still separate. Root WhatsApp/privacy work remains excluded. See the
[integration and release record](implementation/dashboard-release-20261021.md).

## Deployed: closing picker and manual backup health (22 October)

The closing picker/default and manual backup-health diagnostic are deployed at
`08f558b5`, image
`sha256:2c4f5837991d1f72f8d2cd5892912b6a6e2227d9a52de72f77a52c3f8d16a425`.
[PR #9](https://github.com/rajeshr188/rokkad/pull/9) integrates the changes into main
while preserving printing PR #5. Printing's physical acceptance and production
promotion, dashboard PR #8 and root WhatsApp work remain separate.

All eleven required jobs pass for the exact deployment revision and the combined
main integration. Exact encrypted application recovery, fictional desktop/mobile
checks, three-Workspace restricted read-only acceptance, protected configuration,
all three application readers/four scheduled readers, public static/HTTPS and
encrypted pre/post backups pass. No migrations, financial corrections or test
settlements are applied. General Loans-list search is unchanged. The health
command is installed for manual use and returns OK after the post-release backup;
no schedule, alert routing or retention change is introduced.

See the [release record](implementation/closing-release-20261022.md).

## Future-work review and selected backup health check (21 October)

The [future-work register](plans/future-work.md#current-review-21-october-2026)
and [active sequence](plans/active.md) now distinguish current production,
committed local work, open PRs and deferred acceptance. Production remains
`c1ae606e`; main/default is `5b9d5ac6`. Draft dashboard/performance PR #8 is at
`b3ece110`, printing PR #5 at `7fc4da8a`, and closing UI at local `1dd4c014`.
These candidate features are not described as deployed. Original dated evidence
and explicit staff-role, Khata, provider and monitoring-load holds are preserved.

FW-023's selected slice is a read-only stdlib host health command for disk/staging
headroom, job state, fresh completed publication and current-runtime recovery
acceptance, including a backup after the current application restart. All 17 new
cases pass on Windows/Linux; the 45-case Linux backup suite passes 44 with one
existing missing-age integration skip. All 16 CI/hygiene
guards and quality/document preservation checks pass. The exact reviewed script
returns OK in a one-off read-only production observation at 22:43 IST, with
about 9.72 GiB free and fresh local/remote evidence. The selected diagnostic
slice is complete locally; installation/scheduling/alert routing and wider
capacity work remain separate. It adds no sends, retention changes or automatic
cleanup. See the
[implementation record](implementation/backup-health-20261021.md).

## Committed locally: closing picker; production handovers corrected

The owner requests number-only active-loan search with saved principal displayed,
confirmed collection/return as the new completed-settlement default, and correction
of historical production handovers. The isolated branch is
`work/closing-handover-20261021`, preserving the unreleased performance and printing
work. Existing unspecified input, financial/permission/date/quote safeguards and
immutable evidence remain supported. A restricted READ ONLY inventory/proposal
finds 665 eligible unconfirmed releases and 667 items across JCL/JSK/Lakshmi, with
no blocked rows; imported closed positions already record return. The production
correction committed all 665 confirmations / 667 custody events atomically, using
owner-confirmed recorded settlement dates and explicitly unknown missing
recipients. Independent restricted READ ONLY verification confirms original
financial evidence and cash basis are unchanged; all 665 retry checks passed.
All 106 regressions and fictional desktop/mobile checks passed for the local form
changes, which are not yet deployed. The verified encrypted pre-backup followed
owner-approved removal of 15 unused September build images, restoring 4.5 GiB;
current/rollback images, recovery archives, files and backups were preserved.
The post-correction encrypted backup also passed recovery/retention verification.
A final all-workspace read-only check found no collateral still held against any
of the 833 original unreversed closed releases. See the
[implementation record](implementation/closing-picker-handover-20261021.md).




## Rechecking: dashboard candidate with current main

The owner updates the Actions budget and hosted jobs start successfully on
`17fa3ab8` (attempt 3); the account blocker recorded below is resolved. During
that run, printing PR #5 merges into main at `005cb6e5`. PR #8 is reconciled with
that main revision, preserving the printing implementation and both documentation
histories. Only Status has a merge conflict; application files merge without
conflict. The dashboard diff retains its original scope, while the combined
runtime now includes the approved main printing feature.

Run fresh full CI and rebuild/verify the combined application image before
completing PR review. Earlier runtime manifests and hosted runs are checkpoints,
not acceptance of the newly merged source. The PR remains draft and production
deployment, startup/recovery and physical/staff acceptance remain separate.
See the [integration record](implementation/dashboard-release-20261021.md).

## Awaiting hosted CI: combined dashboard and read-performance candidate

The owner authorizes dashboard commit, current-main performance integration,
combined regression checks, CI and coordinated release preparation. The dashboard
checkpoint `afa1a1b6` and performance checkpoint `f822ad5f` are retained separately;
integration is isolated on `work/dashboard-release-20261021` from main `5b9d5ac6`.
Current-main return navigation, period receipts and single-query health groups
are retained together, with DPD/worklist parity checks. No schema, financial write,
policy, permission or worker change is added. Printing and WhatsApp are excluded.
The candidate is published as draft [PR #8](https://github.com/rajeshr188/rokkad/pull/8);
its latest checks and description track combined regression/CI acceptance. All 45
Node cases, 17 boundary/CI cases, Python quality, system checks and model drift pass.
The local application image verifies all 2,036 runtime files, non-root execution,
hashed static assets and native fragments with networking disabled. Production
startup, recovery and switching remain subsequent gates; no deployment occurs. See the
[integration record](implementation/dashboard-release-20261021.md).

The combined 203-case Django run passes, including 21 offline browser states;
its exact fictional database is removed and absence verified. Broader CI catches
older all-panels-at-once journey assertions and a missing Today template fixture.
The test-only follow-up retains financial/lifecycle and access checks while
verifying selected views. Two live-browser journeys and four counter unit cases
pass; final operator-module and full-CI acceptance are tracked on PR #8. The
application rules remain unchanged; rebuild the source image for the final test
checkpoint because test files are included in the runtime source allowlist.

Final local acceptance adds all 17 operator journeys (124.372 seconds), two live
browser journeys and four counter unit cases. All dedicated QA databases are
removed with absence verified. Rebuilt runtime checkpoint `c146c6d1`, image
`sha256:d77bec75f979798efee894f447ae3f5d08f5028db5adca5f8f99f53fdccc3b7d`,
verifies all 2,036 source files and the same offline asset/partial checks.
GitHub blocks corrected-head [CI](https://github.com/rajeshr188/rokkad/actions/runs/39642656407)
before jobs start because account payments or the Actions spending limit need
attention. The owner is asked to resolve Billing & plans. Full latest-head CI
remains required; the PR stays draft and production is unchanged. No billing
setting is modified by the agent.

## Locally verified: task-focused dashboards (21 October)

The owner approves Today, Business overview and Loan health with existing-role
defaults and task switching under existing read permissions. Implemented in the
isolated `work/dashboard-views-20261021` checkout from `2635d642`; unrelated shared
WhatsApp work is preserved. Only the selected view loads, with matching private
fragments, retry/full-page fallback and retained navigation. Period receipts share
existing component/reversal rules. DPD, known shortfall and independent evidence
queues open bounded worklists over saved assessments; no new worker or financial
action is introduced. Administration remains separately guarded.

Final 64 affected Django tests, 42 CI Node checks, 17 boundary/CI tests and 21
desktop/tablet/phone browser states pass. A fixture-only follow-up repeats the same
browser states with populated current risk. System/model/import/format/link/hygiene
checks pass; the exact dedicated test database is removed and absence verified.
See the [acceptance record](implementation/dashboard-task-views-20261021.md) and
[plan](plans/dashboard-task-views-20261021.md). The owner now authorizes a local
checkpoint, current-main performance integration, CI and release preparation.
Production deployment and staff visual acceptance remain separate.
Profitability, regulatory NPL, historical migration and acquisition metrics remain
dependent on agreed definitions and reliable data, as discussed with the owner.

The approved native-template follow-up defines the dashboard's `queues`,
`overview` and `health` partials in their owning page, preserving the substantial
section includes and explicit context/authorization contracts. Both full-page and
standalone responses use those definitions. All 29 selected Django tests pass,
including markup parity, rejected arbitrary fragment names and the 21-state
browser case. See the [fragment convention](implementation/htmx-template-fragments.md).
This is a maintenance refinement; the separate measured read-performance candidate
remains independent and no query reduction is attributed to this change.

## Committed locally: measured dashboard and report reads

The owner approves the measurement-first read-performance recommendations.
Implementation is isolated on `work/read-performance-20261021` from maintained
main; unrelated local work is preserved. A fresh restricted read-only production
probe identifies an overview opening-correction N+1. The first exact-output
comparison reduces overview queries from 2,396/2,193/2,103 to 19/14/17 across
JCL/JSK/Lakshmi. Monthly opening validation reuse, saved-health grouping and
tranche ORM construction refinements preserve exact output in three-Workspace
read-only comparisons. All 293 broader servicing/report-worker tests and 85 final
focused tests pass (296 distinct cases across these runs). Six final runtime
source hashes match the measured restricted reader. Final overview medians are
2.952/1.873/1.986 seconds; JCL's two-second investigation target and concurrent
request capacity remain unproven. Full monthly timings still vary and large
reports retain background preparation. FW-030 records remaining queue paging,
request/concurrency measurements and the conditional source-versioned projection
contract; no permanent projection is introduced. The owner authorizes the local
commit; no push, deployment, financial posting or migration occurs. See the
[implementation record](implementation/loan-read-performance-20261021.md).

## Merged into main: completed printing follow-ups (21 October)

PR #5 is now merged at `005cb6e5`. The preparation checkpoints below retain their
original results; the merge does not establish production or physical acceptance.

The owner approves committing the completed printing follow-ups, reconciling
current main and updating PR #5 with fresh CI. Follow-ups are committed at
`c64a49af`; merge `a3524625` incorporates main `5b9d5ac6`, retaining its released
preparation/report/monitoring work. Final review reproduces and repairs an audit
foreign-key deadlock between activation and draft deletion. Workspace serialization
uses a no-key lock while retaining revision/hash/state safeguards. Automatic file
cleanup is also prevented from bypassing the shared-artwork/namespace guards.
All 264 focused tests pass on the corrected combined source in 78.407 seconds,
including three new two-connection regressions and two retained-artwork cases;
repository checks pass, including Black on 22 changed
Python files and 16 CI guards. [PR #5](https://github.com/rajeshr188/rokkad/pull/5)
tracks the combined candidate and fresh CI results. This section supersedes the
earlier local/uncommitted checkpoints retained below.

An ignored file checkpoint and isolated-database backup preserve the review.
Only the fictional review database receives main's three existing migrations;
draft/asset hashes, assignments and zero business-record counts are unchanged.
The stale no-reload server causing the local starter-library NoReverseMatch is
refreshed; document/detail pages resolve against the matching schema. The owner
confirms both physical 100 mm rulers measure correctly; copy placement and
stationery alignment remain unconfirmed. No PR merge or production deployment
is included. See the
[integration record](implementation/printing-pr-update-20261021.md).

## Implemented locally: reusable ticket workflow examples (21 October)

The owner approves the next printing recommendation. Documents & printing and
both custom paths now expose complete neutral JCL-style plain-paper and JSK-style
preprinted examples, with per-copy artwork, positioned fields and matching paper.
All seven fictional cases work before business records exist. Users can compare
guide/print PDFs, rehearse on blank artwork, download an ordinary workflow ZIP or
copy through the existing importer into two inactive destination-owned drafts.
Repeated copies preserve current assignments; the paired review links directly
to the existing editor and artwork controls. Classic A4 and Compact A5 remain intact.

All 259 focused tests pass (250 printing/setup/concurrency plus nine Khata document
navigation cases). Style, dependency, app boundaries, documentation/archive/hygiene
and 16 CI guard checks pass. Sample PDFs and the gallery are reviewed locally;
preview/pack generation performs zero business queries. The isolated local review
is available on port 8134 at
`/w/ticket-setup-review/loans/setup/documents/ticket/examples/`.
The follow-ups remain uncommitted/unpushed; integration with newer main and fresh
remote CI remain release work. No production configuration or physical printer
acceptance is claimed. See the
[implementation record](implementation/ticket-starter-library-20261021.md).

## Implemented locally: both ready-made ticket samples (21 October)

The owner identifies the original production fallback as the second ready-made
design to preserve. Setup now presents Classic A4 (the unchanged fixed renderer)
and Compact A5 (the unchanged local editable starter), with fictional previews.
Fresh Workspaces can keep Classic without creating configuration; any active
published custom assignment prevents that choice from silently replacing it.
Compact retains its existing draft/paired-activation flow. All 248 focused printing
tests pass in 35.785 seconds, including native Classic geometry, copy ordering,
sample-only headers, unchanged assignments and setup/source boundaries. All five
QA sample pages are visually reviewed; both designs render with zero business
queries. Browser review confirms both choices and the distinct Classic setup.
Repository checks pass. All follow-up changes remain local, uncommitted and
unpushed; earlier PR CI does not cover them. No production settings change.

## Implemented locally: document draft cleanup and revision usage (21 October)

The owner authorizes safe unused-draft deletion, explicit assignment labels and
retirement-impact confirmation as follow-up printing improvements. Implementation
uses the existing isolated PR branch, covers both layout and paper drafts and
preserves published/issued history. Signed review is rechecked under locks;
exact unshared draft artwork is cleaned only after commit. List/detail pages
show actual assignment scopes separately from publication status. All 242 focused
printing tests pass, including fourteen new lifecycle/security cases. Restricted
runtime checks delete only task-created disposable drafts and retain all existing
assignments and zero loan/Party/issue counts. Style, dependency, documentation,
archive/hygiene and CI-selection safeguards pass. The follow-up remains uncommitted
and unpushed; earlier PR CI covers `53e5d6f2`, not these local changes. Integration
with newer main and fresh remote CI remain release work. No production records,
merge or deployment are part of this change. The loopback review is available at
`http://127.0.0.1:8133/w/ticket-setup-review/loans/setup/documents/`.
See the [decision](adr/2026-10-21-document-revision-cleanup-and-usage.md).

## In review: guided loan-ticket printing (21 October)

The owner authorizes preparing a printing-only PR and running CI. The local
checkpoint `a07d96e0` is applied to current main in isolated branch
`work/ticket-printing-pr-20261021`; earlier WhatsApp commits and unrelated root
changes are excluded. The [implementation record](implementation/loan-ticket-setup-20261020.md)
retains the original local review and records integration acceptance.

The first screen offers ready-made tickets, own forms on blank paper (JCL-style)
and preprinted stationery (JSK-style), with artwork guidance, actual-size presets
and reviewed atomic activation. Fictional samples work without business records;
real-source previews independently require data-view authority. The schema-3
selected-paper mismatch is repaired. Saved official PDFs retain exact bytes.
Alignment PDFs, complete workflow packs importing two inactive drafts, editor
grid/nudges, seven sample cases and a series impact summary are included.
Repeated imports preserve existing names and assignments. All 228 focused tests
also pass on the integration branch in 56.731 seconds. Dependency/style checks,
1,312-file app-boundary checks, documentation/archive/hygiene checks and 16 CI
guard tests pass. Full remote CI and review are tracked on
[PR #5](https://github.com/rajeshr188/rokkad/pull/5).

The [operator guide](flows/document-printing-workflows.md) and
[system review](implementation/document-printing-system-review-20261020.md)
cover supported workflows and remaining improvements. Physical printer alignment
and driver acceptance remain open. This PR preparation does not merge or deploy
the changes or alter production configuration or business data.
## Deployed: owner reports, loan preparation and monitoring

Production runs `c1ae606e` from maintained main, following PR #7 and all eleven
successful selected CI jobs, including 3,043 Loans tests. The release includes
unified ordinary preparation and concise entry/review, bounded monitoring reads,
due-work scheduling/retries and seven owner decision reports. Loans 0101/0099/0100
are applied, with no pending migrations.

Monthly statements and portfolio summaries above 1,000 selected ordinary loans
use the existing independent report worker. Explicit preparation produces a
private, expiring result from a consistent read-only snapshot, preserving frozen
monthly cutoffs, numeric amounts and separate view/export authority. Small
selections stay immediate. JCL's full statement completes through the live worker
in 106.243 seconds with private CSV/XLSX/PDF downloads; earlier full-source probes
across all three Workspaces use 293.3 MiB peak RSS within the existing 0.5 CPU /
512 MiB worker limits. These are measurements, not a latency SLA.

All 73 targeted report/worker/recovery and 371 fresh-database boundary cases pass.
Exact-image recovery, schema-only upgrade/reverse/upgrade, authenticated local
entry/report/background checks and six desktop/mobile layouts pass. Production
checks cover thirty existing screens, twenty-four report pages and sixty-three
filtered downloads across three Workspaces. Three live readers and four scheduled
readers use matching source; six timers are restored, public HTTPS/static assets
pass and startup logs are clean. Canonical source/grant hashes and fifteen
financial/policy/access samples match across the paused migration. Only four
expected unassigned Django permission definitions are added; no operator financial
posts, customer corrections or database restore occur. Existing encrypted pre/post
backups pass remote-download and retention verification. WhatsApp stays receive-only.
See the [delivery decision](adr/2026-10-21-background-owner-summaries.md) and
[release evidence](implementation/owner-reports-release-20261021.md).

For this delivered scope, the production entry above supersedes the deployment
status in the earlier implementation checkpoints retained below.

## Committed locally: owner decision reports

The owner accepts the report recommendations in order: monthly business
statement, interest ageing, ordinary-loan cash daybook, collateral coverage,
borrower concentration, upcoming maturities and owner exception review. These
extend existing Reports and exports with scoped filters and source links.
Canonical recorded/collection readers and guarded saved assessments retain their
separate meanings; no financial write, schema change or risk refresh is added.
All 59 final functional cases pass, including genuine receipt restatement,
approval evidence, supported auction cash, isolated reads and separate export
permission. Seven localhost pages and 21 downloads pass; all seven PDF layouts
are rendered/reviewed with printable widths and Tamil/Latin font support. The
10,000-import monthly statement passes in 15.245 seconds/110 queries after a
99.774-second first probe prompted narrower source reads. This is local capacity
evidence, not a production SLA. Ageing exports cap at 1,000 loans; wider exports
are recorded in FW-029. Committed locally at the owner's request on 21 October;
not pushed or deployed. See the
[report decision](adr/2026-10-20-owner-operational-reports.md) and
[implementation/verification](implementation/owner-operational-reports-20261020.md).

## Committed locally: reporting and monitoring improvements

The owner requests a local commit of the verified Portfolio summary fix,
bounded monitoring query improvements, due-work scheduling and failed-assessment
retries on work/payout-timing-20261020. The validation and remaining measurement
limits are recorded below. Separate WhatsApp work remains in its own checkout.
This checkpoint includes the additive Loans 0099 migration; it has not been
pushed or deployed to production.

## Verified locally: monitoring due work and failed-assessment retries

The owner accepts indexed due-work selection and bounded retries under FW-004.
The additive Loans 0099 candidate stores hints on existing risk snapshots,
retains daily/evidence-boundary expiry and schedules repeated errors after
5/15/60 minutes. Atomic source invalidation resets waits while preserving ERROR
diagnostics; bounded startup/periodic reconciliation repairs missed hints without
clearing competing failures. Existing manual refresh can retry sooner. The 253
distinct regression/probe cases pass across complete affected-class reruns,
including clock/recovery, concurrent errors, healthy-loan progress, isolation and
financial/correction parity. A 1,000-snapshot selection probe uses two queries,
finds only the genuine due loan and skips ten deferred errors, with local median
6.259 ms; unassessed discovery remains a separate portfolio read. Python quality,
boundaries, hygiene, documentation, owner-only migration/model drift and
authenticated localhost checks pass. Preview source rows remain unchanged by
upgrade. These changes are included in the local commit; no production change
is made. See the
[decision](adr/2026-10-20-monitoring-due-work-and-retries.md) and
[implementation](implementation/monitoring-scheduling-20261020.md).

## Verified locally: bounded monitoring-worker efficiency

The owner resumes a focused FW-004 improvement, preserving the paused large
capacity programme. Baseline probes confirm that one-loan claim rechecks scan
unrelated current snapshots and source fingerprints load the same loan repeatedly.
The candidate scopes both sides of explicit-ID selection and consolidates those
source reads: single-loan query count is 114 rather than 118, and the 1,000-row
metadata probe eliminates the unrelated snapshot scan. Five final alternating
same-fixture pairs save four queries each, with local medians 182.911/154.608 ms
and identical snapshots. All 75 targeted regressions, before/after source and
result comparisons, Python quality, boundaries, hygiene and 2,813 documentation
links pass. No financial formula, snapshot version,
cadence, durable scheduler, pool, migration or production change is made. See the
[bounded implementation](implementation/monitoring-worker-efficiency-20261020.md).

## Fixed locally: Portfolio summary request timeout

A scoped read-only production log check confirms a Gunicorn worker timeout on
the summary report in revision 17df4ee2, while repeatedly validating historical
closed-position evidence through the complete report bundle. The four summary
cards previously loaded and analyzed the entire portfolio, including reconciliation
and evidence work belonging to other reports. Summary now batches the canonical
balance fold, reuses joined immutable closed-source records with full validation,
and links to the separate paged integrity report. All-loan scope, selected-date
balances, Workspace isolation and unavailable-balance warnings are preserved.
A 10,000-loan fictional imported-history summary returned HTTP 200 in 8.38 seconds.
All 261 targeted regression executions pass, including restricted reads, source
validation and report/export routes. Authenticated localhost summary and existing
entry/review pages, Python quality, app boundaries, repository hygiene and 2,808
current documentation links pass. No migration, financial write, worker setting,
push or production deployment is made. See the
[fix and measurements](implementation/portfolio-summary-timeout-20261020.md).

## Committed locally: unified loan preparation and entry

The owner reviewed the local preview and requests a local commit of the shared
preparation, canonical draft/review and focused entry presentation changes on
work/payout-timing-20261020. Separate WhatsApp work stays in its own checkout.
New loan now groups customer/loan, collateral, agreed terms and amounts, with a
compact factual payout status. Routine monitoring/setup-reference blocks are
removed; original terms/payout/source exceptions and existing transactions are
contextual. Book assurance moves to existing loan-detail reconciliation, while
retained claims/cutoffs survive draft edits. Completed amounts gain stale-response
protection and a retry. All 219 distinct targeted regressions pass across final
whole-class reruns, plus 32 browser interactions, seven repository guard tests,
38-file Python quality and 2,801 current documentation links. Authenticated local
entry/edit/review and desktop/phone browser checks pass. Existing financial
commands, numbering, permissions and production remain unchanged. This is a
local commit only, without a push, merge or deployment. See the
[implementation record](implementation/unified-loan-entry-ui-20261020.md).

## Verified locally: canonical origination preparation and clearer review

The owner accepts the simplicity review and its implementation order. Local work
now removes duplicate editable common facts from completed-preparation metadata,
shares ordinary collateral persistence, adds browser stale-edit checks, separates
draft saving from approval valuation, and permits read-only agreement review
without granting financial authority. Preparers can review actual original terms
without simulating or confirming historical postings. Effective terms disclose
recording/correction support, fee limits and incompatible standard tenure.
All 595 distinct regression identities pass across final whole-class reruns;
30 Node interactions, 35-file Python quality, import/hygiene guards, model drift
and authenticated localhost checks pass. The test-only recovery fixture takes
existing archive locks before DML to prevent a confirmed autovacuum deadlock;
production locking/autovacuum and all assertions are preserved. FW-025/FW-026,
production, role grants, push and deployment stay outside this
implementation. See the
[delivery record](implementation/loan-preparation-simplicity-20261020.md) and
[decision](adr/2026-10-20-canonical-loan-preparation-and-review.md).

## Reviewed: remaining origination simplification

The owner's request for a complete origination review confirms that the latest
local draft/payout-timing change completes a useful slice, not all preparation
consolidation. At review time common facts had duplicate preparation storage and
writers; validation timing, stale-edit protection and review/permission routing
differed. The verified local refinement above addresses these routine gaps.
The proposed order is common preparation/concurrency, draft readiness and edited
proceeds, coherent review/handoffs, then setup compatibility. FW-025/FW-026 remain
separately shelved proposals, not prerequisites for those simplifications.
The shared lifecycle, number-at-approval, distinct actual-fact admission,
immutable correction boundaries and independent monitoring should remain.
This is source review and documentation only: no new application/data changes,
tests, production checks, commit, push or deployment. See the
[architecture review](architecture/loan-origination-simplicity-review-20261020.md).
Current documentation validation passes: 2,792 local links across 799 files;
the working diff has no whitespace errors.

## Verified locally: shared loan preparation and payout timing

The owner accepted removing unnecessary paper/direct workflow distinctions.
New loan describes payout timing; an already completed payout can save and edit
the ordinary draft before a signed review/confirmation of the actual agreement.
One additive field retains pending input; financial confirmation reuses existing
recorded admission, numbering and immutable evidence. Current repayment defaults
are independent of origination preferences. Retained approvals, opening imports,
contract support, role permissions and monitoring policies remain explicit.
All 589 distinct targeted/regression cases pass across the final reruns, including
26 new preparation/recovery cases. Twenty-nine Node interactions, 20 CI/hygiene
guards, import boundaries and documentation checks pass. Owner-only empty-schema
upgrade/reverse/upgrade, populated migration preservation, pending-input downgrade
refusal and restricted-role confirmation/startup pass in fictional databases. No
production data, policy mutation, push or deployment is included. See the
[implementation record](implementation/loan-preparation-payout-timing-20261020.md).

At the owner's request, a localhost-only review is running on port 8020 from this
isolated checkout. The fictional Payout timing review Workspace has a real local
trial through 19 November, three demo borrowers and one unconfirmed draft for each
payout choice. Authenticated entry/edit/review and current source assets return
200. Production and existing local Workspace data remain untouched.

## Delivered: measured CI speed improvements

The owner-approved CI improvements are on remote `main` at `6c928884` after
[full acceptance](https://github.com/rajeshr188/rokkad/actions/runs/39312523735).
All eleven selected jobs pass in 23 m 18 s, versus the earlier release's
38 m 37 s Loans job and the profiling run's 55 m 50 s Loans job. Three independent
database jobs pass 933 / 1,020 / 980 tests: all 2,933 cases in 345 complete classes,
with exact discovery/reload coverage audits. The dedicated reversal-DDL fixture
retains all assertions and takes its locks before fixture DML; application
migrations and production autovacuum are unchanged. Restricted-role isolation,
financial regressions and the other domain suites remain intact.

Sixteen local CI/hygiene guards, twelve exact final-gate scenarios and the prose
checks without site-packages pass. The real
[documentation-only push](https://github.com/rajeshr188/rokkad/actions/runs/39316096322)
passes all four selected jobs in 27 seconds after runner startup, without any
database jobs. Unknown/contract/code changes and manual runs retain full checks.
Work uses an isolated checkout; all 16 dirty main checkout paths are byte-for-byte
preserved. No production deployment or business data change is required. See the
[implementation record](implementation/ci-speedup-20261020.md).

## Released: counter workflows and large Form E reports

Application revision `17df4ee292d908e2703ee1f8435215100679035f` is on remote
`main` and live in production as of 19 October, 15:11 UTC. The release includes
routine origination UX, automatic draft amounts, audited loan-level LTV
exceptions, loan-directory selection/UI improvements and compact current Form E
PDFs. The dirty local main checkout's 16 unrelated paths are byte-for-byte
preserved. See the [release record](implementation/counter-workflow-release-20261019.md).

All seven exact-source CI jobs pass, including 2,933 loan tests and 37 Node
checks. The first final-image run's sole error is a confirmed autovacuum/DDL
deadlock in an existing migration test; the entire loan job passes on retry
without source changes or skipped tests. Empty-schema upgrade/reverse/upgrade,
restricted startup, exact encrypted application recovery and the history-rich
10,000-loan background resource/interruption gate pass. The report contains every
loan reference, with maximum measured HTTP latency of 1.594 seconds and no OOM.

Five owner-only migrations and scoped legacy portability-function alignment are
complete. During the guarded rollout, canonical business rows and 15 sampled
financial/policy/grace positions across three workspaces remain unchanged. All
three matching application readers, four scheduled readers, six timers, 30
read-only screens, public HTTPS and six hashed assets pass verification.
Approved pre/post encrypted R2 backups and remote-download checks pass. Risk V13,
monitoring resources, subscriptions, agreements and receive-only WhatsApp are
preserved; no operator financial posts or loan corrections occur.

Compact selections through 1,000 remain immediate; larger selections through
10,000 use a private preparation page and an independent restricted report
worker. Permanent physical books and saved reprints retain their workflow. See
the [decision](adr/2026-10-19-background-current-form-e-reports.md) and
[implementation](implementation/form-e-background-20261019.md).

The following sections retain earlier pre-release checkpoints; this section
records the current production outcome. FW-025/FW-026 remain shelved.

## Local commit checkpoint: 19 October counter-workflow improvements

The owner authorized committing the completed work in
`work/origination-ux-20261018`: routine origination UX, automatic draft amounts,
loan-level LTV exceptions and servicing bundle 9, selected loan actions/list UI,
compact current Form E PDFs and their decisions/tests/documentation. The local
commit includes the four additive LTV migrations and fixes the folded CI Node
test command to include the new amount checks correctly. It is not a push or a
production release. Unrelated WhatsApp work in the main checkout is excluded.
The exact folded CI command passes all 37 Node checks; final Ruff/Black,
documentation links, document preservation and whitespace checks pass.
Release still requires the coordinated LTV schema/reader rollout and the recorded
Form E whole-series timeout/memory/load acceptance gate. FW-025/FW-026 remain
shelved. Feature records below retain detailed verification and limits.

## Implemented locally: loan-list UI refinement

Following the owner-approved review, the list now highlights the selected status,
shares coarse action eligibility with command validation, hides unusable draft
selection and shows a sticky toolbar only after selection. Compact responsive rows,
one filter panel, removable chips, current-balance controls and top/bottom pagination
reduce clutter. Browser checks cover phone/tablet/desktop, persisted selection,
balance toggles, eligibility and sticky reachability; related search/export/closing
regressions pass. The loopback preview is refreshed. No production, schema, role,
policy or financial record changed; work is included in the local commit. See the
[implementation record](implementation/loan-directory-actions-20261019.md#loan-list-ui-refinement-implemented-locally).

## Implemented locally: compact current Form E PDFs

The owner retained both Form E workflows and authorized compact on-demand reports
and measured generation improvements on 19 October. New compact A4/A3 reports
retain all columns, simplify download and batch source reads; existing permanent
books/layouts and saved reprints remain unchanged. Large-row continuation and
permission/isolation/legacy-book regression checks pass on fictional local data,
including 93 focused/browser cases. Complete 10,000-loan restricted-role output
is verified; observed full-generation times vary from about 17 to 69 seconds.
Whole-series production release therefore requires an actual timeout/memory/load
rehearsal and background generation if those limits cannot be met reliably. No
runtime database setting, production or schema change is part of this work.
The local preview is available; changes are included in the local commit. See the
[record](implementation/form-e-compact-20261019.md).

## Deferred: staff roles and combined origination

The owner requested future-work capture on 19 October: [FW-025 named Workspace
staff roles](plans/future-work.md#fw-025-owner-managed-named-workspace-staff-roles)
and [FW-026 authorized-staff combined approval/payout](plans/future-work.md#fw-026-combined-approval-and-payout-for-authorized-staff).
Both are shelved and unscheduled, with explicit resumption required. Recommended
order is role assignment first, then the existing combined-flow extension and
clearer handoffs. Current role grants, memberships and owner-only combined
completion remain unchanged; no implementation is part of this documentation task.

## Implemented locally: selected loan actions

Filtered Loans results now offer per-loan selection, an explicit page selector,
selection count/clear controls, the existing closing handoff and a combined
collateral-label PDF. Selection is user/Workspace/filter scoped, persists across
pages, clears on filter changes and is capped at 20 loans. Both actions recheck
permissions/eligibility; label audit issuance is atomic. All 118 targeted/related
regression checks pass, including desktop/tablet/phone selection and restricted
runtime audit issuance. Four existing directory JavaScript checks, quality,
documentation/preservation and repository checks pass. The refreshed loopback
preview passes list controls and a real-CSRF closing handoff without recording
a release. Work is committed locally and not deployed. No production,
schema, policy or financial changes are part of this feature. See the
[implementation record](implementation/loan-directory-actions-20261019.md).

## Implemented locally: loan-level LTV exceptions

The owner approved the one-loan exception design on 19 October, including the
lasting effect on partial releases and independent monitoring thresholds.
Implementation is isolated with the routine UX work: explicit delegable authority,
draft inputs, shared calculation, frozen normal/effective limits and authorizer,
and servicing bundle 9. Existing loans default to no exception. The 84-test final focused/browser run passes, following 389 successful broad
regression cases. The earlier-payout test label was corrected in that final run.
The public download route is also verified to select version 9 without photos.
Owner-only migration upgrade/reversal and model-drift checks pass on the isolated
fictional database. The loopback preview has the additive schema/Owner grant and
passes normal and 90% exception quote smoke checks without saving an exception.
No production policy, loan, subscription or role grant has changed. See the
[decision](adr/2026-10-19-loan-ltv-exceptions.md) and
[implementation record](implementation/loan-ltv-exceptions-20261019.md).

## Implemented locally: routine origination experience

The owner approved the UI review recommendations on 18 October. Implementation
is isolated in `work/origination-ux-20261018`: consistent borrower collection
balances, original paper facts, one New loan/Edit draft presentation, grouped
collateral, contextual actions, compact mobile summaries and clearer lending
terms date/screen preference labels. Financial commands, approval permissions,
number allocation and monitoring policy remain unchanged. The 218-test broader
regression run, final 74-test focused/browser run and 22 JavaScript checks pass
against fictional local data. Desktop/tablet/phone layouts and normal scoped
lookups are checked. A separate restricted-runtime demo is available on loopback
port 8128 using the existing fictional review database. This work is committed locally
and not deployed.
The owner-created local `test-jcl` Workspace has no subscription. Local public
trial signup is disabled (`BILLING_ALLOW_TRIAL_START=False`), so its plans screen
offers support rather than trial activation. The separately seeded demo has full
trial access through 31 October. No billing state was changed; normal trial signup
needs explicit local configuration before testing fresh-Workspace onboarding.
On 19 October the owner also approved contextual valuation guidance and automatic
server-calculated direct-loan amounts. Appraisal-only lending hides the price
panel and explains the appraisal basis beside the field. Price-based lending
keeps a compact status with expanded problems. New direct/Edit draft request the
existing calculator without saving, discard outdated replies, and show explicit
calculating/incomplete/needs-attention states. Recalculate is beside the breakdown;
Review loan and Save draft retain their existing permissions and final checks.
The final 172-test Django/browser regression run and 29 JavaScript checks pass.
Desktop/tablet/phone interactions retain photos and discard stale estimates;
the refreshed local preview passes its scoped CSRF quote smoke check.
See the [implementation record](implementation/origination-ux-20261018.md).

## Production: origination, approval numbering and searchable closing

The authorized release is committed/pushed as `4d291dba` and deployed on the
matching web, monitoring and four scheduled readers. All seven exact-source CI
jobs pass, including a clean 2,813-test Loans run. Loans 0093/0094 and
`data_portability` 0032 applied after schema-only upgrade/reversal rehearsal,
exact encrypted application recovery and the approved encrypted pre-backup.
Existing canonical business rows were unchanged during the 250.299-second
write pause. Restricted three-Workspace screens, calculations/policy/grace parity,
public HTTPS/static assets, six resumed timers and the encrypted post-backup pass.
No financial corrections, business setup amendments or messages were created.
Unrelated source/dirty worktrees and JSK WH02306 remain preserved. See the
[release record](implementation/origination-numbering-release-20261017.md) and
[de-identified proof](implementation/origination-numbering-release-20261017.deployment.json).

## Released: approval numbering and remaining origination simplification

The owner approved the explained delayed-numbering design and remaining review
recommendations. Local verification covers draft scope edits, approval/payout
atomicity, concurrent numbering, printing, historical reservations, recovery and
closing. Existing issued numbers remain unchanged. The broad initial snapshot
ran 2,806 tests with failures; all 45 distinct failing cases pass together on
final-code reruns. Final print/document checks pass 38 tests plus 12 page checks,
and number-allocation/concurrency checks pass 17 tests. See the
[implementation and verification record](implementation/approval-numbering-20261017.md)
for the separate runs and coordinated migration/recovery release boundary.
The owner clarified that drafts must not print loan tickets or draft PDF previews.
Approval enables ticket printing with the permanent number; reopening disables it
until reapproval. The preview route/action has been removed.
See the [numbering decision](adr/2026-10-17-loan-number-at-approval.md).
The release above is authoritative; existing customer agreements were preserved.

An interactive local review was verified on `http://127.0.0.1:8127/` in Workspace
`local-origination-review`, with a fictional unnumbered draft and approved
`AA05001` example. It uses an isolated copy of the fictional test database,
matching migrations, the restricted runtime role, local media/cache and in-memory
email. The banner identifies fictional data; the lending-terms and New loan
screens were opened through ordinary authentication. Review helper/PID/logs live
under ignored `.tmp/local-origination-review/`; no production data was copied.

Current delivery and open work only. The full prior chronology, including old
release gates, test counts, migration/import approvals and source/customer-specific
limits, is preserved in the [17 October context snapshot](archive/context/2026-10-17/INDEX.md).
See [memory](AGENT_MEMORY.md) for durable rules and [completed work](plans/completed.md)
for delivery history.

## Released: business lending terms and entry preference separation

The owner requested comparison of automatic numbering with agreement/policy setup.
The [complexity review](implementation/origination-complexity-review-20261017.md)
finds implicit policy composition and operational entry preference coupled to
financial revisions to be the primary simplification opportunities. Permanent
number allocation before final review is a separate draft-recovery tradeoff;
automatic counters and historical range reservations remain necessary. Product
versions, frozen agreements and current monitoring have distinct responsibilities.
The owner approved the order. The implementation presents the effective
business lending terms and scoped narrow rate/tenure/upfront-interest actions,
with an independent RLS-owned entry preference rather than financial revisions.
It adds Loans 0093 and setup/package profile 5 (`data_portability` 0032), preserving
old profiles and exact native recovery. See the
[implementation](implementation/business-lending-terms-20261017.md).
Validation passes: 173 combined tests, including concurrent/restricted-role checks,
native recovery, setup/package round trips, onboarding and 30 desktop/mobile page
checks. A separate 31-test run verifies repayment compatibility and the final UI.
Quality, migration-drift, documentation/archive, boundaries and hygiene checks pass.
Included in the verified production release above; no existing business setup was amended.

The owner confirms official numbers are used only after payout confirmation.
The [numbering proposal](implementation/loan-numbering-stage-proposal-20261017.md)
was subsequently approved. Its local implementation and verification are tracked
in the [approval numbering checkpoint](implementation/approval-numbering-20261017.md)
and the production release above; the compatible migration boundary is live.

## Released: release navigation and searchable selectors

The owner reported Releases, Completed closures and Release batches in production.
The [navigation review](implementation/closing-navigation-review-20261017.md)
confirmed all three on the preceding image across three Workspaces. Completed
closures opens a help guide; Release batches is batch-only despite its general
Closure history heading, so standalone current releases are absent from that view.
The released correction uses one Releases destination with the shared closing action,
All releases, secondary Grouped submissions and contextual Help with closing.
Standalone releases remain in the complete per-loan history; grouped history does
not pretend to include them. Legacy routes, records and receipts remain available.

Closing has a searchable multi-loan selector for active loans with outstanding
collateral, matching loan number, borrower name, Party code or primary phone.
Party relationship add/edit now uses the existing stateless Party search pattern,
with a source/Workspace-bound token, edit permission, pagination and selected-only
rendering. Relationship status eligibility, self/duplicate validation and loan
servicing rules are preserved. An open-dropdown width overflow found by browser
interaction checks is fixed in the shared Select2 CSS rule.

Validation passes: 121 Party/relationship/isolation/closing/release-batch regression
tests in 143 seconds, including two browser tests covering 38 desktop/mobile page
checks. Typed loan/Party search, multi-selection/removal, mode-change review
invalidation, relationship editing, active navigation and open-dropdown overflow
checks pass. Ruff, changed-file Black, documentation/archive checks, app boundaries,
repository hygiene and diff whitespace pass. See the linked review for artifacts.
Included in the verified production release above. Independent worktrees and root
WhatsApp edits remain untouched.

## Previous production baseline: origination and closing

The preceding combined loan workflow was deployed from `a14b5a7f0ca8ee753a57aac9ae5944a0c4d0e233`, image
`sha256:60868e8324cb16040e4ae7f0eabb5d6ddfd79c35bb465a03841edb2acbbeb73a`. All seven exact-source CI jobs pass;
481 combined local regression tests, 366 fresh boundary tests and 30 browser
page/viewport checks pass. The release adds reviewed origination/setup changes,
safe unposted wrong-register/product recovery and one explicit one/many closing
flow, including the prominent active-loan Close / release action.

That earlier deployment made no schema, saved agreement, monitoring-policy,
subscription/grace or messaging activation change. Risk V13, Loans 0092, portability
0031/package 4 and servicing bundle 8 remain compatible. Both readers match all
1,962 runtime files; four scheduled readers, six timers, three-Workspace read-only
screen acceptance, 15 shared-snapshot financial/policy/grace comparisons, separate
static assets, exact encrypted application recovery and encrypted pre/post R2
backup download/retention checks pass. See the
[release record](implementation/loan-workflow-release-20261017.md) and
[de-identified proof](implementation/loan-workflow-release-20261017.deployment.json).

Maintained remote main includes the verified source. Independent source worktrees
and unrelated root WhatsApp changes remain preserved. The dirty root checkout is
not reset or overwritten. JSK WH02306 remains unchanged.

The following two sections retain the independent source-worktree checkpoints;
the combined release status above is authoritative for integration.

## Independent origination checkpoint (before integration)

The owner approved the [review](implementation/loan-origination-friction-review-20261017.md)
and its recommended order. The isolated `work/origination-simplification-20261017`
implements shared rule/provenance review and changed-term explanation, reviewed
configuration/rate amendments, contextual correction guidance and unposted mistaken
register/product replacement. The owner confirms all paper agreements use full
monthly interest; existing monthly correction parity is retained and other direct
rules' capability limits are disclosed. See the
[implementation/capability matrix](implementation/origination-simplification-20261017.md)
and [plan](plans/origination-simplification-20261017.md).
Local verification passes: 368 regression tests, 88 final focused tests including
concurrent confirmation/restricted-role DML/recovery, and 18 offline desktop/mobile
page checks. Ruff, changed-file Black/AST formatting review and documentation/
archive/boundary/hygiene checks pass. This is uncommitted local implementation;
integration and release remain pending. Closing and WhatsApp work remain separate.
No production setup, customer correction, deployment or outbound action is performed.

## Independent closing checkpoint (before integration)

Local implementation in isolated `work/unified-closing-20261017` adds a prominent
active-loan Close / release action and one shared one/many-loan selection with an
explicit current/completed mode. Completed recording requires the actual date;
ordinary date-aware settlement supports saved started-week agreements without
converting their terms to monthly rules. Existing posting, custody, concessions,
atomic batches and legacy issued forms are retained.
See the [decision](adr/2026-10-17-explicit-closing-mode-and-shared-contract-checks.md).
No production transactions or deployment are part of this local implementation;
the owner explicitly requested leaving WH02306 unchanged.

Changed-file quality gates require Black formatting of the touched Python files.
For Python review, `.tmp/closing-behavior.patch` compares the change against the formatted
baseline; `.tmp/closing-formatting-only.patch` isolates baseline formatting, whose
AST equivalence was checked. Keep these changes separate when committing.

Validation passes in the isolated local `.test` database: 105 closing, completed
batch, servicing eligibility, concessions and opening-release regression tests,
plus the connected mixed completed-batch servicing-bundle round trip. This includes
50 real fictional loans completed atomically. Offline Chromium checks pass for
six screens at 1440px and 390px, including both detail layouts, Select2 setup,
selection/mode invalidation and no page overflow or JavaScript exceptions.
Ruff, Black on nine changed Python files, app boundaries, repository hygiene,
diff whitespace, 2,665 documentation links across 767 files and all 22 preserved
document originals pass. The work remains uncommitted and has not been deployed.

## Previous baseline: original-rate correction

The previous original-rate correction release was verified as application
`b0d572940dd2ed3f33f8e860d6a1a3ba6202e1b2`, image
`sha256:00d351bd154c1f68d27d6c5d72302a6b2beb4352e830d8708979d7c62053de98`.
Runtime V13, Loans 0092, `data_portability` 0031/package 4 and servicing bundle 8
are the compatible boundary. The image includes reviewed dependency/tooling
updates, including Django 6.1.2. All seven exact-source CI jobs pass, including
2,717 Loans tests. See the [release record](implementation/jsk-wh-original-rate-release-20261017.md)
and [de-identified proof](implementation/jsk-wh-original-rate-release-20261017.deployment.json).

The owner-authorized correction covers all 826 active JSK WH loans carrying wrong
2%: 824 imports and two unserviced native agreements. All are corrected to original
1.1%, retaining confirmed first-month-upfront coverage and saved document charges.
The live query confirms no active WH agreement/item remains at 2%; all 826 risk
assessments are current without changing monitoring policy. Principal, borrowers,
numbers and collateral facts stay intact; original source/evidence is preserved.
The app reopens after a 495.49-second coordinated write pause. No new cash or
messages are recorded. Broader payment-history claims are not inferred.

The isolated 222-table/1,160,810-row copy passes full correction, unchanged retry,
72 preservation groups and bounded risk catch-up. Exact encrypted application
recovery, 14 pre-correction balance samples, 1,947 runtime files per web/worker,
four compatible scheduled readers, six timers, restricted runtime, twelve counter
screens across three Workspaces, and encrypted pre/post backup recovery/retention
checks pass. Prior counter-release evidence remains preserved in its
[record](implementation/counter-release-20261016.md). Failed `a68dbcb0` was never deployed.
The disposable server copy and two plaintext dumps are removed after verified
recovery; encrypted recovery points and release evidence remain retained.

Canonical integration/default is `main`, advanced by the owner's reviewed
[fast-forward transition](implementation/canonical-main-20261017.md).
The old integration ref remains at the verified application checkpoint; other
branches, dirty worktrees, upstream settings and protection are preserved.

## Completed: Python dependency and tooling review

The owner also raised the need for a consistent agent/development process.
The [proposed workflow](implementation/development-workflow.md) now covers scoped
task branches/worktrees, change-specific checks, PR/CI integration, immutable
release candidates, hotfix reconciliation and separate data-repair authority.
It remains a reviewable draft; no GitHub protection, merge policy or future
production/data authority is activated. Main alignment is separately authorized.
The owner confirmed the source
session is finished and authorized independent review/integration. The frozen
24-file snapshot passes pin/tool/document checks, seven guard tests and all 18
shell/credential tests. Exact-revision Linux CI and the authorized release now pass.

The [17 October audit](implementation/python-dependency-audit-20261017.md) inventories
84 installed packages and separates 41 direct runtime requirements from 65 resolved
runtime distributions. Requirements/lock now include Django 6.1.2, cryptography
50.0.2, PyJWT 2.15.1 and refreshed certificate/timezone data. Twelve unused/retired
local packages are removed from `.venv314`; dynamic app/backend/export dependencies are retained.
Pinned uv/Black/Ruff/pip-audit tooling has a separate development lock and a CI
quality job. Ruff found an active Notify credential lookup using an undefined
legacy connection; it now uses canonical Workspace context, with fail-closed tests.
Clean-install, pin/version, Django system and runtime advisory checks passed
(65 packages, no known advisories). The focused run passed 353 of 355 tests; two
pre-existing session-less rendering fixtures also failed on Django 6.1.1, were
corrected, and all 18 shell/credential rerun tests passed. Seven boundary/hygiene
tests passed. The 96-package local runtime/dev/browser environment passes pip,
pin, Ruff and changed-file Black checks. The later authorized release includes
this reviewed work, with full Linux CI, image integrity and production acceptance.

## Repository hygiene (FW-024)

The owner authorized execution on 17 October, emphasizing document preservation.
[Execution record](implementation/repository-hygiene-20261017.md) records snapshots,
reference moves, reproducible fixtures/static collection, documentation compaction,
local retention and CI alignment. Core cleanup is committed/pushed as `d4a5d5ed`.
The owner then selected [individual retention and pruning](implementation/repository-retention-20261017.md):
verified Git recovery, eight merged local branches, two clean worktrees and
recoverable duplicate build copies. Dirty/unmerged work and customer/recovery
evidence stay preserved. No loan behavior, schema or production deployment changes
are part of cleanup. Exact revision `693031a7` passes all six CI groups, including
2,695 Loans tests. FW-024 is [completed](plans/completed.md#fw-024-repository-hygiene-and-reviewed-retention-2026-10-17);
routine retention remains separate work. The reviewed canonical-main transition
is now complete without branch pruning or history rewriting.

## Open business and acceptance work

- **Loan-ticket printing:** guided setup and reusable workflows are in PR review,
  as recorded above. Physical alignment and printer-driver acceptance remain
  operator work; the [dated initial review](implementation/loan-ticket-setup-review-20261019.md)
  retains its historical findings separately from the current implementation.
- **Monitoring capacity:** normal bounded catch-up is deployed. Scheduling and
  scale optimization remain measurement-gated [FW-004](plans/future-work.md#fw-004-launch-scale-loan-monitoring-capacity).
  No one-hour launch-scale claim; large local runs remain paused by the owner.
  Current assessments do not certify missing prices, appraisals, books or custody.
- **WhatsApp:** PW-01 through PW-05 implementation/evidence is retained; live
  sender/provider acceptance remains separate. Production sending stays disabled
  at the last verified release. See [PW-05 gates](implementation/platform-whatsapp-pilot-pw05.md).
- **Billing:** existing purchased terms and grace are preserved. Live checkout and
  recurring-provider acceptance remain governed by their
  [rollout gates](plans/subscription-monetization-rollout.md), not local test success.
- **Source/physical acceptance:** broader portability, real-book/history completeness,
  print/hardware, source-specific unsupported corrections and live pilots retain
  the limits in their implementation records. Deployed code is not blanket
  acceptance of every source graph. See [future work](plans/future-work.md).

## WhatsApp recovery publication staged (21 October)

On 21 October, attended encrypted privacy-journal publication/recovery tooling and
a fresh frozen local WhatsApp image are prepared under the deployment hold.
Twelve fake-store tests pass on Windows and Linux; the Linux CLI round trip checks
private files, root-only operation and fresh-target recovery with networking off.
All 2,012 packaged source files match the frozen manifest; existing privacy sources
match the earlier database/replay acceptance. Independent latest-receipt custody
remains an operator gate, and a valid old receipt cannot prove freshness. No cloud
bucket/token, production lineage/maintenance role, migration, restart, schedule,
policy adoption or outgoing message is activated. See the
[candidate and operational limits](implementation/platform-whatsapp-privacy-recovery-20261020.md#frozen-local-release-candidate-21-october).

On 22 October the owner authorizes the independent-storage continuation. Both
the current local checkpoint `2676f2af` and the staged image contain identical
packaged application source across 2,012 files. However, both
browser-control entry points fail to start their Node runtime with path-not-found
error 3; session reset/retry also fails. The attended bucket/scoped-credential and
fictional remote-recovery checklist is documented, but Cloudflare has not been
inspected or changed. No bucket/token/upload, production setup or sending occurs.
See the [continuation record](implementation/platform-whatsapp-privacy-recovery-20261020.md#independent-storage-continuation-22-october).

The owner later reports the dedicated bucket ready after manual creation guidance.
Account/bucket privacy/scope are not independently verified because browser control
still cannot start. A console-only credential helper now passes fictional DPAPI,
private ACL/disk-readback and overwrite-refusal checks; it will save owner-entered
S3 credentials encrypted outside OneDrive/Git. No actual token creation, credential
receipt or remote publication/recovery is yet verified. See the
[handover record](implementation/platform-whatsapp-privacy-recovery-20261020.md#owner-created-bucket-and-credential-handover).

Browser control is subsequently restored. The dedicated bucket is independently
verified in the intended Cloudflare account: APAC, empty, public access disabled,
no custom domain or object-expiry rule. No bucket settings change. A dedicated
account-token form is prepared for only that bucket, Object Read & Write and a
30-day TTL, with no IP filter. The owner then explicitly approves creation.
Submission succeeds; a separate token-list readback verifies the expected name,
sole bucket, permission and Active until 21 November 2026 status. The one-time
credentials page remains open for owner transfer into the protected local helper;
credential values are not read/captured or installed by the agent. The helper's
save receipt is not yet present. Remote fictional recovery, independent latest-
receipt custody and production setup remain pending; deployment and sending stay
on hold. See the
[created-token checkpoint](implementation/platform-whatsapp-privacy-recovery-20261020.md#approved-token-created-22-october).

The owner then reports Credentials saved. The actual save receipt and independent
owner/SYSTEM-only ACL checks pass. At 11:27-11:29 IST, real R2 fictional publication,
conditional-write rejection, readback and fresh-target recovery pass; missing or
corrupt artifacts and existing targets fail as required. Four clearly identified
test objects remain, including a separate negative fixture; no deletion occurs.
A fictional receipt is stored in the existing owner-only Google Drive recovery
folder, downloaded byte-for-byte and used by a fresh process to recover the good
R2 pair. No source journal/original receipt is read by that recovery. The real
production key and database are untouched. The same-workstation rehearsal does
not establish independent-host acceptance or production latest-receipt custody.
Their operator procedure is prepared, with actual production acknowledgement,
lineage/key/role provisioning, migration and publication monitoring still pending.
Deployment and sending remain on hold; no schedule or renewal is installed. The
dedicated token expires 21 November 2026. See the
[real-cloud acceptance and remaining gates](implementation/platform-whatsapp-privacy-recovery-20261020.md#saved-credentials-and-real-cloud-fictional-recovery-22-october).

The owner next authorises the separate-host fictional drill. Its minimal-source,
short-lived GET-capability packet and offline restore container are prepared and
pass local validation; actual Docker isolation/resource limits are independently
verified. A non-production remote host is not yet identified. Automatic approval
review rejects the root SSH inventory of the existing live server because the
instruction did not clearly authorise privileged production access; no remote
command executes. The owner is asked to supply a non-production destination or
explicitly authorise the narrowly scoped isolated drill on the existing server.
Separate-host acceptance remains pending. Deployment and sending remain held. See
the [prepared drill and access boundary](implementation/platform-whatsapp-privacy-recovery-20261020.md#separate-host-drill-prepared-destination-pending-22-october).

The owner subsequently explicitly authorises the existing-server root SSH
preflight and isolated drill. At 11:43 IST it passes on a different physical host:
two fictional artifacts are fetched directly from R2 and authenticated/restored
offline with the independent Drive receipt and disposable key. Effective Docker
isolation/resource limits pass inspection. Both wrapper and final independent
readbacks confirm all three production container identities/images/start/restart
states are unchanged. The successful test container is stopped and retained; no
production credential/configuration, migration, deployment or sending changes.
The earlier access blocker is resolved. Fresh replacement-host bootstrap and
actual production key/latest-receipt custody remain separate acceptance work.
See the [completed separate-host drill](implementation/platform-whatsapp-privacy-recovery-20261020.md#owner-approved-separate-host-fictional-drill-passed-22-october).

## Retained local administrative notes

The owner-requested 19 October repository privacy readback, deferred development
workflow/Cloud ideas and reviewed literal `%SystemDrive%` cache removal are
preserved in checkpoint `c02f9a44` and their existing implementation/future-work
records. This reconciliation does not repeat those external or deletion actions.
The private-repository and cache-retention guidance stays in Agent Memory and
the retention record. Historical closing/WH02306 investigation notes remain in
that checkpoint; the later released closing workflow and instruction to leave
WH02306 unchanged remain authoritative.
