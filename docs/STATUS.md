---
status: active
owner: project
updated: 2026-11-02
tags: [status, architecture]
---

# Status

## Closed imported-loan source details restored locally (2 November)

The owner authorizes the bounded H02892 readability correction. Isolated branch
`fix/closed-source-details-20261101` starts from reviewed baseline a6f96d4d.
The project folder remains on main, and the register-lending design remains
separate. No production record, setting, migration or deployment is changed.

The closed-position page now shows the retained source amount and inline
collateral description prominently, and normalized collateral when supplied.
Original principal remains unknown when the accepted position does not establish
it; a stored source amount is not promoted to original principal, present debt
or release cash. Source weights remain distinct from established measurements.
Loan, payment, release and setup fields remain expandable. An explicit ordered
section list avoids Django resolving the dictionary's items key as its iterator;
the existing source_groups mapping remains unchanged for archive consumers.

All eight new display regressions pass, with 52 total selected checks covering
both embedded and compact closed evidence, archive browsing/permissions,
restricted-role reading, unknown/zero facts, escaped text and unchanged source
exports. They use the dedicated disposable local test database
`test_rokkad_owner_report_ci_20261101` through test settings. The original viewer
fails six of the initial seven display checks; the fix resolves them without
rewriting stored evidence. Formatting preserves the exact changed-file ASTs.
Ruff/Black, 982 current-document links, 1,404 tracked-file app boundaries and
whitespace checks pass. The actual fictional Django page passes offline rendering
at 1280, 390 and 320 pixels before and after expanding source groups, with no
horizontal overflow or browser errors. Desktop/phone screenshots are visually
reviewed under ignored outputs/closed-source-details-20261102/. All traffic is
intercepted; unrelated external hyperscript is blocked, so this is closed-page
reading acceptance rather than shared-script acceptance. No application endpoint
or provider is called by browser checks.

