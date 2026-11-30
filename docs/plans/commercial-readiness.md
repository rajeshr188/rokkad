# Rokkad commercial readiness

Owner direction recorded 26 November 2026.

## Executive summary

Keep the existing SaaS and prepare one narrowly scoped paid pilot for ordinary
Pawn. The strongest initial investment is proving numbering and counter
reconciliation on the release candidate. Local tests give a baseline for
selected workflows. Operator independence, candidate performance, recovery
and commercial operations still need acceptance evidence. This assessment is
for owner review before implementation.

## Product strategy

Rokkad Cloud is the primary commercial investment. Its first customer is a
Tamil Nadu pawnbroker who wants to run the counter from a dependable digital
register. The owner should be able to set up the business, continue paper
numbering, find borrowers, issue tickets, collect payments, release pledges,
review the portfolio and take their records with them without a developer.
Rokkad Local is an independent offline-first Android product. PledgeBook is a
reference for workflow simplicity. Shared business vocabulary and acceptance
cases are useful across products.

Keep Django, PostgreSQL, Bootstrap and HTMX. Preserve Workspace isolation,
authorization, agreed terms, money and custody evidence, issued documents and
recoverability. Commercial maturity can add better bulk operations, staff
tools, reporting and communications as pilot demand warrants. Defer ERP,
general accounting, inventory, commodity accounting and cross-product sync.

## Current-state assessment and architecture review

Source inspected at `50052d21` on `work/loan-setup-cleanup-20261125`.
Cached `origin/main` was `0db72152`, with five branch-only and two main-only
commits. The repository contains merges for #51 (`c62bbdf0`), #52
(`7f23242c`), #54 (`f5f91bdd`), #55 (`74100128`) and #61 (`0db72152`).
Older status entries for open PRs describe earlier checkpoints. Use
[Status](../STATUS.md) for recorded deployment and verification evidence and
[Active work](active.md) for the selected engineering sequence.

| Layer | Evidence and assessment | Disposition |
| --- | --- | --- |
| Control plane and isolation | [Contracts](../architecture/control-plane-contracts.md) define separate Workspace, authorization and entitlement checks. PostgreSQL forced RLS and the restricted runtime role are essential SaaS boundaries. | Keep and verify exact candidate |
| Setup and numbering | Loan Setup consolidation is in the reviewed branch. `loans/services/license_series.py` locks sequence configuration and reservation. `loans/services/number_allocation.py` owns allocation. Neither source inspection nor a configuration lock establishes every issue/import race. | Verify before changing |
| Balances and terms | `loans/selectors/current_position.py` resolves current-state overrides and retained representations. `test_current_position.py` is the starting point for parity evidence. The [current-state ADR](../adr/2026-11-21-current-state-lending-architecture.md) governs ordinary Pawn. | Keep the read boundary and inventory remaining callers |
| Servicing and custody | Current-state closure and legacy full release have separate services. Dated bulk release exists in history at `b5b02d33`. The reviewed branch adds payment and handover confirmation and guidance for blocked legacy release. | Reconcile candidate workflows and historical cases |
| Documents and compliance | Existing [printing workflows](../flows/document-printing-workflows.md) retain issued evidence. Tamil Nadu applicability, required forms and retention need independent review for the pilot scope. | Keep and confirm gaps |
| Reporting and risk | [Monitoring](../architecture/post-origination-loan-monitoring.md) is a projection. Confirm which reports consume the current position and which still use supported historical readers. | Reconcile reports and measure before redesign |
| Portability | `data_portability/simple_business_views.py`, jobs, importer and `test_simple_business_data.py` cover the exchange path. Status records prior exact-head CI and a disabled workbook at that checkpoint. | Verify candidate availability and round trip |
| Counter experience | Existing owner journeys cover entry, editing, search and settings. Branch changes directly affect setup and release steps. | Observe first-time owners on desktop and mobile |
| Operations | Existing release, backup and billing foundations have recorded acceptance at specific revisions. Renewal, recovery and support readiness require candidate evidence. | Verify before pilot |

The source supports a credible pilot candidate with substantial functionality
already present. Independent owner setup, the supported paper cutover and
end-to-end release evidence are the highest-value adoption questions. A
commercial launch decision still needs candidate reconciliation, recovery,
billing, compliance and observed owner use.

### Verification baseline

On Windows with the shared Python 3.14 environment, `manage.py check --settings
django_project.settings.test` first stopped at missing `SECRET_KEY`. With
synthetic connection settings pointing to an unused localhost port, both
that check and `makemigrations --check --dry-run` stopped at missing
`DJANGO_ALLOWED_HOSTS`. The database suite, migration application, browser
journeys and portfolio benchmarks remain pending on disposable infrastructure.
For the next baseline, record exact source, synthetic fixture, Python and
PostgreSQL versions, commands and exit codes. Include current-position,
numbering, servicing, workbook, restricted-role RLS and browser checks.

