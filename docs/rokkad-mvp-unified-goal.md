# Rokkad Cloud — unified MVP completion goal

**Decision date:** 27 November 2026

**Repository:** [rajeshr188/rokkad](https://github.com/rajeshr188/rokkad)

**Purpose:** Implementation brief for Codex, to be adopted as the single active MVP roadmap in the repository.

## Goal and operating instructions

Complete Rokkad Cloud as a commercially usable digital pawn register for small Tamil Nadu pawnbrokers. Build on the current-state lending transition and existing Django/PostgreSQL workspace architecture. Deliver an intuitive, correct, portable product for a non-technical owner and counter staff, covering setup, recording, servicing, collateral, statutory operations, reporting and monitoring.

Treat this document as one goal with sequenced, independently testable milestones. Work within the existing repository rather than starting another product. First inspect the latest branch, read project instructions, establish the current baseline, and reconcile the current-state ADR, existing work and any already-implemented numbering changes with this brief. The earlier source review was of main at 0db7215; verify the actual branch and HEAD before changing anything.

Create or update the canonical roadmap in the repository and maintain its status and acceptance results. Add concise domain, statutory traceability and UX specifications as supporting documents using existing documentation conventions. Avoid parallel plans. For each milestone, inspect actual behavior, classify existing components as retain/simplify/complete/defer/retire, identify data dependencies, implement the smallest complete vertical slice, run targeted tests and record outcomes. Use reviewable branches/commits or PRs according to the repository workflow. Keep continuing through recoverable blockers. Stop for genuine product decisions, legally material ambiguities or irreversible production actions. Do not deploy or run destructive production migrations merely because implementation is complete.

## Settled product decisions

- Rokkad is an owner-operated digital pawn register, financial calculator, monitoring assistant, document system and portable store of accepted business records.
- Use the existing current-state lending architecture: canonical current balances, actual payments and custody records, explicit atomic corrections with concise actor/time/reason/before-after history.
- Workspace isolation, roles and authorization, transactional integrity, issued documents and required records remain foundational.
- Series defines loan numbering and chronology. Lending settings provide suggestions. Saved loan and collateral terms establish the actual agreement. Calculators compute from these facts. Monitoring evaluates the current portfolio.
- Keep workspace → licence → series hierarchy for both register identity and lending defaults. Keep separate current monitoring settings.
- Historical paper loans and ordinary counter loans use the same basic record and servicing contract. Preserve actual business dates and original agreements, regardless of entry time.
- Reuse tested domain calculations and existing useful workflow/document capabilities. Prefer explicit models and functions over generic engines, duplicated permanent paths and unnecessary evidence layers.
- Scope is Rokkad Cloud's pawn-lending MVP. Preserve unrelated working capabilities and their data; defer wider ERP/accounting/product expansion except the necessary cashbook and pawn operations.
- The final thorough cleanup occurs only after functional MVP review and owner acceptance. Removing superseded code safely within a milestone is appropriate when its replacement is verified.

## Essential pilot scope

The essential pilot journeys below remain the first acceptance checkpoint.
The owner also brought broader reporting, navigation, workbook formats and
browser automation into the completion scope. Use the expanded work below
alongside the JCL pilot checks. The live switch requires explicit approval.

| Area | Required for the pilot |
| --- | --- |
| Setup and counter | One Workspace, licensed register, flexible-bullet defaults, borrower and collateral, new and earlier-loan entry, printed ticket. |
| Servicing | Accepted balance, agreed interest, partial and full payments, receipt, ordinary redemption and custody, common error recovery. Verify existing bulk release and renewal if pilot operators use them. |
| Documents and cash | Verify the existing ticket, payment and release documents and Form E against actual records and a physical print sample. Confirm how the pilot will keep and reconcile each required register, cashbook and return. An accepted external method can satisfy a requirement where permitted. |
| Monitoring | Verify existing loan search, outstanding balance, overdue review and reconciliation with the accepted register. |
| Portability and recovery | Rehearse onboarding from a representative workbook, confirm all supplied facts and incomplete history are handled accurately, and prove full backup restore including issued documents and auction evidence. Document workbook limitations and reject unsupported restore paths before rollout. |
| Usability and release | Walk through the ordinary operator journeys, fix blockers, verify isolation, migration, recovery and commercial access, and obtain explicit owner acceptance. |

Move the following to future work. Retain the existing verified capabilities.

- Partial ownership claims, partial auction remittances, deficit offsets, completed-sale corrections and multi-pledge catalogues.
- New statutory form generators, notice automation, integrated cashbook features and additional returns when an accepted external process covers the pilot obligation.
- Additional visual layout variants and performance changes without a demonstrated workload need.

### Expanded completion scope

- In Phase 6, complete the owner dashboard and reports described below. Reconcile each metric to its source and give the owner routes to the underlying loans, custody or transactions.
- In Phase 7, extend XLSX exchange for the additional business records, including auction data. Keep the existing workbook contract compatible and exercise round trips, invalid batch rejection and retention of original references.
- In Phase 8, redesign desktop and mobile navigation around the primary destinations below. Keep counter actions easy to reach and verify which links are available to each role.
- In Phases 8 and 9, automate the first-time Chromium walkthrough and the supported legacy draft validation recovery even where HTTP checks already cover the workflow. Reuse existing fixtures and include the mobile counter and desktop owner views in browser acceptance.

Verify the pilot's operating method for forms, signing, records and filing.
On November 28 the owner confirmed that the existing advance interest and
deducted fees are part of current operations. Preserve those settings for
the switch and reconcile their recorded payout amounts. Keep research on
the applicable rate and charges in the statutory record as a follow-up.
Phase 10 remains subject to explicit owner acceptance of the integrated pilot.

Use one pilot Workspace and collect the remaining evidence together in the
[pilot acceptance review](#pilot-acceptance-review). Review the register,
ordinary counter journey, physical print and one reconciled business day.
Rehearse the supplied workbook and restore the matching database and private
media from the intended backup location. Check monitoring on the accepted
register and rerun focused checks for changes made during the review. Build
a statutory feature during the MVP only if the verified operating method
requires it.

## Phase 0 — Baseline, domain and statutory workflow definition

Inspect the repository, current-state rollout, live and historical creation/servicing paths, models, settings, documents, reports, imports, permissions and tests. Produce a concise coverage matrix indicating verified working, partial, missing, blocked or deferred. Do not infer functionality from filenames alone.

Define workflows for licence/series setup and expiry, borrowers and owners of pledged articles, counter disbursement, historical entry, collateral custody, payments, release, renewal/top-up, reminders, overdue management, exceptional redemption, auction, sale proceeds and surplus, corrections, daily cash and statutory returns. For each record actor, entry facts, rules, action/result, financial effects, documents, dates, exceptional cases and acceptance examples.

Use the Tamil Nadu Pawnbrokers Act, 1943, associated Rules, applicable amendments, notifications and local directions. Establish a traceability matrix linking legal provision, trigger, required data, responsible actor, output, signing/service/retention, current implementation, gap, acceptance evidence and any unresolved legal review. Distinguish statutory requirements, discretionary business settings and internal operational conveniences. Verify authoritative current sources and obtain informed review where necessary; do not hard-code a guessed legal interest limit or treat configurable terms as permission to violate applicable requirements.

Sources to start:
- [Act, India Code](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf)
- [Tamil Nadu government Rules PDF](https://www.cra.tn.gov.in/tnscs/Files/act/003b_Tamil%20Nadu%20Pawnbrokers%20Rules%201943.pdf) (previous fetch timed out; verify afresh)
- [Rules reference copy](https://indiankanoon.org/doc/77133003/)
- Existing repo ADR docs/adr/2026-11-21-current-state-lending-architecture.md and docs/plans/statutory-forms-and-notices.md.

Acceptance: agreed workflow map; current repository coverage; concrete implementation gaps; verified legal source references or explicitly tracked open questions. Begin UX journey sketches now; implement and validate UI with each vertical slice rather than delaying it.

## Phase 1 — Licence, series, numbering and chronological integrity

Series configuration: parent licence, name, optional prefix, digit padding, minimum and maximum integer sequence, locked flag. Store numeric sequence independently of display formatting; ensure printable identities remain unambiguous within their licence/series context. Use database uniqueness equivalent to (series_id, sequence_number).

Suggestions:
- Empty series: minimum number. Ordinary counter entry: maximum recorded sequence + 1, with today's business date if valid.
- Number-first historical entry: show inclusive permissible issuance dates from the closest lower and higher recorded numbers. Apply only the available boundary. Suggest a sensible date within that range; the owner confirms the actual date.
- Date-first historical entry: suggest the lowest unused compatible sequence in the configured range; allow another valid choice. Ordinary counter entry prefers the next sequential number. If no compatible number exists, explain why.
- Suggestions are editable. Preserve deliberate user selections and surface conflicts rather than silently changing them.
- No persistent number counter, reservation, optional starting number or cutover field. During partial paper migration, suggestions reflect known digital records; owner confirms the actual paper number and may enter the next live number manually. Subsequent suggestions advance naturally. Unrecorded gaps may correspond to paper tickets.

Invariant: for any saved loans A and B in the same series, if A.sequence < B.sequence, A.loan_date <= B.loan_date. Same-day loans are valid. Actual issuance date is distinct from created_at. Loan dates cannot be in the future. Release dates independently reflect actual redemption and may be out of issuance order. Validate both date and number on every relevant write, including corrections and bulk import. If data already violates the invariant, identify conflicts and preserve original records for owner reconciliation; never silently renumber or alter dates.

Protect issued numbers and series identity from ordinary reassignment, reuse, deletion or overwrite, including cancelled/released loans. Protect prefix/padding after issuance and restrict range changes to preserve existing identities. Lock prevents additional loan recording, including historical entries; servicing remains available. Date corrections preserve chronology. Serialize chronology- and number-changing writes within each series, including lock/range changes, and validate transactionally with uniqueness constraints. Handle race conflicts intelligibly.

Derive capacity, used count, unused count, gaps, last number/date, remaining sequential capacity and next suggestion. Distinguish locked, sequentially exhausted (earlier gaps may remain), fully exhausted and open. Avoid redundant stored states.

Acceptance: empty/new/same-day cases, date-first and number-first, backfill between neighbors, invalid date boundary, cross-series independence, paper jump, duplicate and concurrent writes, locked/exhausted series, retained released numbers, corrections, batch conflict handling, export/import fidelity. Verify database migration of existing formatting and identities.

## Phase 2 — Lending settings and agreed terms

Retain workspace, licence and series hierarchy with field-level inheritance: series override > licence override > complete workspace defaults. Use one simple scoped settings representation where practical, distinguish inherited from explicit false/zero, constrain scopes to their parent workspace, and centralize resolution. Settings UI shows effective value and its origin, permits override and reset to inherit.

Consolidate existing economic policies, metal rates, fees, product/version dependencies and calculation parameters around actual operational requirements. Retain supported relevant defaults: metal-specific interest rates, tenure, interest method, minimum first-month period, partial-month method and slab parameters, capitalization if required by supported agreements, rounding, advances/charges, origination valuation and LTV guidance/exception handling. Verify applicable legal constraints. Avoid introducing new configurable dimensions without a concrete requirement.

Save actual agreed contractual terms directly on the loan and each collateral. Collateral principal and agreed rate are authoritative; loan principal is the sum of allocations; loan effective rate is principal-weighted and calculated precisely. Interest is computed from individual allocations and agreed rules, with explicit rounding and handling of mixed metals. Preserve sufficient parameters to calculate correctly over the loan's life. Settings changes affect subsequent suggestions in inheriting scopes while existing agreements retain recorded terms. Historical entry accepts actual terms without reconstructing old policies or product versions. Overrides are explicit, authorized and validated.

Replace effective-dated policy/revision management for ordinary entries with editable settings and lightweight change history. Reuse legacy policy data and calculation contracts during migration where necessary for correctness; reconcile historical and existing loans, preserve prior terms and issued documents, flag genuinely unknown terms rather than infer them from today's defaults. Retire policy reviews, revision chains and obsolete product paths after dependency verification.

Acceptance: inheritance and independent fields, reset, zero/false, overrides, concurrent saves, mixed gold/silver and any supported metals, unchanged existing loan calculations after settings update, historical entry, renewals, export/import, authentic policy-data migration and authorization.

## Phase 3 — Calculation and servicing

Use recorded contractual facts, collateral allocations, accepted current balances and relevant payment records in a deterministic, common calculator. Reuse proven interest calculation methods. Resolve the limited legacy-only current-state payoff suggestion found in the prior source review. Provide date-based payoff estimates for current-state loans, including historical entry and current counter loans.

Define interest calculation boundaries, minimum periods, partial-month methods, rounding, advances, accrual/recognition dates, principal changes, interest paid, and corrections. Explicitly handle partial repayments across differently priced collateral: use a documented allocation rule or operator allocation that preserves item-level correctness. Prevent double-counting against accepted balance positions; do not invent unavailable pre-migration payment history. Clarify how opening balances and dates are confirmed. Keep one operational balance authority and avoid permanent event replay/parallel financial ledgers.

Complete search, payment collection and receipt, settlement estimate, actual payment and release date, redemption/custody handover, renewal/top-up and relevant bulk workflows. Preserve actual cash and payment history, no duplicate settlement on retry, and release only after applicable settlement and eligibility checks. A release retains the original loan number. Historical financial corrections are authorized and logged.

Acceptance: worked examples for supported calculation conventions, mixed-metal principal changes, zero/partial/full payments, as-of dates, accepted balance boundaries, release and renewal, cash movement, stale/conflicting submission, rounding and migrated loan comparison. Have the owner review representative calculation results before declaring this phase accepted.

## Phase 4 — Complete pawn lending workflows

Reuse existing working borrower, collateral/custody, communications, auction and handover features where appropriate; verify their compatibility with current-state records. Close missing or incomplete paths identified in phase 0.

Ordinary flow: select licence/series → number/date → select/create borrower → collateral/terms → confirm paid-out record → pawn ticket. Historical paper records are actual past events and must not be counted as today's new cash payout.

Support everyday payments, individual and bulk redemption, documents, reminders, loan renewals/top-up, overdue review, collateral custody and corrections. For special scenarios expose contextual actions: lost ticket; agent/representative; death/legal representative; assignment/transfer; third-party ownership claim; court/police restrictions; notices and prescribed declarations. Validate exact requirements under Section 8 and associated Rules; capture actual signed documents or service facts where applicable.

For unredeemed pledges, implement or complete eligible auction workflow according to verified statutory requirements: notices, auctioneer handover, catalogue, readiness, actual sale, recovery, charges, surplus and unclaimed surplus handling. Keep redemption possible where legally appropriate; preserve actual dates and external evidence. Do not fabricate authority approvals, signatures or service outcomes. Ordinary reminders are distinct from prescribed notices.

Acceptance: each workflow demonstrated with fictional records via its normal UI entry point, including exception and failure cases, permissions, correct balances/custody and applicable outputs. Where a legally material path is unresolved, track it explicitly and do not claim that the product supports it fully.

### Work deferred after the essential Phase 4 checkpoint

Proceed to Phase 5 under the [essential pilot scope](#essential-pilot-scope).
Keep completed exceptional paths in the integrated regression checks.

## Phase 5 — Statutory documents, registers and cashbook

Start by reconciling the existing pledge book to current-state loans and
payments. Then verify the ordinary pawn ticket, payment and redemption
documents and the minimum cashbook and required reporting for the pilot.
Use the inventory below to check acceptance. For each applicable obligation,
record the in-app or external procedure, who performs it and a verified
sample. Prescribed output automation and additional report layouts are future
work when that procedure covers the obligation.

Implement and verify the current requirements from phase 0 against existing statutory forms/notice plan. Candidate inventory (verify current authoritative wording and applicability):
- Licence application (Form A) and authority-issued licence (Form B; record/attach actual issued licence).
- Special redemption declarations/notices (Forms C, D, D-1 through D-8).
- Pledge book (E), pawn ticket (F), sale book (G), redemption receipt (H).
- Account-copy certification (I/J), passbook (K), auctioneer register (L, responsible auctioneer), half-yearly return (M).
- Cashbook with actual cash balance and reconciliation; receipt for payments; statement of account; auction notices/catalogues and surplus notices.
- Applicable bilingual wording, signature fields, prescribed layout, retention, inspection and access requirements.

Generate report outputs from canonical business records, reconcile original issuance dates/amounts, actual payments and actual redemption/sale dates. Preserve issued document integrity and required retention. Imported historical records must disclose missing data rather than fabricate. Clearly identify draft/issued documents and actual signatures or external approvals. Ensure individual and bulk printing, paper-friendly layouts, authorized exports and practical corrections. Cashbook should be a straightforward operational cash register with opening balance, cash in/out, non-loan cash entries, closing actual cash and reconciliation, enough for applicable statutory requirements; avoid broad general-ledger redesign.

Acceptance: authoritative form/field matrix; fictional populated samples and physical print review (including Tamil as required); half-yearly return reconciled to recorded advances and principal/interest recoveries; cashbook reconciliation; past/current/closed/auction loans and partial migration cases; inspection access, retention, archival and reprint correctness. Record any required professional/local authority review before production use.

The fictional Chromium counter journey produced a ticket, partial-payment
receipt, release memo and facing-A4 Form E working preview for the same loan.
The seven PDF pages were rendered and reviewed digitally. The ordinary release
memo now keeps the signatures with the settlement on one sheet and displays an
unrecorded release valuation explicitly. Form E uses appraisal evidence saved
at live issue when available. The sample reconciles Rs 500 principal, Rs 100
part-payment, Rs 400 settlement and the original Rs 1,000 appraisal.
Physical print review and local-language forms remain open. The [cashbook and
return rehearsal](domain/pawn-mvp-statutory-traceability.md#cashbook-and-return-rehearsal)
reconciles a fictional day with both physical cash and UPI. The existing cash
reports include confirmed current-state payouts, ordinary receipts and
reconciled releases and confirmed renewal cash. They withhold affected cash
totals when payout, settlement, renewal or auction
evidence remains unresolved. Confirm the prescribed cashbook, operative
filing date and actual pilot-day reconciliation before release.

## Phase 6 — Monitoring and business reporting

Keep current monitoring settings independent of agreed loan terms. Simplify current risk and valuation rules, retain useful thresholds, maturity/overdue classification, current LTV, price/appraisal freshness, and action-oriented views. Prefer calculation from current records and rates where practical; measure performance before retaining/adding background or cached assessment machinery. If cached, treat assessment as replaceable and invalidate relevant changes. Verify live rate changes and stale/missing data behavior.

Provide owner dashboard, daily activity (recorded versus business dates where meaningful), portfolio outstanding principal/interest, recoveries, borrowers, collateral holdings and custody, gold/silver exposure, maturity/overdue and LTV risks, licence/series statistics, cash movement and interest received. Reconcile each total against canonical records and support useful filters, drill-down and exports. Keep statutory reports separately identifiable.

Acceptance: representative multi-licence/series portfolio, closed vs active distinctions, valuation changes, stale rates, repayment/release/correction updates, reconciled reports, practical responsiveness on approximately 1,000–5,000 active loans and existing larger supported workloads where feasible.

The loan cash daybook, its export and monthly business statement include
ordinary current-state payment receipts on their recorded business dates.
Voids identify the original receipt and void dates. Totals remain unavailable
for affected amounts until the actual cash outcome is reconciled. Current-state
releases appear at the handover date. The final receipt carries the cash once
when payment happens at release. A handover after earlier settlement carries
zero additional cash. The monthly statement counts supported full releases.
Auction payments linked to remittance stay out of ordinary receipt totals
because they describe the allocation to debt. Same-day loan entry records
the confirmed payout date and net cash in the append-only origination audit.
The daybook shows net cash paid and records upfront deductions in separate
columns. Later changes to the loan agreement leave the saved cash entry
intact. Earlier entries and older origination records without this evidence
leave payout amounts unresolved. Current-state renewal records carry a signed
net payout. Reports use that record for the actual amount collected or paid.
The source loan and its register carry the cash and renewal count. A
successor-only view names the source loan. Carried principal and interest
offsets stay outside cash totals. Collection components remain unresolved
when the record provides only the net amount. Auction remittance contributes
the net proceeds actually received on the receipt date. The linked payment
supplies the debt allocation and contributes no second receipt. Claims paid
to pawn-ticket holders and deposits of unclaimed surplus contribute cash
outflows on their recorded dates. Money order despatch and undelivered
returns require reconciliation for the dates and amounts of funding and
refunds. Earlier auction records without actual receipt evidence remain
unresolved.
Forty-two PostgreSQL regressions passed, including receipt entered with a
sale, receipt entered later, partial recovery, paid claim, unclaimed deposit
and money-order exceptions.

Today and the Business dashboard now include current-state issues and
ordinary receipts alongside retained event-backed records. The cards use
business dates. A linked release payment counts once, and an unresolved
void or release prevents a complete receipt total. Business counts
renewals separately. Both screens link to the loan cash daybook for the
selected dates, where renewal and auction cash are visible. Sixty-seven
PostgreSQL and Chromium checks passed, including payout, payment, void,
handover, renewal, auction exclusion and desktop and mobile dashboard views.

In current-state workspaces, Reports offers Daily activity for the
selected business date. It uses the cash daybook sources with a separate
recorded date column. Auction disposal appears at its business date.
Remittance and its debt allocation contribute cash once on the receipt
date. Licence, series and loan or borrower filters carry through to exports.
The recorded date describes when a source row was saved in this Workspace,
including records created by a workbook restore.
Sixty-four PostgreSQL tests passed, covering a backdated receipt, separate
auction sale and remittance dates, CSV/XLSX/PDF, and the legacy correction
page used by workspaces outside the current-state rollout.

On the upgraded November 24 restore, an authenticated read-only check of
`3a0c6faa` compared saved event amounts with each row and total on Cashbook,
Daily activity and their CSV downloads. JCL matched 13 disbursals and two
release receipts on November 23. JSK matched six disbursals and six release
receipts on November 21. Lakshmi matched 13 release receipts on November 23.
Its 17 disbursals on that day recorded proceeds only. Both reports preserved
the known receipt amounts and marked the complete cash totals unavailable.
The owner still needs to reconcile the selected JCL day to the actual till
or paper cashbook.

The Today and Overdue payments queues use the accepted current-state balance
at contractual maturity. A part-paid loan is due on its maturity date and
overdue the next day. Unavailable historical balances go to review. Legacy
repayment schedules remain the source for scheduled loans. Seven focused
PostgreSQL and Chromium checks covered the due-date boundary, the overdue
page, queue navigation and access.

Licence, register, maturity, loan year and borrower reports now read
accepted current-state balances for ordinary loans. Retained loans still
use their recorded transaction evidence. Dates before an accepted balance
show as unavailable. Loans with unknown issue dates are counted separately,
and metal and custody totals link to the matching collateral inventory.
Fifty-seven PostgreSQL tests passed, including a part payment, a maturity
boundary, drill-down parity and CSV export.

The monthly statement includes accepted current-state principal at supported
opening and closing dates. Dates before the latest accepted balance remain
unavailable for loans that had already been issued. Where complete movement
history is unavailable, the statement preserves known principal subtotals
and keeps actual cash rows available from their transaction sources.
Interest ageing shows recorded principal, interest and fees for accepted
loans. It uses valid receipts for the latest interest payment date and leaves
monthly attribution unavailable when the accepted balance does not supply it.
The per-loan payoff calculator remains available for settlement estimates.
Sixty-two PostgreSQL regressions passed, including payment and void, CSV
export, and prepared report jobs. The monthly selector reconciled the
principal total for 2,500 synthetic accepted active loans in 1.07 seconds
and 24 queries on the local test database. The synthetic cohort measures
accepted-row reads. Each loan's actual transaction history still needs
verification on the pilot data.

A one-pass selector check on `96472c63` used a separate local clone upgraded
from `0121` to `0129`, with a restricted read-only connection. The largest
Workspace had 2,441 active legacy loans and 29,953 ordinary records overall.
One ticket search took 0.40 s and the overdue queue took 1.55 s. The
portfolio balance selector took 60.24 s. Both reporting paths counted 1,528
overdue loans, with no reported balance or schedule errors. A profile traced
most summary time to loading and validating archived closed-loan evidence.
The Portfolio summary page offers Prepare report above 1,000 records and
uses the existing worker for the full calculation. The preparation gate took
1 ms on the clone, and a restricted worker pass returned a matching Ready
result in 66.55 s on an uncapped worker. With the checked-in half-CPU and
512 MiB limits, the previous selector reached the memory cap and the trial was
stopped. Totalling one batch at a time finished in 82.55 s under those same
limits with 286.1 MiB peak process memory. The completed report hashes matched.
The interrupted job published an explicit failure with no partial result.
These are local measurements on legacy data. Verify the report worker and
current-state mix in the intended pilot.

## Phase 7 — Data portability and operational recovery

Preserve and simplify the current-state XLSX contract. Inspect existing workbook implementation and review shared exchange format where provided. Data exchange must include the records necessary for accurate relationships, licence/series identity, sequence/date, borrower, collateral, agreed terms, active/closed loans, payments, accepted balances/dates, relevant rates/settings and required operational data. Document columns, types, units, keys, validation and version. Where attachments/issued statutory documents require separate backup, document and test their inclusion through the appropriate recovery mechanism.

Support onboarding from historical paper records, validated whole-workbook import into a prepared empty workspace, atomic application and clear row-level errors (duplicates, chronology, invalid dates, referential errors, totals). Preserve original terms and identities. Avoid silent overwrite/renumbering or fabricated history. Keep non-overwrite exchange behavior. Reconcile exports with original records and test actual restore, including relevant files and settings, permissions and workspace isolation. Distinguish portable exchange from full recovery where their contents differ.

Use the existing [consistent recovery procedure](flows/loan-candidate-recovery-lo06.md#consistent-recovery-checkpoint)
for the pilot checkpoint. Record the database snapshot, matching private media
manifest and compatible reader. Verify original issued bytes and auction evidence
on restore. The recurring database dump covers database references. The private
media checkpoint supplies the files those references identify.

Acceptance: export → import → export round trip, no silent loss or duplication, invalid batch rollback, prior/current records, mixed rates/terms, series chronology, closed loans, payment and custody integrity, reconciled totals, documented backups and successful restoration in a safe test environment.

### Representative workbook rehearsal

The fictional round trip uses two borrowers and four loans across two registers,
including two equal printed numbers, gold and silver, two agreed rates, partial
receipts, a dated release and a closed position with an unknown original date.
It compares all five sheets after remapping generated row IDs to their business
references. The restored chronological register suggests ticket 9 after tickets
7 and 8. The importer rejects the missing issue date in a chronological register
before writing any loans or borrowers. The original legacy register retains that
record and its unknown date. Reapplying into the populated destination is refused.
The 37-test Business Data suite passed. The fixture reconciled Rs 925 outstanding
principal and Rs 575 in recorded principal payments across both exports.

The separate legacy Business Package formats retain their published setup rows
and restore legacy counters in their original mode. Their exporter detects
chronological numbering and saved current lending defaults that the older
formats cannot represent. Business Data remains available for workbook records
with prepared destination setup. Full recovery retains the original settings
and private files.

For real pilot onboarding, prepare each matching licence, register and product
before applying the workbook. Review chronology per register and retain legacy
mode where original dates cannot yet be verified. Use full recovery for issued
PDFs, original auction notices and private attachments.

A production-size read-only rehearsal on the isolated JCL November 24 copy
exported and previewed 29,953 loans, 5,919 customers and 3,331 collateral
items with the candidate code. Its 2.78 MB workbook expanded to 31.01 MB,
within both import limits. The preview ended before apply. The earlier JCL
reconciliation worksheet is retained as review evidence. The owner-supplied
pilot import sample still needs to be selected.

An administrator can export auction attempts, actual sale and remittance
facts, linked payments, disposed items and surplus evidence alongside
ordinary workbook data. The [workbook contract](implementation/simple-business-xlsx-20261121.md)
documents units and relationships. Thirty-eight PostgreSQL checks passed
at the export checkpoint, including the original workbook round trip and
export of a completed sale with later remittance and surplus follow-up. The test
reconciled INR 625 received, INR 520 applied to debt and INR 105 in surplus.
A prepared empty Workspace can restore completed current-state sales,
their disposed items, linked payments and surplus follow-up. Existing
issued documents, private attachments and unsupported auction history
still require full recovery.
Forty-one PostgreSQL checks passed. The destination re-export retained
the auction number, remittance reference and money-order evidence.
The restored daybook counted INR 625 once. Mismatched remittance and
invalid surplus left the destination empty and its ticket sequence intact.

### Local recovery evidence

The fictional `drill02` rehearsal at `32211b65` migrated a fresh local PostgreSQL
database, recorded a pledge and completed its auction with later remittance.
A PostgreSQL custom dump and separate private-media archive restored into a
new database and media directory. All seven private files matched by SHA-256.
The authenticated ticket and auction memo routes returned the same issued
bytes. The restored catalogue, three evidence attachments, handling events,
sale, dated remittance, payment and collateral custody matched the source.
A restricted reader saw two document issues, one catalogue and four handling
records in the owning Workspace and zero in the other tested contexts.

The rehearsal used a local filesystem and separate databases in one local
PostgreSQL service. An owner-supplied workbook and a restore from the intended
pilot backup location with matching private media remain open.

## Phase 8 — Product UX, navigation and usability

Design around the actual domain workflows; validate each slice as it is completed, then unify the experience. Retain appropriate Django/Bootstrap/htmx conventions and responsive layouts. User priorities: clear terminology, minimal steps, predictable navigation, immediate feedback, focus, keyboard-friendly counter operations, mobile/responsive support and practical printing.

Primary navigation: Home, Loans, Borrowers, Monitoring, Cashbook, Reports, Settings. Provide clear licence/series context and accessible selection. Home should expose Record loan, Receive payment, Release pledge, Find borrower and Print as useful quick actions. Loan details unify borrower, collateral/custody, agreed terms, balances, calculator, payment history, servicing actions, documents and special actions. Use contextual menus/sections for rare cases and simple settings inheritance controls. Support onboarding from first business, licence, series and lending defaults to first loan. Provide clear empty states, errors, success states, loading feedback and recovery from stale submissions.

Create a coherent UX specification with navigation, screen map, key journeys, interaction details and acceptance criteria. Conduct real browser walkthroughs for first-time and returning operators using fictional data, including bulk and print workflows, errors and responsive layouts. Improve confusing paths instead of adding explanatory burden. Assess actual missing screens and reuse appropriate components.

Acceptance: owner can independently set up and complete ordinary workflows with minimal friction, finds exceptional actions and reports, recovers from errors, and can confidently understand numbers, dates, terms, balances and printed outputs.

Workspace navigation now links directly to Overdue payments, Loan Health for
users with Loan Setup access, and the existing loan cash daybook. Chromium
verified the new destinations and active links alongside workspace switching
and the mobile menu. In current-state workspaces the sidebar now uses Home,
Loans, Borrowers, Monitoring, Cashbook, Reports and Settings. Monitoring
opens overdue work and links to custody and authorized Loan Health. Home
links to release and pledge-book printing, with release limited to users
who can record it. Cashbook opens the loan cash daybook described in Phase 6.
Fifty-seven focused checks passed, including desktop and mobile Chromium
navigation, read-only access and existing dashboard journeys.

A follow-up usability review of the fictional JCL trial found Releases buried
below loan results and Collateral hard to locate. Current-state Loans now shows
Loans, Releases and Collateral together above the search controls. Releases
places its handover action beside the heading for authorized users. The two
browse lists explain when records first appear and distinguish this from
filters with no matches. Paper-book progress and retained imported documents
share a contextual section in Loans.

A populated fictional rehearsal covered the Borrowers list, borrower record,
Loans list and current loan detail. Borrowers now uses consistent labels,
with filters under More filters. The borrower record provides a direct New
loan action and a view of active and closed history. Secondary borrower
sections stay available under More. The loan list links each ticket and
borrower once, displays accepted balances when requested, and opens the
current-state payment form for accepted loans. Loan detail puts payment,
release and ticket printing first. Back to results restores the validated
Workspace search and filters, including after opening a payment form.
The desktop walkthrough and 45 focused PostgreSQL checks passed. Chromium
also checked the borrower list, record and history and the loan list and
record at 390 px and 1440 px. Filters and both More menus opened with the
keyboard and let focus move into their controls. The Loans destination stays
highlighted on current-state loan detail. The owner walkthrough still needs
the actual counter device and includes physical printing.
A navigation follow-up keeps Loans selected when staff open New Loan in a
current-state workspace. The mobile Chromium journey checks the public New
Loan route and continues through payment, release, and document download.

On November 28, a read-only inventory checked ticket layout assignments for
all seven active production Workspaces. All four JCL registers use the
existing JCL A4 Side By Side profile on one landscape sheet. Both JSK
registers use JSK A5 Both Simplex on two portrait sheets. Lakshmi's two
registers use the built-in two-page A4 portrait ticket. The other four
Workspaces have no active register assignment. One official PDF per
lending Workspace matched its stored hash in private storage.

The local comparison used the same restored setup in the deployed source
and the candidate. JCL's assigned sample, JSK's assigned sample and
Lakshmi's built-in ticket matched pixel for pixel. The four JCL background
files came from the retained accepted cutover layout bundle. Its package
hash matched the manifest and all four file hashes matched the published
production layout. The candidate restores the earlier built-in ticket
fields and collateral table. A ticket with an assigned chronological number
includes the register to distinguish equal ticket numbers. Existing issued
PDFs still use their archived bytes. Confirm alignment on the actual JCL and JSK
printers before the release. Form E now prints a single item's rate without
a leading item number. The separate JCL loan-media recovery rehearsal
still needs its protected database and media pair.

The authenticated New Loan journey on `3a0c6faa` issued a fictional ticket
in each restored lending Workspace through the ordinary PDF route. JCL
issued one A4 landscape page, JSK two A5 portrait pages, and Lakshmi two A4
portrait pages under their saved layouts. Reprint returned the original PDF
bytes with the same issue ID and stored hash in every case. All test writes
rolled back. A separate query found the original 47,862 loans and no test
borrower in the restored database.

The 47-test counter batch found one stale assertion for the old ticket
preview wording. The corrected test checks the automatic register label and
assignment on save. It passed a five-test rerun with both Chromium layouts
and the filtered-return checks.

The fictional 390px Chromium counter walkthrough covers payout review,
suggested number and ticket, partial principal payment and receipt, settlement
and borrower handover, and the closed loan's documents. It found the receipt
outside the visible payment columns. The receipt is now under the payment date
and the browser check verifies it fits within the initial table viewport.
Four focused Chromium tests passed, covering this journey, earlier-date
entry, register conversion and dashboard search.
The browser walkthrough uses a prepared Workspace and borrower. A separate
HTTP journey under a restricted database role verified creating a Workspace,
explicitly activating its trial, saving a licence, chronological register and
current defaults, enabling flexible bullet, and issuing the first loan.
The loan used the suggested number, saved rate and appraisal-based valuation.
The focused PostgreSQL rerun also verified that a fictional loan configured
with zero deductions pays the full Rs 500 principal and saves zero advance
interest and zero deducted fees. For the existing pilot setup, reconcile
the configured deductions to the recorded net payout.
First-time setup and physical printing remain part of the owner walkthrough.
First-time browser setup and legacy draft validation recovery passed in
Chromium against the restricted PostgreSQL role. The first journey creates a
workspace, explicitly starts its trial, saves a licence and chronological
register, sets lending defaults, enables flexible-bullet lending, adds the
borrower and downloads the first issued ticket. The legacy check verified
desktop and mobile recovery after invalid net weight and saved the corrected
draft with its borrower, register and collateral intact.

New Loan prefills one editable ticket number for chronological registers.
Changing the issue date refreshes an untouched suggestion. Explicit ticket
numbers remain in the form for review and validation, and save rechecks the
number against the register. Four focused PostgreSQL journeys verified the
first loan, earlier entry, manual and duplicate ticket handling, release,
and selection of a legacy register.

For a same-day current-state loan, a fresh buying rate prefills an editable
staff appraisal from net weight and purity. A manually entered appraisal
stays in place. Missing or stale rates leave appraisal entry to the operator.

## Phase 9 — MVP review and pilot acceptance

Run integrated acceptance against the current branch. Verify:
- Workspace isolation and authorization across normal routes and imports/exports.
- Number/date invariants, saved agreed terms, financial calculations, payment and custody consistency.
- End-to-end business journeys and exact statutory coverage matrix, with unresolved obligations identified explicitly.
- Migration on representative existing data in a safe environment, backup/restore, report reconciliation and unchanged earlier issued documents.
- Relevant Django/PostgreSQL regression suite, migrations/checks, concurrent operations, browser journeys, real-world print samples and performance.
- Onboarding and commercial access/billing foundations already required by the existing product; verify readiness and explicitly track any blockers rather than invent new monetization initiatives.

Prepare a concise MVP acceptance report with evidence, remaining known limitations, release readiness, reconciliation and rollback/recovery considerations. Seek owner review and explicit agreement that the MVP scope and behavior are settled before final cleanup. If accepted, proceed to the final phase. Do not count incomplete statutory obligations as delivered.

### Pilot acceptance review

The local candidate at `233297be` passed 136 integrated Django and Chromium
tests across current-state lending, reporting, Business Data, trial and access
rules. A further 15 tests passed for simultaneous numbering, retry, first
print, payments and interest. Nine browser-script tests passed for rate
readiness. Django system checks, model/migration drift detection and the
pending-migration check on the fictional recovery database also passed.
These runs used the working checkout with the previously retained reminder copy
edit. Exact-revision PR checks and current-state pilot response times remain open.
The earlier-date Chromium check passed a focused rerun with assertions that
the borrower balance finished rendering after each entry refresh.
The committed application at `03cec3b0` passed 175 Django/PostgreSQL tests
from a tracked-source archive for current-state origination, interest,
payments, documents, reporting, Business Data, trial and operator journeys.
The model/migration drift check and 14 JavaScript tests for rate readiness
and dashboard navigation also passed from that archive.

The clean tracked-source export of `25b52500` passed 20 JavaScript
tests covering counter entry, rate readiness and dashboard navigation.
Django system checks and model/migration drift checks passed. The disposable
test database reported no pending migration for that revision. The public
production landing page returned HTTP 200 on 28 November at 11:42 IST.
The read-only host preflight later on 28 November confirmed production is
running the GitHub main revision `0db72152` at Loans
`0113_current_state_dated_release`. Web, monitoring and reports share image
`sha256:5934eab5560fdc3afc7b54fe2fa1ed40a91626d34a54bd1413e40e09277ebe78`
and their static binding. Restricted read-only database access and HTTPS
passed. About 26 GiB was available against the 8 GiB baseline preflight guard.
Current-state lending is already enabled for all Workspaces and Business Data
is enabled. Use those settings when comparing the candidate to the live counter.
The host reported the November 28 09:30 IST backup healthy with an off-server
database verification receipt at 09:31 IST. This probe read existing receipts.
The matching private-media pair and candidate-specific staging reserve still
require verification.

At 13:20 IST on 28 November, a repeatable-read query of the live database
found 48,007 pawn loans. All 6,210 active loans had a ticket and an accepted
current-state balance (JCL 2,408, JSK 1,462 and Lakshmi 2,340). None were
in the four other workspaces. No duplicate groups matched the candidate's
printed-ticket, payout-evidence or auction-surplus uniqueness rules. There
were no draft or approved loans and no open pawn auctions. Repeat these
checks after pausing writes and before applying the migration. This was
a read-only check of existing rows on Loans `0113`.

At 12:58 IST on 28 November, the live commercial policy allowed writes in
JCL, JSK and Lakshmi. The read-only policy projection, assuming no access
change, keeps JCL writable in grace until 6 December 00:00 IST and JSK until
31 December 00:00 IST. Lakshmi becomes read-only on 2 December at 00:00 IST.
Treat these dates as a separate continuity check immediately before a release.

The same committed export passed 165 PostgreSQL and Chromium tests, including
first-time setup and issue, counter payment and release, legacy origination
layouts, Business Data, reporting jobs, trial access and Workspace isolation.
Using that export, the full Django upgrade from Loans `0113` to `0131` passed on
a separately named local copy of the November 24 production restore. Fingerprints
of ticket number, register, original date, state and principal, plus balance,
payment, release and issued-document references, matched for JCL, JSK and
Lakshmi. The copy contains 47,862 ordinary loans, of which 6,235 were active
legacy loans at backup time. These figures describe the pre-cutover backup.

On the upgraded restore, `tenancy.E021` flagged missing grants for the restricted
runtime login on the new lending-settings table and its sequence. The
[existing-role grant procedure](implementation/postgresql-runtime-role.md)
repaired the local copy. The database deployment
checks then passed. The restricted role saw zero unscoped loans and zero
foreign loans when inspecting each of the three Workspace scopes. Verify the
same check using the actual release runtime connection after migration and
before reopening lending. The rehearsal covers database records and issued
document references. The matching private-media backup remains part of pilot
recovery acceptance.

#### Pre-reopen rollback reader rehearsal

An exact source export of the currently deployed `0db72152` passed its
runtime startup guard against the isolated database already upgraded
through Loans `0131`. With the installed lending and Business Data flags
enabled and a read-only restricted database connection, each of JCL, JSK
and Lakshmi opened the loan and borrower lists, New Loan, an active loan,
an imported closed loan and Cashbook. The test used disposable application
configuration. This covers 18 authenticated reads of pre-release records.
The rollback decision still depends on a verified pre-reopen recovery point.
Writes by the old release and reads of new candidate transactions were
outside the rehearsal.

#### Local compatibility check across JCL, JSK and Lakshmi

The committed application at `25b52500` passed six counter checks on the
separate upgraded November 24 restore using that day's business date. The
restricted runtime role and each Workspace's owner were used. With the
current-state switch off and then on for each Workspace, the authenticated
loan list, borrower list, New Loan entry screen, cash daybook and an imported
closed loan opened. Each mode then recorded a payment and completed a full
release on one representative existing loan, returning the collateral.
Current-state runs first reconciled the sampled loan's accepted position.
Each scenario rolled back. An independent check matched the pre-test loan,
active, balance, payment, release and issue counts in all three Workspaces.
Six further authenticated submissions on the same restored data passed
preview, confirmation, ticket assignment and detail display. Current-state
New Loan recorded the reviewed payout in JCL, JSK and Lakshmi. With
current-state lending disabled, JCL and JSK passed direct origination and
payout. Lakshmi passed its configured paper-record entry and retained its
disbursal history. Each submission used a fictional borrower and rolled back.

With the existing advance-interest and fee rules, the authenticated New
Loan and top-up renewal journeys reconciled the saved deductions and
actual cash totals in Cashbook for all three Workspaces on the local
copy. The renewal recorded cash once and retained the collateral.
Lakshmi's restored rates first produced the stale gold quote warning
on renewal. The same review passed after recording a fresh fictional
quote. All test loans, renewals and the quote were rolled back.

At 13:36 IST on 28 November, the production quote selector returned current
gold and silver quotes for Lakshmi (three calendar days old) and JSK
(six days old). JCL's quotes were eight days old against its seven-day
limit. Refresh quotes through Rates before JCL quote-based lending or
renewal. Check freshness again on the actual walkthrough date.

A separate local replay covered servicing already accepted by the live
revision. On an isolated November 24 restore copy at Loans `0113`, exact
`0db72152` source accepted one existing active loan and recorded a
fictional principal payment in each lending Workspace. The `ae4436fd`
candidate migrated that copy through `0131`. The restricted runtime
role confirmed that the earlier payment and its accepted principal,
interest and fees matched the recorded audit, then recorded another
principal payment, completed full release and confirmed zero due and
returned custody. All three post-upgrade scenarios rolled back.

The fictional private-media archive still matched all seven restored files.
The local media paths checked contained none of the 869 issued JCL PDFs
referenced in this database copy. On 28 November, the production document
references for JCL through the November 24 backup time matched the restore
across all 869 issue IDs, artifact references and recorded hashes. Three
samples also matched their live private-storage PDF bytes. Only aggregate
results left production. The bounded inventory of the production deployment
and backup directories found no dated private-media archive paired with the
November 24 restore. The verified live storage is a source for a recovery
checkpoint. The pilot still needs a verified private archive and a cold
restore of the matching pair.

The existing storage reference registry passed coverage for all 19 installed
file fields on the local candidate restore. It identified 12,927 distinct
JCL objects, including issued documents, retained historical evidence, photos
and templates. The 869 PDFs alone are only part of the checkpoint. On the
fictional cold restore, all seven references matched the archive and the
restored files, and both issued PDFs matched the hashes recorded in the
restored database.

A metadata-only comparison found all 12,927 of the November 24 JCL
references in live private storage. Their listed sizes total 333,249,793
bytes. The comparison transferred only key fingerprints to the source
host and returned counts and sizes. This confirms source availability at
the time of listing. Record the selected private checkpoint destination,
capture the referenced bytes and verify the restored pair before accepting
recovery.

#### JCL pilot register

The owner selected JCL. Use `LINODE-11` for the first pilot rehearsal. The
retained 24 November backup copy, upgraded locally through Loans `0129`, has
831 issued tickets and 442 active legacy loans in this register. The built-in
read-only reconciliation preview, run under the restricted runtime role,
accepted all 831 tickets and found a next suggestion. It reported issue-date
order conflicts in the other three open registers, `LINODE-10`, `LINODE-4`
and `LINODE-8`. Keep those registers on their existing numbering rules until
their dates are reconciled against the paper books. Current-state lending
enables origination across a Workspace, while chronological numbering enables
one register at a time.

At 13:08 IST on 28 November, a read-only check of the live JCL register ran
the candidate's printed-ticket parser and chronology rules against the
saved ticket numbers and issue dates. With a review minimum of 1, all 850
issued tickets in `LINODE-11` passed, including the register's 439 active
loans. Its licence was within the saved dates and the calculated next
suggestion agreed with the saved counter. `LINODE-10`, `LINODE-4` and
`LINODE-8` still showed issue-date order conflicts. This check returned
only aggregate results. The paper book comparison and a fresh digest from
the migrated candidate are still required before changing numbering mode.

Confirm `LINODE-11` against JCL's current register and latest paper ticket
before any switch. JCL uses retained collateral renewal, so include renewal
and actual cash reconciliation in the pilot walkthrough.

The digest-checked switch on a separate JCL rehearsal copy failed when
PostgreSQL's closed-position guard rejected filling a numeric ticket identity
on an accepted closed loan. The copy verified rollback. All 831 printed
tickets remained, zero numeric identities were added and chronological
numbering stayed disabled. Migration `0130` permits the exact numeric identity
derived from an accepted closed loan's existing printed ticket and preserves
the remainder of the record. The repeat rehearsal under the restricted
runtime role mapped all 831 tickets, including 239 accepted closed positions.
Every other loan field, all 583 retained origin records and all saved counters
matched the pre-switch copy. Only `LINODE-11` switched numbering mode and its
next suggestion matched the reviewed preview. Database digests also matched
for the 869 JCL document issue records and 1,065 loan events in the register.
The current register and latest paper ticket still require owner verification.
Wait for the owner's explicit approval before switching JCL live.

The `4bc030da` rehearsal used authenticated New Loan routes on the restored
JCL copy with current-state lending enabled for the Workspace and only
`LINODE-11` converted. Each register recorded a fictional Rs 500 loan.
`LINODE-11` accepted the prefilled number from its editable field and kept
its old counter. `LINODE-10` allocated the next available ticket and advanced
its counter. Retained-pledge renewal on `LINODE-11` closed the source at
zero, issued the next ticket with Rs 750 principal, preserved the agreed
source terms, and kept the collateral in custody. Recorded cash matched the
review, and a confirmation retry returned the same successor. The rehearsal
rolled back all writes and verified the pre-test loan count and counters.

A restricted-role Form E comparison before and after the numbering switch
covered all 831 issued LINODE-11 tickets, including 239 accepted closed
positions. The projections matched apart from the displayed register label.
Form E now displays the accepted facts for those closed positions and flags
the missing original article particulars for paper-book reconciliation.
The restored register's authenticated direct download returned 106 compact
A4 pages in 34.81 seconds. Text extraction matched all 831 ticket numbers.
The loan, issued document, statutory book and report-job counts stayed the
same. The physical print check is still part of owner acceptance.
The JCL rehearsal found artifact references and stored SHA-256 values for
all 869 document issue records in that copy. The later production checkpoint
verified the matching private-media bytes.

#### Production and owner review on 28 November

PR #62 passed the hosted checks on `15323fbc` and merged as `1d3275fb`.
The approved cutover deployed the verified artifact. JCL, JSK and Lakshmi
each passed six authenticated production routes and an issued PDF hash
check. The private JCL checkpoint verified 12,998 referenced files and all
932 issued PDF hashes. Post-switch backup `20261128T102904Z` restored
48,011 loans, and the recovered image loaded successfully.

After reviewing JCL, the owner confirmed that everything looked OK on
November 28. This records acceptance of the deployed integrated MVP and
opens Phase 10. The owner's confirmation was for the review overall.

For the walkthrough, review a recent JCL ticket, its balance and any payment
or release already recorded. Compare the ticket number, amounts and signature
space on the actual printer. Open Cashbook for November 23 and compare its
13 loan payouts and two release receipts with the corresponding till or paper
entries. Record any discrepancy by workflow or document field.

#### Evidence to review

| Review with the owner | Verified evidence available | Pilot evidence to record |
| --- | --- | --- |
| Setup and ticket numbering | Restricted-role first-loan journey and JCL rehearsal of both numbering modes. Chromium check for an earlier-date entry and populated register conversion. | Compare LINODE-11 to the current paper book. Review the saved flexible-bullet defaults, actual ticket sequence, and original dates for any uncertain historical records. |
| Counter and monitoring | Chromium journey covers the ticket, part-payment, payoff, handover and exact ticket reprint. Tests cover earlier entries, renewals, dated payments, auctions, search and balances. | Walk the ordinary journeys in the pilot setup. Compare sample balances, maturity dates and custody to the accepted register and verify the owner can recover from a rejected submission. |
| Documents and cashbook | Matched A4 sample PDFs, Form E register checks and fictional till/return reconciliation. The loan cash reports disclose current-state coverage gaps. | Select the applicable local-language forms and signing procedure, review a physical print, reconcile an actual business day using the existing payout setup, and confirm the cashbook, filing and retention method. |
| Onboarding and recovery | Five-sheet fictional workbook round trip, JCL matching database/private-media restore and separate post-switch backup and exact image recovery. Restricted reads and retained PDF hashes matched. | Review a representative owner-supplied workbook if available. |
| Review and rollout | PR #62 passed exact-revision checks. Read-only production verification passed for JCL, JSK and Lakshmi after cutover. | The owner accepted the deployed MVP after reviewing JCL on November 28. |

Use [the statutory traceability record](domain/pawn-mvp-statutory-traceability.md)
for form and operating evidence. Use the [recovery procedure](flows/loan-candidate-recovery-lo06.md#consistent-recovery-checkpoint)
and [release flow](flows/development-to-production.md) to preserve a compatible
reader and a matching database/media pair. Phase 10 begins after explicit owner
acceptance.

The November 28 pre-PR check confirmed GitHub main at `0db72152`.
Formatting-only commit `be7a5269` resolved the Black failure for the changed
Python files. Black's syntax-tree equivalence check passed for all 67
formatted files. The local CI quality command then passed Ruff and Black
for the candidate diff. The documentation, repository hygiene and supported
app boundary checks passed. Exact-revision hosted checks remain pending.

#### Fictional owner walkthrough

The loopback review at `127.0.0.1:8015` runs the local candidate source on a
separate database cloned from the fictional recovery drill. It uses its own
restricted database role and private media copy. Owner sign-in, Business setup,
the loan list and the Rs 400 release review rendered successfully. The test
account's temporary sign-in file is stored outside the repository.

The separate `jcl-1` first-time review exposed a missing local trial plan
and a current-state allowlist limited to the existing sample Workspace.
The local server was restarted with the reviewed 30-day trial offer and
`jcl-1` in the current-state allowlist. In the owner's browser, Plans
rendered the trial terms and Start 30-day free trial button. The owner
still needs to consent in that Workspace before recording a loan.
On a server without self-service offers, Plans explains the missing offer
and links to Business setup. The owner can save configuration before activation.
The 58-test onboarding and billing run passed, including Chromium signup
through trial acceptance and the first issued ticket, workspace switching,
and legacy draft recovery.

An authenticated recheck of the restored sample loan returned both its ticket
and its partial-payment receipt as PDFs. Two downloads of each document
matched byte for byte. The ticket and receipt text matched the ticket number
and the Rs 500 principal and Rs 100 payment respectively. Open the sample
directly for the physical print check.
[Fictional loan RV-00001](http://127.0.0.1:8015/w/current-state-origination/loans/current/3/)

1. Open Business setup and review the licence, `Review register` and current
   lending defaults.
2. Find `RV-00001` for Fictional Priya. Compare the Rs 500 principal, Rs 100
   part-payment and Rs 400 remaining balance. Open the repayment receipt,
   then review the settlement and borrower handover confirmation. Print the
   ticket and receipt using the intended printer and paper. Compare the
   licence, register, ticket number, dates and amounts to the loan detail.
   Check that the relevant signature spaces fit on the printed page.
3. Use `RV-00002` for Fictional Arun to rehearse an independent part-payment.
   Open New Loan with the fictional chronological register selected to review
   its editable ticket number and payout. Gold and silver buying rates here
   are fictional. Use the pilot's own documented procedure for real cash and
   handovers.
   [New Loan in the fictional review register](http://127.0.0.1:8015/w/current-state-origination/loans/new/?series=2)

## Phase 10 — Thorough post-acceptance cleanup

After owner acceptance of the integrated MVP, establish a fresh baseline and do a repository-wide cleanup with the accepted product contract as the reference.

- Inventory obsolete origination/lifecycle paths, superseded counters and sequence mechanisms, policy/version/review abstractions, legacy readers/writers, unused forms/views/routes/templates, dead tasks, duplicated selectors/services/helpers, unnecessary dependencies and stale docs/tests.
- Trace actual callers, migrations, operational scripts, stored data and externally referenced routes. Remove retired code and redundant abstractions where verified safe. Keep required historical readers, data, legal records and compatibility until a proven migration/reconciliation and retention review makes removal safe.
- Consolidate duplicate calculation and validation logic while preserving behavior. Align model constraints, permission checks, RLS, settings, navigation, docs and tests with the accepted contract.
- Clean migrations only where safe for the actual deployment history; never rewrite applied production migrations or discard production data just to make the history tidy. Use forward migrations and verified backups for destructive schema changes.
- Remove obsolete plans or mark superseded decisions historical according to project conventions. Establish one canonical architecture, domain contract, workflow map, statutory traceability, UX guide, exchange contract and release/operations guide.
- Run full regression, migration, route/permission/workspace tests; repeat integrated user acceptance, report reconciliation and backup/restore checks. Document what was removed, retained temporarily, results and remaining technical debt.

Completion requires retained functional behavior and verified data integrity after cleanup. A deployment or merge follows the repository's authorized review process.

The owner-accepted production baseline was `1d3275fb`, running artifact
source `15323fbc` with Loans migration `0131`. The cleanup included the
bulk-release follow-up from [PR #63](https://github.com/rajeshr188/rokkad/pull/63).
Staff can confirm the combined collateral handover with optional payer and
reference fields. The release keeps a separate record for each loan.

| Area | Initial inventory and decision |
| --- | --- |
| Origination | The old current-state create action switched to the shared New Loan view in `d3d27bbd`. Removed its unused template. Keep the bookmarked route and the shared entry, payout and draft recovery paths. |
| Home | Current-state payment and review queues remain on the dashboard. Older drafts and approvals appear under **Older unfinished loans** only when records exist, with links to loan detail. |
| Numbering and terms | All eight live registers retain their existing numbering. The populated chronology rehearsal verified conversion and original reprints. Keep legacy counters, saved calculator terms and policy fields that production and historical recovery still use. |
| Calculation and rendering | Consolidated duplicate month arithmetic after parity checks and switched the test dashboard to Django's built-in rendering. Removed the redundant rendering dependency. |
| Dynamic views and documents | Khata templates are selected dynamically. Issued pawn documents, statutory data, legacy imports and the versioned package readers still have compatibility duties. Keep their routes and call chains in the inventory. |
| Plans and operator guidance | One active Pawn roadmap links the architecture, workflow, statutory, exchange and operations contracts. Superseded plans retain their inbound links as historical records. |
| Git and recovery | Retired the three merged local delivery branches. Keep the compatible recovery checkout at `7f0721aa`, historical refs and stashes. |

Post-cleanup local checks cover origination and closing, calendar-month
calculation and Cashbook totals. Chromium repeated first-loan setup, a
mobile payout-to-release journey, and conversion of a populated register.
The conversion retained the original ticket and release reprints and
verified the editable number and date review without JavaScript. A separate
fictional database and media restore matched issued PDFs, auction evidence,
cash receipt and collateral custody. The [hosted checks](https://github.com/rajeshr188/rokkad/actions/runs/46140638624)
passed on exact source `141bf44b3d1212b72ca13f20a8b1c7384e19587e`.
[PR #64](https://github.com/rajeshr188/rokkad/pull/64) merged the identical
source tree into `main` at `4e90e0f180d114d79039f8899ac890e881676b32`.

The cleanup went live on 28 November 2026. The switch took 207 seconds,
starting from verified backup `20261128T121615Z`. The schema stayed at
`0131_protect_current_state_payout_evidence`. Authenticated read-only
checks passed on 18 routes across JCL, JSK and Lakshmi before reopening
and again on the live readers. A previously issued PDF in each Workspace
kept the same hash. The staged image matched all eight configured ticket
profiles. All three Home pages showed the current payment queues and had
zero older unfinished loans. Fictional automated journeys verified write
operations separately.

The off-server post-switch backup `20261128T121915Z` was downloaded and
verified. An isolated PostgreSQL restore recovered 48,015 loans. The
deployed image passed startup and all 18 authenticated route checks against
the restored database as a restricted, read-only runtime. The owner-key
rehearsal independently decrypted the backup, matched the dump and four
configuration hashes, and loaded the exact application image with all eight
layers verified. The production engine image is
`sha256:d91aa6fb042668bbe66f553bc4ecf72b970d081a3292c710c0b3fbaa83b57a4d`.
The standard backup service completed successfully with backup
`20261128T122916Z`. The scheduled timer remained active and backup health
returned `OK`. Production preflight confirmed HTTPS 200, the deployed image
on all three runtime processes, and 169 forced-RLS tables.

The primary checkout is the development starting point. The recovery
checkout is kept for its compatible runtime. Keep local-only history and
protected release backups under the existing
[retention plan](plans/production-storage-retirement-20261115.md). Later
statutory, auction and capacity follow-ups are tracked in
[future work](plans/future-work.md).

## How to track this one goal

### Working progress

Implementation began in the primary `rokkad` checkout on
`work/commercial-readiness-20261126` at `706fdca8`. The initial production
baseline was `0db72152`. PR #62 integrated the deployed MVP in `main`
at `1d3275fb`. PR #64 integrated the deployed cleanup in `main` at
`4e90e0f1`. The primary checkout follows `main`. The separate checkout
at `7f0721aa` serves release recovery.

| Phase | Status | Evidence and next action |
| --- | --- | --- |
| 0. Baseline and workflow definition | Ready for review | [Workflow/coverage map](domain/pawn-mvp-workflows.md) and [statutory traceability](domain/pawn-mvp-statutory-traceability.md) reviewed against source. Twenty-four synthetic PostgreSQL tests passed for the authenticated counter journey, dated bulk release, renewal and workbook exchange. Live browser, physical print and current legal questions stay open in the map. |
| 1. Numbering and chronology | Ready for review | The populated synthetic rehearsal and 14 focused tests passed through `0118`, including conflict refusal, register conversion, date suggestion, loan and release preservation and custom PDF reprints. Earlier PostgreSQL coverage includes equal printed numbers across registers and workbook restore. Keep physical print, deployed layout assignments and a production-shaped review on the rollout checklist. |
| 2. Lending settings and terms | In progress | Current defaults inherit field by field. New Loan, earlier entry and renewal preserve original calculation rules and payout deductions where supported, and Business Data carries both through XLSX. New Loan checks the reviewed quote before recording payout. Six focused PostgreSQL journeys and seven JavaScript tests passed. The isolated 24 November restore passed conversion and rollback for 6,235 active legacy loans across all three Workspaces, matching original deductions on 1,688 and calculation terms on 869. Missing evidence stayed unknown. The [fee and rate review](domain/pawn-mvp-statutory-traceability.md#phase-2-fee-and-rate-review) records the scope exclusion, outstanding pawn-specific instruments, and configuration of advance interest and deducted fees in all eight active registers under valid licences on the copy. The [database deploy check](implementation/postgresql-runtime-role.md#postgresql-runtime-role) passed under the restored runtime role after the grants were repaired. |
| 3. Calculation and servicing | In progress | Payments and Business Data preserve calculation inputs and pending review after a void. Earlier simple-interest loans can start from confirmed item balances and advance. Receipts support exact reprints and marked VOID copies. Targeted runs covered payment and workbook restore (35 tests), release and rollback (12), and calculation conventions and counter journeys (14). The [worked calculation review](domain/pawn-mvp-calculation-review.md) includes the read-only comparison of 6,235 active loans from the rehearsal copy. Owner review, physical signing and remaining release variants are open. |
| 4. Pawn workflows | Ready for review | Ordinary servicing and supported exceptions have local verification. Sales retain actual disposal and remittance dates. Shortfalls stay payable and settle without a collateral release. Surplus follow-up retains payment and unclaimed deposit evidence. Remaining enhancements move to [future work](#work-deferred-after-the-essential-phase-4-checkpoint). |
| 5. Documents, registers and cashbook | In progress | Matched A4 samples passed digital review and 15 focused tests passed. Confirm physical printing, signing and the operating method for each applicable obligation, including cashbook and returns. |
| 6. Monitoring and reporting | In progress | Existing search, overdue review and balance reporting passed in a 24-test PostgreSQL run covering Phases 5 and 6. Reconcile selected balances and dates to the accepted pilot register. |
| 7. Exchange and recovery | Ready for review | [Fictional workbook round trip](#representative-workbook-rehearsal) and [pilot and post-switch recovery](#production-and-owner-review-on-28-november) passed. Review an owner-supplied workbook if available. |
| 8. UX consolidation | Ready for review | Desktop and mobile navigation, mobile counter, first-time browser setup and legacy draft recovery passed. Verify the navigation, first-time setup and physical print on the owner's actual counter device. |
| 9. Integrated acceptance | Accepted | [Production and owner review](#production-and-owner-review-on-28-november) records the live verification and November 28 JCL acceptance. |
| 10. Final cleanup | Accepted | PR #64 deployed after the owner accepted the integrated MVP. The production route and print checks, isolated database restore, exact image recovery and standard backup cycle passed. |

Maintain one roadmap with each phase's status (pending / in progress / blocked / ready for review / accepted), target acceptance scenarios, actual evidence (commit/PR, tests and walkthroughs), dependencies, outstanding issues and next concrete action. Use small reviewable vertical slices. Record decisions once in the canonical domain/architecture docs. Keep focus on useful business outcomes and avoid repeated sweeping architecture reviews once a decision is settled. Report any new material trade-off and continue independent work when possible.

Final deliverable: a reviewed and accepted Rokkad Cloud MVP plus a verified cleanup, with updated canonical docs, reproducible test results, migration/recovery evidence and a concise final completion report. Start with phase 0 and proceed toward this goal; do not stop after producing another planning document.