Both earlier PRs [36](https://github.com/rajeshr188/rokkad/pull/36) and
[37](https://github.com/rajeshr188/rokkad/pull/37) pass their exact-head hosted runs
(41282205401 / 41282270734). They remain separate from this new local fix; no merge
or deployment is performed here.

## Owner-report CI month-boundary fixture correction (1 November)

Both published PRs, #36 (baseline) and #37 (cleanup), failed the same four
owner-report checks on 1 November. The unchanged baseline reproduces the exact
three failures and one error locally; all 16 OwnerReportTests pass with a
31 October clock. The shared fixture used today minus eight days while those
assertions expected current-calendar-month activity. On 1 November its payout
and receipt correctly belong to October, outside the default November daybook.

The bounded fix pins the owner-report test clock before preparing the trial and
loan history. Reporting selectors, financial calculations, download limits and
all original assertions remain unchanged. The existing preceding-month test
continues to verify carried principal without another payout. All 29 checks in
test_owner_reports pass in the dedicated disposable local database
`test_rokkad_owner_report_ci_20261101`, through test settings; a second 29-check run with an outer clock of 1 January
2027 also passes. Ruff and changed-file Black pass, as do all 982 local links
in the baseline current-document check and whitespace checks.
Publication and hosted verification follow; no merge, deployment or production write is performed.

## 31 October baseline review preparation

The owner authorizes publishing the existing local-main baseline and isolated
cleanup for PR review and hosted CI. The baseline review starts at 3b2c5b6d;
Black formatting of settlement_preparation.py preserves its exact Python AST.
Root main and the preserved origination branches are unchanged. No deployment,
provider call or business-data write is included.


## Closing fix independently applied to main (31 October)

At the owner's request, local main takes only closing fix `f881a6af` from
`work/shared-loan-preparation-20261028`. The closing service and two affected
test files have identical pre-fix content on main and the source branch.
Application and guide patches apply unchanged; the two progress-document
conflicts retain main's prior history plus the isolated closing records below.
Shared preparation, transfer, submission and origination experiments remain
outside main. All 74 main-specific checks pass (220.160s): partial-month policy,
closing HTTP workflows and shared settlement continuation. They run from this
main worktree against the separate disposable local database
`test_rokkad_closing_main_20261031`, initialized through test settings. Ruff,
repository hygiene, 1,404-file app boundaries, all 3,362 current-document links
and whitespace checks pass. The earlier 131/17 results below belong to the
source preparation branch; counts overlap and are not added. No push, deployment
or production financial write is performed.

## Full closing automatically saves completed simple native periods (31 October)

The owner authorizes fixing the diagnosed closing prerequisite. Local full-
release preparation now includes unfinalized completed simple native policy-1/
policy-2 periods in its read-only quote. The existing locked atomic writer saves
those periods, including zero-net advance coverage, before recalculating and
recording the closing. Failed closing rolls back the new period evidence; exact
retries do not charge twice. Original contracts, amounts, rounding and advance
semantics are retained. Current and completed-recording closings share the fix.
Renewal, auction, compound, opening and recorded-cumulative boundaries retain
their existing behavior. No migration or policy conversion is required.

All 131 selected regression checks pass (334.329s), covering closing HTTP flows,
grouped/current/completed releases, concessions, settlement continuation and
opening release. The final updated 17-check focused suite also passes (8.734s);
these overlapping counts are not added. Coverage includes authentic policy-1
full-month/started-week origins, zero-net recognition, failed-close rollback,
multiple unpaid periods, retry/reversal, release-only staff permission and the
retained compound prerequisite. The completed-recording HTTP test no longer
manually finalizes before review. Tests use only the disposable local database
`test_rokkad_simplicity_checks_20261030`. Changed-Python Ruff, changed-test Black
formatting, repository hygiene, 1,417-file app boundaries, all 3,415 current docs
links and whitespace checks pass.
The [decision](adr/2026-10-31-full-closing-completed-interest.md) and staff/technical
guides describe the change. No production financial record, deployment, push or
message is performed; production remains on its existing code.
The owner subsequently requests committing this fix, its tests and documentation
on `work/shared-loan-preparation-20261028`. The recorded validation above applies
to the committed implementation; this checkpoint adds no runtime changes.

## Two JSK closing blockers inspected read-only (31 October)

At the owner's request, restricted-runtime production inspection of WH02151
(19186) and WH02184 (19317) reproduces the completed-period finalization error
for 31 October. Both are native policy-1 origination contracts with only their
disbursal event and no finalized accruals. Their completed first periods are
fully covered by saved upfront interest, so each missing completed charge has
zero newly recognized interest. WH02151 is simple/full-month; WH02184 is
simple/started-weeks. Automatic recognition excludes both saved contracts, while
settlement preparation gates on the existence of any pending completed period,
including a zero-net period. WH02151 also previews current partial-period
interest; WH02184 has no extra calculated interest through the selected date.
This establishes a closing workflow limitation, not evidence of an unpaid first
month. The database transaction is repeatable-read/read-only under the runtime
role with no superuser/RLS bypass. Private exact terms, periods and balances are
retained in `.tmp/loan-closing-inspection-20261031/contracts.private.json`.
No accrual, payment, release, production code or configuration is changed.

## Local main reconciled with GitHub; experiments remain separate (31 October)

The owner authorizes local reconciliation and propagation into the two active
working branches. Local main merges GitHub main `4b608384`, retaining the two
local documentation commits and newer WhatsApp operational records alongside the
accepted appearance release. Application source on main matches GitHub main.
The shared-preparation implementation at `4725b36e` and the experiment checkpoint
`91dbe9e0` remain outside main. Three `preserve/*-before-reconciliation-20261031`
branches retain the original main, preparation and experiment tips. This merge
does not select the simplicity proposal or authorize publication/deployment.
Updated main is the baseline to propagate into the working branches, followed by
their relevant local integration checks. No production changes or remote push.

## Origination paper/direct coupling investigated (28 October)

The owner asks why old/current entry still distinguishes paper and ordinary
loans. Source review confirms the necessary boundary is actual payout status,
already used in the shared screen, while two form vocabularies/handlers, mode-
specific terms/calculation handling, entry-default fallback and narrower recorded
agreement support remain coupled to internal paper/direct routing. Canonical
loan/item rows, draft revisions/media and saved-contract servicing are already
shared; do not repeat the earlier consolidation or infer a separate loan type.

The [current coupling review](implementation/loan-origination-coupling-review-20261028.md)
records concrete source evidence, necessary financial/number/permission/coverage
boundaries and a proposed common-editor increment. This is investigation only;
no application change, test run, production inspection or customer mutation is
performed. Existing unrelated working-tree changes are retained.

## 28 October JCL diagnostic confirms Meta sending-authorization rejection

The separately approved diagnostic run `d58f15ae-b31f-486d-839e-02d32beeceda`
(job2) makes exactly one observed POST at17:24:16IST. Meta returns **HTTP400,
code10: missing WhatsApp granular permission to send for JCL's WABA**. No provider
message ID or delivery receipt is returned. Both tests are consumed/held, each
with one attempt and INR10 application reservation; the original run is unchanged.
No automatic retry or further test is authorized. Persistent send policy and
customer allowlist stay empty, with no restart, migration or new credentials.

The existing token scopes and dashboard Messages grant are already present;
no narrower unchecked send switch is identified. The confirmed failure class is
effective Meta authorization, not a proven funding or business-verification error.
The exact backend grant correction still needs reconciliation with Meta.
Rokkad business verification is Verified; Tech Provider access remains **In review**;
App Review29207549582208937 is **Not submitted**. WhatsApp permission rows show
Ready for testing, and the messaging form says API test calls Completed. These
are not approved cross-business sending access or delivered acceptance.

The [review preparation pack](implementation/whatsapp-meta-review-preparation-20261028.md)
contains draft descriptions and evidence requirements. Owner-confirmed No national-
security disclosures / None of listed request processes are entered in the
unsubmitted draft, along with the prior controller/country and processorsYes.
No policies are invented, no allowed-usage agreement accepted, no final submission
made and no processor entry saved without verified categories/country coverage.
Next finish the truthful App Review pack and existing Tech Provider review, then
verify effective JCL authorization before another separately approved live test.
Earlier checkpoints below are historical; customer sending remains disabled.

## 28 October first JCL test held; diagnostic follow-up prepared

The owner approves one dated test in `call_47e2fd9cada1497b8f0fbbacf1518d42`.
Normal UI consent/confirmation creates run `ed4fd5b8-98b5-411c-9d13-a2e55b1d41e3`
and job1. The existing single-run worker claims it at17:08:55IST, reserves INR10.00
and makes one attempt. Meta does not confirm acceptance: submission **UNKNOWN**,
job FAILED, attempt_count1, no provider message ID and no delivery receipt.
The claim is consumed and cannot retry; current readiness remains false.
Persistent test policy and customer allowlist remain empty; no restart, migration,
customer activation or existing platform-owner choice change occurs.

JCL funding is verified (INR100 manual payment Funded, INR99.99 available at check).
Meta's read-only diagnosis shows CONNECTED/CLOUD_API/VERIFIED phone, APPROVED WABA,
and messaging AVAILABLE for WABA/app. Phone/business health is LIMITED, mentioning
business verification/display-name limits. Those observations do not establish
the cause of the rejected request. Calling/SIP warnings are unrelated; no SIP
setup is needed. The current sender discarded Meta's detailed error code, leaving
only the generic failure; do not guess a legal/payment/permissions root cause.

A process-local response observer is prepared and passes seven synthetic checks
with zero network calls. It preserves the existing exact payload/one-time claim,
allows only one provider call, and redacts tokens/numbers/emails/URLs from bounded
diagnostics. A fresh same-message UI review is prepared with unchecked consent;
the original unknown run remains visible. **No second run or send is created.**
Next request fresh explicit approval for one new diagnostic test before18:00IST
today with an additional INR10 application reservation. Do not reuse the consumed
approval, resend the old job, activate customers or claim successful integration.
Earlier zero-run and billing-pending checkpoints below are historical.

## Workspace WhatsApp deployed; JCL receive-only connected (27 October)

PR32 is merged as `cdae10fc`; production image `39b4905fca1b` matches approved
source `4d104935`. All eight migrations, 2,229 hashes per application reader,
89 original-data table comparisons, 15 financial samples and 52 read-only screens
pass. Encrypted image/configuration recovery and pre/post remote backups verify.
HTTPS is 200. Existing owner policy/pairing/choices remain unchanged. Customer/test
sending stays off, acceptance policy and customer challenge allowlist are empty.

The first cutover's narrow REFERENCES prerequisite is corrected and the successful
rehearsal preserves original ownership/ACLs. Prior-image rollback checks cover
startup/read-only behavior; new Workspace inserts need a tested forward correction
or explicit compatibility work before any future rollback opens those workflows.
See the [release record](implementation/workspace-whatsapp-code-release-20261027.md).

JCL's dedicated sender ending **2536** is now connected receive-only following
the owner's explicit approval in `call_5fa49650715640faaf146a4590802bf1`.
The two limited partner grants, separate Employee runtime and scoped 60-day token
remain in place. Existing Workspace encryption protects its saved credentials;
the sender and WABA membership pass Meta verification. The per-WABA subscription
returns the exact JCL callback override and actual Meta handshake verifies current
configuration revision1 at 11:21:44 UTC. The platform callback is unchanged.
No restart, migration, payment change, job/run creation or message sending occurs.
Acceptance policy and customer challenge allowlist remain empty; jobs/runs are zero.

`jcl_connection_test_v1` is submitted as English Utility, template
`2994205880924833`; the 28 October 16:50 IST read-only Meta check confirms
**APPROVED**, category UTILITY, language en, with the exact static body unchanged.
The existing scoped token and exact sender/WABA checks pass. PR33's substantive
hosted CI checks pass at `cbed138e`; its documentation check is skipped.
The user then authorizes test preparation. JCL-only local event-type/template1
now bind that exact approved static template, with audit. Fresh service and normal
UI previews pass for sender2536 to the owner's paired personal recipient6981
(pairing revision9, configuration1/business2). Consent remains unchecked and no
test request/job/run/message exists. Send policy/customer allowlist remain empty.

The owner completes JCL billing. A fresh read-only view of payment account
2114985565786963 confirms manual payment INR100.00 **Funded**, **INR99.99 available**,
INR currency and saved business name/address. The GST prompt remains visible; no
tax certification or billing change is made by the agent. This is prepaid funding
evidence, not inspection of a stored card/autopay mandate.

Fresh sender/template/callback/pairing checks and the normal timed UI preview pass;
local records already exist, jobs/runs remain zero and sending gates stay empty.
Next request exact one-test consent/send authority for 28 October before18:00IST,
proposed INR10 application reservation, no retry, then confirm and send through
only that run's process-local worker. Nothing has been confirmed or sent yet;
customer sending remains disabled. Existing owner-message choices stay unchanged.
Preparation uses the subsequently accepted UI image6e68a524/sourceba2443cb;
critical WhatsApp service hashes match and no restart or migration is needed. Encrypted recovery
coverage passes: the remotely verified 11:22:35 UTC dump contains all three exact
JCL credential ciphertexts. Readers are not restarted; existing low-disk warning
is the only backup-health issue. No repeat registration or
token generation. Root pre-existing work is preserved.

## Historical pre-approval preparation checkpoint (27 October)

All eleven substantive CI gates pass at PR 32 head `4d104935`; the PR remains draft
and mergeable. The owner requests proceeding in the recommended release/connection/
controlled-test order. The candidate host image `39b4905fca1b` matches 2,229 source
files and passes restricted read-only preflight. All eight migrations pass a
production-schema-only scratch rehearsal with fictional records, including new
table RLS/defaults and previous-app/new-schema rollback startup. Exact image
recovery verifies 31 OCI blobs using the established key. Candidate/rollback inputs
and migration-aware probes are staged; main source and live readers are unchanged.

Automatic approval review rejects off-server publication because the particular
image/configuration artifacts and existing R2 destination need explicit user
authorization. The concrete backup request is prepared; nothing is published to
R2, merged, migrated or deployed in production. See the
[release preparation](implementation/workspace-whatsapp-release-preparation-20261027.md).
Existing owner policy/choices remain unchanged; test/customer sending and new
customer checks stay off. Resume at the artifact-publication approval, then finish
the code-only release before JCL-scoped credentials/callback and a separately
approved live test. Do not repeat business registration, sender creation or key custody.

## Icons and Light / Dark / System appearance live (27 October)

[PR 34](https://github.com/rajeshr188/rokkad/pull/34) is merged as `fc02ee77` after
all eleven required CI checks pass. Production image `6e68a524941f` matches
reviewed source `ba2443cb`; three readers verify 2,238 files and four scheduled
mail readers align. No migrations or business-code changes are applied.
The shared appearance switcher, local Bootstrap Icons and theme-aware surfaces
are live across public, account, Workspace and portal layouts. Browser appearance
remains independent of account density. Invoice previews and print stay readable.

Local 104-case layout acceptance, 52 read-only production screens, 15 financial
samples, canonical-table parity, five public assets and three public browser widths
pass. Exact-image recovery, encrypted configuration recovery and pre/post remote
backups verify. Existing WhatsApp policies/choices, JCL receive-only configuration
and disabled customer/test gates remain unchanged. The dirty original checkout is
preserved. See the [release and acceptance](implementation/icons-color-mode-release-20261027.md).

## Customer WhatsApp verification and consent staged (27 October)

Draft [PR 32](https://github.com/rajeshr188/rokkad/pull/32) now also extracts the
WhatsApp-only customer workflow from retained mixed PR 28. Authorised Party staff
can prepare a requested 15-minute opaque challenge for one contact/revision and
record a separate append-only `requested_documents` choice. Refreshing is read-only.
The exact authenticated sender/configuration callback consumes a matching challenge
once. STOP remains processed when new checks are disabled, covers matching shared
and legacy-formatted contacts within that Workspace, and is idempotent by provider
message ID. Re-pairing does not restore consent. Number/type/subject changes invalidate
current proof and choice, including change-back; retained evidence prevents ordinary
contact deletion and populated schema downgrade.

The challenge Workspace allowlist defaults empty. It also requires current Meta
sender identity, callback revision and delivered connection-test acceptance. Customer
sending remains closed at Notify's existing private test-permit boundary. No SMS
account, transport, fields or personal-number workflow is brought in from PR 28.
Two additional Party evidence tables have forced RLS, registry coverage, composite
Workspace parents, immutable sources and one-way proof guards (165 registered models;
eight total candidate migrations). Owner messages and production are unchanged.

Initial PR 32 CI passed all other suites; boundary had one error because the new
dispatch guard read the channel before the existing business-write check. The
continuation restores that check's precedence; its regression passes. The 43-test
customer/webhook/access subset passes and all eight migrations pass owner-settings
rollback/replay on the isolated test DB. **276 broader regressions pass** in 380 seconds, covering Party, Notify,
connection acceptance, callbacks, access policy and the RLS registry. Ruff/Black,
Django checks, migration drift, import boundaries, hygiene and all-current docs
checks pass. Application source `2cfb048c` is pushed; refreshed hosted CI is running.
See the [workflow](flows/phone-verification-and-workspace-whatsapp.md) and
[implementation](implementation/workspace-whatsapp-acceptance-20261027.md).

Fresh authenticated Meta recheck after the test run still shows Rokkad business
Verified, access verification In review and App Review Not submitted. No repeated
business registration or access submission is needed. Genuine client authorization,
review evidence, deployment and a separately approved live JCL test remain.

## Workspace WhatsApp connection-test candidate verified locally (27 October)

Draft [PR 32](https://github.com/rajeshr188/rokkad/pull/32), application source
`4645102e`, established the connection-test portion; the continuation above records its CI result and customer extension. The isolated
`work/workspace-whatsapp-acceptance-20261027` branch implements the
[connection-test candidate](implementation/workspace-whatsapp-acceptance-20261027.md):
optional business/sender numbers in both creation flows, pending setup display,
database-controlled revisions, exact Meta phone/WABA identity checks, callback
revision evidence and separately consented test preview/confirmation. A single
operator-activated claim commits before the ordinary Notify provider boundary;
generic dispatch, batch and retry cannot authorize it or customer traffic.
Two new evidence tables have forced RLS, composite parent guards and immutable
source/results. Exact authenticated delivered/read evidence is required. A newer
claimed failure/unknown cannot inherit an older passed test.

Validation: the **70-test focused suite passes** (196 seconds), followed by the
additional latest-unknown regression plus two affected delivery reruns (**3 pass**).
Owner-settings rollback/replay of all six new migrations on the isolated test DB,
migration drift, Django checks, Ruff/Black, supported-app boundaries, repository
hygiene and documentation links pass. All Meta calls are mocked; restricted
NOSUPERUSER/NOBYPASSRLS tests cover claims, independent-connection visibility,
concurrency, immutability and isolation. This is not live provider acceptance.
The hosted boundary suite now explicitly includes the Notify regression and new
acceptance modules; the existing CI selection remains conservative.

Source is under `.worktrees/workspace-whatsapp-acceptance-20261027`; main retains
the current production source. No deployment, live migration, JCL token/access
grant, callback registration, test message or customer activation occurs. The
operator test policy defaults empty. Owner sending policies/choices are unchanged;
SMS remains deferred and the mixed PR 28 is untouched. The customer WhatsApp
challenge/consent/STOP extraction is now staged above; genuine Meta authorization
and App Review evidence remain separate. Canonical JCL callback planning
is corrected to `/w/jcl/notifications/webhooks/whatsapp/cloud/` before any registration.

## Cross-business app authorization checkpoint (27 October)

Authenticated Rokkad Platform inspection finds both WhatsApp permissions at
**Ready for testing**, and the dashboard still offers **Become a Tech Provider**.
Its opened confirmation describes serving other business portfolios and lists
business verification, access verification and App Review. It explicitly warns
the Tech Provider identification cannot be reversed. The owner approves and the
declaration is COMPLETE. Fresh UI removes the enrollment card and exposes the
Review pages; this is identification, not completed provider approval. Verification
confirms **Rokkad business Verified**. The owner approves the exact access form and
submission completes on 27 October: Meta shows **Submitted / In review**. It says
it will reach out within 5 days if more information is needed; this is not a
guaranteed approval time. Do not resubmit or call access verification Verified.
Meta's displayed completion deadline is **26 December 2026** to avoid app
restrictions. The submitted form truthfully identifies SaaS Platform, Rokkad/JCL
portfolios and current versus planned messaging. App Review draft **29207549582208937** remains
**Not submitted**: both WhatsApp permissions and public_profile require allowed-use
steps, with WhatsApp screen recordings/API tests, data-handling answers and reviewer
instructions still ahead. No claim of customer delivery or review approval.
The direct use-case
onboarding panel is blank, so this dashboard dialog is the authoritative observed
next step. Do not mistake existing app publication or JCL's Connected phone for
cross-business production authorization. No new app, token, permission grant,
callback, customer send or production change occurs. Review questions and approval
are still ahead, not claimed complete. See the
[authorization checkpoint](plans/workspace-whatsapp-cloud-integration-acceptance.md#cross-business-app-authorization-checkpoint).

## JCL selected for Workspace customer messaging (27 October)

The owner selects JCL and supplies a dedicated Indian business number ending
2536, initially reporting no existing WhatsApp registration. Its subsequent Meta
phone verification and Connected status are now established below. The earlier candidate ending 6981
stays on personal WhatsApp Messenger with its existing Rokkad owner pairing;
no app migration or pairing change is needed. Its current pairing may be considered
for a separately consented acceptance test once the distinct JCL sender is ready.
The owner approves creation and Commercial Terms: **J Champalal Pawn Brokers**
is created as portfolio **1304699488403826**, with Rajesh Rathod /
rajeshrathodh@gmail.com shown with Full control/Everything. No optional social
asset or extra person is added. Direct Business settings works despite the
generic home page's missing Page/Instagram notice. The separate WhatsApp profile
form is prepared with the same display name and Finance and Banking category.
The owner's subsequent attempt reports **2655102**, requesting contact details.
Direct inspection finds legal name/address/business phone/website all blank and
email Pending confirmation. The owner supplies **J Champalal Pawn Broker**
(singular) and the Vellore shop address, with no website or public social Page.
The owner approves public Page creation/Pages Policies and contact-profile save.
On resumption the prepared Page already shows creation success. Approved address
and phone are added; optional artwork, WhatsApp app linking and invitations are
skipped. The [real JCL Page](https://www.facebook.com/profile.php?id=61595632123474)
has the singular legal name, Pawn Shop category and contact bio. Meta accepts its
actual URL in Business info and confirms **Changes saved**, with the truthful
legal name/shop address/phone. Tax ID remains blank. Email confirmation and full
business verification remain pending. This does not establish WhatsApp eligibility.
The WhatsApp profile matches the singular legal name and Page URL. The owner
approves the separate WhatsApp/Cloud API terms and retry. At resumption Meta is
already at number entry, with Details completed. The dedicated Indian number is
entered and Meta confirms a verification SMS to sender ending 2536. The verification
window is handed off; the owner completes it directly and Meta confirms **Phone
verification completed**. No code is requested/read/stored and no resend is made.
The owner approves final account creation/WhatsApp terms. At resumption creation
is already complete; no duplicate is attempted. Messaging account/WABA
**1845603269778871** shows Approved and JCL portfolio ownership. The earlier
presence asset **1839207803762347** shows Pending, but the later WhatsApp Manager
readback explicitly shows **Connected**, phone-number ID **1395719510295537**.
The messaging account has no payment method/currency; the last inspected business
verification and email confirmation remain pending. Rokkad's JCL Workspace is not
configured yet: scoped API authorization, callback setup and controlled delivery
acceptance remain next. No token, app permission, runtime or customer send changes.
At 05:28 IST, a restricted read-only production inventory under JCL's explicit
RLS context confirms the active Workspace has no Workspace WhatsApp integration,
active WhatsApp templates, WhatsApp jobs or authenticated status receipts. This
does not affect its separate platform-to-owner enrollment or rollout.

The [Workspace acceptance plan](plans/workspace-whatsapp-cloud-integration-acceptance.md)
records this starting point. Existing credential storage/callback authentication
is not delivered sender acceptance. The next implementation extracts WhatsApp
identity/revision work from retained PR 28 and adds controlled acceptance evidence;
SMS stays deferred. No production change, credential decryption, customer message
or live sender configuration occurs during this inventory.

## Service sender code deployed; owner rollout preserved (27 October)

Approved PR 29 merges as `c2f193dd` after all eleven hosted gates
pass. Exact image `f3889dc1714f` is deployed with 2209 verified
files on each reader, 89 unchanged canonical tables and
15 matching financial samples. Installed owner sender checks,
actual configuration recovery and pre/post remote backup checks pass.
See the [actual deployment](implementation/whatsapp-service-release-deployment-20261027.md).

The first cutover safely restores the prior release after an outdated probe
expects subscriptions off. The assertion is corrected to JCL's genuine setup +
subscription choices, passes independently, and the same approved image succeeds.
No application fix, database restore, migration, test message or real notice is
created. Policy/mappings/limits/history and all owner choices stay unchanged.
Service helper/check-only unit are installed inactive with no sending binding;
the approved template does not activate service. Workspace sender onboarding is
next; SMS remains FW-034. Only the existing low-disk backup warning remains.

## Service template approved; all sender readiness checks pass (27 October)

Meta now shows `rokkad_service_update_v1` / `1588586743041966` Active - Quality
pending. Authenticated API checks verify APPROVED, English UTILITY and the exact
four-variable BODY. Service, setup and subscription children all pass GET-only
readiness inside the hardened systemd sandbox with restricted read-only DB
connections. The temporary check policy is not installed for sending.

The [code-only release packet](implementation/whatsapp-service-release-preparation-20261027.md)
prepares the exact staged image and rollback inputs, preserving the current
setup/subscription policy, mappings, dates, limits and owner choices. All 101
prepared input members pass encrypted off-server download/decryption/hash checks
using the established key. No migration, live switch, service activation or new
message occurs. Exact candidate image recovery and off-server ciphertext verification now pass
(30 OCI blobs). The code-only release is ready for a final deployment decision.

## Service template submitted; staged sender fully passes CI (27 October)

The owner authorizes the exact submission. Meta creates `rokkad_service_update_v1`
/ `1588586743041966`, English Utility, and shows In review with zero sends.
All hosted checks pass for source `15ee6874` in CI 40397226966. Host image
`f3889dc1714f` passes 2,209-file parity, 22 offline wrapper cases, unit syntax
and restricted-role read-only startup. See the
[actual submission record](implementation/whatsapp-service-template-submission-20261027.md).
No service activation or production switch occurs. Actual provider approval,
credential-fed readiness and a scoped real notice remain next; owner rollout
stays unchanged.

## Reviewed service sender prepared; live owner rollout preserved (27 October)

Draft PR 29's original command source `8c5d2e22` passes every hosted gate in
CI 40370919271, including the formerly deadlocked unchanged Loans export test.
The separate exact-source Linux sender is now implemented; 22 combined
service/subscription wrapper boundary tests pass on Windows and isolated Linux.
The service check-only systemd proposal sends nothing and has no timer. New
source still needs fresh hosted/actual-host release acceptance. See the
[operator implementation](implementation/whatsapp-reviewed-service-command-20261026.md).

Meta's English utility service-template form is prepared with the exact native
four variables and fictional examples; submission confirmation remains pending.
No real notice, template approval, service choice or service activation is claimed.
The production read-only check at 02:01 IST confirms image `91a553785949`, all
2,205 files on three readers, no pending migrations, no web token/dispatch, current
JCL setup/subscription choices, successful receipt processing and the unchanged
27-29 October shared limits. Backups are current; only the existing disk warning
remains. SMS stays FW-034 and the primary checkout's existing edits are untouched.

## Service command candidate refreshed after owner rollout (26 October)

The independent exact service first-attempt command retains nine passing local
restricted-role/RLS tests and no schema change. It is not deployed; the template
is unsubmitted. The initial hosted Loans shard hits a database DDL deadlock in
an unchanged legacy export test; other hosted checks pass. Refresh this branch
with the accepted deployment records and require fresh full CI before merging.
The approved owner setup/subscription release remains unaffected.

## Owner setup/subscription rollout deployed; JCL consent verified (26 October)

Approved PR 27 passes all eleven hosted gates, merges as `4b9f2ef5` and deploys
source `25709faf` on exact image `91a553785949`. All 2,205 files match across three
readers; four scheduled mail readers align. Both installed sender checks pass;
89 canonical table comparisons, 15 financial samples and 40 loan/billing pages
pass read-only. No migration, artificial source or outgoing message occurs.

The shared policy is live for the exact three business Workspaces on 27-29 October,
09:00-18:00 IST, with three total first attempts/day, two/contact and INR 10/day
reserved. Both timers first run at 27 October 09:00 IST. The site reopens at
20:57:50 IST; complete recovery/pre-post backup acceptance ends at 21:02:47 IST.
JCL's owner then saves subscription consent, verified server-side at 21:04 IST:
setup/subscription true, service false, pairing revision 9 and Delivery 3 Read
unchanged. JSK stays unconsented; Lakshmi's owner stays unpaired. No future budget
row is manufactured. The primary checkout is synced to merged main while existing
document edits are byte-preserved before scoped updates.

See the [actual deployment](implementation/whatsapp-subscription-release-deployment-20261026.md).
The independent service command is tested/published in draft PR 29 (`5eda2cf4`),
with nine focused tests passing; its template and operator-host acceptance remain
pending. Workspace sender/customer acceptance follows. SMS stays FW-034. Backup
health has only the existing low-disk warning; no new key-custody work is required.

## Subscription WhatsApp release staged and no-send readiness accepted (26 October)

Source `25709faf` fixes exact shared setup/subscription policy admission without
changing the bounded subscription queue. Ten wrapper checks pass on Windows,
local Linux and the actual host. Image `91a553785949` has 2,205 verified files,
unchanged dependencies/static and no pending migrations under the restricted role.
Both staged workers pass GET-only readiness in the actual hardened systemd sandbox.
Exact image recovery/off-server verification and all 94 encrypted prepared/current
input members pass using the existing key; no further owner key-custody task exists.

The [review packet](implementation/whatsapp-subscription-release-preparation-20261026.md)
prepares code-only or bounded shared-policy activation: the existing exact three
business Workspaces, 27-29 October 09:00-18:00 IST, three total attempts/day,
two/contact and INR 10/day. Subscription consent is still false; no choice is
changed for an owner. Hosted exact-head checks remain the final source gate.
Production source/policy/timers/history are unchanged at the 20:25 IST read-only
check. Workspace acceptance planning is reconciled to current shared-schema/RLS;
SMS remains FW-034 and service/customer dispatch remain later acceptance.

## SMS deferred as FW-034; WhatsApp workflows resumed first (26 October)

The owner explicitly shelves MSG91/SMS setup and prioritises WhatsApp completion.
Provider choice, source `88cd64a5` / draft PR 28 and its 246-test acceptance are
retained; all hosted checks for that PR now pass. No signup/code action is needed
from the owner now, and no SMS account/funding/credential/registration is activated.

The separate subscription candidate [PR 27](https://github.com/rajeshr188/rokkad/pull/27),
head `6e2753c5`, also passes every hosted check. Fresh read-only Meta GETs now
confirm all three exact standardized English utility templates APPROVED, including
trial-start and payment; no template edit, permission change or message occurs.
Approval evidence is now pushed as `0f0ac5bf`; its fresh hosted run is in progress.
A separate local image passes nine offline Linux wrapper checks and verifies all
2,205 packaged files, with no dependency or migration change. Host staging/recovery/
reader binding and genuine category consent remain before release/activation,
followed by reviewed service notices and Workspace sender onboarding. The two
workers currently pin different policies, so preserve setup-only operation while
preparing coordinated subscription activation. Fresh production reads at 20:02 IST
confirm the live baseline and setup/receipt controls unchanged.
SMS is not a prerequisite. See the
[active completion sequence](plans/whatsapp-workflow-completion-20261026.md).

## MSG91 selected for the SMS pilot; signup verification blocked (26 October)

The owner selects MSG91 for the first phone-verification pilot. Its email signup
is prepared with Rokkad's business contact, but reCAPTCHA connectivity fails twice
and no email/mobile verification success or account creation is observed. Chrome
is left at the form for the owner to complete verification directly. Public SMS
pack and indicative DLT costs are recorded for review; no funding or paid sending
is approved. See the [provider onboarding plan](plans/msg91-phone-verification-pilot.md).
PR 28 remains a draft: hosted foundation/boundary/rates/quality checks pass, with
the remaining checks still running at this checkpoint. Production is unchanged.

## Three-number onboarding implemented locally; live SMS setup remains pending (26 October)

The tested source is published as [draft PR 28](https://github.com/rajeshr188/rokkad/pull/28),
commit `88cd64a5`, in `.worktrees/phone-onboarding-20261026`. Main's application
source is restored to its original baseline; the full candidate is retained in
that clean worktree/branch. Full hosted CI is running; initial quality checks pass.

The owner accepts the investigated approach and requests implementation. The local
candidate adds business contact/proposed WhatsApp numbers to both creation flows,
pending/verified business sender status and a read-only exact Meta number check.
Ordinary setup continues while connection is pending. Personal account SMS checks
are self-only; customer SMS and inbound WhatsApp checks bind the exact scoped
Party/contact and revisions. Separate append-only requested-document choices and
authenticated STOP handling never infer consent from proof or restore withdrawal.

Number/configuration changes invalidate evidence even when changed back. Two new
customer evidence tables have forced RLS/registry/parent guards. A concrete MSG91
Flow candidate uses one committed SMS claim before IO, bounded daily partitions
and no automatic retry. The owner confirms no provider account exists. Live SMS,
customer WhatsApp challenges and customer dispatch remain disabled; existing
approved platform-owner rollout is unchanged. Final combined verification passes
246 tests, schema-drift, Ruff/Black, import-boundary and documentation-link checks.
Eight candidate migrations have
not been applied to production. See the
[implementation and rollout boundary](implementation/phone-verification-20261026.md).

## WhatsApp login deferred; three-number verification investigated (26 October)

At the owner's request, optional WhatsApp sign-in is recorded as FW-033 with no
implementation/activation selected. Investigation separates the Workspace's
business sender number, the signed-in owner/admin's personal number and each
customer Party contact. Existing owner pairing and encrypted Workspace integration
are reusable foundations; Company creation has no phone field, staff/customer
challenge flows are absent, and SMS has no delivery provider.

The [investigation](plans/phone-number-verification-20261026.md) proposes collecting
the business number during creation and gating messaging on actual Meta sender
verification/readiness. Admin proof binds to the account; customer SMS OTP or
scoped inbound WhatsApp QR proves channel control at that time, with separate
messaging consent. It establishes neither legal SIM ownership nor identity/KYC.
Provider/SMS setup, current external-business onboarding/coexistence requirements
and borrower-message eligibility remain separate acceptance. No source, OTP,
customer message, account/permission, schema or production setting is changed.
Current approved setup rollout and separate subscription work are preserved.
## Repository and next rollout verified against live production (26 October, 16:54 IST)

Fresh GitHub fetch confirms local `main` at `8b16b6b8`, one documentation commit
ahead of remote `f851999f`, with no application difference from the deployed source.
Main has verification-document edits; unrelated dirty worktrees remain preserved.
Latest remote main CI succeeds. Draft PR 27 is the separate subscription worker
candidate; hosted CI is still running after recorded local acceptance.

Read-only production checks verify all 2,200 packaged files in each of web,
monitoring and reports on image `7719ee8ea815`, zero restart counts, HTTPS 200 and
no pending migrations. Setup policy/timer and receipt workers 1/2/3 are installed:
the first setup run is 27 October 09:00 IST under the already approved 27-29 October
setup-only cohort/caps. JCL is Read/setup opted in; JSK needs setup choice and
Lakshmi's owner needs pairing/consent. Subscription/service/identity stay off.
Backup health has only the disk warning, with 6.13 GiB free. No send, settings
change, service start or deployment occurs in this audit. See the
[verified repository and next rollout](implementation/repository-rollout-status-20261026.md).

## WhatsApp business verification reconfirmed; badge page clarified (26 October)

Read-only authenticated Meta inspection confirms Rokkad **Verified**, originally
24 October, with the WhatsApp Business account use case selected in Security
Center. The linked Meta Verified page is a separate subscription/badge surface;
it says the portfolio has no profiles and needs an eligible profile to continue.
No business-verification rejection is shown. No profile/account, purchase, settings
change, deployment or sending activation occurs in this inspection. The separately
approved 26 October deployment and 27-29 October setup controls remain as recorded
below; the older staging hold is superseded.
See the [setup reference](implementation/whatsapp-setup-reference.md).

## FW-009 approved Surepass counterproposal sent (26 October, 15:30 IST)

Gmail confirms the approved reply was sent from admin@rokkad.com to
gaurav.kalra@surepass.io, cc techsupport@surepass.io. It proposes INR 3 per
completed address retrieval including required calls and INR 5,000 initial wallet,
requests exact failure/abandonment/422/repeat charges, taxes, validity/refund terms,
and a technical discussion on onboarding, recovery and retention documents.
Replies are requested at support@rokkad.com. These are explicitly non-binding
negotiating targets, not a purchase, recharge or production agreement. See the
[readiness record](plans/surepass-production-readiness.md); await their response.

## Disk maintenance recorded as future work (26 October)

The owner adds planned production disk maintenance to
[FW-023](plans/future-work.md#fw-023-database-backup-capacity-after-closed-position-conversion):
review current usage, then choose safe cleanup or additional capacity while
preserving required backups. The last verified release check reports 6.15 GiB
free with only the existing disk warning; no fresh inspection or remediation is
performed by this documentation update. Maintenance remains unscheduled.

## FW-009 Surepass commercial reply reviewed (26 October)

Gaurav's 13:19 IST reply states successful-response charging and invites an
expected price and pilot wallet amount. It does not confirm the total cost per
completed journey, endpoint/repeat/422 treatment or a reduced wallet. Eligibility,
retry/reconciliation and data-handling documents remain for discussion. The
[readiness record](plans/surepass-production-readiness.md) distinguishes the new
statement from unconfirmed terms. No response, purchase, code change or production
enablement was made; the agreed workspace success-only charging policy stands.

## WhatsApp owner release deployed; approved setup window installed (26 October)

The owner approves the reviewed release and 27-29 October setup scope. The
no-migration application reopens at **12:58 IST** on image `7719ee8ea815` / source
`7db0982d`. Visible review/results and receipt workers for Workspaces **1, 2 and 3**
are live. All 2,200 files per reader, 89 canonical table fingerprints, 15 financial/
policy samples, 30 loan and ten billing screens pass acceptance. Both release
backups are verified; the retained rollback image and prior worktrees are intact.

The approved JCL/JSK/Lakshmi setup controls reopen at **13:13 IST**, after a guarded
configuration rollback, corrected environment comparison and fresh backup. The
actual sender sandbox is verified with its writable path aligned to the new
folder. Final recovery verifies all 15 installed-configuration members, including
the unchanged credential. HTTPS, six assets, restricted owner pages and all three
receipt services pass. Backup health has only the existing 6.15-GiB disk warning.

The first sender check is **27 October at 09:00 IST**; sending ends on **29 October
at 18:00 IST**, with 09:00-18:00 quiet-hour limits, three cohort first attempts/day,
two/contact and INR 10/day. Today's sender returns closed with zero dispatches;
JCL remains Read and its one reservation/history are preserved. JSK still needs
its own setup opt-in; Lakshmi's owner needs pairing/consent. Owners confirm fresh
requests only during the approved window. No repeat JCL message, historical replay,
automatic retry or subscription activation occurs. See the
[deployment and acceptance record](implementation/whatsapp-owner-release-deployment-20261026.md).

## WhatsApp owner feedback integrated; existing-Workspace rollout proposed (26 October)

[PR 23](https://github.com/rajeshr188/rokkad/pull/23) integrates visible setup
review/results and bounded no-send receipt reconciliation after all eleven full
CI checks pass. All 250 local WhatsApp tests and six offline Chrome states pass
(1365/390/360 pixels, JavaScript on and off). Main is synchronized and clean;
the implementation branch, checkpoint and other dirty worktrees are preserved.
The receipt scheduler templates remain uninstalled and production is unchanged.
See the [implementation record](implementation/whatsapp-owner-experience-20261026.md).

The owner selects existing Workspaces for a small next rollout. A restricted
read-only inventory finds JCL already delivered/read, JSK paired through the same
owner but not opted in, and Lakshmi's owner still unpaired. Three test Workspaces
are excluded. The [concrete proposal](plans/whatsapp-existing-workspaces-rollout-20261026.md)
records exact owner actions and proposes 27–29 October, setup only, three cohort
first attempts/day, two/contact and INR 10/day. These dates and ceilings are
**proposals, not activated permissions**. Today's consumed JCL allowance remains
unchanged; compatible release and separately reviewed dated sender controls come
next. Subscription messaging is a separate increment.

## Today's JCL setup request delivered and read (26 October, 10:36 IST)

The owner locates the preparation review below the workspace cards/saved history,
reviews it and confirms the fresh request at **10:33:12 IST**. Delivery 3 is a new
non-capture source for the genuine revision-9 pairing. The existing scheduled
sender claims its sole attempt at **10:34:14 IST** and Meta accepts it with a real
message ID. Native no-send reconciliation for this exact delivery matches
authenticated Sent, Delivered and Read receipts; restricted readback confirms
**Read**, verified at **10:36:07 IST**, with one attempt and no retry.

Today's single-attempt allowance is consumed, with **INR 2.497100 reserved** under
the INR 10 cap and no pricing hold. This is a reservation, not an invoice or actual
charge. The two older sources/attempts remain intact. Setup-only consent, web-token
absence, restricted sender and the 26 October deadline are unchanged. No broader
messaging is activated. Browser control remains unavailable; the owner performs
the signed preparation/confirmation on the ordinary account page. See the
[activation and delivery record](implementation/whatsapp-setup-activation-20261026.md).

## Integrated six-migration release deployed (26 October, 07:07 IST)

The owner approves the prepared release and maintenance pause. Production reopens
at **07:07:02 IST**, after **8 minutes 50 seconds**, on image `8d14e684b714` / reviewed
source `b09f3fb4`. PR 20 is merged as `3f32c80d` after all eleven required checks
pass in [full CI 40232660337](https://github.com/rajeshr188/rokkad/actions/runs/40232660337).
All six Accounts/Loans/portability/Party migrations are applied. Subscription
journey and lifecycle/density/staff work are now live; identity features remain off.

All 2,197 canonical files match each of three running readers. Four scheduled-mail
readers use compatible bindings; all seven operational timers resume. Paused
fingerprints across 89 canonical tables and 15 financial/policy samples match.
Thirty loan and ten subscription/invoice pages pass restricted read-only checks
across three Workspaces; public HTTPS, six hashed assets and startup checks pass.

Actual encrypted-backup restore and six-migration rehearsal preserve 225 existing
tables, with only expected new density/system metadata. Exact image, sender and
reader configuration recovery and full pre/post backup cycles are verified.
Current backup health retains only the disk warning, with **6.19 GiB free**.
The dated JCL sender is rebound and validated without dispatch; pairing revision 9,
setup-only choices, credential/version, one-attempt/INR 10 cap and today's
09:00–18:00 IST window remain unchanged. No source/message is created by deployment.
The owner must confirm a fresh setup request during that window. Other dirty
worktrees remain preserved. D00062's correction and paid identity remain separate.
See the [deployment record](implementation/integrated-release-deployment-20261026.md).

## WhatsApp JCL setup rollout activated for today's bounded window (26 October)

The owner explicitly approves resuming/deploying the held WhatsApp setup rollout.
The five-file candidate is live at **02:03 IST** with verified HTTPS/static/owner
page, no migrations and unchanged monitoring/reports/mail readers. A replacement
sender credential and the dated restricted timer are installed at **02:11 IST**.
The owner genuinely pairs again and saves JCL setup-only consent at revision **9**.
Activation is JCL setup only, **26 October 09:00–18:00 IST**, one first attempt /
**INR 10**, after a fresh owner-confirmed request. No message or new request is created.

The pre-existing backup failure is traced to stale image-recovery acceptance.
Both exact images are encrypted/recovered/verified and source compatibility is
proved; normal full pre/post-release backup cycles pass. Latest health has only
the existing disk warning, with about 6.90 GiB free at 20:46 UTC. No ad hoc cleanup
or customer-database restore occurs.

The old Windows-bound token cannot be unlocked; the owner supplies a replacement
for the existing Rokkad WA Runtime / Rokkad Platform assets through a hidden prompt.
Exact sender/template checks pass, encrypted custody/recovery is verified, and the
configuration version is rotated. Web retains no sending token and web dispatch
stays off; dated setup intake and the separate sender timer are enabled. Restricted
sender validation passes without dispatch. Current pairing/consent match, both old
attempts remain, and today's allowance is unused. The next timer check is **09:00
IST**; the owner must confirm a fresh request during the window. Subscription,
service and borrower messages remain outside this scope. See the
[deployment and activation checkpoint](implementation/whatsapp-setup-activation-20261026.md).

## Worktree checkpoint committed for integration review (25 October)

The owner selects a repository checkpoint before further feature/release work.
The pending subscription, identity-sandbox and WhatsApp setup files are preserved
in a verified ignored snapshot and carried onto
`work/reviewed-candidate-20261025`, based on `9917fc03`; a fresh fetch confirms
remote main remains at that baseline. Main is unchanged.
Separate dirty worktrees remain untouched. Planning now reflects the accepted
JSK payment/public monthly activation, successful JCL pilot and explicit held
WhatsApp candidate rather than repeating their superseded pending states.

Separate commits preserve subscription, identity and WhatsApp source, with a
subscription test/CI follow-ups and shared project records. The explicit CI jobs
now include public trial, subscription journey and initial setup. Broader local
coverage exposes presentation/fixture gaps; the corrected final **42-check** run,
including both browser walkthroughs, passes on a fresh disposable database.
All **45 JavaScript** and **three isolated payment-browser** checks, Ruff,
49-file Black/AST, dependencies, migration drift, source boundaries, archives and
hygiene pass. The broader 930-check selection is not claimed as a full passing
result. Complete hosted CI and PR review remain integration gates. See the
[checkpoint record](implementation/worktree-checkpoint-20261025.md). No deployment,
normal/attended database change or external activation is included.

With explicit destination approval, the initial six-commit checkpoint is pushed and
[draft PR 20](https://github.com/rajeshr188/rokkad/pull/20) is open. Initial hosted
quality, foundation, rates and billing checks pass. Boundary acceptance identifies
the shared HTTP fixture's superseded direct-to-setup assumption; its helper now
follows the accepted access-choice journey. The supplemental local run separately
reveals billing migration cleanup leaving dependent WhatsApp tables rolled back.
Full graph restoration plus the next WhatsApp history case passes on one fresh
database; the fixture repair changes no application migration/runtime behavior.
The corrected full operator journey passes all **17 cases**, including creation,
lending, release/reprint and Workspace/permission boundaries, in 268.853 seconds
on a fresh disposable database, which is destroyed. Hosted CI for the final
commit is recorded on PR 20 and remains an integration gate alongside review.

## FW-009 charging policy accepted; uncharged retrieval history tested (25 October)

The owner accepts one charge for completed retrieval even if staff declines to
save, with failed/abandoned retrieval costs absorbed by Rokkad. The
[accepted decision](adr/2026-10-25-workspace-identity-usage-charging.md) and
[delivery plan](plans/workspace-identity-usage.md) cover separate provider costs,
customer charges, delivery uncertainty, spend limits, capped pilot and later
prepaid self-service. No price or commercial activation is set.

The first local slice adds one immutable uncharged observation per successful
sandbox server retrieval and a tester-bound recent history on the sandbox page.
Save/decline/cancel do not add or erase retrievals. Migration 0006 enforces forced
RLS, same-Workspace completed parent, uniqueness and immutable source linkage.
All 45 focused sandbox/provider/registry tests pass in the separate disposable
`test_rokkad_fw009_shadow_20261025` database, which was destroyed. These include
failed-result exclusion, restricted-role isolation, direct mutation rejection,
save/decline behavior and the explicit remaining rollback limitation.
Ruff, migration-drift detection and 290 local documentation links also pass.

The attended database/server is unchanged; migration is required before loading
this code there. No real provider request, invoice, payment, price or backfill was
made. The current transaction can still erase observations after remote success;
browser delivery is also unconfirmed. Durable operation dispatch, delivery evidence
and reconciliation are required before these workflows can support paid metering.

## WhatsApp owner keeps the candidate staged (25 October)

The owner explicitly chooses "Keep everything staged" after reviewing the tested
pairing/queue candidate and proposed 26 October JCL window. Do not deploy, install
the sender token, enable the timer/intake or send another message. The proposed
window and INR 10 allowance are unapproved and must not start automatically.
Retain the candidate/static volume and private rollback inputs. The successful
pilot and restored JCL setup-only opt-in remain as last verified; resumption needs
a new instruction and fresh production/date checks. See the
[staged rollout record](implementation/whatsapp-setup-rollout-20261025.md).

## FW-009 approved Surepass follow-up sent (25 October, 12:48 IST)

Sent the exact approved production-pilot clarification from admin@rokkad.com to
techsupport@surepass.io, cc gaurav.kalra@surepass.io. Gmail Sent confirms the
message and recipients; replies were requested at support@rokkad.com. The
[readiness plan](plans/surepass-production-readiness.md) records the sent message.
Await eligibility, endpoint billing, interrupted-call reconciliation, provider
retention and smaller pilot-wallet answers. No purchase or contract acceptance;
production remains disabled. This supersedes the unsent checkpoint below.

## FW-009 provider reply reviewed; stop/uncertainty controls tested (25 October)

Read Surepass's 24 October 17:12 response to ticket 16971 in admin@rokkad.com.
Initialize and Download Aadhaar are mandatory; Status/List Documents are optional.
Their reply assigns our own storage decisions to us, without settling provider-held
retention, production lender eligibility, endpoint charges or retry guarantees.
The [readiness plan](plans/surepass-production-readiness.md) contains customer
consent/retention requirements and a concrete follow-up awaiting explicit send
instruction. No new email, purchase or commercial acceptance was made.

Implemented local Stop this test with minimal audit and check/save invalidation.
Recorded uncertain results now block fresh tests after expiry and after stopping;
expiry is not evidence of remote failure. All 37 focused KYC/service tests pass in
a separate disposable database, including cancellation idempotence/rollback,
foreign actor/Workspace rejection, review invalidation and persistent uncertainty.
Ruff and documentation-link checks pass. No migration or real provider call was
needed; the running attended server was not restarted.

The [durable-call boundary](adr/2026-10-25-kyc-interrupted-call-boundary.md) is a
proposal, not delivered crash safety: the current outer-request transaction can
still roll back after a remote success. Production stays disabled pending that
implementation, reconciliation terms and finalized customer retention policy.

## FW-009 attended address review/save accepted (25 October)

After restarting the preview-only server to load the new review/save code, the
owner confirms the save option appears and the workflow behaves as expected:
the reviewed address is saved separately as KYC and HOME/default remains unchanged.
This completes owner-reported attended retrieval and review/save acceptance.
No identity details or screenshots were collected by the agent for this record.
Production remains disabled; provider operating/commercial terms, customer
consent/retention lifecycle and durable interrupted-call handling remain pending.

## FW-019 subscription journey implemented and locally accepted (25 October)

Following owner approval, local UI changes correct misleading offer/access messages,
route new Workspace owners to trial/monthly/Set up first choices, and preserve
validated setup navigation through monthly preparation and owner actions. A bounded,
owner-scoped read-only confirmation endpoint waits for captured/applied access;
authorization alone never produces a paid-success message. Existing consent,
financial evidence, trial allowance and lifecycle restrictions remain unchanged.

The subscribed walkthrough adds complete paginated invoice history, wrapping phone
invoice rows, current seat reservations and saved billing contacts. Unusable annual
promotions and empty paid-invoice review forms are removed. Cancellation pending,
confirmed stop and payment attention stay distinct. The final fresh-database run
passes 83 checks, including new-owner and subscribed browser walkthroughs at 1365,
390 and 360 pixels. A separate saved-annual-resume regression and all three isolated
payment-browser checks pass. Ruff, twenty-file Black/AST, import boundaries and
885 documentation-link checks pass.
See the [implementation record](implementation/subscription-journey-20261025.md).
No production release, new payment or email is included. The existing explicit
status check now retains valid provider next-payment schedule evidence for display;
it never infers a debit date from paid-through time. Reminder delivery and real
novice observation remain separate work.

## WhatsApp pairing improvement and first-attempt queue staged (25 October)

The owner authorizes the next setup-assistance work. Pairing gains a dedicated
copy-message button, labelled recipient and pending/paired/paused guidance. Owner
intake display follows current source controls without requiring web-side sending
credentials. A new explicitly scoped command selects fresh unattempted setup
requests, with a locked first-attempt guard against overlapping-run retries.
Original source uniqueness, consent, RLS, budgets and immutable history remain.

All initial 75 focused enrollment/dispatch/queue tests and both follow-up owner-page
checks pass with mocked provider calls in separate disposable databases. Ruff and selected-file Black/AST checks
pass; fictional Chrome preview and isolated copy/fallback checks complete. The
five-runtime-file overlay is built from the actual paid-access production web
image and its source/dependencies/separate static assets are verified. Candidate
image `c89aebcb7f3b` is staged; web/monitoring/reports retain their exact identities
and start times. No migration, timer, permanent token or sending activation occurs.
Exact rollback/candidate Compose inputs are privately retained and validation
passes without installation. Restricted readback at 11:41:31 IST confirms JCL
still verified at revision 8, setup-only, unsuppressed, with two historical attempts.

JCL revision 8/setup-only consent and sequence-4 custody remain current. Proposed
first activation is JCL setup only on 26 October, 09:00–18:00 IST, one first attempt
within INR 10, triggered only by a fresh owner-confirmed request. The consumed
25 October allowance is not reset. The new window/deployment/secure worker
activation await a dated decision; see the
[implementation and release scope](implementation/whatsapp-setup-rollout-20261025.md).

## JCL opted back in after the completed STOP test (25 October)

At the owner's explicit request, the supported same-number pairing message is
received at 11:19:31 IST and verifies contact revision 8. JCL's previous setup-only
choice is saved for that revision. Restricted read-only acceptance at 11:20:49
confirms current sender binding, no suppression and setup eligibility; the browser
shows Account paired and setup checked. Subscription/service remain off.

No additional source, outgoing message or reservation is created; totals remain two
historical requests/deliveries/attempts, including the old failure. The delivered/
read/link/STOP pilot and sequence-4 recovery custody remain accepted. Permanent
dispatch stays off; opt-in restoration is not authority for another pilot message.
The [setup reference](implementation/whatsapp-setup-reference.md) reflects the
restored current state rather than the earlier temporary STOP pause.

## JCL opt-in restoration requested; pairing callback pending (25 October)

After the completed STOP test the owner requests JCL opted in again. The supported
same-number flow issues revision 8 at 11:18:29 IST; only the previous JCL setup
category is saved, subscription/service off. The owner reports sending the exact
line, but at 11:19:29 IST no new inbound event or mismatch is present. Pending
pairing/suppression remains enforced until the authenticated callback arrives.
No new outgoing source/attempt is created and the consumed pilot allowance is not
reset. The delivered/read/link/STOP acceptance and sequence-4 custody stay intact.

## WhatsApp first JCL setup pilot passed: delivery, link and STOP (25 October)

One explicitly approved fresh setup message is sent through native restricted
services at 11:09 IST. Authenticated Meta callbacks confirm Sent 11:09:48,
Delivered 11:09:49 and Read 11:09:52, with no error/conflict. The owner confirms
phone receipt and opens the correct JCL setup link. The old 22 October failed
source/attempt remains unchanged; today has exactly one actual attempt and one
INR 2.497100 reservation under INR 10. Utility pricing evidence is INR 0.115 before
applicable invoice taxes; repeated status observations are not additional charges.

Owner-sent STOP is processed at 11:11:42: contact revision 7 is Paused/suppressed
and Read history remains. Three pending withdrawal records are exported to journal
sequence 4; encrypted R2 publication/readback and independent owner-only Drive
download/hash/MAC verification pass. Protected local/server latest custody is
acknowledged; the final export has zero new withdrawals. All permanent sending
flags stay off, the outbound token remains absent and readers are unchanged.

This completes the first requested setup-help live acceptance. Meta business/name
verification and account/API readiness are approved; 131042 does not recur on this
message, without a new registration, funding, token, permission or application
release. The connection remains paused after the successful STOP test. Continuing
rollout and subscription/service categories need their own bounded activation;
this one-message approval is consumed. See the
[completed pilot and next scope](plans/whatsapp-launch-completion-20261024.md).

## FW-009 explicit address review/save rehearsal tested (25 October)

Following successful DigiLocker retrieval, the owner approves storing only an
explicitly accepted address plus minimal consent/source/audit records, without
Aadhaar image, XML or full number. The existing isolated self-test now offers
editable address review and separate retention consent. Save creates one new
unverified, non-default KYC address; HOME, names, phones and defaults are preserved.
Signed short-lived proposals bind to the Workspace/Party/actor/session; locks and
the address_saved state reject duplicates, including after address deletion.
Address, audit metadata and state commit together, with no extra provider call.

All 32 focused KYC/service tests pass in a separate disposable database, including
tampering, actor/Workspace binding, expiry, revocation, edited inputs, audit rollback
and consent boundaries. Ruff passes; the actual child template is inspected with
fictional data in an isolated fixture shell. No real address was saved or provider
call made by the agent. No migration is required. The attended --noreload server
has not been restarted, so this new step is not yet active there. Production
remains disabled pending consent/retention and provider/dispatch contracts. See the
[decision](adr/2026-10-25-sandbox-reviewed-address-save.md).

## FW-009 attended DigiLocker self-test succeeded (25 October)

The owner reports completing the full verification journey and fetching their
Aadhaar details in the local test after the CSRF troubleshooting. This is
owner-reported end-to-end sandbox acceptance; no real identity fields or screenshots
were collected to document it. The earlier pending retry is resolved. Production
remains disabled. Customer consent/evidence retention, staff review and explicit
address-save behavior, provider eligibility and durable call reconciliation remain
separate work. Credential address retrieval is not proof of current residence.

## FW-009 stale duplicate self-test server removed (25 October)

The repeated 403 after restart came from two Windows listeners on port 8086:
the browser remained connected to the 10:33 process, predating the 10:48 fix,
alongside the new 10:56 process. Stopped only the identified old process; verified
one listener remains and reloaded the authenticated consent page. No provider
call or account-holder consent was submitted. The launcher now rejects an occupied
port before password/token prompts; parser and actual occupied-port guard checks
pass. The participant's fresh consent submission is still needed to confirm the
end-to-end journey.

## FW-019 novice subscription journey reviewed (25 October)

The owner requests a usability review after public monthly activation. Read-only
live walkthrough verifies contradictory unavailable-purchase messaging on JCL,
conflicting historic/read-only and current extension dates, lost setup context
when entering monthly billing, an unusable annual promotion for paid JSK and a
placeholder billing-contact link. Source review also identifies the technical
authorization-completion message and absence of a guided verified-payment finish.
The canonical create-business/setup path is distinguished from the older separate
four-step introduction; no fresh signup, trial, payment or cancellation is submitted.

The [review](plans/subscription-journey-review-20261025.md) records twelve prioritized
findings, observed versus source-only evidence, a proposed simpler flow and release
acceptance. Recommended first work is truthful status/CTA display, then continuous
setup/payment navigation. This is review documentation only; no application change,
deployment or newly accepted billing-policy change is included. Public activation
and outstanding renewal/settlement acceptance remain as recorded below.

## FW-009 local CSRF origin fix verified (25 October)

The Party sandbox's `no-referrer` response policy caused native Chrome POSTs to
send `Origin: null`. Changed it to `same-origin`, retaining external-link
`noreferrer` and full CSRF validation. Chrome fixture submissions reproduce the
failure and verify the corrected Origin. All 26 focused KYC/service tests pass in
a separate disposable database, including same-origin acceptance and null-origin
rejection; Ruff passes. The attended `--noreload` server needs a launcher restart
and fresh page load. Successful real DigiLocker retrieval remains unconfirmed.

## WhatsApp approved test remains unsent; same-number pairing pending (25 October)

The owner approves one exact fresh JCL setup message before 18:00 IST within INR 10.
The first process is interrupted at the separate billing web restart; readback
proves no new source/attempt/reservation. A guarded continuation returns the old
setup source and stops before dispatch: the deployed service/constraint permits
one request per contact enrollment revision. Preparation incorrectly assumed a
new review could create another source under revision 4. Actual state remains
one 22 October failed attempt, original 131042 receipt and old reservation, with
no 25 October provider attempt or budget. Both interrupted records are retained.

The existing supported same-number pairing flow is prepared in the authenticated
owner session, now Pairing pending with a one-time 15-minute challenge. The owner
must send it from the same personal WhatsApp number; current JCL setup choices
must be established before the approved single send. No code is recorded in chat
or diagnostics. Source uniqueness, permanent outbound-off settings and old evidence
are preserved; no app release, migration, new Meta token, payment or automatic
provider retry occurs. See the [completion plan](plans/whatsapp-launch-completion-20261024.md).

The owner's reported pairing send reaches Rokkad twice at 10:53 IST, but both
messages are `code_rejected` while the challenge is valid; contact remains pending.
The browser shows an out-of-date form. A fresh supported challenge (revision 6)
is issued at 10:54:56 IST, expiring 11:09:56 IST. Its exact on-screen message is
copied to the owner's clipboard, and a hash-only server comparison passes. The
owner is asked to paste/send it as one WhatsApp message. No code/body is recorded,
no new setup attempt exists, and no pairing/consent guard is bypassed.

The reported clipboard send also reaches the authenticated webhook at 11:01:06 IST
but is `code_rejected`; revision 6 remains pending. The browser-session clipboard
still matches the exact single-line prepared message, and its hash still matches
the server challenge. Actual WhatsApp sent text is unavailable, so desktop clipboard
behavior or extra text is not assumed. No new challenge is issued in this follow-up;
the owner is asked to describe the sent-message format, keeping the code private.
No setup source, outgoing attempt or new budget reservation has been created.

The owner confirms additional text was included in the sent message. The exact
code line alone is required; the still-valid revision-6 code is retained and the
owner is guided to send only the small code-box text before 11:09 IST. No parser,
pairing guard or source uniqueness change is needed to explain this mismatch.

## FW-019 public monthly billing and routine receipts activated (25 October)

The owner explicitly approves public INR 1,499/month billing (owner plus five
staff, at most twelve collections) and automatic live payment receipts, with
actual renewal/failure acceptance still unfinished. Activation passes at
**10:43:55 IST**. Only the monthly cohort restriction is cleared; live binding 1,
30-day trial terms, annual JSK-only scope and disabled generic checkout remain.
The existing bounded mail worker now includes live paid receipts alongside
invitation/account mail. First JSK receipt remains Delivered with exactly one attempt.

HTTPS pricing and deployed restricted read-only owner renders pass. JCL and
Lakshmi can start the offer with their own verified-owner consent; JSK's existing
agreement prevents a duplicate purchase. JSK remains Active & Paid with six seats
through 24 November 00:00 IST, one applied cycle and preserved trial/grant history.
No new agreement, payment, charge or access extension is initiated by activation.
Mail dispatch/health runs pass and all four mail timers remain active.

The same `rokkad:paid-access-20261025-330597eb82bb` web image is retained. Container
environment differs only by monthly cohort; mounts and image identity are unchanged.
Prior configuration, guarded rollback and acceptance are retained privately under
`public-monthly-20261025`. Existing source tests (52) cover the paid-access fix;
this activation adds no application-code or schema change.

The public monthly launch is now delivered. FW-019's remaining acceptance is
settlement, actual renewal/failure recovery and the requested shorter held-period
rehearsal; those results are not inferred from the successful first payment.
Annual recurring remains separate and annual prepaid is not publicly activated.

## WhatsApp verification and API readiness pass; fresh send awaits approval (25 October)

Meta's exact sender account now confirms Verified business, Approved account,
Connected sender, approved Rokkad display name and a 2,000 rolling-24-hour limit.
INR 999.99 remains funded. The owner's local helper initially fails before Meta;
an explicit-signature Windows credential reader and one-use encrypted handoff
complete the actual GETs at 10:31 IST. Overall and PHONE_NUMBER/WABA/BUSINESS/APP
messaging health are AVAILABLE. The exact template is APPROVED, English/Utility,
with the unchanged body. No new token or further owner-run check is required.

JCL pairing revision 4, setup-only consent, no suppression and the original failed
attempt remain verified. Fresh 25 October one-attempt/INR 10 controls validate
against deployed code; the current official tariff is unchanged. The unsent native
candidate pins each actual reader independently, including the separately deployed
web paid-access fix, and preserves old source/attempt/custody evidence. Its outer
and embedded child scripts compile. No source, send, payment, account change or
restart occurs; permanent dispatch remains off. Today's specific send approval and
actual phone/authenticated-delivery acceptance are next. The earlier 131042 failure
is not declared fixed merely from readiness. See the
[completion plan](plans/whatsapp-launch-completion-20261024.md).

## FW-019 first live JSK payment accepted; paid-access display fixed (25 October)

Fresh live API and restricted read-only database checks verify INR 1,499 UPI
payment `pay_TrotDmOxNUwSeY` Captured, no refund, invoice `inv_To9o6LTvwdSzfn`
Paid, and agreement `sub_To9o5SYEBR5ofM` Active with paid_count 1. The actual period
is 24 October 22:29:12 IST through 24 November 00:00 IST. Both payment.captured and
subscription.charged webhooks processed successfully into exactly one local
invoice, payment and recurring cycle. The cycle applied paid access; Subscription 2
is Active on Plan 2 with six members. Original trial history is preserved.

The old plain administrator extension masked paid access in `workspace_activity`.
The tested one-file fix now prefers an effectively active paid subscription's
reason/expiry over that compatible extension. Immutable grants remain fallback;
explicit read-only and lifecycle restrictions retain precedence. JCL and Lakshmi
retain their extensions. See the [decision](adr/2026-10-25-paid-access-over-plain-extension.md).

All 52 access-policy/recurring-cycle tests pass. Candidate and deployed read-only
checks verify the paid period, six-member entitlement, removal of the temporary
banner, and unchanged subscription/grant fingerprints and financial counts.
Release `rokkad:paid-access-20261025-330597eb82bb` is live at 10:21 IST, overlaying
only access_policy.py on the accepted 23 October performance image. HTTPS and mail
timers pass; no migration, payment, billing flag or worker-scope change occurred.

The owner explicitly approves the prepared first live receipt. Exactly one attempt
is accepted by SES at 10:30:49 IST; correlated Send and Delivery events confirm
recipient mail-server delivery at 10:31:22 IST. The durable delivery and attempt
are both Delivered, with no errors. No repeat send or inbox-read claim is made.
First live capture/webhook/invoice/access/receipt acceptance is now passed.

Before the subsequent approved activation above, public-monthly and routine-receipt configuration copies were staged
in the private `public-monthly-20261025` server folder. Read-only preview verifies
JCL/Lakshmi eligibility, INR 1,499 monthly public pricing and preserved trial terms.
The candidate removes only the monthly cohort restriction and includes live paid
receipts in the existing bounded mail worker; annual stays JSK-only and generic
checkout stays off. There are zero queued receipts at preparation. Broader billing
and future email authorization remain pending. Settlement and actual renewal/failure
acceptance are separate; the first payment does not prove the shorter future-period
Test Mode hold or resolve its unpaid invoices.

Private operator evidence is under `outputs/paid-access-20261025/` and the dated
JSK live observation/audit JSON files. No keys or customer contact details are
included in this tracked record.

## FW-009 attended self-test prepared (25 October)

The owner reports that Surepass mobile prefill returned their real details and
authorizes continuing with their own attended DigiLocker account. The earlier
fictional-fixture prerequisite is removed. The Party screen requires explicit
versioned account-holder consent, an allowed tester/Workspace and DEBUG=False;
legacy sessions cannot retrieve documents under the new consent contract.
Thirty focused tests pass, including consent rejection, legacy-session refusal,
tester gating and the existing provider/RLS tests. Ruff, launcher PowerShell syntax
and documentation checks pass. No real DigiLocker retrieval has occurred.

A new local `rokkad_baseline_rehearsal_surepass_20261025` database is prepared with
current migrations, one test Workspace (57), tester (57) and placeholder Party (33).
Restricted-runtime readiness confirms RLS, page rendering, consent and no-store
without making provider calls. Do not rerun test suites on this now-reserved
self-test database. No JCL/customer database is migrated or enabled.

The [attended launcher](../scripts/start_surepass_self_test.ps1) prompts locally for
the test user's password and hidden sandbox bearer, then starts loopback port 8086.
The account currently has no usable password and no provider credential is installed.
The participant must run the launcher and personally complete government sign-in/
document-sharing consent before the app can check retrieval. Identity fields remain
transient; provider retention is not changed. See the
[self-test runbook](plans/surepass-identity-sandbox.md).

## FW-019 owner-requested test retry also unpaid; simulator advances cycle (24 October)

The owner chooses retry instead of sending support mail. At 17:39:36 IST, GET
confirms the first invoice remains Issued/payment Created with zero paid. Exactly
one further Charge as success is submitted. The same failure/scheduled-retry toast
returns. GET at 17:40:09 shows the simulator advanced to the next period rather
than retrying the prior invoice: new invoice `inv_TrjxnMEZy9wDJZ` is Issued/zero
paid and payment `pay_TrjxoldYwvrbLX` is Created. Both amounts are INR 1,768.82.
Agreement paid_count is still zero; auth_attempts is two and one cycle remains.

The second real unpaid invoice is also rejected by existing owner reconciliation
at 17:40:38. All financial/access/subscription/receipt counts stay zero and nine
model fingerprints remain unchanged around the rejected operation. No third
simulation, new agreement, live charge, email or production change is performed.
The revised support draft remains unsent. Further Charge this now clicks are not
a verified retry path for the existing invoice; preserve these distinct periods.

## FW-019 authentication passes; successful-charge simulation remains unpaid (24 October)

The owner approves continuing with the retained admin email. Exactly one Dashboard
Charge as success is submitted for the existing Test Mode agreement at about
17:37 IST. The dashboard reports **Charge attempt failed. A retry is scheduled.**
GETs at 17:37:01 and 17:38:08 show provider agreement Active/paid_count 0, invoice
`inv_TrjuV2jYJ3tyQ1` Issued/INR 0 paid, and payment `pay_TrjuWrbePuKZWm` Created
for INR 1,768.82 with no error fields. This is neither captured-cycle acceptance
nor a proven terminal payment failure. No second simulated charge is submitted.

The frozen start (17:31:35 IST) had passed while the email clarification was pending;
the clock should have been rechecked before submitting. This run therefore cannot
prove a pre-start financial hold, even if payment later captures. No timestamps,
dates, agreement identity or financial evidence are changed to manufacture that
result. The actual unpaid reconciliation guard passes at 17:37:48: provider Active
is recorded locally but all invoice/payment/cycle/access/subscription/receipt counts
remain zero, with nine model fingerprints unchanged around the rejected attempt.

Scheduled authentication is verified. Shorter held-access and first live payment
remain incomplete. Preserve this one unpaid provider attempt; the runbook contains
a new, unsent support follow-up with exact evidence. No live charge, new agreement,
email, tunnel, automatic local retry or production change is performed.

## FW-019 scheduled authentication accepted; monthly simulation awaits contact clarification (24 October)

After the owner clicks Success on the demo-bank page, fresh API GET at 17:13:28 IST
reports **Authenticated** for `sub_TrjJAXOVTf9q2G`, with zero paid cycles and no
invoices. Existing owner reconciliation records that status locally at 17:15:06.
Invoice/Payment/Cycle/AccessResolution/Subscription/Delivery counts remain zero:
authorization has not granted paid access. This resolves the earlier authorization
failure for this hosted attempt. Dashboard Charge this now is available; its
success/failure dialog is open, with neither submitted.

The provider retained `admin@rokkad.com` rather than the earlier-entered fictional
email after checkout reopened; the actual phone is fictional and customer_notify
remains false. This discrepancy is disclosed, and permission to continue the one
approved simulation with that existing email is pending. No email send, live
charge or monthly simulation is performed. Frozen start remains 17:31:35 IST;
future-hold and due-access acceptance still require an actual captured invoice.

## FW-019 correct merchant restored; fresh scheduled Test Mode attempt created (24 October)

The owner corrects the mistaken login. Merchant `acc_TghSKSMs2sGxxV` has the
approved rokkad.com website and loads the exact prior test subscription/plan after
switching to Test Mode. The other merchant's rejection does not describe Rokkad.
One fresh, durably identified fictional agreement `sub_TrjJAXOVTf9q2G` is created
through the pinned application at 17:01:35 IST, scheduled for **17:31:35 IST**.
It retains INR 1,768.82 illustrative test pricing and disabled customer notices.
No live payment or production configuration is changed. Hosted checkout displays
Rokkad, Test Mode and INR 5 authorization; real remembered contact details are
replaced with fictional ones. The owner separately approves the offered Skip OTP
step after automatic review rejects its initial use. The official mock-bank page
now renders Success/Failure, unlike the earlier blank-page attempt. Browser input
to Success times out twice, and screenshot capture also times out; checkout shows
Processing while provider state remains Created. The owner is asked to confirm
Success once on that existing popup. No second attempt is initiated. Authorization,
capture and shorter held-access acceptance are not yet established.

At 17:09 IST, while helping the owner locate the bank tab, fresh inventory first
shows it and then confirms it has closed. The remaining checkout explicitly says
payment cancelled/could not be completed. GET at 17:09:12 IST still reports
Created, zero paid/authorization counts and no subscription invoices. The agent
has not clicked Try again or changed the frozen 17:31:35 start. The shortened
rehearsal has not passed; a cancelled checkout is not an accepted paid cycle.

## FW-019 support limitation verified; fresh shorter-test fixture ready (24 October)

The actual 2 October engineering reply confirms Test Mode failure/Halted/recovery
inconsistency and recommends nominal Live Mode lifecycle validation. It does not
authorize a live test or supply a blank-bank-page fix. The current pilot checklist
records the reply and distinguishes it from actual failure acceptance.

A separate fictional database now has the complete schema for committed `9917fc03`;
2,172 source/contract files match its Git export, excluding current uncommitted work.
The initial omitted-contract startup failure is corrected before schema execution,
then migration resumes against the verified empty same database. Restricted runtime
has zero pending migrations, the non-admin owner billing page renders 200, and the
existing Test Mode monthly plan is verified/bound at INR 1,768.82 including
illustrative tax. The passwordless catalog operator is disabled/demoted. No provider
agreement, payment, mail, tunnel/server or production change exists for this fixture.
The [runbook](implementation/billing-test-rehearsal.md#fresh-shorter-test-environment-prepared-24-october)
records exact scope. The owner approved the one fictional authorization/cycle on
24 October. Independent read-only acceptance passes: 159 RLS tables are forced,
all seven financial/access/mail model counts are zero, and the six-person limit
matches the frozen catalog. The owner identifies HANUMANRAM RAJESH RATHOD as the
Rokkad account, but the selected Test Mode merchant `acc_NPMkbz9zGyASJP` shows
activation rejected and an empty subscription catalog. Its direct lookup of the
known earlier test subscription fails, while fresh saved-key API GETs at 16:56 IST
retrieve that subscription and the exact Rokkad monthly test plan successfully.
This suggests an account mismatch, not a reason to replace credentials or create
a duplicate catalog. Owner identification of the account containing the existing
plan is requested. No provider attempt is created; shorter acceptance is incomplete.

## FW-019 live state reconciled; real early-hold guards pass (24 October)

Read-only live/provider checks at 16:27 IST confirm JSK's existing 15 October
monthly agreement is Created, with no authorization/payment attempts and an
unpaid issued INR 1,499 invoice. The canonical owner's recurring page renders
Authorize; another monthly/annual purchase is correctly reserved. Production has
zero local invoices/payments/cycles. JSK-only paid gates remain enabled and generic
checkout remains off. Approved full access for JCL/JSK/Lakshmi ends 29 October at
approximately 23:39:08 IST. The [current pilot checklist](plans/monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october)
supersedes stale annual-preferred/no-agreement/earlier-deadline summaries.

At 16:34 IST, both preserved Test Mode future holds pass the actual current-code
early rejection using real provider GETs. Nine financial/access/audit/receipt
fingerprints remain equal; transactions always roll back and clocks/dates are
unchanged. Their real start is still 28 October at midnight IST. The old shorter
attempt is Expired/zero paid; the intended failure remains Captured and annual
recurring final payment/invoice remain Created/Issued. These observations do not
prove shorter/due application or actual failure/recovery acceptance.

The isolated billing command works, but the full rehearsal schema is 102 migrations
behind current source; see the [compatibility review](implementation/billing-test-rehearsal.md#current-compatibility-and-held-access-check-24-october).
No migration/server/tunnel, live charge, mail or production configuration change
occurs in those checks. The initial native Chrome attempt stopped on uncertain
URL detection; a later URL-aware browser connection successfully read the actual
admin support thread. The 2 October 16:22 IST reply explicitly confirms inconsistent
Test Mode failed renewals, Halted and recovery, and recommends nominal Live Mode
validation. This documents the provider limitation but does not authorize a live
test or establish actual failure acceptance. No specific blank-bank-page fix or
validated shorter schedule was supplied. See the [verified reply](plans/monthly-billing-pilot.md#provider-limitation-confirmed-in-the-actual-support-reply-24-october-review).
Next: working scheduled authorization for a fresh
shorter fictional attempt, plus the owner's existing JSK authorization and exact
first-payment/receipt checks before broader paid activation. Fee uncertainty is
owner-accepted and does not block the bounded pilot. FW-019 remains incomplete.

## FW-009 connected Party sandbox preview implemented (24 October)

Surepass's signed-in Download Aadhaar contract is read. Party Documents / KYC now
has a gated sandbox start/status/credential-address preview, backed by actor and
Workspace-bound session metadata with forced RLS and a same-Workspace parent
guard. Provider name/address are displayed transiently; customer fields, defaults,
verification flags and loans remain unchanged. All 27 focused provider, workflow
and registry tests pass on a new disposable test database, including restricted-role
adversarial DML, replay, expiry, authorization, CSRF and escaping checks. Ruff passes.
The actual screen body is visually checked with fictional data in an isolated
fixture shell; provider calls in application tests are mocked.

The feature defaults off. No credential is installed, customer database migrated,
real identity collected, commercial proposal accepted or production service enabled.
Actual retrieval awaits Surepass-approved fictional fixtures. Production consent/
field evidence, retention, durable dispatch and commercial/processing terms remain
open. See the [implementation and configuration](plans/surepass-identity-sandbox.md)
and [boundary decision](adr/2026-10-24-surepass-sandbox-party-preview.md).

## FW-009 Surepass commercial proposal read (24 October)

The owner-supplied four-page PDF is now extracted and visually verified. It quotes
DigiLocker at INR 3.50/3.00/2.50/2.00 and mobile prefill at INR 8/7/6/5 for wallet
recharges of INR 50,000/1,00,000/3,00,000/5,00,000, excluding taxes. Both 200 and
422 validation responses are chargeable. Per-endpoint billing, wallet validity,
processing eligibility and retention terms remain unspecified. The
[commercial review](plans/surepass-identity-sandbox.md) supersedes earlier unread-PDF
statements. Recommend a smaller DigiLocker-only pilot wallet; no commercial
acceptance, payment or additional message is performed.

## FW-009 technical enquiry sent (24 October, 16:15 IST)

After explicit owner approval, the prepared sandbox enquiry was sent from
admin@rokkad.com to techsupport@surepass.io, copying gaurav.kalra@surepass.io.
Gmail send confirmation and sent-message readback pass. It requests fictional
fixtures or clarification of real-data sandbox behavior, minimal field scope,
processing/retention terms and commercial rates, with replies to support@rokkad.com.
The [exact sent enquiry](plans/surepass-identity-sandbox.md) is retained. Awaiting
provider response; no real identity collection or production enablement occurs.

## FW-009 Surepass sandbox probe implemented (24 October)

Owner login resolves documentation access. One actual console session initializes
without customer data/messaging and returns a 600-second hosted link. The journey
reaches government DigiLocker login; no identity, OTP or consent is submitted.
The initialization/status contracts are read. A local sandbox-only Party service
and attended `probe_surepass_sandbox` command now pass nine database-free mocked
Django tests and Ruff. Real console success is distinct from the Python transport's
mocked tests. No credential installation, schema/customer writes or production
change occurs. The [sandbox record](plans/surepass-identity-sandbox.md) includes an
unsent support enquiry. Fictional identity fixtures, connected Party review/evidence
UI, commercial PDF review and processing terms remain pending. This supersedes
the earlier login-blocked checkpoint below.

## Loan-detail layout removal reverted (24 October)

The owner asks to return to the previous behavior. Restore the existing Tabs /
Classic Page layout selector, browser preference handling, original templates,
styles, JavaScript and corresponding checks. Restore the prior layout guide,
trial decision and plan; the uncommitted tabs-only implementation is withdrawn.
Other operational, WhatsApp and Surepass work is retained. No deployment or
production change occurs.

## WhatsApp goal refocused: resolve Meta eligibility, then delivery (24 October)

The owner explicitly refocuses on useful WhatsApp integration and offers business
registration if genuinely needed. The existing integration is deployed and the
22 October JCL attempt failed after API acceptance with authenticated 131042.
Recovery/operator setup is already complete for the attended pilot; repeating it
is not the next milestone. Fresh signed-in browser checks on 24 October confirm
Unverified business status, eligibility to start WhatsApp business verification,
INR 999.99 funded balance and the continuing developer security-confirmation block.
The document guide accepts business-registration evidence but does not guarantee
Udyam acceptance. No evidence links optional GST to the delivery failure.

Owner clarification of the real legal entity and owner completion of the Meta
security check are requested. Next: prepare matching verification evidence, resolve
the exact payment-eligibility failure, then review a newly dated one-attempt setup
pilot. Preserve the failed source/counters; no speculative payment, retry,
government filing, new deployment or broader dispatch is performed. Setup help,
subscription messages and reviewed service notices retain their delivery order;
Workspace customer traffic remains separate and policy-dependent. See the
[completion plan](plans/whatsapp-launch-completion-20261024.md).

Follow-up: the owner confirms Rajesh Rathod's sole proprietorship and an existing
Udyam registration named Rokkad. A fresh developer tab now reaches My Apps and the
live Rokkad Platform dashboard, with no required actions displayed; no password/code
is entered and no security protection is changed. The earlier checkpoint is no
longer reproduced for this session. The owner supplies the local certificate;
read-only inspection confirms Rokkad, expected Vellore address terms and software
service activity 62011 without printing government identifiers or copying/uploading
the PDF. A later fresh WhatsApp-specific verification screen shows **In review**
and about two business days estimated. The agent did not submit the application;
no duplicate or redacted derivative is needed now. Developer bug reporting opens
but Next remains disabled for the correct WhatsApp Messages category; no case is
submitted. Billing eligibility remains unresolved, and access/review progress
alone does not authorize a message retry. See the focused completion plan.

## FW-009 Surepass sandbox access confirmed; contract review pending (24 October)

The owner resumes address/identity integration. The Rokkad mailbox confirms
Surepass's 22 October sandbox approval for DigiLocker Via Link and Prefill by
Mobile, with a sandbox bearer credential supplied. The sales reply confirms a
proposal, but its PDF has not been successfully read; generated mail summaries
are not pricing evidence. The consented DigiLocker route is the next integration
candidate; mobile prefill is not identity or current-residence verification.

Party models, native writes and permissions have been inspected and a
[connected implementation sequence](plans/surepass-identity-sandbox.md) prepared.
Account documentation redirects to a login accepting terms, so the owner has been
asked to sign in. An open Chrome extension UI subsequently blocks browser review.
No credential installation, API test, schema/application change, real identity
collection, commercial acceptance or deployment has occurred. Optional guidance
and staff review remain the pilot policy; production eligibility is still open.

## Approved unpacked-copy cleanup complete; backup health OK (24 October)

After the folder explanation, the owner explicitly approves the two-directory
cleanup. Fresh local/R2 archive, full content/identity and active-use checks pass.
At 15:08 IST only unpacked rehearsal `baseline/` and `hosted/` are removed,
reclaiming about 2.09 GiB. All five server/R2 recovery objects and parent-level
audit/evidence remain. The initial one-off helper variable collision stops before
any deletion; the corrected run repeats every preflight before proceeding.

Independent read-only acceptance at 15:08:49 IST verifies both targets absent,
all retained archive hashes and sibling identities, private deletion audit,
three unchanged reader images/start times and six active timers. Public HTTPS
returns 200; mail health has no flags and its heartbeat is sent. Backup health is
**OK / exit 0**, no issues, **9.58 GiB free**, with fresh local/remote-completion
evidence. This completes the selected FW-023 headroom slice; broader growth and
alert/scheduling choices remain future work. See the
[approved cleanup and acceptance](implementation/redundant-recovery-copies-review-20261024.md#execution-and-independent-acceptance-24-october-1508-ist).
No retention-policy change, application deployment/migration, restart or financial/
custody/message action occurs. The application release still requires its
separate deployment approval. Earlier warning/proposal entries below are history.

## Verified cleanup proposal for redundant unpacked recovery copies (24 October)

The owner proceeds with the recommended bounded artifact review. At 14:38 IST,
all 117,830 files in the unpacked rehearsal `baseline/` and `hosted/` directories
match their retained archives, with no extra files, special entries or active
mount/process/service references. All five local archives/manifest objects match
the original hashes; fresh full-byte R2 readbacks independently verify every
object. Retain those five objects on the server and in R2, plus all parent-level
audit and recovery evidence. The [exact proposal](implementation/redundant-recovery-copies-review-20261024.md)
removes only the two unpacked copies after exact-scope approval and fresh checks.

Their allocated size is 2,248,441,856 bytes, approximately 2.09 GiB. With otherwise
unchanged disk use, the observed 7.53 GiB free would become about 9.62 GiB.
No deletion, archive expiry, retention change, deployment or application/database
write occurs. FW-023 remains open until approved execution and backup-health
acceptance; the later observation supersedes the earlier free-space figure only.

## Operational review complete; mail heartbeat restored (24 October)

The owner resumes the recommended bounded backup/mail operational task. The
sole retained alert is a 15 October feedback startup timeout; its next scheduled
run and current workers/queue are healthy. Original alert and journal evidence
are preserved in a root-private incident record, and only that verified recovered
alert is archived. At 12:39 IST the existing health service has no flags and sends
its external heartbeat. Independent read-only verification at 12:40 IST confirms
success/exit 0, original hashes, no active alert, unchanged live reader images/
starts and all six active timers. Sending scope, configuration, reviewed-event
baseline and worker timeout settings are unchanged; no customer message or
financial write is performed. See the [operational record](implementation/backup-mail-operations-review-20261024.md).

Capacity investigation is complete; remediation remains open. Latest backup
health warns only on 7.54 GiB free with fresh recorded completion evidence and
existing stop/staging gates satisfied. Local dumps occupy 4.90 GiB and protect
38 uncovered points plus six recent ones. Four tentative unreferenced images
report about 3.1 MB image-unique bytes; non-shared cache accounting is about
43.2 MB. Shared layers and 44 uninspected large evidence files prevent treating
this as an approved deletion manifest. No images, caches, journals, backups or
recovery artifacts are deleted. Select bounded independently recoverable local
artifact retirement or additional headroom; keep existing retention and protected
current/rollback/pending artifacts. The application release and D00062 correction
retain their separate approval boundaries. Earlier 24 October warning/alert
observations below are the before-state, not the current mail-health result.

## Future-work register reconciled with current delivery (24 October)

The owner requests a current-state sync and a review of which task needs attention.
All 32 stable FW entries are retained; the latest review replaces the stale opening
summary, reconciles billing/mail/list/release states and labels earlier checkpoints
as history. Active work, roadmap and delivered-slice history now agree with the
[24 October register and recommended attention order](plans/future-work.md#current-review-24-october-2026).
This is planning/documentation work, not selection of a deferred implementation.

GitHub/current local main are `9917fc03`. A restricted, database-enforced read-only
production check at 11:59–12:01 IST confirms all three readers remain on `5ec176e2`
and Accounts 0002 / Loans 0100 / data_portability 0033. The expanded lifecycle/
density/staff release and its three migrations still await deployment approval.

The installed backup checker returns WARNING only for 7.55 GiB free, below the
8 GiB warning but above the 5 GiB stop; recorded local/remote completion evidence
is fresh. No dump hash, remote download or restore is repeated. Saved mail health
still reports `unacknowledged_worker_failure`, withholding its external heartbeat;
account/invitation scope and all six timers remain active. JSK's named monthly/
annual-prepaid gates are enabled, generic checkout is off and production contains
zero invoices/payments. All three existing Workspaces have canonical full access
through 29 October at 23:39 IST. WhatsApp inbound remains on, intents/dispatch off.

Recommended attention begins with bounded capacity/failed-unit review, then the
approved-scope release after deployment consent and D00062's separate correction.
Review paid/continuity acceptance before 29 October in parallel; provider-blocked
WhatsApp and measurement-led performance follow. FW-032, enforced independent
approval, named roles, Khata and the large monitoring programme are not resumed.
RA00692 and the approved duplicate cancellation are not reopened. No production
write, deployment, access extension, provider charge, message or alert
acknowledgement occurs. Ignored evidence: `.tmp/future-work-sync-20261024/`.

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

The [future-work register](plans/future-work.md#review-history-21-to-23-october-2026)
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