### Numbering verification started

The local candidate remains `50052d21`. The current-state origination service
uses the locked allocator for live loans and skips occupied numbers. Its
Earlier Loan path instead requires a verified live start date and a ticket
below the configured starting number. It rejects duplicates and skipped
tickets. Advancing the counter by entering a higher paper number was an
example in the brief. Review that case with operators before treating it
as a required change. Keep the current cutover contract in candidate tests.

On 26 November, a fresh loopback-only PostgreSQL 16 container with synthetic
settings and Windows Python 3.14 passed 33 tests in 224 seconds after database
setup. Ran `manage.py test` with `test_number_allocation`,
`test_numbering_concurrency` and `test_current_state_origination` under
`django_project.settings.test --noinput` (modules in
`apps.tenant_apps.loans.tests`). Django's system check found no issues
(one silenced). The run covered concurrent legacy approval and retry,
populated migration rehearsal, and current-state entry and release cases.
The follow-up on the same source plus local test changes passed five targeted
cases in 40.851 seconds on disposable PostgreSQL 16. Run the three
current-state cases in `test_numbering_concurrency` and the
`test_accepted_balance_does_not_replay_earlier_payments` and
`test_owner_ui_completes_current_state_loan_journey` cases in
`test_current_state_origination` with the same test settings and
`--noinput --keepdb`.

Two independent browser submission tokens produced distinct active loans.
Two submissions of one token returned the same loan and allocated once.
Exhaustion left no partial loan or additional balance. Earlier Loan entry
retained an unused number below the boundary without moving the counter
and rejected duplicate, skipped and boundary numbers. The synthetic owner
journey reconciled a 500 principal loan through a 100 principal and 5
interest payment and a dated 415 settlement. The final payment was 400
principal and 15 interest. The ticket and release memo endpoints returned
PDFs, custody returned to the customer, the release appeared in the daily
report, and both portfolio and borrower statement showed zero due.
This is local milestone evidence. Repeat on the selected integration
revision before release.

## Target architecture and scope boundaries

Workspace resolution begins in `apps/orgs/middleware_v2.py`. Preserve the
independent checks for identity, membership, action permission, lifecycle
and subscription entitlement. `apps/subscriptions/entitlements.py` owns the
commercial capability decision. Restricted-role PostgreSQL RLS enforces
row ownership beneath application checks. Test each layer independently
with fictional workspaces and staff roles.

The ordinary counter should have one entry experience. Current-state
origination in `loans/services/current_state_origination.py` activates an
accepted position and selects live allocation or Earlier Loan ticket
preservation. Keep separate validations for those two facts. The current
position selector is the boundary for balance reads, with retained adapters
for historical rows. Payments, corrections, payoff, renewal and closure have
dedicated current-state services. Preserve effective dates and saved item
terms. Review descriptive edits separately from changes to principal, interest
or custody. Verify each dependent report and document on the same fixture
before removing a reader or writer.

Use `loans/selectors/owner_reports.py`, `selectors/reports.py` and the pledge
book report service as the starting inventory for register, statement,
collection and portfolio reconciliation. Monitoring can derive risk from
position, valuation and date, with unknown rates reported explicitly.
Retaining the existing projection is the current recommendation until
measured latency, freshness and cost justify a change. On-demand ranking
may need more work than on-demand detail. A hybrid is worth evaluating if
portfolio ranking needs materialization while individual views stay cheap.

Business Data has preview and apply entry points in
`data_portability/simple_business_import.py`, with empty-destination and
historical boundary logic and sequence advancement. Workbook restoration
and counter Earlier Loan entry are distinct workflows. Verify their numbering,
permissions and replay behavior separately. Treat workbook exchange,
attachment custody and database recovery as three acceptance cases.

The current-state ADR supersedes ordinary Pawn designs that make event replay
the default operating model. Earlier lifecycle evidence and rollback
contracts still govern their retained records. The active plan preserves
superseded release and origination sequences for their historical rationale.

## Cleanup plan

Keep historical document, workbook, loan and recovery readers while they
serve retained records. Keep Funding available per the active plan and
review Khata independently. Treat duplicate intake routes and replaced
ordinary write orchestration as candidates only after tracing current URL,
template, command, worker and data consumers. Inventory flags and stale docs
first. Before retiring a candidate, record its original purpose, replacement,
remaining readers and writers, affected records, parity checks, retention
obligations and restore path. Route retirement can be reviewed separately
from schema retirement. No additional removal is cleared by this assessment.

