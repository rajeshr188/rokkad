---
status: active
owner: project
updated: 2026-12-03
tags: [status, release, housekeeping]
---

# Status

PR #73 merged the read-only disk inventory and explicit-ID release-image
cleanup tool. On 4 December 2026, the daily disk-check timer was installed
and enabled on production Nanode. The initial service run succeeded and
reported 33 GB free (31% used). The cleanup dry run found no eligible images.
Operational backup publication now verifies R2 readback in bounded chunks
without storing a second encrypted archive. An opt-in multipart publisher
streams encrypted parts directly to R2 and verifies the resulting object
before recording completion. Retention coverage checks also stream readback.
A synthetic PostgreSQL dump went through Nanode's production R2 transport,
checksum readback, decryption and isolated PostgreSQL restore. A separate
synthetic two-part upload verified multi-part handling. Both rehearsal
objects were removed. Production rollout is pending.

## Pledge book downloads (3 December 2026)

The everyday pledge book offers PDF and Excel snapshots of active and closed
issued loans across the Workspace, ordered by licence and register. Downloads
require export permission. The statutory Form E workflow and saved reprints
remain accessible from the pledge book. Forty-three focused PostgreSQL checks
passed. A synthetic 26,000-row PDF rendered in about 11 seconds locally.

## Consolidation follow-up

Historical balance preparation and activation now use one fingerprint
function. A comparison against the prior revision matched the stored digest
in 12 cases covering dates, loan states and decimal representations. All 34
focused PostgreSQL tests passed across current position, payment and opening
import. The supported-app import boundary check passed. Both operator
transition commands still serve historical loans. The Monitoring policy
receiver remains registered during Django startup.

The lending-defaults inventory now identifies which effective fields still
come from dated policies. A read-only production snapshot checked eight
Workspaces, five active licences and nine active registers. None had a
current settings row. Eight active registers still resolved dated values;
the ninth had no resolved terms.
The three dated changes in the production inventory are expiry dates on
one Workspace policy and its two metal rates, all on 1 January 2030. The
inventory flags scheduled rows that an existing current settings record
masks at the same scope.
The affected active licence expires on 10 January 2030. Both active
registers passed the deployed issuance guard on 2 January, after the
dated terms expired. The conversion inventory now reports licence expiry
alongside effective dates. Outside that case, six of seven active
registers have complete calculation defaults and at least one monthly
interest rate. A disposable PostgreSQL rehearsal recreated the three
unaffected Workspaces from pseudonymized production configuration. All
seven register lookups matched the captured terms and sources. The
existing settings writer converted two Workspaces and six registers with
no change in terms or inheritance. All six then resolved without queries
to dated calculation or metal-rate tables. The remaining register needs
complete Workspace defaults. The fixture contained configuration only;
fee handling and existing agreements were outside this rehearsal.

A separate isolated issuance regression copied defaults between two
otherwise equivalent loans. Both used the same selected product, agreed
terms and licence-level fee override. The earlier issued reference and
recorded agreement also matched after the copy. Two focused PostgreSQL
tests passed. In the six-register production cohort, all three licences
still resolve dated fees and both Workspaces select a product version.
Read-only counts found 27,267 numbered loans, including 153 with saved
terms and 5,603 with product bindings. No production settings were copied.

The restored 4 December production checkpoint tested the six-register
conversion using the existing settings writer under the recorded Workspace
owners. All 27,258 numbered loan rows and their current balances, policy
snapshots and disbursal snapshots matched before and after by checksum.
The checkpoint included 144 saved agreement terms and 5,594 product
bindings. Effective fees and product selection matched, and none of the
six converted registers queried dated calculation or rate policies.
The conversion rolled back and the disposable database was removed.

On 4 December, owner-approved review `dafbb0a0c463` was applied on Nanode
for JCL `LINODE-10`, `LINODE-8`, `LINODE-11`, `LINODE-4` and JSK
`LINODE-1`, `LINODE-2`. The transaction copied 11 current settings
scopes. Independent readback matched the local values, effective terms,
inheritance, fee policy IDs and selected products. The six registers
resolved without dated calculation or rate queries. Public HTTPS
returned HTTP 200. This operation wrote settings only; the Workspace
with the expiry mismatch and the incomplete Workspace were excluded.

The numbering follow-up uses one sequence lookup for preview and locked
allocation. Current production still has nine active pawn counters and
nine separate release sequences. A read-only chronology scan found eight
registers with stored exceptions and one clear software candidate:
JCL `LINODE-11`, with 893 issued tickets and proposed next reference
`RA00895`. It still requires a fresh paper-book comparison and approved
cutoff. All 53 isolated PostgreSQL tests passed for concurrency, historical
numbering migrations, series availability and delayed numbering. No
production numbering settings were changed.

Local candidate `f567abd9` passed 376 PostgreSQL tests across changed and
adjacent Loans modules and another 139 for Workspace isolation, the first-loan
journey and Business Data. Both native and imported-loan browser checks, 50
JavaScript checks and 40 tooling tests passed. The CI shard planner accounted
for all 3,388 discovered Loans tests. Static code, application boundaries,
repository hygiene, document archives and current documentation links passed.

A new local paired restore of the same candidate applied Loans `0132` through
`0134` and verified 12 loans across four fictional Workspaces. All 16 private
files matched their restored copies, including 13 hashes stored in PostgreSQL.
Authenticated downloads matched the original bytes under the restricted role.
The post-cutover production pair remains a separate acceptance gate.

Register review, single historical admission and batch admission now share
the retained import alias reader. An opening import with a different local
ticket kept its original source number reserved in the mapped register and
blocked duplicate admission. All 147 targeted PostgreSQL tests passed on
the final implementation, including chronology, concurrent allocation,
historical import and Business Data exchange.

New Loan now reads only the selected register's inventory for chronological
ticket suggestions. On a three-register fixture the preview used three SQL
statements instead of twelve and returned the same number and date bounds.
All 68 targeted PostgreSQL tests passed, including chronological and counter
origination, release, and renewal.

Interest ageing and the Loans directory export now use the same dated loan
summary. Both showed an unavailable amount before the accepted balance date.
Interest ageing still reports monthly attribution separately and preloads
retained receipt reversals for the selected loans. A three-receipt comparison
matched the report rows and totals while issuing 19 SQL statements instead of
21. All 49 targeted report and export tests passed.

Retained batch release now uses the fee amount already read by the full-release
quote. On a retained opening with unpaid interest and fees, signed evidence
and settlement components matched with 64 SQL statements instead of 67. All 65
targeted release and batch-correction tests passed.