| Priority | Candidate | Evidence required for a safe change |
| --- | --- | --- |
| Early, low risk | Stale navigation copy and instructions | Compare candidate screens and docs with active routes and supported roles |
| Next, medium risk | Duplicate legacy intake entry points | Verify Business Data availability by workspace, redirects, blocked writes, retained attachments and exports |
| After reconciliation, high risk | Duplicate balance reads and settlement orchestration | Trace callers and compare amounts, dates, audit, custody and documents for native, paper and converted records |
| Separate decision, critical risk | Tenant controls, schema or historical record retirement | Preserve authority and retention, inventory dependencies and rehearse recovery before changing the boundary |

## Commercial roadmap and gap tracker

Estimates are working ranges for verification and preparation. Size fixes
after a reproducible failure demonstrates the need.

| Order | Work and business value | Status and evidence | Next action and definition of done |
| --- | --- | --- | --- |
| 1 | Select candidate and prove official numbering (1–2 days) | Under investigation. Cached main differs from the task branch. | Run exact-candidate checks and exercise concurrent issue, duplicate/retry, series exhaustion, same-prefix ambiguity and unused paper numbers below and above the counter. An older ticket never rewinds the counter. Failures leave no partial loan. Verify on disposable PostgreSQL. |
| 2 | Reconcile the counter journey (2–3 days) | Implemented but candidate verification pending. Dated release and setup/edit work exist. | Run new and supported paper entry through ticket, payment, settlement, dated single/bulk release, correction and reports. Cover mixed-metal terms, allocation totals, unchanged historical terms, retries and partial bulk failure. Compare financial positions, custody and documents after each action. |
| 3 | Observe setup and daily usability (1–2 days) | Under investigation. Existing isolated owner runs are recorded in Status. | Observe a first-time owner and a counter operator on desktop and mobile. Record time, failed attempts, assistance and print results. Fix only demonstrated blockers first. |
| 4 | Prove portability and recovery (2–3 days) | Implemented in parts. Candidate workbook availability and restore acceptance need confirmation. | Rehearse preview, rejection, duplicate handling and import/export in fictional Workspaces. Confirm counts, amounts, dates, documents and attachment custody. Separately restore an operational backup and measure recovery time and data freshness. Publish supported paper admissions and manual exceptions. |
| 5 | Close pilot gates and agree support (2–4 engineering days plus external review) | Planned. Existing SaaS foundations and release process are documented. | Record staff/RLS acceptance, subscription lifecycle, verified restore, compliance review and a candidate rollback rehearsal. Agree pilot cohort, supported scope, operator support and stop conditions before enrolling customers. |
| After core verification | Improve reporting and monitoring where measured (1–3 days for initial evidence) | Under investigation. Existing snapshot path has operational history. | Compare live, snapshot and hybrid reads with synthetic 1k/5k/20k portfolios when capacity work is selected. Measure freshness, missing-rate handling, ranking, pagination and query latency. Keep the existing path until parity and retention are established. |
| After pilot evidence | Retire obsolete paths and expand selectively | Deferred. Dependency and retention reviews required. | Approve and test each retirement independently. Use adoption and incident evidence to prioritize commercial-maturity features. |

## Pilot acceptance criteria

- A representative owner completes business setup, licence and series setup,
  borrower lookup and first issue without developer intervention. Record
  elapsed time, attempts and assistance. Agree speed targets using the first
  observed baseline.
- Counts and amounts reconcile across loan detail, borrower statements, loan
  and release registers, collections and portfolio reports. Test effective
  dates separately from recorded timestamps. Unknown valuations stay visible.
- Staff can perform permitted counter work. Restricted-role isolation checks
  and application permission tests pass on the candidate. Supported desktop
  and mobile journeys and physical ticket printing pass.
- Workbook export is usable and round-trip checks preserve supported records.
  Backup recovery proves readable records and attachments. Document
  offboarding, support access, recovery ownership and what gets retained.
- Trial, payment, renewal, failed payment, access expiry and account recovery
  have documented results. The pilot starts with zero known critical
  financial, security or data-loss defects.
- Have a qualified reviewer fill a traceability matrix covering registers,
  tickets, receipts, notices, redemption, auctions, interest, retention and
  licence information. Each row needs an authoritative source, applicability,
  mandatory/useful/optional/redundant/clarification classification, Rokkad
  evidence and gap owner. Applicability remains open until reviewed.

Start with a small cohort of representative pawnbrokers whose paper and
counter workflows fit the supported scope. Record setup and issue times,
assistance, reconciliation discrepancies, support requests and willingness
to pay. Pause on unexplained balances, custody discrepancies, data loss or
isolation defects. Move from pilot to broader availability only after reviewing
the evidence and resolving launch blockers.

### Operator rehearsal record

Use a fictional workspace and record the candidate revision, browser, device,
printer and operator role. Give the operator the intended outcome and observe
without coaching. Record elapsed time, retries, help needed and final result
for each task.