On `eb4df561`, all 334 changed-module and adjacent regressions passed in
three isolated PostgreSQL batches. All 76 JavaScript checks and 33 CI workflow
checks passed. The separate full Loans run on `2bb347d8` lost its process
before reporting a result. [PR #71](https://github.com/rajeshr188/rokkad/pull/71)
passed hosted verification on `9db40918` in
[run 47112968205](https://github.com/rajeshr188/rokkad/actions/runs/47112968205)
and merged into `main` as `9410fd67` on 3 December.
The [post-merge run](https://github.com/rajeshr188/rokkad/actions/runs/47117961261)
passed and retained the tested image for that exact `main` revision.

On the same revision, a local PostgreSQL rehearsal converted nine fictional
lending settings scopes. Ten existing agreements retained their terms,
product bindings and fee deductions. Current quotes matched before and after
conversion. Each new issue recorded the licence fee selected for its quote.
The converted quote made one fee-policy query and no dated calculation or
metal-rate queries. Every rehearsal change rolled back.

For scopes still using dated policies, the defaults resolver loads one
eligible policy per scope and one rate per metal per scope. A mixed-scope
fixture loaded four rows instead of seven and matched the ordered values,
source rows and revision. All 94 targeted tests passed on a fresh local
PostgreSQL database, including new loans and renewals. An earlier run used
a test database that already contained a policy row. Django detected no
schema changes.

A separate local rehearsal activated forward-only numbering in three
fictional registers. It preserved ten existing tickets and nine saved
document hashes. New issues took their expected ticket numbers, and an exact
handover retry reused its release number in each register. Release allocation
left the next pawn-ticket suggestion unchanged. Every change rolled back.

Two restricted-role workers reconciled 500 current-state loans in each of
three sequential quote waves across two fictional Workspaces. All 1,500
saved assessments matched their Workspace quote and accepted exposure.
Refreshes completed in 31.8 to 36.6 seconds with 180 concurrent authenticated
Loan Health requests and payment-and-void pairs in total. These are local
service and template measurements. Production capacity and overlapping quote
updates require separate observations.

New origination and ordinary closure now write the same accepted balance
fingerprint as payments, renewal, cancellation, corrections and auctions.
This removes two runtime imports of the legacy balance-shadow service.
The normal balance update refreshes the fingerprint. Historical conversion
verifies its original shadow fingerprint before accepting a recorded balance.
This removed 25 net runtime lines. All 78 local PostgreSQL origination,
payment, accepted-position and auction tests passed. The Django migration
check detected no model changes.

The local monitoring benchmark now attaches copied policy and disbursal
snapshots after their own loan rows exist. A focused check verified snapshot
ownership on 12 synthetic copies. Both the 3,000- and 10,000-loan mixed stages
reconciled sampled assessments and verified quote invalidation. At 10,000
loans, the portfolio summary ran in 1.65 seconds and the committed worker
verified 50 assessments in 7.19 seconds on the local PostgreSQL fixture.

Current-state New Loan and renewal now prepare the loan and collateral
inside the issue transaction, then record origination directly. Both paths
reuse the draft constructor's permissions, lending terms and collateral
checks. Browser submissions retain their existing retry and photo rollback
boundary. The legacy draft flow records its draft audit as part of saving.
All 101 targeted PostgreSQL checks passed. The origination regression
observed one audit write for the accepted loan.

Release readiness now calculates settlement for the full outstanding pledge.
A partial selection returns a full-release requirement before quoting an
amount or looking up rates. The retired partial-release URL gives HTTP 410
and directs the operator to full release or renewal. Renewal still selects
the collateral carried into the successor loan, and release documents keep
their existing settlement evidence fields. Before-and-after output matched
in 24 full-release cases covering saved valuations, missing values,
previously returned items and a funding-lender custody blocker.
All 99 targeted PostgreSQL tests passed across full release, paper closure,
opening-loan renewal, settlement continuation, lending limits and the retired
partial-release route.

Current-state renewal now selects its flexible product version in the
service. The review signs that version and the confirmation checks it
before calculating the successor quote. Completed retries continue using
the saved successor after its product is retired. New Loan, setup and
renewal share one bounded catalogue query, including when they use a
fallback. All 14 focused catalogue and renewal tests passed.
The broader PostgreSQL catalogue, origination and closing run passed
72 tests on `92c96a2a`.

The retained full-release writer now reuses the recorded balance from
settlement preparation for readiness and posting. It uses the fresh
preparation returned after interest recognition under the loan lock.
On the same fictional concession fixture, the quote and write went from
57 to 52 and 285 to 235 SQL statements respectively. Quote amounts,
release number, cash, concession, closing balance and custody matched.
The 78-test PostgreSQL run covered native and retained closures, renewal,
concessions, retries and reversals. The readiness selector also verifies
that the reused balance and collateral belong to the scoped loan.

Retained renewal now sends its already scoped collateral and recorded
balance through the same readiness selector. Confirmation uses the balance
read after the paired interest accrual. The selector that reloaded the loan,
collateral and balance had no remaining callers and was removed. Across four
fictional source loans, each preview and write used five fewer SQL statements.
The review fingerprints, source settlements, successor numbers and custody matched.
All 84 targeted PostgreSQL tests passed, including retained openings,
missing source valuation, frozen lending limits, renewal and reversals.
Another 89 passed for current origination, payments, draft submission and
the product catalogue on the same application revision.

A fresh local paired recovery at `e0ae9d13` upgraded a fictional database
through Loans `0134` and restored the resulting dump and private-media
archive into a second database. Restricted-role reads matched the loan,
agreement, balance, payment, custody, correction and document fingerprints
for 12 loans across four Workspaces. All 16 media files matched, including
13 hashes recorded in PostgreSQL. Authenticated document downloads matched
the saved bytes. The post-cutover production pair remains a separate gate.

Interest, full release and renewal callers now import their owning service
modules. The Loans package dropped 23 forwarding exports. The executable
syntax outside imports matched across the 12 updated callers. Django
discovered 4,045 Loans and Business Data tests without import failures.
All 54 targeted PostgreSQL tests passed, including interest, settlement,
release concessions, renewal and redisbursement.

A follow-up caller audit removed 47 unused package-level service exports,
including draft split, obligation, reversal, collateral and notice helpers.
This deleted 91 lines from the package initializer. Django discovered 5,436
tests across the installed project apps without import errors. All 70 focused
PostgreSQL tests passed for draft processing, numbering, historical intake,
accepted positions and recorded auctions.

Interest, repayment, release, renewal and auction services share a Workspace
loan lookup. All nine calls retained their original query structure, related
records, lock targets and operation errors. Each rejected missing Workspace
scope without issuing SQL. The consolidation removed 27 net runtime lines,
and all 76 focused PostgreSQL tests passed.

Business Data now reads each Loans row's latest unreversed release with
one correlated lookup. Number, date, cash and handover fields come from
the same release. A restricted-role comparison on the restored fictional
database matched all 12 loan rows, including two with release evidence.
The Loans query went from 19 release lookups to one. All 46 targeted
workbook and source-evidence tests passed.

The Collateral sheet also reads each item's release number and return time
together. Its query now looks up the loan's latest unreversed release once
and the matching item once. All 12 collateral rows matched the previous
output on the restored fictional database, including two with release evidence.
All 46 targeted workbook and source-evidence tests passed again.

Seven lending services now share the accepted balance revision, actor and
fingerprint update. Sale completion uses the revision already advanced by
a remittance recorded with the sale. Sale completion without a remittance
advances the revision itself. All 107 targeted PostgreSQL tests passed.
The Django migration check found no changes.

Historical balance activation now uses one financial read under lock to verify
the reviewed shadow and reconcile collection interest. Both operator commands
use that activation service. A recorded payment invalidated a prior single-loan
review in testing. A Workspace rehearsal rolled back its balance and audit,
and apply replayed the reviewed totals on the fictional fixture. All 75 targeted
PostgreSQL tests passed, including opening imports and Business Data exchange.

The Workspace conversion command now saves the shadow from the balance it read
under lock during the batch review. A before-and-after rehearsal on the same
fictional loan matched the review totals and used 131 SQL statements instead
of 134. The full targeted local run passed 76 tests, including the comparison.

Loans URLs and Workspace wrappers now import their decorated handlers
directly. The removed views re-export had no other runtime callers.
All 243 Loans routes and 19 Workspace loan wrappers matched their prior
paths, names and callback bindings. All 217 local route, permission,
setup, media and document tests passed.
Removed 32 setup form aliases from the central Loans forms module.
Document, economic, funding, custody and licence setup forms are imported
from their owning modules. All 208 local setup, forms, funding, media and
earlier-agreement tests passed on a fresh PostgreSQL database.
Current defaults and earlier-agreement confirmation now share field
definitions with dated setup without depending on the dated form class.
The 14 field definitions and their order matched before and after the
move. All 40 local lending form and agreement tests passed.
Dated calculation rules and metal rates now share one scoped policy
lookup. Each reader uses one selection query after validating the chosen
licence and register, including when it inherits from the Workspace.
Effective end dates and historical recorded-before filters still govern
which rows are eligible. All 82 local PostgreSQL policy, lending setup,
economics, earlier-entry and rate-readiness tests passed.
On the same fictional restored register, the dated rule and metal-rate
read took eight queries with the `683eb630` readers and six with the
`e1011e11` readers, including licence and register validation. Ten paired
reads per revision selected the same saved policy and rate rows.
Fee policies now select one eligible row per fee code in a single query
after licence validation. Loan quotes and the setup worked example share
the conversion to calculation inputs. All 195 local PostgreSQL checks
passed, including the licence override and historical cutoff, setup,
agreement correction and payout calculations.
The onboarding review also verifies one fee query and the same INR 9,790
example payout under both rollout settings. The combined local run passed
all 107 onboarding, Workspace routing, Business Data and registry checks.
Seven Chromium journeys passed on `e3e8e84d`, covering desktop and mobile
setup through first ticket, populated register conversion, earlier-date
terms, historical entry and selected release, and desktop and mobile
counter issuance, payment and release.
Portfolio reports and the event balance now share the resolved-custody
rule for customer handover, auction disposal and renewal transfer. The
report regression distinguishes settled loans with resolved custody from
settled loans whose pledges are still held. All 59 local balance, portfolio,
owner report and current auction checks passed.
The Loans directory Excel export reads accepted principal, interest and
fees for current loans, including loans without legacy lifecycle events.
Dates before the accepted balance stay unavailable. Interest ageing and
directory exports load accepted balances with the loans. All 61 local
directory export and report checks passed.
Closed-loan diagnostics also use the shared custody states. Auctioned and
renewed pledges reconcile at zero balance, and a paper settlement still
shows an unconfirmed handover warning. All 58 focused report, balance and
current auction checks passed for this follow-up.
Cash daybook and Daily activity now count zero cash for a mistaken closure
and its exact linked reversal when the reviewed evidence confirms no
receipt and continuous custody. Other reversals remain unresolved without
cash evidence. All 71 local owner report and paper closure checks passed,
including a mixed-cohort day with a genuine INR 125 receipt.
Register and date changes on the direct entry form now use the shared
lending-terms reader to suggest tenure when the operator leaves it blank.
The form uses current defaults for today's enabled workflow and dated
rules for earlier entry. All 78 local entry and origination checks passed.
An exact retry of a completed current renewal returns the saved successor
even after the product version is retired. A new renewal still checks the
signed selection against the active catalogue before issuing. All 57 local
current-state origination and servicing checks passed.
Direct and paper entry no longer send or read the retired cross-mode form
state. An already-open form can still use the read-only refresh action. The
refresh ignores the old hidden field, preserves entered facts, and retains
the selected photo in the live browser input until save. All 87 local
direct-entry, paper-entry and register availability checks passed, as did
the five focused JavaScript tests. Chromium also passed the earlier-date
terms and historical entry through selected release journeys.
Workbook preview and apply now keep previously skipped paper numbers
reserved below a forward-only cutoff alongside reviewed paper slot aliases.
Cutoff approvals now bind the legacy reservation settings. Editing a skipped
number invalidates an earlier approval even if the counter is unchanged.
All 12 local chronology, cutoff and workbook checks passed.
Future-dated cutoffs show the start date in setup and keep the register out
of the ordinary New Loan picker until that date. Ticket previews honor the
same date; releases retain their independent sequence. The setup and numbering
run passed 127 checks, and all 10 focused checks passed on the final change.
Loan Health applies the shared borrower-notice eligibility rule before
looking up delivery options. Alerts for accepted current loans remain visible,
while eligible retained alerts can still offer a notice preview. The combined
Business Data, borrower notice and monitoring run passed all 65 local checks.

The agent memory now points to the current architecture, domain contracts,
active work index and release runbook. Dated environment details, test
results and approvals are retained in their source documents and Git history.
The branch footprint at `e3e8e84d` has 20 Loans runtime files referencing
the rollout switch, down from 22 on the follow-up base. Loans runtime code
grew by 250 net lines, down from the 352-line increase at `925da00b`.
Python dependency manifests and locks match. The local PostgreSQL migration
plan and model drift check found no changes to apply or generate.

The local review branch shares accepted-balance selection across ordinary
servicing, loan detail, auction, release and counter routing. The New Loan
form, valuation preflight and setup checklist share lending terms and rate
resolution. Save-time economics uses the same date selection, and a
register review expires when inherited terms change. The roadmap records
the production census, local transition and payoff rehearsals, and the
remaining production validation.
The dated setup checklist now uses the same entry resolver as rate readiness
for calculation rules and per-metal rates. Thirty-six local PostgreSQL setup
and readiness checks passed.
Current origination, payment and renewal share one entered-money parser.
Existing paise precision and workflow-specific validation errors were
preserved. Six local financial workflow checks passed.
The business setup review reuses the checklist's resolved fees for the
same licence and date. Thirty-eight local tests passed, including a query
count check and unchanged example payout under both rollout settings.
Setup, draft entry, current renewal and draft validation share the scoped
active-product lookup. The automatic flexible product choice and saved
historical bindings remain supported. Forty-one local checks passed.
The remaining paper-entry, lending-terms, split and replacement paths now
reuse that lookup. Sixty-one local tests passed, including an exact split
retry after its original product version was retired.
Borrower correction now has one service import path. The correction tests
use the same service as the view after removal of its old re-export module.
All 20 local borrower correction tests passed.
The dated lending rules preview now reads financial terms independently of
the Workspace's New Loan path. If saved register paths disagree, the page
shows the conflict alongside the selected rates and terms so the owner can
review both. All 28 local lending setup and setup experience tests passed.
The earlier New Loan workflow has a single Workspace route reader. Its
fallback uses the licences already selected with the available registers.
Onboarding, lending setup, counter entry and Business Data recovery passed
68 local PostgreSQL tests, including restored preferences, dated
inheritance and preservation of an existing agreement.
Saving current lending defaults now validates calculation rules directly,
independently of payout snapshot versions. Historical imports still decode
the original version through the same calculation rules. Forty local
policy, setup, issuance and renewal tests and 58 historical import tests
passed.
Today's entry and renewal use the current defaults lookup for missing
calculation rules or metal rates as well as configured values. The resolver
still checks dated rules at unconverted scopes once. Forty-one focused
PostgreSQL checks and all 57 current-state origination tests passed locally.

Current loan detail, Loan Health and the dashboard now agree on whether
saved financial and coverage values are usable. The detail preserves the
last assessment time and displays unavailable values when saved evidence
fails the checks. Twenty-three monitoring tests and four current-state
workflow tests passed on local PostgreSQL.
Loan Health now loads reviewed Rokkad-only collateral and recognition
evidence in two batched reads. Local PostgreSQL verified equivalent
disclosures to the individual reads and no extra queries for an unreviewed
page. All 44 monitoring, capture review and notice-readiness tests passed.
The local monitoring workload verified 100 loans issued through the
current workflow across two fictional Workspaces. Restricted workers
processed the pool alongside 51 portfolio reads and payment reversals.
The final assessments matched the canonical current positions and expected collateral
values. The roadmap records timing and the remaining sustained load checks.
The follow-up repeated four quote waves. Each wave refreshed all 100 loans
in 7.31 to 8.68 seconds while the foreground ran 168 portfolio read and
payment-void pairs in total. All 400 saved assessments matched the new
Workspace quote and canonical position.
The authenticated Loan Health workload also passed through Django middleware
and template rendering. All 79 timed requests returned HTTP 200 with the
expected Workspace rows. Per-wave medians were 0.250 to 0.264 seconds
while restricted workers refreshed the same 100-loan portfolio.
A monitoring attempt whose input quote changes during calculation now
discards an obsolete failure before it can replace a saved assessment or
raise a staff alert. A restricted-role concurrency test verified that an
older attempt left a newer current-loan assessment and its retry schedule
intact. All 29 local PostgreSQL monitoring operations, scheduling and
efficiency tests passed.

The numbering roadmap now identifies the live counter callers and the
evidence needed before retirement. Ordinary New Loan still needs its
fallback for unconverted registers. Unnumbered historical drafts,
reservations and release documents have their own callers to verify.
Chronological previews and issuance reuse the chosen pawn sequence when
validating the register and formatting the printable ticket. A scoped test
confirmed that a loaded sequence needs only one identity query and that
release sequences are rejected. All 38 local PostgreSQL numbering tests
passed, including legacy and chronological issue, release, renewal,
populated upgrades, and concurrent issue and retry.
Business Data historical import and restore now use the shared ticket
parser for pawn and release references. Restoring a reference beyond
minimum padding keeps its printed identity and advances only the applicable
counter. All 41 Business Data PostgreSQL tests passed, including forward-only
workbook validation and release round trips.
Removed the unused earlier-ticket suggestion and paper-number override
from current origination. New Loan keeps chronological historical entry
for eligible registers, and historical Business Data import remains
available for counter registers. All 165 local PostgreSQL origination,
submission, numbering and Business Data tests passed.
In three fictional restored registers, activation rejected a stale review,
issued the next ticket in the same register, and preserved ten retained
tickets, nine stored document hashes and the independent release counters.
All rehearsal writes rolled back.
The local cutoff review also blocks two distinct retained loans claiming the
same paper number, even when both printed references have been reviewed.
Business Data preview and apply now also reject a second printed reference
for a pre-cutoff number reserved in the register's activation audit.
Unused historical slots remain eligible under the existing rules. All 47
Business Data, setup compatibility and cutoff tests passed on a fresh local
PostgreSQL database.
The paired fictional recovery at `248b3730` restored 14 loans and their
register settings, the reviewed cutoff audit and 13 authenticated files.
The restricted runtime login confirmed that preview and apply still reject
the duplicate paper number and that an unused slot still previews.

The notice register now uses the same loan-level retry rule as the retry
endpoint. Delivery history stays visible after conversion, and a failed
notice offers Retry only when the loan still supports legacy delivery.
All 13 local PostgreSQL notice tests passed.
The loan portfolio now uses the same loan-level notice rule. Its overdue
notice link stays available for eligible retained loans and stays hidden for
accepted current loans when issuance is off. Twenty-one local tests passed.
The legacy detail and direct risk-alert notice routes now share that rule.
Twenty-four local tests passed, including direct GET and POST rejection for
an accepted loan's retained risk alert with issuance switched off.

The read-only lending defaults check captures local values, effective
values and inheritance sources for each active scope before and after
conversion. Two local PostgreSQL tests passed for scope parity,
inheritance, stale edits and preservation of saved terms. Production
scope comparison is still pending.
The PostgreSQL command test also verified that current terms, a future rate
and today's expiry appear together without writing a settings record.
On the fictional restored database, a rollback rehearsal copied six licence
and register scopes across three Workspaces. Effective values, inheritance
sources and all ten existing agreements matched. Each Workspace lacked
Workspace-level defaults, so its register reads still consulted dated policy.
The follow-up rollback rehearsal supplied explicit fictional Workspace
defaults and converted all nine scopes. Before-and-after loan quotes and
ten prior agreements matched. Each Workspace issued one trial loan without
querying dated calculation or metal-rate policies for its quote.

Renewal now selects the accepted current balance through the same rule as
ordinary servicing. The rollout switch still gates issuing a successor.
Seven local PostgreSQL checks covered that gate, chronological and retained
opening renewals, settlement, custody, rollback and retries.

When staff open closing with selected loans and no explicit purpose, the
selection determines the next step. Accepted current loans open the release
review. A mixed selection or only retained loans opens the purpose chooser
under either rollout setting. Fifty local PostgreSQL checks passed.
The current-loan batch review now uses the same explicit combined payment
and handover confirmation under both settings. Earlier forms with one
handover confirmation per loan still work. A payment-only submission cannot
record a handover. Two focused PostgreSQL tests and three local Chromium
journeys passed, covering the historical batch and desktop and mobile
counter flows.

The pledge book uses shared accepted-balance selection and one collateral
prefetch for current entries and reviewed corrections. Seventy-seven local
PostgreSQL checks passed, including corrected source particulars, current
entries and renewal, saved batches and PDF and Excel output.

The loan portfolio and its exports use the same dated accepted balance as
the borrower statement. Earlier report dates keep the balance unavailable
when it cannot be reconstructed. Both report paths reuse the balance and
custody already loaded by the report query. Thirty-two local PostgreSQL
position and report tests passed.

The local paired recovery passed at `207b8d0c`. The fictional database
advanced through Loans `0134` and a fresh database dump and private-media
archive restored into an empty target. The restricted reader matched
twelve loans, nine issued PDFs, the auction catalogue and three attachments.

The combined local PostgreSQL run passed 222 tests on `8195d0e5`.
The next commit, `207b8d0c`, changed formatting in five files. The Python
syntax trees matched before and after that commit.
The separate full Loans suite passed 3,363 local PostgreSQL tests on
`363fb06c`. Later follow-up changes have their own recorded checks.
The `38e8c535` combined run passed 206 local tests, including Workspace
authority and the tenancy registry, numbering, notices, closing and reports.

## Isolated Nanode release rehearsal (2 December 2026)

The Nanode loaded and verified the merged `b92da111` archive. Migration
`0134` applied in 11.6 seconds on the isolated database. All 48,137 loan
rows and the existing sequence settings were preserved. No register was
activated. The exact image returned HTTP 200 after collecting static assets.

A compressed backup of that rehearsal database took 70 seconds and used
403,645,491 bytes. Restoring a second database on the same isolated host took
141.1 seconds. The restore matched the loan count, 169 forced-RLS tables and
zero activated registers. With the dump and both databases present, 12.2 GiB
remained free. During the restore, 12 public-page requests through the existing
rehearsal proxy had a 0.271 second median and a 1.675 second maximum while the
existing workers were running. This measures public-page response during the
restore. Authenticated counter load and exact-candidate worker performance
still need verification.

The Nanode read from both R2 buckets. One saved PDF per Workspace matched the
hash recorded at issuance. Production traffic remained on the old server.
The production backup health and cutover recovery checks are still open.

### Post-cutover recovery evidence (3 December 2026)

The protected Nanode cutover record at `07efd411` confirms that production
writes moved to the Nanode and the old server was fenced. The normal backup
timer published and read back encrypted PostgreSQL checkpoint
`20261203T053020Z` in R2. A verified private-media archive from the same
checkpoint and an independent restore remain outstanding. Automatic expiry
and the backup-health timer were held pending independent restore acceptance.
The earlier JCL-pilot restore provides separate matched recovery evidence.
The 3 December read-only Nanode audit found the enabled backup timer runs
at 08:00 and 16:00 UTC and that the 08:00 service exited successfully. The
local receipt for `20261203T080005Z` records an encrypted checksum readback.
R2 metadata over the backup service's IPv4 path showed one encrypted
artifact and one completion marker at each of `20261203T053020Z` and
`20261203T080005Z`. The newer marker matched its local receipt. Neither
operational checkpoint prefix contained a separate media archive. The
newer marker supplied no media receipt, and the known Nanode recovery
directories supplied no matched cutover pair. This inspection transferred
only metadata and completion JSON.
The read-only production sizing check covered eight Workspaces and all 19
registered private file fields. All 32,094 distinct references resolved
in R2. The matching objects total 1.16 GiB. The live database was 2.06 GiB,
the last compressed dump was 0.39 GiB, and the Nanode had 32.49 GiB free
with 1.21 GiB available RAM. The fenced former host had 7.67 GiB free and
its backup timer was inactive. These are sizing observations for a future
coordinated capture. Production writers stayed online.
The shared reference inventory now includes persisted checksums of stored
media bytes. It matched seven saved digests on the retained fictional paired
restore. Key coverage includes objects that have no saved digest, and a
conflicting digest stops verification.

## Forward-only pawn numbering preview (2 December 2026)

Published business setup package formats retain their existing schemas.
These formats still refuse export when chronological numbering is active,
including registers with a forward-only cutoff. Full recovery preserves the cutoff.

The owner confirmed that each existing register must continue in place.
The read-only cutoff preview was exercised on the isolated production
checkpoint. Four registers had room above their reserved references and
saved counter, including three previously blocked by historical date
reversals. The first available number exceeded the configured ceiling for
JCL LINODE-4, JCL LINODE-8 and Lakshmi LINODE-3. JSK LINODE-2 still had two
unrecognized printed references. The preview preserves issued records and
does not enable forward-only issuance.
The post-release checkpoint confirmed that all three exhausted registers
had a ceiling of 10,000 and require at least 10,001 for continued issue.
JSK LINODE-2 had a preliminary lower bound of 2,568 pending resolution of
its two printed references.
The isolated JSK preview verified both possible paper-book outcomes:
reserving the implied numbers raises the floor, and a reviewed exclusion
keeps the existing floor. Both modes preserved all 2,565 issued records in
the register. The owner confirmed that both references occupy numbers in
the same register. The isolated activation using the confirmed reservations
preserved all 2,565 issued records, proposed 6,891, and rolled back.
In the isolated rehearsal, the existing settings service raised each
exhausted ceiling to a temporary 10,002. Forward-only activation then
proposed 10,001 in all three original registers and preserved all 20,725
issued references, dates and numeric identities. Both the ceiling changes
and the activations rolled back. The test ceiling was used only for this
rehearsal.
The local implementation adds a nullable cutoff to the existing pawn
sequence. The shared register reader uses the reviewed numeric floor to
exclude older tickets from date validation. Next-ticket proposals enforce
sequential issuance and the cutoff date for the governed cohort. The local
command now applies an exact reviewed digest under lock without updating
historical loans. Corrections preserve the existing ticket cohort and
workbook imports check the cutoff, occupied references and new sequence.
The PostgreSQL activation regression passed on a fresh schema. It rejected
a stale digest, preserved the issued reference and date, then issued the
next number in the original register. The nine focused chronology and
workbook tests also passed.

The populated rehearsal applied migration `0134` on the isolated
post-release checkpoint and exercised the owner-authorized activation
service under the restricted role. JCL LINODE-10, JSK LINODE-1 and
Lakshmi LINODE-4 preserved all 14,206 existing ticket references, dates
and numeric identities. Each proposed only its next sequential ticket
and refused the numbers on either side. All three activations rolled
back, and the isolated database was stopped.

The broader PostgreSQL run passed all 60 numbering concurrency,
chronology and simple business workbook tests on the final numbering
code. It included the new cutoff migration, retained numbering migration
tests, concurrent issuance and workbook validation and restore.

## Owner acceptance confirmation (2 December 2026)

The owner confirmed that the paper-book comparison, physical print results,
qualified statutory review, counter walkthrough and calculation check were
satisfactory. The owner provided summary confirmation for these checks.
Per-register findings, printer settings, the qualified reviewer's underlying
record and the walkthrough measurements were not supplied.

## JCL paired recovery rehearsal (2 December 2026)

The coordinated checkpoint `20261202T024501Z` paired a production
PostgreSQL snapshot with R2 identities for JCL's registered private-media
references. The isolated PostgreSQL restore contained 48,148 loan rows
across all Workspaces and 169 forced-RLS tables. A restricted reader saw
zero loan rows without Workspace context and recovered all 13,083 media
references in the JCL pilot scope. All archive members matched the cold
restored files, and all 987 saved document hashes matched. The protected
receipt ties the database dump, media archive and verified file inventory
to the same checkpoint. JCL resumed edits after checkpoint capture.
The same isolated database refreshed the app-side register inventory across
JCL, JSK and Lakshmi. It checked 38,368 issued tickets in eight registers.
JCL LINODE-11 remained clear, and seven registers were flagged for paper
reconciliation. JSK LINODE-2 had two tickets outside its configured format
at the checkpoint.
The actual conversion preflight passed only for JCL LINODE-11. A
rolled-back conversion on the isolated restore mapped all 872 numeric
identities, preserved every issued reference and date, and retained the
same next ticket suggestion. The seven other preflights refused conversion.

A restricted read-only comparison on the same restore ran the merged current
resolver and the dated policy readers for all eight active registers in JCL,
JSK and Lakshmi as of 2 December. The effective policy fields and configured
monthly rates matched in every register. None had a current settings row
at Workspace, licence or register level, and neither path found a bronze
rate. All eight still relied on the dated fallback at that checkpoint.
The conversion rehearsal exposed a nullable Workspace tenure that the save
path treated as a missing field. With the fix, all seven JCL scopes saved
with exact parity across four registers and the transaction rolled back.
The setup form now distinguishes an explicit blank tenure from inheriting
the parent tenure. All four JSK scopes then saved with exact parity across
two registers, and the transaction rolled back. Lakshmi's expired trial
correctly denied the initial save. After replaying the approved access
extension on the isolated copy, all four Lakshmi scopes preserved exact
parity across two registers. The access replay and settings saves rolled
back. No live lending settings changed. The focused Django regression
passed on a freshly migrated PostgreSQL database. It verified explicit
unset register tenure, restoring inheritance and preserving previously
saved agreement terms.

## Consolidation candidate acceptance (1 December 2026)

The roadmap now records the candidate evidence and remaining acceptance for
lending, reporting, recovery, repository cleanup and integration.
The Monitoring architecture reference now owns the live and saved read map,
including accepted balances, retained continuations and invalidation.
At `f906cc7b`, both Chromium layout suites passed on the isolated test
database for ordinary and imported detail pages. Current-state counter
journeys then passed in desktop and mobile Chromium at `181612a7`, covering
entry, payment and release on the isolated test database.
The integrated boundary run found an onboarding worked example still reading
older setup row fields. It now uses resolved terms and the saved monthly rate.
All 20 onboarding business-journey tests passed after the fix.
The integrated Workspace isolation, onboarding and commercial access rerun
passed all 154 tests at `c318aff5`.
GitHub `main` was verified at `8ed35099`. The consolidation candidate
`d6bd42ff` has 78 commits after local `main` at `26d75854`. That local base
contains five unpublished backup and recovery commits. Review those changes
as a separate operational batch before opening the consolidation PR.
The isolated review commit `93ac12a6` is based on GitHub `main` and matches
the tested application and template tree. Ruff and Black passed on the review
scope, and CI selection calls for all eight database jobs. Publishing the
review branch awaits explicit authorization.
An archive of the exact review commit passed 3,458 documentation link checks,
verification of 30 preserved originals and their reading copies, and two
archive evidence checks.
The matching application tree passed 65 Rates and Monitoring valuation tests.
Local CI planning verified 3,359 Loans tests across three shards. Hosted
execution of the selected jobs remains pending.
Local shard 1 exposed two readiness fixtures with incomplete dated-policy
rows. Both fixtures now supply complete terms, and all ten rate readiness
tests passed on the working branch.
Shard 2 also found a legacy economics fixture missing the saved policy
fields. The fixture now uses complete workspace defaults and its valuation
test passed independently without a database.
The three local Loans shards ran 3,359 tests. PostgreSQL exhausted disk
space during their concurrent run, causing write and cleanup errors.
A serial rerun passed 24 of the 26 affected tests. The two remaining
errors were the valuation fixture corrected above and a duplicate ID
in a historical migration rehearsal. The rehearsal helper now resets
sequences after copying fixtures with their original IDs. Both risk-evidence
upgrade tests passed with this fix, covering rejection of invalid links and
preservation of populated history. All 26 affected tests now have passing
evidence across the serial and focused reruns.
With issuance disabled, the legacy detail URL still opens accepted current
loans and their payment action works. The rendered detail omits the legacy
notice link, and the direct notice route returns 404. Both focused tests passed.
The 15-test notice compatibility run passed. It covered legacy scheduled
delivery, Workspace-wide suppression of customer notices when issuance is
enabled, and suppression on accepted current loans when issuance is disabled.
The review footprint compares both bases against `0474d2b9`. Loans rollout
references fell from 25 source files to 22. Application and template
lines grew overall, and Python dependency manifests have no changes.
The synthetic monthly report reconciled 5,000 accepted balances in 0.743 s
and 24 queries at `42ba0367`. A concurrent 10,000-loan retained-history run
reconciled in 45.985 s and missed the 30 s gate. On `1a0a7366`, the isolated
repeat passed in 13.640 s and 126 queries after stopping stale formatter
processes. These measurements cover the selector and exclude fixture setup.

## Correction service boundaries (1 December 2026)

The roadmap records the current writers for position and collateral changes,
receipt voids, release reversals and issuance cancellations. It also identifies
the retained settlement reader used for older report and export evidence.
All 36 current and retained settlement correction tests passed. Release and
renewal report queries load linked source events before restating evidence.

## Current lending defaults (1 December 2026)

Entry, origination calculations, rate readiness and register setup use one
check for a complete resolved current policy. This includes the entry layout
and first-loan readiness checklist. Earlier-date terms use their dated reader.
At `ad4a813e`, 46 lending setup, concurrency, rate and origination tests passed.
Five current settings and pilot tests passed with the remaining callers unified.
Ordinary calculations consume the validated current terms directly. The
dated policy reference remains available for unconverted scopes.
At `9e94178a`, Black passed across 91 changed Python files, Ruff passed,
and the migration dry run found no pending model changes.
The `2831157c` candidate passed 116 combined current-state origination,
lending defaults, readiness, chronology and Business Data tests. Four local
recovery-pair verifier tests also passed. A production-shaped matched recovery
drill remains an open acceptance item.

## Register sequence reads (1 December 2026)

Register display and new-loan availability use the same pawn-ticket sequence
lookup and reuse prefetched sequences when present. Eight chronology and
numeric-ticket workbook tests passed with this change.
The chronology reader loads a configured pawn sequence and its register together
and still distinguishes a missing register from an unconfigured range.
At `c62c2c55`, 13 numbering tests passed across chronology, issuance, release,
range setup, retained-ticket preflight, date correction and renewal. The
production register reconciliation still requires the paper records.

## Loan reporting reads (1 December 2026)

Borrower statements reuse the Workspace report loan query and its related
evidence preloads, with the existing borrower filter and statement ordering.
Statements build the shared portfolio rows and dated transactions directly.
Report-only reconciliation and settlement rollups run in the full report path.
Borrower statements skip the full report's accrual, release and renewal preloads.
Borrower statements use accepted current balances from their position date and
show unavailable totals when any loan lacks a usable balance for the date.
The report row and evidence disclosures share one dated transaction completeness
read per loan.
Daily activity and its exports use the cash daybook for Workspaces with
accepted current balances even when new issuance is disabled.
Portfolio report rows preload the accepted balance and suppress legacy notice
links for current loans, matching the direct route guard.
Monitoring communication readiness applies the same notice retirement rule
before offering channels or preparing a borrower message.
Current loans keep legacy digital borrower notices retired when issuance is
disabled. The notice routes, service and scheduled dispatch respect that boundary.
Auction initiation also uses the shared notice guard for optional courtesy
messages, so a retired channel cannot interrupt statutory auction preparation.
The borrower-statement, opening-event, continuation, transaction review and
report export run passed 118 tests at `b87787e2`.
The combined current-state origination, reporting, Monitoring and notice run
passed 140 tests from `f9472633`. Three auction journeys passed separately with
the courtesy-notice change at `8c8b52a9`.
CI's Black formatter was applied to 21 changed Python files. A separate
syntax-tree comparison verified that formatting preserved each file's code.
The current documentation links, archives and repository hygiene checks passed.
At `8662837f`, 122 candidate application tests passed across current settings,
origination, owner reports, exports, notices and Monitoring. Dependency pins,
36 CI-tooling tests and the Django migration dry run also passed locally.
The supported-app import boundary check passed across 1,471 tracked Python
files, with four checker tests passing. The roadmap records the remaining
issuance-switch dependency in Business Data and historical import routes.
Workspaces with accepted current loans now keep Business Data access and
read-only legacy imports when issuance is disabled. The workbook feature
switch and Workspace access checks still apply.
Workspace and Loans setup navigation use the same workbook access condition.
The switch-disabled workbook test verified that the worker rejects a restore
into an occupied Workspace and preserves its existing loan.
All 38 Business Data tests passed at `053daca3`. Black passed across all 89
changed Python files against cached `origin/main` with the local cache bypassed.
The roadmap records comparable Git tree counts for the baseline and reporting
checkpoint, including the remaining 25 Loans rollout-switch references by file.
The roadmap distinguishes switch-controlled issuance, closing presentation,
daily reporting and borrower notices from record-selected current servicing.
The switch-disabled HTTP rehearsal verified the direct new-loan route is gated,
the existing loan redirects to current servicing, and payment posts against the
accepted balance and advances its revision.
Combined closing selects current settlement review for an all-current loan
selection even with issuance disabled. It validates the settlement date and
keeps the existing handover confirmation for that Workspace mode.
The switch-disabled posting rehearsal confirmed that a mixed selection still
requires a purpose, missing handover confirmation prevents posting, and a
confirmed retry preserves exactly two releases and their zero balances.

## Monitoring after current-state writes (1 December 2026)

Payments, renewal, auction, correction and issuance cancellation invalidate
the affected loan through the monitoring scheduler. The existing Workspace
filter, transaction fence and workflow messages still apply.
Legacy agreement, collateral and checkpoint corrections, reappraisal and
transaction review now use that same per-loan entry point.
Live rate impact and saved assessment share the rule for which held
collateral the monitoring policy permits.
The batch quote read and single-commodity valuation lookup share the same
tie-break order for competing quotes.
Removed unused Monitoring portfolio date bounds that queried legacy repayment
schedules. The assessment reads maturity and overdue inputs from the current
loan position, which also resolves retained schedule-based agreements.
Repayment schedules, current position, auction handovers and retained opening
and terminal admissions use the existing `monthly_contract.add_calendar_months`
rule for anniversaries measured from the original date.
The monitoring and risk suite passed 203 tests from `5aee2af4`. A separate
fresh-database run started at `6a21862d` passed 192 tests covering dashboard
health, Monitoring work views, owner reports, auction handovers and historical
admissions. The eight repayment-schedule tests passed with the existing calendar
helper at `bbd5ba6d`.

## Borrower balance reads (1 December 2026)

Origination checks accepted current positions before fetching legacy servicing
evidence. A borrower with only accepted current balances no longer triggers
a loan-event query.
Workspace dashboard debt totals now use the same batched recorded-balance
reader as portfolio reports. An unavailable balance suppresses the totals.
Borrower history also treats an unavailable accepted position as final for that
read. It skips the legacy fallback and leaves the outstanding total unknown.
Legacy borrower history and origination guidance share the servicing check
for an established financial origin. History reads the balance directly,
without calculating the monthly report breakdown.

## Settlement interest review (1 December 2026)

Current renewal and release share the check for additional interest after a
saved calculation position. Each retains its existing confirmation message.
Payment recognition and estimates still use the managed-interest projector.

## Collateral principal limit (1 December 2026)

Origination, appraisal guidance, LTV exception review, partial release and
legacy renewal share the same collateral principal ceiling calculation. Each
caller supplies its existing ratio and currency precision.
Origination, appraisal, live and saved monitoring, and partial release share
the pure metal value calculation. Partial release retains half-up rounding.
Quote selection and rounding precision remain specific to each caller.
Origination, monitoring and partial release share valuation-basis selection.
Each workflow still checks its own required evidence and reports its own blockers.
Saved assessment, live rate impact and partial release use the same unrounded
LTV ratio. A missing or non-positive collateral value leaves the ratio unknown.

## Register chronology preflight (1 December 2026)

The read-only `check_pawn_series_chronology --workspace-id ID --by-series`
preflight groups existing number and date exception counts by register without
including individual loan identities. It includes active and chronological
sequence status, empty configured registers and mismatched numeric identities.
The PostgreSQL management-command regression verifies the aggregate output
and the existing no-write contract. Paper-book reconciliation remains
necessary before switching a flagged register.
The domain ticket formatter and parser now serve issuance, previews,
chronology review, and workbook validation with the same minimum-padding rule.
The operations console reads chronological availability from issued tickets
and distinguishes earlier gaps from a fully exhausted register.
Chronological tickets are excluded from legacy reservation choices. The
reservation service rejects both new reviews and previously signed reviews
for a register after its numbering mode changes.
Licence setup hides the legacy paper-register reservation shortcut for
chronological registers based on the saved numbering mode.
The unused skipped-number writer was removed. Legacy registers still respect
saved skips in suggestions and admission. Chronological registers ignore the
retained starting boundary when generating earlier-ticket guidance.

## Current lending settings resolution (1 December 2026)

Converted settings scopes bypass dated economic policy and metal rate queries.
Mixed scope chains still read dated defaults for each unconverted scope. The
existing inheritance and saved-agreement regression also checks that a fully
converted chain skips both dated tables and retains an explicit zero rate.
Current settings coerce their own inputs and validate the effective calculation
rules directly against the shared policy contract. The dated models still
serve unconverted scopes and callers that expect a dated-policy-shaped result.
Setup completeness and current direct-entry suggestions consume resolved
settings values. Direct entry reads tenure, valuation method, upfront periods
and monthly rates from those values. Earlier-date suggestions use dated rules.
The current register summary uses the same resolved terms and rates. It keeps
the dated provenance label for registers whose settings have yet to be converted.
The origination price preflight displays the resolved valuation method and
monthly rates directly, with the existing dated lookup for earlier agreements.
The dated metal-rate resolver is now limited to dated records. Current reads
use the settings resolver, including when it falls back for unconverted scopes.
Tenure prefill and appraisal guidance also read resolved terms, and the dated
economic-policy resolver now serves dated queries only.
Origination economics uses resolved monthly rates directly. Its optional dated
rate references preserve the provenance of inherited legacy rates and leave
current-settings rates without dated IDs.
Current origination and renewal use resolved calculation terms without
constructing a dated economic policy. Dated origination retains its original
policy reference and the current review signatures keep their existing inputs.

## Architectural consolidation baseline (1 December 2026)

Committed the previously unfinished operational status record at `26d75854`
after both documentation checks passed, then opened
`work/architectural-consolidation-20261201` as the single task branch. A fresh
fetch showed the checkpoint five commits ahead of `origin/main` at `8ed35099`
and no remote commits missing. The five preserved stashes, compatible recovery
worktree and unique historical branches remain untouched.

The active simplification roadmap now contains the dependency-led baseline,
canonical operation map and implementation sequence. Current-state services
are the accepted ordinary writers, but the default-off rollout switch still
branches through 25 non-test Loans modules. It remains a verified migration
dependency until supported Workspace and record cohorts are reconciled. The
tracked baseline is 1,368 documentation files, 881 Loans files, 469 non-test
and non-migration Loans Python files, 232 Loans templates and 137 Loans
migration modules. No application behavior or production state changed.

## Reuse of calculated collateral values (1 December 2026)

Saved monitoring reuses a usable calculated metal value on an accepted
current-state loan when its collateral, rate and policy evidence still
matches. A repayment or a new day can update the balance, overdue
classification and LTV without repeating the valuation. A changed pledge,
applicable price or policy, an elapsed evidence deadline, or expired
freshness sends the loan through ordinary valuation. Appraisal-dependent
loans retain their existing calculation path.

The local one-loan repeat-refresh measurement went from 51 to 43 SQL
queries and from 101.8 to 81.7 ms median. Regression checks covered LTV
and provenance parity, repayment, scheduled quote activation, changed
weight and stale rates. This is per-assessment evidence. A full-stack
Nanode rehearsal still needs to cover concurrent counter, report and
backup work. The existing worker and scheduling are retained.
See the [valuation reuse decision](adr/2026-12-01-reuse-calculated-monitoring-valuation.md).

## Live rate impact preview (1 December 2026)

Monitoring and Loan health now link to Live rate impact. It uses the
latest workspace buying prices and today's accepted balances, with
optional gold and silver trial prices. The comparison shows collateral
value and LTV by loan and filters loans moving to higher or lower
monitoring bands. It counts appraisal-based and unavailable loans
separately and does not write rates, snapshots or alerts. The existing
worker still maintains saved monitoring.

The implemented selector compared 5,000 synthetic active loans in five
queries with a warm local median of 0.414 seconds. This measurement
excludes page rendering and uses one calculated-valuation licence.
Local HTTP tests verified canonical LTV parity, threshold crossing,
case exclusions, read-only behavior and workspace access. The port 8017
browser check passed at phone width with HTMX and at desktop width with
JavaScript disabled.

## Live monitoring investigation (1 December 2026)

A disposable single-workspace benchmark uses 5,000 active current-state
loans with calculated gold valuation. One loan is created through normal
origination. The other rows copy its accepted balance, collateral and
starting assessment for load measurement. The first local run saved a new
quote and made all 5,000 snapshots due in 1.89 seconds. A read-only
projection over the same accepted balances and pledge weights took a warm
median of 0.63 seconds. A real principal payment on the seed loan took
0.14 seconds while the background refresh was starting. This measures
service operations on fictional data with a single collateral/policy
profile. It does not establish browser latency or support for appraisals.
The full Windows run saved all 5,000 assessments at the new value in
15 minutes 39 seconds with application CPU pacing. Its final harness
assertion confused principal with total exposure. The concurrent payment
left 499 principal and 10 interest, and a targeted rerun verified the
snapshot against the canonical total exposure.

On cached source d7292de3, with the application container capped at
0.35 CPU and 512 MiB and PostgreSQL in a separate disposable container,
the corresponding operations took 0.98 seconds to save and invalidate,
2.16 seconds for the warm median read-only projection, and 0.12 seconds
for the concurrent payment. The probe groups background work in passes
of 100 and measures calculation and persistence without the production
polling pauses. It saved all 5,000 assessments in 15 minutes 45 seconds
and verified their updated collateral value before hitting the same
principal-versus-exposure assertion. An independent query during the run
found the paid loan's saved exposure was 509, matching its accepted
499 principal and 10 interest. The corrected 40-loan verification passed.

The proposed live review uses the latest confirmed buying rate or a
user-entered scenario rate and today's accepted balances. It can calculate
collateral value and LTV in batches and show which covered loans cross
their monitoring thresholds without waiting for the saved assessments.
The worker remains responsible for durable assessments, risk transitions
and alerts. Keep separate counts for appraisal-based loans and loans with
insufficient usable inputs. Use the same custody, freshness, scope and
rounding rules as normal monitoring before exposing portfolio-wide results.

## Counter Home and pilot verification (30 November 2026)

Home now opens with borrower and loan search, New loan, Release pledge and
links to the due and overdue worklists. The full queues, business overview,
loan health and portfolio metrics load on selection. With 500 synthetic
active loans, the local median was 53 SQL queries and 58 ms for Home.
The previous owner and staff landing routes, including their deferred
sections, took 102 queries and 239 ms and 96 queries and 184 ms respectively.

The combined local regression check covered Form E, statutory notices,
directory actions, dashboard views, ticket printing and the mobile and
desktop payment-to-release journey with Form H. The dashboard browser
check passed on rerun after narrowing its locator to the Home worklists.
Port 8017 serves this working checkout and the isolated review database.
The restored Form E selection returned a valid PDF and portfolio navigation
and the borrower treemap passed desktop and phone checks.

For this candidate the isolated preview contains fictional loans and a JCL
workspace with no active loans. Populated isolated copies of JCL, JSK and
Lakshmi are still needed for workspace-specific verification. The pilot
review still needs an observed operator session, physical print and paper
reconciliation evidence, and a matched database and private-media restore.
See the [operator and recovery rehearsal records](plans/commercial-readiness.md#operator-rehearsal-record).

## Pawn product simplification (29 November 2026)

The [simplification roadmap](plans/pawn-product-simplification.md) is active.
The verified remote `main` is `4e90e0f1`. The local closeout and
bulk-release fix are retained at `5dbdf513` and `8d4116e1`. The first
statutory slice starts with the reports, books and external operating steps
that an owner can use today. The statutory guide links to both cash reports
and documents the existing surplus actions. Sixteen statutory-notice
regression tests passed on a freshly migrated disposable PostgreSQL database.

Form E source notes now distinguish confirmed net payout and deductions
from original principal, flag unconfirmed earlier cash and report net
renewal top-ups. Twenty-two PostgreSQL tests passed for the pledge book,
cross-report cash reconciliation, and saved reprint preservation.

Portfolio metrics is linked from Home and Collateral and loads only when
opened. It groups held pure weight by metal, uses accepted current-state
principal and matching pure grams for single-metal ratios, and groups
current monitoring assessments into clickable LTV bands. Licence and
series filters apply to both inventory and portfolio reads. The Collateral
list also shows held-weight subtotals across the current filtered results.
The Borrowers view loads a separate active-loan count by borrower on demand.
Its treemap sizes tiles by the number of active pawn loans and links to
the filtered loan directory. Licence and series filters apply to the chart
and its links. A list view presents the same borrowers.

The loan cash daybook provides period reconciliation for one selected
licence and date range, with advances, receipt allocations and renewal
cash separated in the screen and export. Tests verify missing amounts,
licence scope and business dates. Thirty-six focused PostgreSQL tests
passed.

Release detail now links staff to a matching recorded payment receipt or
points to earlier payments for a zero-cash handover. The statutory record
maps Form H particulars to the saved sources and flags open questions.
Twenty-two release and document tests passed, followed by four focused
checks including byte-identical reprinting of an earlier memo.

Form H now prints from loan, release, and bulk release details for completed
full redemptions. The supplied counter layout fills in supported payment
evidence. The release workflow offers Form H and linked payment receipts.
Earlier memo URLs still resolve for retained copies.
Twelve focused checks passed, with visual checks of filled and manual-completion
PDFs.

The Workspace toolbar shows current effective metal buying prices per gram and
the date of older quotes. Update prices opens daily entry and confirmation.
Rates links to the separate lending and monitoring settings for setup users.
Thirty focused checks passed. Chromium exercised price entry on desktop and
mobile, individual release and bulk release printing.

Loan detail now offers Preview loan ticket. Before first issue it renders the
assigned layout and paper as a marked preview. After issue it opens the
verified saved PDF. Ticket requests avoid loading the complete loan detail
and skip projection when a matching current-state issue already exists.
Sixteen focused checks and both desktop and mobile Chromium journeys passed.

The release preflight verified production source `141bf44b`, healthy backup
coverage, local HTTPS, forced RLS and approximately 12.1 GiB of usable disk
space. The backup pipeline now has one local selection step, based on retained
off-server coverage, with local expiry sizes reported. The proposed journal
cap is 512 MiB, with earlier required evidence subject to verified custody.
The release suite passed 108 checks on its first run. Seven owner journeys
passed on rerun after their assertions were updated for Form H and verified
that saved release memos remain readable. The preflight did not change the
production runtime or retention policy.
PR #65 reached full hosted verification at `1ffe2275`. The annual pricing
disclosure and collateral-focus test fixes passed locally. The loan-suite
follow-up also verified the Hindi monitoring labels and the bounded
pledge-book correction query. The first hosted run identified these changes
before any production switch.
The corrected candidate `d7292de3` passed hosted run `46405548558`. PR #65
merged at `5a5c2030` with the tested source tree. The primary checkout is on
`main`. The staged runtime passed verification on the production host and
owner-key recovery from off-server storage. The isolated production backup
upgraded to Loans `0133` and returned to `0131` with seven matching lending
fingerprints and 18 authenticated page checks across JCL, JSK and Lakshmi.
The first live attempt rolled back before reopening after an unnecessary
blanket grant failed on an existing historical table. Public traffic
returned to the prior source and schema. The retry used the verified
existing grants and deployed in 236 seconds. Production now serves
`d7292de3` with Loans `0133` and three matching readers. Before reopening,
all 18 authenticated routes and three retained PDF checks passed across
JCL, JSK and Lakshmi. Public HTTPS returned 200 after reopening.
Post-switch backup `20261130T114316Z` completed under the installed policy.
The timer is active, backup health is `OK`, and the read-only host check
verified 169 forced-RLS tables under the restricted runtime role. The
retention operator follow-up preserves incomplete-upload reporting and
passed 20 Linux tests. Applying that operator and archiving the current
journals for the proposed 512 MiB cap remain pending.
Production cleanup reclaimed approximately 331 MiB by removing two redundant
encrypted runtime downloads after full-byte verification against protected
off-server originals. The current and rollback images, database recovery
points, journal files and reader processes remain in place.

Current-state onboarding now has four setup stages. It puts lending
defaults and repayment type together, links directly to adding the first
numbering series, and puts ticket samples beside the first-loan action.
Lending defaults now return to guided setup after saving. All 31 checks
passed, including complete desktop and mobile Chromium first-loan journeys.

Lending defaults now put common rates, tenure, interest, valuation and
lending limits first. The form shows each saved effective value and its
source. Licence and register overrides can be cleared one field at a time.
Additional calculation settings appear under More lending defaults, with
slab and compounding fields shown for the relevant calculation method.
All 28 targeted PostgreSQL and Chromium checks passed, including the
individual override reset and the desktop and mobile first-loan journeys.

New loan defaults and existing loan monitoring now show the rules in effect
for the same selected scope. The summary distinguishes the lending LTV from
the monitoring warning levels and identifies where each value comes from.
Routine monitoring edits show valuation and warning settings first. Timing,
evidence age and version controls remain available under More monitoring
settings. Agreement history and versioned monitoring policy remain separate.
All 37 focused checks passed, along with both Chromium first-loan journeys,
which verified that the selected register carried across the two screens.

Current loan details now place the borrower link beside the loan number and
put the second reminder under More loan actions. The Workspace design system
starts with the shared record heading, existing theme and form components, and
one HTMX search feedback component used by the Loans and Borrowers directories.
See the [Django and HTMX component conventions](implementation/htmx-template-fragments.md).
Nine Django checks, five JavaScript checks, and both desktop and mobile
loan-to-release journeys passed locally.

Loan setup now has direct links to loan fees and monitoring settings.
Guided setup opens the same fee screen. It shows saved fees and supports
revising a dated fee through the existing writer. Historical terms, fee
resolution and legacy setup remain available for their existing callers.
The 70-test run passed, including both first-loan Chromium journeys. Six
final checks passed for the dated fee revision, setup routes and history.

Current loan detail links to payment correction, release records and change
history. Payment correction now opens a balance review before the existing
void action. Confirmation returns to the receipt and offers the applicable
next step for recording the correct payment or checking interest.
Nine targeted checks passed, including stale-review rejection, receipt
retention, cash reconciliation and a mobile Chromium correction through
replacement payment and release.

Owners can correct a current-state release entered by mistake when no
payment was received at release and the items never left custody. The
review restores the prior accepted balance and custody, preserves earlier
payments, and marks only the linked false receipt void. Migration `0132`
allows a guarded reversal without a legacy financial event. The original
release, issued memo and batch records remain available.
Twenty-eight PostgreSQL and Chromium checks passed. A final mixed-batch
case verified that its other member stayed closed, and migration drift
checks passed.

Loan details now offer cancellation of an unchanged current-state issuance
that was entered by mistake. The operator confirms no payout and no pledge
acceptance. The ticket stays reserved, accepted debt is cleared, and the
original issued ticket can still be opened. Migration `0133` protects the
linked cancellation audit used by the daybook and pledge book.
The mobile review passed. Thirty-eight final checks passed for
cancellation, retained tickets and workbook operations. Migration drift
checks passed.

The integrated correction review now checks loan-date changes against
recorded payout, payment and release dates. Loan corrections that affect
printed facts get a fresh ticket copy. Documents & history opens the
earlier issued artifacts, and cash reports retain the original payout date.
Twenty integrated PostgreSQL and Chromium checks passed. A final PDF
check verified the corrected date in the rendered ticket.

The first counter usability sample ran at 390 and 1440 pixels. Payment
errors now open in the payment form with the entered values intact, and
the focused summary links to the field that needs editing. Seven checks
passed, including keyboard recovery through payment, correction and release
in both viewports. The roadmap records the observed control actions and
the scope of the browser evidence.

The exact-ticket search is now preserved through payoff and ordinary
release. Staff land on the release memo and any matched settlement receipt
after saving. A fresh handover after a mistaken-release correction can issue
a new release number. Repeating the same handover keeps one release.
Twenty-one PostgreSQL checks and both Chromium journeys passed. Browser
checks verified keyboard focus on the completion panel, the released
ticket's receipt and return to the filtered loan list.

New Loan distinguishes the earlier issue date, original payout deductions
and accepted balance for servicing. A saved bulk release exposes each
memo and verified current-state settlement receipt on the corresponding
loan row. Historical cash reporting continues to flag unconfirmed net
payouts. Twelve PostgreSQL checks and both desktop and mobile Chromium
journeys passed, including matched receipt PDFs and a mixed-batch
correction.

New Loan can record the cash actually handed over on an earlier issue
date when the payout reconciles to original principal and both deductions.
The existing protected origination record supplies the daybook and pledge
book. Blank payouts remain unconfirmed.
Nineteen PostgreSQL checks passed for the payout, daybook, PDF and
adjacent servicing paths.

The five-sheet workbook now preserves the confirmed original payout
date, principal, both deductions and net cash. Restore validates the
whole payout before writing and preserves it separately from corrected
loan terms. All 53 workbook and cash-reader checks passed, including
older header layouts and the restored daybook.

The retained pilot copy passed chronological numbering preflight only for
JCL LINODE-11. Seven other active registers need paper date reconciliation.
One JSK register also has a ticket outside its configured format, and its
frozen active agreements include two interest conventions. The roadmap
records per-register findings. Eleven focused checks and the Chromium
conversion and reprint rehearsal passed.

Today's lending readiness and payout calculations now reuse one
resolved set of calculation rules and metal rates. The retained-copy
comparison matched eight dated policies and sixteen metal rate records.
The focused regression retained a saved started-weeks agreement after
switching new loans to full month.
Flexible bullet was the only available new-loan product in the three
retained Workspaces, and 4,544 active loans still referenced a legacy
product version. All 52 focused checks and both Chromium journeys passed.

The portfolio summary and grouped and owner detail reports now share
the recorded-balance reader. Accepted current balances bypass legacy
event loading, while dated retained records keep their reporting scope.
The regression run also exposed a missing Workspace on two legacy
release-reversal writers. Both now use the original release's Workspace
when recording their compensation row. All 91 release and monitoring
checks passed on the follow-up.

Monitoring detail, portfolio and scheduling now agree on freshness when
saved valuation deadlines are malformed or omit a timezone. The worker
can refresh the affected assessment. Five restricted-role refreshes used
the same query counts before and after the change. All 47 targeted
monitoring and dashboard checks passed.

Business Data now uses the recorded-position reader for active legacy loans
with shadow balances. After a mistaken release is undone, workbook rows
show the accepted balance and current custody without restoring the void
handover. The earlier memo and release history remain in full recovery.
All 112 focused PostgreSQL checks passed across workbook export and restore,
origination and servicing, portfolio reports and Monitoring.

The repository cleanup refreshed the tracked inventory and made the
documentation index and active roadmap the entry points for current work.
Three unused pre-baseline backfills and an unlinked Girvi printing
overview were retired. Existing SQL guards and migration files are intact.
All 45 focused PostgreSQL tests passed on a fresh database. The current
documentation link scan, archive integrity and import boundaries passed.

Older import reviews now display saved evidence without controls that
the current-state Business Data rollout blocks. Retained source exports
and the existing compatibility import paths remain available. All 60
focused PostgreSQL checks passed.

Series setup now offers a read-only check for older registers in
current-state Workspaces. It shows adjacent ticket date conflicts with
links to both loans, or suggests the next numeric ticket where the
existing conversion preflight passes. All 13 focused numbering, setup
and migration tests passed.

Register setup now pages through every date and format exception. The
read-only JCL LINODE-4 copy returned all 87 issues across three pages.
The three focused PostgreSQL checks passed, including an authenticated
request for the second page of a synthetic register.

An owner opening a ticket from register review can return to the same
review page from loan detail after using a supported correction.
All seven focused navigation and correction checks passed.

Milestone H is underway. Exact committed source `f287c4a8` passed seven
Chromium journeys and one workbook round trip. The retained three-Workspace
clone migrated from Loans `0129` through `0133`. Restricted reads matched
47,862 retained loan identities and matched custody, release and issued
document fingerprints. All 60 sampled active balances were available.

The same candidate passed independent recovery from a fictional database
dump and matching private media. The restricted runtime matched 12 loan
records and their saved correction evidence, nine issued PDFs and four
statutory files after restore. A matching production-shaped media rehearsal
remains open.

The owner calculation review now includes the printed follow-up from the
fictional counter journey. The desktop Chromium check passed and captured
the voided, replacement and settlement receipts. The locally available
post-switch recovery archives cover the database and runtime. The
matching production-shaped private-media archive remains unverified locally.

New release memos show local handover time. Earlier issued copies still
reprint from their saved artifact, and paper records with an unknown
handover time retain the date-only explanation.

The milestone H roadmap now compares the candidate with the original
eleven-area audit. The evidence supports a supervised owner rehearsal.
Paid-pilot acceptance still needs observed operation, physical printing,
qualified statutory review and matched backup recovery and rollback.

Local commercial checks covered trial access, expiry, payments, renewal
and recovery with fictional provider responses. The 221-case run exposed
seven account errors due to a missing test role. After the fixture fix,
all ten account tests passed on both databases and both offline Chromium
walkthroughs passed. Pilot provider configuration remains to be verified.

Fixed release-memo recovery reuses the document projection prepared by
the download view. All 63 focused checks passed, including the audited
fixed recovery path, a byte-identical issued reprint and desktop Chromium
counter servicing through release.

The local monthly statement reconciled the 5,000-active-loan and
10,000-historical-loan fixtures. One historical run exceeded the
30-second test limit. The existing query is retained after a slower
rewrite. The roadmap records the timing range and remaining investigation.

Monthly balances now use the prepared evidence once per loan and skip
loading borrower details for that part of the statement. The restricted
10,000-loan comparison produced the same statement and warnings in
21.15 and 20.71 seconds. Larger mixed workloads remain open.

The fictional pre-reopen rehearsal passed with predecessor `141bf44b`
and candidate `a1233fda`. Restricted reads matched selected loan
records, two issued PDFs and four statutory files before the upgrade,
after Loans `0133`, and after returning to the Loans `0131` recovery
point. Production-shaped paired recovery remains open.

Three completed origination plans now point to the current pawn guides
and their original Git delivery records. The unreferenced DEA-era
auction guide was retired. Frozen archive links to the three retained
page addresses still resolve.

All 83 local counter and concurrency checks passed. They covered
mixed-metal terms, historical and ordinary entry, renewal, corrections,
redemption, auction, and cash reconciliation. The new payment race
asserts one receipt, one audit row and one accepted balance revision
when two submissions compete for the same revision.

The exact `52f63451` source is available on local port 8016 for owner
review. Its separate database and media copy use Loans `0133`. The
original owner-review environment on port 8015 remains available.

The disposable mixed monitoring benchmark now creates correctly dated
quote evidence and attaches each copied snapshot to its own loan.
The 2,000-active-loan wave refreshed both Workspaces by 368.75 seconds,
with no worker or foreground errors. List and summary reads took 1.22
seconds at the 95th percentile across 58 samples.

The roadmap links the owner print and workflow review to the live
loopback preview and the fictional ₹400 settlement sample. It records
what to verify on the physical print and where the register, statutory
and paired recovery reviews are tracked.

The integrated browser and workbook follow-up passed ten Chromium
journeys and one workbook round trip across two runs. The mobile
appraisal test now explicitly opens current-state New Loan and verifies
rate autofill, manual override and missing-quote behavior. Migration
drift and pending migration checks passed.

The verified GitHub main tip is `4e90e0f1`. The active-work index
identifies the primary development checkout, retained recovery checkout
and local-only closeout and bulk-release checkpoints. Its inventory
accounts for 49 local branches and five stashes.

A reusable local verifier now checks a recovery pair against its protected
receipt and database reference inventory. It passed on the retained
fictional restore, matching all seven media objects and six recorded
hashes. The production-shaped checkpoint still needs matching media.

The candidate passed the local integration quality gate against GitHub
main `4e90e0f1`. Black reformatted 47 files in `e468002d`, and their
Python syntax trees matched exactly. The documentation and ten counter
and directory JavaScript checks also passed.

[Draft PR #65](https://github.com/rajeshr188/rokkad/pull/65) publishes
candidate `c21bd503` for hosted verification. GitHub Actions stopped
before executing its jobs because of an account payment or spending-limit
restriction. Owner review and production-shaped paired recovery remain open.

The published draft head `c21bd503` passed 219 local workbook, history
and restore checks on isolated PostgreSQL. The run covered retained
media, custody, payment allocation and rollback on tampering.

The published draft and production predecessor resolved identical ticket
layouts and paper profiles on all eight retained registers. Stored
references and hashes matched across 1,404 issued-document records.
All 54 focused print and rendering tests passed. Physical print review
remains open.

An old New Loan link with an unavailable series now opens the form and
asks staff to choose a running series. Valid links still prefill the
series. Restricted, read-only checks passed on 33 lending and reporting
pages across the retained JCL, JSK and Lakshmi copy.

The restricted recovery inventory found 12,927 distinct JCL media
references, 5,894 for JSK and 12,949 for Lakshmi. Saved document hashes
cover 869, 533 and two objects respectively. The roadmap records how to
verify the rest against the selected checkpoint.

Draft `0553bba0` passed 67 focused checks for notices, auction handover,
recorded auctions, owner reports and top-up. Nine further checks passed
for exceptional redemption, surplus handling and Form E. Eighteen authenticated
directory requests successfully opened active and closed records across
the retained Workspaces. JCL's first active request took 1.72 seconds
on repeat. The earlier 13.30-second first request was not reproduced.
GitHub Actions still cannot start jobs on this revision.

The current glossary now defines pawn-lending terms. Five retired or
superseded domain guides point to the maintained documentation. The
existing addresses still work, and the full prior text is preserved at
`4e90e0f1`.

New Loan no longer performs an unused register lookup in its presentation
layer. A restricted comparison across JCL, JSK and Lakshmi saved one query
per ordinary request and confirmed the same behavior for valid and
unavailable register links.

New Loan now reuses resolved current defaults for readiness and
selected-register guidance. Prefilled-register requests saved 25 queries
in JCL, JSK and Lakshmi. The guidance values matched the previous read,
and earlier dates use the same dated policies.

New Loan shows its date directly and uses a labelled trash icon to remove
collateral. The mobile top bar shows the menu icon, app icon and Workspace
switcher labelled with the active Workspace. The menu opens Workspace
navigation. A separate top-bar control opens account, language and
appearance settings.
Loan and release details share the navigation row above the record heading.
Release links preserve the list filters when browsing by release date.
The Loans directory adds a Performance filter for Overdue and
Non-performing. Overdue follows the collection queue. Non-performing
uses current assessments to check Substandard status or collateral
coverage against outstanding principal and accrued interest.
The active loan's Collateral tab reuses the New Loan camera and preview
when adding a photograph. Saving returns to the item in the gallery.
The floating Quick actions menu opens ordinary borrower, loan and release
workflows. With a borrower in context it can prefill New Loan or open the
contact and address forms. Each loan row offers its available actions.
The loan list offers a Tamil second-reminder print preview for selected
active loans across all filters. It uses each loan's licence and saved
borrower details and prints one letter per loan. JCL can choose a full
template or data-only Letter output for preprinted stationery. The PDF
layout is separate from the statutory auction notice workflow.
Staff can also open the second reminder directly from a loan row's Actions
menu or beside Print loan ticket on the current loan detail page.

Draft PR #65 includes these changes at `6f919721` and preserves explicit
blank register selections at `423ef14c`. The updated commit passed 33
authenticated page checks, 60 sampled balance reads and an ordinary
second-reminder preview on the restricted read-only JCL, JSK and Lakshmi
copies. The stationery option appeared only in JCL. GitHub Actions run
`46234133128` stopped before executing checks because of the account
payment or spending-limit restriction.

CI cost is a release priority. Run development checks locally and publish one
reviewed revision for hosted verification. The local workflow change skips
runner jobs on draft pull requests and starts checks when marked ready.

The redesigned landing page at local commit `f9bff838` describes the current register workflow,
including loan entry, payments, collateral release, earlier loan entry
and portfolio follow-up. The trial and pricing links use the existing
availability settings. The 8017 review app passed viewport checks at
360, 390 and 1440 pixels, including dark mode at 360 pixels.

On 30 November the local Chromium rerun passed the landing, borrower,
rates and notifications checks and the legacy lending journey. Desktop
covered separate approval and payout. Mobile covered combined payout.
Both repaid and released the loans and matched repeat exports of the
ticket, payment receipt and release memo byte for byte.

After the owner reviewed the local candidate, the loan list grouped the
borrower, principal, date and collateral. The loan number identifies the
register. Active rows show LTV from a usable current monitoring assessment.
The current loan overview lets staff add a missing phone, default address
or photo directly to the borrower record. The shortcuts use existing
Party validation and respect Workspace permissions and write access.

## Bulk release follow-up (28 November 2026)

Batch detail offers staff **Start another bulk release** after completion.
The paper receipt correction link appears only for eligible historical
receipt evidence. Older bookmarks to the correction page for current-state
batches show that the batch is unavailable for that kind of correction.
Ordinary bulk release still opens the saved batch and its individual receipts.
All 41 focused PostgreSQL tests passed, including completion, retry, the
shortcut, unsupported correction URLs and historical receipt reconciliation.

## Pawn MVP closeout (28 November 2026)

The owner accepted the MVP after reviewing JCL. PR #64 merged the Phase 10
cleanup at `4e90e0f1` from tested release source `141bf44b`. Production
runs that source with Loans migration `0131`. JCL, JSK and Lakshmi passed
18 authenticated, read-only route checks after the switch. All eight ticket
profiles matched the previous release, and one issued PDF per Workspace
matched byte for byte.

The off-server post-switch backup `20261128T121915Z` restored 48,015 loan
records in isolation. The workstation recovery verified decryption, the
dump and the configuration fingerprints, and loaded the exact runtime.
The standard backup cycle completed at backup `20261128T122916Z`. Its
timer remained active, backup health reported `OK`, and live release
preflight passed.
The [roadmap](rokkad-mvp-unified-goal.md#phase-10--thorough-post-acceptance-cleanup)
records the tests, retained compatibility and deferred work.

The [commercial readiness plan](plans/commercial-readiness.md) records the
owner's product direction, initial source assessment and pilot acceptance
gates. The local baseline at `50052d21` passed 33 targeted numbering and
origination tests on disposable PostgreSQL 16. Five additional local cases
passed for current-state concurrency, retry, exhaustion, paper cutoff and
counter reconciliation. Release candidate verification remains open.

The local integration candidate `b6b5201f` combines readiness checkpoint
`3e35ba11` with refreshed main `0db72152`. It is retained on local branch
`work/commercial-readiness-20261126`. The synthetic PostgreSQL 16 run covers numbering, origination,
payments, Business Data and loan RLS. Results are pending. No production
release or pilot enrollment has been authorized.

On `b6b5201f`, backup-tooling unit discovery ran 49 cases with 6 skipped
and no failures. This verifies script behavior for the executed cases.
Synthetic database and attachment restoration remains open.

## Production storage and sizing, 26 November

Removed seven old production release image archives after matching their size
and SHA-256 to retained workstation copies and release manifests. Reclaimed
1.33 GiB. Production returned HTTP 200 and the backup status check reported OK.
The root filesystem still used 48.65 GiB, with 25.52 GiB available. R2 recovery
objects were retained. The 2 GB / 50 GB tier remains pending a disk inventory
that fits with deployment and backup reserve, and a representative workload and
restore rehearsal on one vCPU and 2 GB RAM.

The R2 retention dry run kept all 34 completed operational backups and verified
the latest encrypted backup by downloading and hashing it. One incomplete
operational upload (372 MB) has no matching completed backup for the same dump.
The bucket held 36.63 GB, including 25.55 GB of release recovery objects.
The server disk audit attributed 25.46 GiB to containerd, 3.39 GiB to Docker's
separate directory, 14.34 GiB to deployment files and 1.57 GiB to system logs.

The follow-up removed 30,293 October staging media files after matching each
file to the retained checkpoint by SHA-256 and checking container mounts.
It reclaimed another 0.95 GiB. The root filesystem used about 47.71 GiB
afterward. Database dumps, the media checkpoint and historical Docker images
were retained. Four workstation archives loaded with different Docker image IDs
than the production copies. The standard backup job restored applied retention
evidence after the R2 dry run replaced it. Backup health reported OK, with 35
completed remote points retained and one local copy expired under policy.

The cost target is the $12 Shared CPU tier. A side-by-side restore rehearsal
is preferred to shrinking production in place. The server still uses 47.71
GiB. Six image IDs are referenced by running or stopped containers, with 120
other images awaiting recovery review. The five Docker volumes mounted by
running containers total about 2.20 GiB. That volume total excludes bind mounts,
release images, backups, and OS overhead and does not establish the target size.
Rehearse a fresh install with the production runtime and restored database and
media, with public traffic and outbound jobs isolated. Require at least 8 GiB
available during backup and deployment, successful restore and overlapping
workload checks, and a write-pause and traffic rollback plan before cutover.

Provisioned the 2 GB, one-vCPU rehearsal instance and installed Docker and
Compose. Transferred a 383,026,977-byte production snapshot over SSH, verified
its SHA-256 on arrival, and completed a logical PostgreSQL 16 restore in a
container with networking disabled. The host had 40 GiB available afterward.
The first restore omitted original ownership and grants. Media, role and grant
parity, application workflows, overlapping jobs, and cutover remain pending.

Restored the same snapshot into a second isolated database with object owners
and grants enabled. PostgreSQL reported 168 tables with forced RLS. The exact
production image connected as the non-superuser, non-bypass runtime role and
returned HTTP 200 over isolated loopback after collecting static assets. The host
had 37 GiB available and 47 MiB swap in use at that point. Production R2 media
inventory was 31,838 objects totaling 1,204,373,391 bytes. Media was inventoried
and verified on a 12-file sample. The rehearsal application opened three files
each from borrower photos, collateral photos, loan documents, and legacy imports
using private local storage. Production R2 media and credentials stayed in place.
Authenticated reads of New Loan, current loan detail, Renewal, and Close /
Release returned HTTP 200 for JCL, JSK, and Lakshmi during a short overlapping
database dump and worker exercise. Monitoring completed 20 assessments with
zero errors. A separate rehearsal dump was readable by pg_restore. Sampled
available RAM bottomed at 841 MiB and disk had 37 GiB available before the final
dump. The first JCL New Loan render took 13.2 seconds during contention.
Lakshmi returned a PDF, while the sampled JCL and JSK tickets returned HTTP 409
unavailable. Write workflows, ticket parity, queued report completion, and
sustained workload performance remain pending before cutover.

## Current-state Loan Setup consolidation

Loan Setup shows today's effective terms and policy sources by register,
including customer interest, valuation inputs, fees and the next available
ticket preview. Missing numbering or pricing is shown alongside the affected
register. Market-based current-state entry needs a usable price on the payout
date; appraisal-only entry does not need a buying price. New Loan and Renewal
automatically select an applicable flexible partial-payment version. Existing
product records and legacy servicing are retained. This checkpoint is local.

The Loan Setup page groups register administration, workspace lending defaults
and counter preferences. The existing forms still edit the policy and print
settings. New Loan and Renewal resolve the applicable repayment type internally
instead of asking staff to choose a product. Read-only inventory found one active
GOLD-FLEXIBLE version in JCL, JSK and Lakshmi. Existing product-version references
and historical readers remain available. Funding Loans stays available for future integration.

## Actual settlement date in bulk release

Staff can review and record a current-state batch using the actual day of
payment and handover. The date must fall on or after each recorded balance
date, which includes its latest payment. The selected date and balance are
checked again at confirmation. Earlier releases retain the business date
without inventing a handover time. Workbook restore keeps date-only returns
when the returned collateral is linked to the release. Legacy completed
settlements continue through their existing workflow.

## Bulk release and New Loan cleanup (25 November 2026)

Bulk release defaults to today’s collection in current-state workspaces. The
completed-settlement option stays available on legacy routes and is hidden
from ordinary current-state bulk release. One confirmation covers batch payment
and handover. Collector details open only for exceptions. An earlier release
blocked by a legacy balance links directly to its completed-settlement form.
The review puts the combined settlement first, shows each balance date and
links to the loan’s payoff check. Custody, payment confirmation and atomic
settlement rules still apply. Appraisal-only New Loan calculates against the staff appraisal without
automatically looking up metal prices. Market-based policies still require the
applicable quote, and monthly interest policy is resolved once per metal.

## Current-state loan entry LTV confirmation (25 November 2026)

New Loan shows the configured limit, requested LTV and excess principal for
each above-limit collateral item. An authorized user can confirm the exception
with a checkbox. Changes to the principal or valuation clear the confirmation.
Save recomputes the minimum effective limit needed across the items, retains
the existing 100% ceiling, identifies amounts above it before confirmation, and
records the policy limit and actual loan LTV
with the origination actor and time. A rejected save explains when staff can
confirm an exception and when the principal must be reduced. Legacy forms and
risk policy are unchanged.

## Lakshmi previous-day loan entry (25 November 2026)

Current-state New Loan uses the same quote lookup in the price check and save.
For today or an earlier date, a usable buying quote must be available as of
the loan date. Quote age is informational and future loan dates are blocked.
Legacy approval keeps its existing quote-age checks.
Production read-only checks found usable 26 October quotes for Lakshmi on
24 November, outside the seven-day legacy approval interval.

## Printable pawn loan reminders (24 November 2026)

Staff can print a reminder from an active loan or print selected active loans
from the directory. Pages group the selected loans by borrower and licence.
The report fetches loans, borrowers and licences together and prefetches
collateral in one additional query. It uses original principal for the receipt
column and has no notification, auction or loan mutation side effects.
JCL can choose an A4 overlay for its preprinted stock or the generic letter.
The overlay coordinates are estimated from the supplied scan and require a
physical alignment test on JCL's stock before operational use.

## MVP cleanup (24 November 2026)

The local cleanup branch starts at deployed revision `e054244b`. Current-state
loan directory offers Active, Closed and Cancelled as filter choices and
removes Draft and Awaiting payout from quick views.
The isolated restricted-runtime rehearsal checked the rendered directory,
entry, editing, settings and closed-loan and party statement access. Historical
rows and the legacy fallback for non-current-state workspaces are retained.
When the simple workbook is enabled, the workspace settings and lending setup
menus now lead to Business Data. The isolated owner journey verified the link.
With the workbook enabled, six legacy intake URLs now redirect to Business
Data, and fourteen legacy intake and review routes reject writes. Existing
review, archive detail, attachment and export reads remain available. The
historical opening export still reads LoanHistoryBatch for source evidence.
The isolated owner journey exercised the redirects and rejected POSTs.
The 24 November read-only production inventory found zero unfinished batches
across guided, opening/history, archive, restore and Party imports.
Completed Party import pages preserve their results and omit legacy write
controls when Business Data is enabled.

A read-only production inventory across seven workspaces found no loans in
draft or approval states. In the 90-day lookback, the three lending workspaces
had 6,391 legacy loan-history batches and 25 Party import batches. JCL had two
failed Notify v2 WhatsApp jobs and no successful jobs were observed in this
window. The receipt timer is waiting and invokes platform receipt reconciliation.
The setup and subscription timers are elapsed. These are platform messaging
units and their state does not establish usage of borrower notices.
The all-time scoped inventory found no loan notice intents, operational
notices, statutory auction notice rows or Notify artifacts in any workspace.
The only Notify jobs were two failed JCL WhatsApp jobs. Current-state workspace
navigation omits the general Notifications link. Direct history routes and
loan-specific notice workflows remain available while those dependencies are
reviewed for retirement.
Current-state workspaces cannot submit digital sends from the general Notify
batch view. Batch details and artifact reads remain available.
Current-state borrower notice creation and retry are disabled at both the
HTTP and service boundaries. The dispatch command skips borrower notices
and still processes staff operational notices. Auction preparation keeps its
postal notice flow and omits the optional digital courtesy reminder.
The isolated restricted-role rehearsal submitted an overdue loan for auction,
previewed and issued the postal catalogue PDF, and confirmed no digital
courtesy notice was created. The scheduled dispatcher delivered an owner's
licence-expiry notice through in-memory mail in the same rolled-back test.

## Current-state completion follow-up

The remaining goal is recorded in the transition plan. PR #54 was refreshed
against the deployed Edit Loan merge. Its combined tree passed a new
Workspace lending journey and historical detail and statement reads on
the isolated restore.

A workbook round trip with the source Workspace still present reproduced a
collision on globally unique collateral and payment identifiers. The local
import fix treats them as workbook row identifiers and allocates new public
IDs for restored rows. A restricted-role rehearsal restored an exported
workbook to a second empty Workspace, verified the loan number, date,
balance, payment and next live number, and rolled back both test Workspaces.
Workbook exchange remains disabled in production.


### Full-Workspace workbook restore

The follow-up branch restores unnumbered cancelled loans as unnumbered.
The isolated runtime-role regression restored two such rows alongside an
issued loan and advanced the sequence only for the issued number.
Historical additions and active loans still require loan numbers.

A restricted production inventory found 26,649 imported closed positions
in JCL, 3,836 in JSK and 8,711 in Lakshmi. Each has incomplete original
agreement terms. The respective counts of closed loans without a recorded
release are 26,656, 3,836 and 8,711. Full restore must preserve null
agreement facts and the absence of release rows alongside series identity.
The isolated follow-up restore now preserves those unknown terms and the
absence of a release for a closed position. The restore writes a zero accepted
balance and retains the historical closed-position classification. Migration
0112 permits that combination at commit while preserving the existing
archival admission checks. The regression verified re-export, detail reads
and rejection of an unsupported closed row without a zero accepted balance.
The same workbook now carries licence, series and product keys on each
loan row. Restore resolves those keys against existing destination setup
and advances each affected number sequence independently. Older workbooks
and historical imports keep their selected-destination behavior.
An isolated two-licence test used the same series code under both licences
and verified separate counters. An owner HTTP export and restore also
passed without selecting a destination. A production-size rehearsal
against matching setup is still pending. The isolated copy also contained
collateral with unknown gross weights and quantities, and one closed JSK
loan with a reference outside its series' active pattern. Restore now
preserves unknown measurements, item principal allocations, agreed rates
and rate overrides, and keeps the exceptional closed reference without
moving the live sequence. Both regressions passed under the restricted
runtime role. The first full-size preview parsed the isolated JCL export
with 29,953 loan rows and seven series within the workbook limits. JSK
exposed a legacy closed loan whose old payoff projection needs a release
record. Closed rows with no accepted balance now export zero current debt
from their recorded status while leaving release details blank. A focused
regression passed. On the isolated production-size copy, all three complete
exports parsed successfully. JCL exported 29,953 loans in 174 seconds, JSK
5,890 in 85 seconds, and Lakshmi 12,019 in 252 seconds, before preview time.
The largest file was 2.42 MB compressed and 28.19 MB expanded. Each file
retained all loan series and fit within workbook limits.

The deployed Gunicorn worker has a 30-second timeout. Treat large workbook
processing outside the web request as a release gate. The JSK full import
into a separate, prepared Workspace reached release-row validation and
rolled back because the workbook contains no valuation snapshot. Release
and item validation now accept an empty snapshot on workbook restore.
An isolated regression restored a release and linked collateral with
empty snapshots. The new workbook also preserves the latest recorded
release's settlement, principal, interest and fees, and only restores
handover links with recorded timestamps. It keeps collateral custody when
an earlier workbook or a date-only release has no exact handover time.
The release round trip passed. The full isolated JSK import reconciled
664 customers, 5,890 loans, 2,054 collateral items and 44 rates in about
381 seconds including export and preparation. Both series and the loan
state counts matched, the number counters held, and all writes rolled back.

The owner workbook page now queues export, preview and import through the
existing restricted report worker. Migration 0035 creates the temporary
queue under forced RLS. Apply the normal runtime table and sequence grants
after the owner migration. Isolated tests verified role-restricted import
and export, upload cleanup, foreign Workspace invisibility, and the owner
HTTP request, status and download flow. Django found no model drift.
PRs #54, #56 and #57 passed exact-head CI. The workbook remains disabled
in production.

### Loan setup consolidation candidate

Current-state workspaces reject direct requests to the old approval
and payout preference. The shared loan-entry settings still let owners
manage currently enforced collateral photo requirements and quote-age
limits. The labels and guidance now describe new loan recording.
The isolated probe checked both rollout states and historical detail
and statements in the three lending Workspaces. This change is held
locally on the cleanup branch pending the rollout release.

## JCL pilot acceptance · 24 November 2026

The owner verified legacy loan release and new loan entry in production JCL.
On the isolated JCL restore, the application code from deployed revision
`c031e501` passed the authenticated HTTP flow for a fictional loan. It issued
₹500, recorded a ₹100 payment, collected ₹400 at release, closed at zero,
returned the collateral to the customer and generated the release memo PDF.
The test rolled back its database writes and used in-memory document storage.

A separate app process with pilot origination disabled blocked new entry and
serviced a previously committed fictional loan through payment, final release,
collateral return and memo. The local JSK check also generated a two-page A5
ticket with its configured JSK A5 Both Simplex print profile.

The read-only inventory on the isolated JCL restore found 2,442 active loans.
One was already current-state. Of the remaining 2,441, 386 had no projected
interest to accept and 2,055 required acceptance of freshly calculated
collection interest. No active legacy loan was excluded for an open auction,
custody mismatch or unresolved position warning in this snapshot. The restore
also held 27,515 closed or cancelled loans and 868 issued document records.
The document count covers database records. Artifact availability still needs
verification before retiring legacy readers.

One JCL legacy loan passed activation and then payment and final settlement
through current-state servicing. Principal, fees and collateral matched before
and after activation, the accepted debt matched the reviewed collection
balance, and issued document metadata and legacy events were preserved at
activation. The loan then closed at zero and generated a release memo. All
writes were rolled back.

The full batch rehearsal on the existing isolated restore converted all 2,441
legacy active loans at the 24 November business date using the deployed
application code. Each accepted balance matched its legacy payoff and each
pledged item retained its custody state and storage location. All 2,442 active
loans had a current-state balance before rollback. All 868 issued document rows,
artifact references and PDF hashes matched the baseline. The PDFs themselves
were absent from the worktree media copy, so storage availability remains open.
The transaction passed database constraints, and a fresh query after rollback
confirmed the original balance and document rows.

The target is one servicing path for every active loan. Closed and cancelled
records retain their documents and historical reads. Before applying in
production, repeat the review against a fresh backup, verify issued PDFs from
their configured storage, review cutover-date interest with the owner, and
obtain explicit cutover approval. See the
[transition plan](plans/current-state-lending-transition-20261121.md#jcl-cutover-to-one-servicing-path).

## Production cutover readiness

A read-only production query under the restricted application role found
2,347 active JCL loans, including one current-state and 2,346 legacy loans.
JSK had 1,451 active legacy loans and Lakshmi Pawn Broker had 2,335. Use fresh
counts for each cutover because the production register changed since the
local restore. The 24 November 09:30 IST operational backup matched its
verified off-server readback receipt. Its checksum matched when streamed over
SSH into a separate database in the isolated local rehearsal container.

All 871 JCL issued PDF references from the production query opened through
configured storage and matched their recorded PDF hashes. The audit emitted
aggregate counts only. It made no production database or storage writes.

The second full rehearsal on that fresh backup passed at the 24 November
business date. It accepted 387 recorded balances and 2,054 balances using
calculated payoff interest. All 2,441 converted balances matched legacy
payoff and retained custody and document references. No active loan in the
copy remained on legacy authority during the rehearsal. The transaction
passed constraints and the post-rollback check. Production has continued
servicing loans since that backup, so the cutover requires a new review of the
live population and cutover-date interest.

JSK and Lakshmi Pawn Broker also passed full conversion rehearsals on the
fresh restore. JSK converted 1,459 active legacy loans, with 1,243 requiring
payoff interest acceptance. Lakshmi converted 2,335, with 1,975 requiring
interest acceptance. Every converted balance matched legacy payoff and retained
custody and document references. A representative converted loan in each
Workspace passed payment, release and memo generation. All rehearsal writes
were rolled back. The read-only production storage audit opened and verified
all 534 JSK and both Lakshmi issued PDFs in scope.

The restored register includes 26,649 JCL, 3,836 JSK and 8,711 Lakshmi
closed-position imports. A representative historical detail page opened for
each Workspace. These records keep their closed status and historical detail.
The Workspace conversion selects active legacy loans regardless of how the
loan first entered Rokkad.

The Workspace batch command passed read-only review and full rollback
rehearsal for 2,441 JCL loans on the fresh local restore. The owner accepted
the freshly calculated legacy payoff interest rule for JCL and confirmed
24 November 2026, 22:00–22:30 IST for the servicing pause. JSK and Lakshmi have
separate production cutovers pending.

Lakshmi's delayed entry passed on the isolated production restore. It saved
a fictional loan dated today, then a fictional paper loan dated yesterday in
the same series. The second save used the next register number and kept the
earlier loan and opening-balance dates. The exact cutover image also generated
the delayed loan's pawn ticket PDF. Both saves and the test issue rolled back. A read-only
production check found the valuation quotes marked stale by the setup
checklist, with the calculation policy and gold interest rate available for
the previous date.

### JCL production cutover

On 24 November 2026, the owner brought forward JCL only and confirmed staff
had paused lending writes. Exact-revision CI for PR #52 passed. The merged
cutover command from `1db10d9d` ran in the compatible deployed `c031e501`
runtime without a service restart. The cutover used the fresh verified
operational and off-server backup at 11:47 IST.

The single transaction converted 2,346 active legacy JCL loans. A separate
read-only session verified 2,349 active JCL loans on current-state servicing,
zero active legacy loans, 2,346 unique activation entries and 873 issued
document records. Production HTTPS returned 200, and JCL was cleared to resume servicing.
JSK and Lakshmi retained legacy servicing pending their separate windows.

JSK's planned servicing pause is 22:30–23:00 IST and Lakshmi Pawn Broker's
is 23:00–23:30 IST on 24 November. The owner approved the same interest
carry-forward rule. The next allowlist change was validated read-only
against live Compose. Apply one Workspace at a time after staff confirm
their pause, using a fresh backup and a live position review. Verify the
committed balances and the production allowlist before reopening servicing.

The retirement audit found no intermediate legacy loan states across the
seven active production Workspaces at the time of the check. The deployment
still uses an explicit origination allowlist, and an unlisted Workspace can
still take the legacy entry path. Before retiring legacy writers, verify the
default entry path for new Workspaces and preserve access to historical loans
and issued documents.

The local rollout predicate now accepts an explicit `*` Workspace scope
while the main lending flag is on. The existing named allowlist keeps its
behavior. After both cutovers, verify zero active legacy loans across
production before separately approving the all-Workspace scope.


A local regression fix preserves collateral principal allocations, agreed
rates, and overrides during item-detail corrections. An actual change of
metal detaches an incompatible rate-policy link while retaining the agreed
rate. The correction regression passed on the isolated restore. This is
separate from the already verified Workspace cutover revision and has not
been deployed. Editing all allocations and rates in one terms correction
remains a separate change.

The local current-state Edit Loan screen now saves the borrower, register
number, agreement terms, accepted position, and corrections to existing
collateral together. It rejects another loan's number within the Workspace
and derives the aggregate rate when item allocations or rates change.
The database permits a number correction only for an active current-state
loan with the matching correction record. The isolated migration and
restricted-role edit were rehearsed locally. Production remains on the
prior release.

The edit preview derives principal and effective rate from changed
collateral terms. The suggested outstanding principal carries forward the
difference between the recorded principal and recorded balance, with an
explicit manual option. A metal change offers the policy rate for the loan
date. The monthly interest estimate is informational, and accepted interest
remains editable without replaying payments.

Edit Loan shares the New Loan customer and loan layout, collateral field
groups, tenure disclosure, and amounts section styling. Its existing
collateral, balance corrections and Save Changes action use the same
section order as entry.

## Legacy Pawn origination route retirement rehearsal

The retirement candidate blocks legacy draft editing, splitting,
replacement, reopening, approval, disbursal and payout admission in
Workspaces where current-state lending is enabled. It also blocks the
legacy origination correction that creates a replacement draft.
Existing permissions still run before the route guard.

A restricted-role isolated restore verified POST rejection for all ten
routes, successful current-state entry and unified loan edits, and
closed-loan detail and party statement reads in JCL, JSK and Lakshmi.
Each Workspace also served fictional issued ticket and release memo
PDFs byte-for-byte to its owner and rejected foreign Workspace requests.
The production release has not changed.

## JCL pawn ticket parity

New current-state loans use the loan's configured ticket layout and print
profile. Precision tickets project the recorded loan and collateral directly,
and a repeat print returns the first issued PDF. The isolated JCL preview
rendered the saved JCL A4 Side By Side profile with the four exact production
background files. The landscape A4 original and duplicate were visible in
VS Code's PDF viewer. The production configuration was read for the rehearsal
and no production data or code was changed.

## JCL browser rehearsal · 23 November 2026

On the isolated production restore, VS Code browser rehearsal passed a prior-day
partial payment followed by next-day collection and collateral return. A two-loan
current-state batch committed ₹875, but its receipt initially returned HTTP 500
because the legacy batch selector expected a financial event on every release.
The receipt now opens with the selector patch and shows the original batch
without resubmission. Deployment and JCL activation remain on hold pending
verification of the release candidate.

JCL requires current-state renewal before pilot activation. The restored
production copy showed seven recent renewals, all top-ups retaining all
pledged items and deducting successor advance interest and fees. Two issued
the successor in another series. The
[accepted renewal contract](adr/2026-11-23-current-state-renewal.md) records
the pilot workflow and acceptance checks. Production remains at the
verified baseline while the renewal is verified.

Legacy servicing eligibility now rejects loans with an accepted current-state
balance, including converted loans that retain the old agreement history.
Current-state balance servicing and compatible payoff suggestions remain
available through loan detail.

Pilot rehearsal started on 23 November. The focused lending and workbook run
passed 46 tests at `57d2eb3d`. The PR check exposed stale tests and documentation
links from the retired guide and branch formatting issues. Those are addressed
in the rehearsal follow-up. Production-shaped staging and owner acceptance
are still pending.

Individual and bulk release can collect a current-state loan's recorded
remaining balance and return collateral together. The release rechecks the
reviewed balance and collateral before writing, and bulk release retains its
all-or-nothing transaction across both balance sources.

Current-state loans without a saved agreement valuation method use calculated
metal value when the applicable monitoring policy asks for the original method.
Loan detail shows the effective policy scope and date and suppresses older
assessments calculated with a different policy or method.

The pilot setup checklist links to Business Data for earlier loans and
continues directly to licence and numbering. The legacy paper-loan setup
choices remain available outside the pilot.

The loan journey guide has been removed. Current-state detail now foregrounds
borrower and agreement details, accepted balances, payment and release actions,
and ticket printing. The collateral tab exposes individual and combined labels,
photos, appraisal history and storage actions. The current-state renewal writer
is still pending the renewal contract identified in the transition plan.

Pilot settings now omit the legacy New Loan path and approval/payout choices
from navigation and business setup. Use New Loan for live entry and Business
Data for earlier loans. Legacy settings remain available outside the pilot.

Current-state servicing now surfaces the total recorded due and links to
retained approval-backed tickets and available release memos. The ticket endpoint
also renders a printable current record for current-state loans without an approval
snapshot. An automatically calculated payoff remains open before final review.
The balance date also advances on payment and cannot establish the date through
which interest was last accounted for.
The first read-only payoff estimate reuses the legacy servicing calculator for
a supported, unchanged activation. Other positions show that a suggestion is
unavailable. Authorized staff can confirm or adjust total outstanding interest
through a chosen date, with a reason and stale-balance protection. Confirmation
updates the accepted balance separately from payment and release.
The servicing detail now links to Loan Health for users with loan setup access.
Loan Health snapshot refresh now uses accepted balances for activated loans.
A regression test verifies that a principal payment invalidates the snapshot
and that refreshing uses the reduced recorded exposure.
PR #51 stays unmerged during this work.
The pilot Business Data page now offers historical preview and apply alongside
empty-Workspace restore. Preview checks workbook structure, loan numbers, dates
and balance rules without writing rows. Preview also validates collateral and
payments using the same row builders as Apply. It also checks existing customer
code conflicts, customer fields, new addresses, loan terms, accepted balances
and release references. Apply repeats boundary checks under lock and validates
model fields before committing the workbook.
After saving an active loan, its detail page shows a one-time confirmation with
the official number, ticket and next-entry shortcuts.
Legacy detail URLs for current-state loans redirect to their servicing page
even after pilot origination is switched off. Existing current-state loans
remain serviceable. Legacy loans and document endpoints keep their routes.
Pilot loan detail now shows the accepted balance and saved monitoring up front.
Servicing and correction forms open on demand; unavailable monitoring is explicit.
Documents & history lists retained documents and the latest recorded changes.
Collateral detail shows item facts and photographs through the existing
Workspace-authorized document route.
Pilot entry shows a rate-based metal estimate even when lending uses a
staff-entered appraisal; the estimate does not overwrite that appraisal.
Loan Health administrators can refresh the saved assessment from active detail
without leaving the loan or changing its recorded balance.
The overview shows actual loan date, agreement terms, borrower context, and
the next servicing action allowed by the recorded balance and custody.
The pilot detail uses Bootstrap-styled tabs with same-series Previous and Next
navigation, borrower photo and actions, and recorded-by information.
Ordinary pilot entry now issues only the next automatic number and starts from
the original principal. The fixed series boundary and incremental historical
XLSX admission are available in the pilot. Nullable boundary fields are additive; existing
series are not assigned inferred boundaries or renumbered.
New pilot series set the live starting number and date at creation; the
starting number initializes only loan issuance, not release numbering.
The historical workbook service checks the verified boundary in preview and
again under the sequence lock at apply. Historical batches can add unused
loans to a populated Workspace, reusing matching customer codes without
overwriting them. Rates are excluded. Owners can preview and apply from Business
Data. An empty-Workspace restore continues a bounded series above its highest
restored number. The legacy range reservation cannot advance a live series
with a starting boundary.
Pilot New Loan uses one live-entry form and assigns the next number.
Earlier loans use Business Data historical import. Owners can import into
a stopped historical series or continue a register by setting its live
starting number after the last issued paper number. The legacy entry
preference and register-reservation links are hidden in pilot setup.
Previously skipped numbers remain reserved.
Legacy business packages keep their published setup schema for existing
series. A series with a live boundary requires Business Data and explicit
destination setup because the legacy package cannot carry that boundary.
The pilot uses one entry form. Keeping an existing number and entering a
separately dated outstanding balance are independent options. Matching, unused
numbers are preserved under the series lock without moving the live counter.
Automatic pilot issuance skips occupied numbers; workbook loan imports also
leave the counter alone. HTTP regression tests
exercise the pilot save and preserve legacy paper entry outside the pilot.
Explicit archive and old-series entry remain on their compatibility routes.
The cutover order now explicitly requires pilot servicing access before
production activation. A flag-off release may review shadows, but it must
not activate real loans or treat disabling the flag as a servicing rollback.
The per-loan activation command now also rejects apply while servicing is off;
review remains available.
The rollout now also requires an explicit Workspace slug for loan entry,
servicing, activation and workbook import. An empty list enables no Workspaces.

## Current-state preview (22 November 2026)

[Draft PR #51](https://github.com/rajeshr188/rokkad/pull/51) is open against `main`.
An isolated localhost preview migrated a fresh PostgreSQL database through
`loans.0107`. Authenticated legacy and current-state detail pages loaded for
fictional loans. The legacy loan activated at 1,020 in a rehearsal transaction,
redirected to its current-state detail, and returned to its legacy detail when
that transaction rolled back. A separate local copy committed activation and a
100 principal payment, then was backed up and restored to a fresh database.
The restricted runtime role verified the payment and 920 outstanding in the
correct Workspace context. Production rollout awaits verification and owner review.

Preview feedback identified a regression in New Loan. The branch now uses the
existing counter entry form for borrower search, collateral editing, estimates,
date and number preview. The final payout action uses the current-state writer.
The refreshed preview verified that **Save active loan** uses one confirmation
and the existing loan date. A fictional save created a 500 current-state
balance dated to the entered loan date. Broader regression verification remains open.

## Current-state lending direction (21 November 2026)

The owner selected a simpler ordinary Pawn boundary. Current accepted loan,
payment, collateral, rate and valuation records will drive business behavior;
authorized corrections may update operational truth atomically with lightweight
before/after audit. Explicit payments/custody, Workspace isolation, authorization,
backups and required issued documents remain. Monitoring consumes one canonical
current loan position plus current valuation, rates and maturity/default rules.

The accepted [decision](adr/2026-11-21-current-state-lending-architecture.md) and
[transition plan](plans/current-state-lending-transition-20261121.md) supersede
further evidence-heavy expansion for ordinary Pawn. This checkpoint changes no
application, schema, production data, import or retained evidence. The first code
slice is a compatibility current-position read boundary, parity tests and Loan
Health adoption; writers and retirement remain later gated phases.

That first slice is now implemented locally on the isolated transition branch.
`CurrentLoanPosition` adapts the existing supported financial inputs, exposure and
delinquency readers; Loan Health risk calculation and snapshot refresh consume it.
It is request-local and Workspace/date-bound, stores no balance and changes no
writer, migration, import or production data. Ruff and Django checks pass; 11
focused current-position/efficiency tests and 41 broader risk/monitoring tests pass.
See the [implementation record](implementation/current-state-position-slice-20261121.md).

Ordinary active-loan detail now prepares that position from its existing shared
inputs and exposes it alongside unchanged balance/collection/exposure context.
The 36 counter workflow/detail tests pass. Borrower and dashboard aggregates remain
on their existing readers until their recorded-versus-collection semantics are
explicitly mapped; no broad caller replacement is inferred.

The [current read inventory](implementation/current-state-read-inventory-20261121.md)
classifies borrower, Party, dashboard, directory, reports and servicing callers.
A bounded current-state overlay now loads accepted balances and custody in at most
two constant queries and returns per-loan errors. Borrower warning, Party history,
Workspace dashboard, business overview and portfolio summary prefer those accepted
rows while preserving existing legacy readers and unknown handling for other loans.
Historical reports and operation-specific servicing remain intentionally separate.
The combined 61-test selector, aggregate, query-bound and native-recovery suite passes.

A per-loan operator command now closes the safe cutover gap without adding a bulk
conversion system. Its default review refreshes a non-authoritative shadow and
prints plain totals; activation requires the exact reviewed revision/fingerprint,
fresh legacy parity and explicit accepted interest when needed. Workspace
administration and business-write checks apply. The production-safe release order
is documented in the [cutover record](implementation/current-state-cutover-20261121.md).
The broader local release selection now passes 148 tests across workbook exchange,
current-state reads/writers/UI, monitoring risk, aggregate/query behavior and native
recovery. Django checks and migration-drift checks also pass. Hosted exact-revision
checks remain a post-push gate, not an inferred result.

An expand-only shadow balance is implemented locally as migration `loans.0102`.
No production or test migration runs automatically outside the normal migration
workflow, no rows are backfilled, and no caller reads the table. Forced RLS,
composite Workspace/loan integrity, non-negative amounts, idempotent legacy shadow
sync and the `CURRENT_STATE` overwrite guard are tested. This is a parity bridge,
not cutover authority.

The next expand-only checkpoint adds an unreachable explicit current-state payment
and void service in migration `loans.0103`. It operates only on a balance already
marked `CURRENT_STATE`, uses revision locking, rejects overpayment, updates amounts
atomically, invalidates monitoring and writes one compact before/after audit row.
Both new tables are forced-RLS and Workspace/loan constrained. No route, form,
automatic activation or production writer uses them. See the
[writer foundation](implementation/current-state-writer-foundation-20261121.md).

An internal read-only five-sheet XLSX exporter now covers Customers, Loans,
Collateral, Payments and Rates with plain typed values and stable relationship
keys. It prefers an accepted current-state balance when present and otherwise uses
the supported recorded-position reader; it never writes. Formula injection is
neutralized and focused contract tests pass 3 of 3. There is no route or import
commit path yet. See the [XLSX record](implementation/simple-business-xlsx-20261121.md).

The exact workbook now also has a strict preview parser. It rejects
formulas, structural drift, duplicate IDs, broken cross-sheet references and
unsafe package features, then returns plain rows/counts without writes. The
expanded exporter/parser selection passes 5 of 5.

An internal atomic apply boundary now imports the validated current rows only into
an empty prepared Workspace using existing licence, series and product setup. It
creates no staging records, manifests, source identities or lifecycle history;
any bad row rolls back all business rows and number-sequence movement. Terminal
current rates and closed-loan release references now round-trip. The 2 focused
database apply/rollback tests pass. No enabled route or production data,
deployment or existing Workspace is changed.

The business exchange now has a minimal owner page behind
`SIMPLE_BUSINESS_EXCHANGE_ENABLED`, which defaults off. Both routes are invisible
while disabled. Enabled route tests prove an authorized fictional owner can export
and atomically import the exact workbook; the service still refuses nonempty
targets. The flag has not been enabled, no navigation advertises it, and no
production rehearsal or deployment has been authorized.

A guarded per-loan activation boundary is now implemented locally. It locks and
revalidates the reviewed shadow against fresh legacy debt, rejects stale identity
or integrity warnings, and requires unposted collection interest to be accepted at
the exact freshly calculated amount before materializing it. Authority change,
revision increment and compact audit are atomic. The service has no route or bulk
entry point; focused activation/payment tests pass.

An internal current-state origination/payout command now commits a numbered ACTIVE
loan, collateral and accepted balance atomically with one compact audit. It creates
no approval/disbursal snapshot, financial event, repayment schedule or payout
evidence. The canonical position reader consumes authoritative current balances
directly and continues to feed monitoring. Focused origination/current-position
tests pass 10 of 10. No route exposes the command. See the
[implementation record](implementation/current-state-origination-20261121.md).

The internal writer can now close a zero-balance current-state loan and release all
in-vault collateral atomically. It allocates the normal release number and preserves
the required immutable release memo without creating a financial lifecycle event.
Existing event-backed release documents remain compatible. Focused closure tests
pass 4 of 4; no route exposes the service. See the
[closure record](implementation/current-state-closure-20261121.md).

Internal owner-correction services now update complete current loan/balance or
collateral rows under revision locking, validation and one concise before/after
audit. Stale submissions roll back, custody remains outside the detail-correction
path, and monitoring is invalidated. Focused current-state workflow tests pass 6
of 6. No route exposes corrections. See the
[correction record](implementation/current-state-corrections-20261121.md).

A minimal current-state owner workflow now connects those internal writers behind
`CURRENT_STATE_LENDING_ENABLED`, which defaults off. Enabled fictional traffic can
originate/payout, correct loan or collateral rows, record and void split payments,
and close a zero-balance loan with collateral return. Current-state detail routing
changes only while enabled; legacy loans retain existing behavior. Payment services
now enforce `loan.repay` and owner/setup authority for voiding independently of the
page. The end-to-end journey and default-off route are tested. The flag has not
been enabled and production remains unchanged. See the
[owner UI record](implementation/current-state-owner-ui-20261121.md).

This file owns the current source/release ledger. Use the [active plan](plans/active.md)
for selected next work and [Memory](AGENT_MEMORY.md) for durable rules. Historical
execution is preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md);
its old approvals and next-step headings are not active instructions.

## Source and release ledger

| State | Identity | Meaning |
| --- | --- | --- |
| Production, read-only verification 17 November | Source `22bf77a2`, engine `e4b32e6f2ee0` | Reader identity, backup health, restricted DB role, verified HTTPS and staging reserve pass. No deployment. |
| Integration main, fetched 17 November | `d1349fc852ca2ed0106969009e045489ffe93889` | PR 48 merged; includes the subsequently rejected origination design. |
| Current application source, local only | `9c1dc3758ec47e232079e141110708cec9a48633` | Includes the reviewed retirement-route correction over `8e5baa6b`; not pushed, merged or deployed. |
| Root task branch | `work/loan-lifecycle-followup-20261116` | One active checkout; later housekeeping commits change documentation/tooling, not this application source. |
| Compatible recovery checkout | `.worktrees/release-recovery-20261113`, `7f0721aa` | Retain for schema-compatible recovery; not an ordinary feature branch. |
| Held release | `d1349fc8` application artifact | Its earlier 16 November, 22:00 IST approval was superseded by the owner's explicit hold. It must not deploy from an old schedule/note. |

Select the new accepted revision through review/final-revision checks, then build
one verified artifact and choose a current maintenance window. A local commit,
merge, pull or elapsed window is not a deployment. Follow the
[release flow](flows/development-to-production.md).

## Current application behavior and acceptance

The owner selected [restoration](adr/2026-11-16-restore-production-loan-behavior.md)
after rejecting the accumulated origination redesign. Workspace entry preferences,
SIMPLE/EXTENDED approval/disbursal, reversal-to-APPROVED, renewal, document eligibility
and unpaid valuation follow the production baseline. Rejected experiments remain
preserved history. No fresh lending-engine rewrite is selected.

Retained improvements include persisted-decimal LTV review, compact numeric/LTV
presentation, ticket contact autofit `2bc3e9af`, shared collateral conversion,
repayment-balance attention, earlier-receipt disclosure, separated/paginated
lending/monitoring setup, collateral corrections, retired generic Data tools,
CI selection and operational/release tooling. See the
[restoration record](implementation/production-loan-restoration-20261116.md).

The [focused setup decision](adr/2026-11-16-focused-flexible-loan-setup.md) supports
flexible bullet principal part-payments. One DRAFT product is prepared for new
Workspaces; other products/history stay intact. Essential-first lending setup
preserves saved defaults, actual dates and signed review. One live setup summary
and one reviewed monthly-rate writer replace duplicate checklists/editors; old
paired-metal submissions retain a narrow compatibility adapter. Detailed portfolio
diagnostics remain in Loan health. Quote-age limits and financial values are
unchanged. See the [assessment and delivery](implementation/setup-to-monitoring-simplification-assessment-20261116.md).

Recorded local acceptance: restoration 788 selected tests; focused setup 308;
final setup consolidation 480 tests in 210.341 seconds and 29 desktop/mobile/
no-JavaScript browser checks. These selections overlap and are not a combined
unique count or a full hosted matrix. Initial stale assertions and reused-database
fixture failures remain diagnostic evidence; the final consolidation suite passes
on a fresh exact disposable DB. That test DB is retired. Formatting, lint, app
boundaries, documentation and repository checks pass at the recorded checkpoints.
Final-revision hosted checks for the new application candidate remain pending.

## Local environments and retained progress

- Review: `http://127.0.0.1:8003/w/origination-review/settings/setup/`, fictional data,
  source snapshots bound to `9c1dc375`; its DB/media remain for owner review. It is
  a source overlay on an existing verified image, not a newly built release image.
- Ordinary synthetic development: isolated `rokkad-dev`, localhost port 8000,
  separate database/media. Its existing image differs from the port-8003 review.
  See the [development baseline](implementation/development-baseline-20261114.md).
- Keep the compatible recovery checkout, original private recovery packet, three
  old stashes and all unique experiment/history refs. Do not apply old stashes or
  merge experiments merely to reduce the list. The [14 November preservation](implementation/worktree-retirement-20261114.md)
  and [pre-housekeeping ref inventory](archive/context/2026-11-17/git-refs.json)
  retain their provenance. No new checkout is needed.

## Housekeeping checkpoint, 17 November

The owner selects a bounded housekeeping pass before more application refactoring.
Four context documents have exact-byte originals, rebased reading copies and
checksums in the [snapshot](archive/context/2026-11-17/INDEX.md). Current Status,
Memory, active plan and roadmap separate present decisions from dated execution.
Seven completed local branch names are retired after full ancestry/upstream/
checkout checks: 42 names become 35. All other refs, both checkouts and three
stashes remain; no Git object or remote ref is pruned. The
[retirement receipt](archive/context/2026-11-17/local-branch-retirement.json)
records exact restoration identities. The [environment map](implementation/development-baseline-20261114.md#17-november-intentional-environment-map)
classifies the two intentional local environments and protected shared resources.
This original housekeeping checkpoint made no production/provider change, push,
hosted CI, database migration or application change.

The local Docker inventory is shared across projects: 238 images in total,
including 100 Rokkad-tagged images, 96 other/shared and 42 untagged. Four running
containers provide the two intentional local environments. Global image/cache
usage is not a Rokkad deletion scope; do not add shared-layer size figures or
claim physical host disk reclaimed. Unknown-source builds, offline legacy custody,
recovery/runtime images and data volumes remain protected pending exact review.

The subsequent source audit inspected `/code` in all 96 unreferenced Rokkad images
without starting them. Thirty-three match their labelled Git project content
after selected text line-ending normalization; this is not executable recovery
proof. Eight old images additionally match independently decrypted, layer-checked
and Docker-loaded encrypted exports. Fresh R2 completion/ETag/length checks confirm
their existing protected custody. Only those eight local identities are expired:
238 global images become 230; the other 88 unreferenced Rokkad images and all 13
original containers remain. No volume, cache or remote expiry and no new upload.
Physical host reclaim is not measured. The [exact custody receipt](implementation/local-image-custody-20261117.json)
preserves every reviewed identity, decisions and proof hashes. Unresolved source
builds stay held; resolving every historical hold does not block release review.

Release review reproduced a restoration regression: three slug-based generic
Data tools aliases imported removed handlers. They now retain the supported
retirement notice instead. Existing retirement tests cover these exact routes;
no importer/exporter capability is restored. Publication remains one combined
batch after this correction's acceptance, without unrelated PawnLoan refactoring.
All eight retirement tests pass after reproducing the three broken aliases;
39 JavaScript checks, 350 internal import statements, seven core production-writer
syntax trees, 16 retained files, ticket-fix preservation and pinned formatting
also pass. See the [release review and remaining gates](implementation/pending-release-review-20261117.md).

## Operational and deferred boundaries

Recorded installed operations: shared 4 GB/two-CPU/$24 base compute, isolated
sequential receipt cycles and the owner-selected four-hour backup routine.
These are operational changes, separate from application deployment. The 17 November
read-only preflight passes, with about 34.9 GiB free, backup health OK, matching web/
monitoring/report readers, restricted non-superuser/non-BYPASSRLS DB access and
HTTPS 200. It ran the reviewed current preflight through stdin without installing
over the older host copy. Stage accepted release tools at deployment, and repeat
time-sensitive health, capacity, timer and backup checks immediately before promotion.
See [efficiency work](implementation/development-deployment-efficiency-20261115.md)
and [four-hour backup decision](adr/2026-11-16-lean-four-hour-backups.md).

Keep protected historical R2/source/image/journal custody and its existing holds;
the owner stopped expanding one-time historical archival. The known suppressed
verification-mail bounce still needs source review; do not clear/replay it.
Workspace WhatsApp authorization, billing renewal/failure/settlement, paid identity
metering, physical print/regulatory acceptance and broader monitoring capacity
retain their specific gates in [future work](plans/future-work.md). Old provider
windows and D00062 discussions grant no new sending or financial authority.
Large local load runs and discretionary portability expansion remain deferred.

Housekeeping acceptance checks context/source/evidence hashes, current links,
repository hygiene and unchanged application paths. Its scoped checkpoint stays
local. The exact eight-image expiry is complete. Finish the revised application's
review and select one publication/release batch before
deeper PawnLoan refactoring. Do not reopen unrelated cleanup or CI optimization.