| Task | Evidence to retain |
| --- | --- |
| Start from an empty workspace and issue a first loan | Setup and first issue times, licence and series chosen, ticket number and print legibility |
| Find a returning borrower and issue another loan | Search and issue times, failed attempts and confirmation that the existing borrower was used |
| Record an eligible earlier ticket | Original number preserved, live counter unchanged and clear explanation for a rejected ticket |
| Collect payment and return collateral | Effective dates, payment receipt and Form H, custody state and matching register totals |

Run the owner setup and counter tasks on supported desktop and mobile
browsers. Retain print results from a physical printer. Compare findings with
the automated synthetic baseline and triage any blocker before enrollment.

For JCL, JSK and Lakshmi, record the workspace, licence and series, paper stock
and printer settings beside the ticket and Form H samples. Reconcile a compact
Form E PDF against the paper register for the same licence, series and dates
using the entry count, principal and the sampled release. Record who handles
paper signing, filing and notice service at each branch and where they retain
that evidence. Keep the completed records in the approved private evidence
location.

### Recovery and rollback rehearsal record

Create a synthetic workspace with a numbered loan, payment, generated
document and uploaded attachment. Record the backup snapshot time and a
manifest of row counts, monetary totals and attachment hashes. Restore
database and media into an empty isolated environment with the candidate's
runtime role. Record elapsed recovery time and the age of the restored
snapshot. Reconcile the manifest, open the loan and attachment through the
normal authorized routes, and verify a second workspace cannot read them.

Exercise the documented pre-reopen rollback path with the candidate
artifact and its compatible database state. Record the artifact identity,
migration state and readiness decision. Keep the post-reopen case separate:
identify how accepted writes would be preserved before selecting any
restore or roll-forward action.

### Compliance traceability worksheet

These rows are questions for the qualified reviewer. Each needs a current
authoritative citation, applicability decision and named gap owner before
pilot sign-off.

Start the review from the [India Code scan of the Tamil Nadu Pawn Brokers
Act, 1943](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf).
Use sections 3–4 for licensing, 6 for interest and charges, 7 for pawn
tickets, 8 and 11 for redemption, and 12 for sale as research leads. The
reviewer should confirm the operative amendments, applicable Rules and
prescribed forms, retention and any additional obligations for the specific
pilot. The scan alone does not close any worksheet row.

| Topic | Evidence to collect from the candidate | Classification |
| --- | --- | --- |
| Register and licence information | Register export, numbering cases and licence fields | Requires clarification |
| Pawn tickets and receipts | Issued examples, physical print and copies | Requires clarification |
| Redemption and release | Dated settlement, receipt, custody and register entry | Requires clarification |
| Notices and auctions | Supported workflows and any manual process in pilot scope | Requires clarification |
| Interest | Actual agreed terms, calculator results and rounding examples | Requires clarification |
| Retention | Backup, export, deletion and offboarding policy | Requires clarification |

## Assessment decision

Rokkad has the foundations for a controlled Cloud pilot. The targeted local
run establishes useful numbering and entry coverage. Full launch readiness
remains open, especially independent setup, paper cutover, release and report
reconciliation, portable records, recovery, subscription behavior and
compliance sign-off. Measure adoption friction with operators before changing
navigation or adding features.

Keep money, custody, issued-document and tenant boundaries. Simplify setup,
counter presentation and competing reads where a canonical position already
exists. Legacy intake writes are the first retirement candidates where Business
Data replaces them and the redirects, write rejection and retained readers
are verified. Source inspection alone supports no further deletion. Stop new
ERP work and speculative lifecycle or monitoring redesign during pilot
preparation. The five ordered verification slices above define the path to
the first paying customer and determine which implementation work is needed.

### First implementation milestone proposed for approval

Prove concurrent current-state issue and retry through the real entry path
using a disposable PostgreSQL fixture. Exercise series exhaustion and the
existing paper cutoff. Then reconcile one synthetic loan from origination to
dated release across payments, collateral custody, issued documents and
registers. Record the revision, settings, fixture and observed results in
Status. Implement only fixes supported by a reproduced discrepancy after
roadmap approval. Before release, repeat acceptance on the selected
integration revision and follow the existing artifact and rollback process.

### Decisions for the owner

- Approve the first milestone and select the release candidate after
  reconciling the local task branch with current main.
- Confirm the pilot's supported paper admission cases. Decide whether
  higher paper tickets need to advance the live counter after observing
  actual cutovers.
- Agree pilot participants, supported workflows, support ownership and
  proposed time targets for setup, returning-borrower issue and search.
  Measure elapsed time, interactions and assistance before setting thresholds.
- Confirm who will review Tamil Nadu applicability and sign off on the pilot
  scope, document set and retention. Record evidence before enrollment.
