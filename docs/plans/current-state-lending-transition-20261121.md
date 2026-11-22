---
status: active
owner: project
updated: 2026-11-21
tags: [plans, loans, simplification, monitoring, portability]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../constitution.md, ../STATUS.md]
---

# Current-state lending transition

## Outcome

Deliver a simple owner-operated lending product whose current accepted records
drive balances, servicing, monitoring, reports and portable XLSX exchange. Keep
tenant safety, atomic business actions, payment records, backups, required issued
documents and a lightweight change history. Stop expanding ordinary Pawn evidence
and historical-reconstruction architecture.

This is an incremental replacement, not a fresh lending engine or a destructive
data conversion.

## Phase 0: checkpoint and contract

1. Keep this work isolated from production and unfinished branches.
2. Review exact ordinary Pawn readers, writers, monitoring, reports, documents,
   imports and recovery dependencies.
3. Define current-position fields, payment/adjustment semantics, collateral states,
   monitoring inputs and lightweight audit fields.
4. Confirm retention obligations before selecting stored evidence for retirement.

Exit: reviewed contract and dependency inventory with no production change.

## Phase 1: canonical current loan position

Introduce one Loans-owned read boundary for principal, interest, fees, status,
maturity, collateral custody and position completeness. Initially adapt existing
supported records; do not create another stored balance.

Move loan/customer reads, dashboards/reports, Loan Health/monitoring, then closure
and renewal preparation. Keep parity comparisons and preserve unknown values.

Exit: ordinary reads and monitoring use one contract with parity tests over native,
paper/opening, corrected and closed examples.

## Phase 2: simple monitoring

Retain replaceable assessments containing exposure, collateral value, LTV,
maturity/DPD, severity, freshness and error. Relevant changes invalidate them.
Monitoring never posts money or becomes a second balance system.

## Phase 3: direct current-state writers

Replace, one workflow at a time: new loan/payout, payment/owner adjustment,
closure/release, supported correction/void/reopen, and renewal only after its simple
contract is agreed. Actions remain authorized and atomic. Material corrections
record target, before, after, reason, actor and time. Stop each replaced creation
path after reconciliation; do not retain two permanent writer systems.

## Phase 4: XLSX business exchange

Publish one documented workbook with `customers`, `loans`, `collateral`, `payments`
and `rates`. Export first, then prove fictional Workspace round trips. Import uses
validation, preview and atomic apply into an empty prepared Workspace. It does not
merge, stage, retain an evidence package, replay lifecycle events, assign immutable
source identities or reconstruct historical actors.

Incremental historical import uses the same workbook. For a series with a verified
live starting number and date, it admits unused loan numbers below that boundary
and loan dates on or before the live start date. It reuses matching customers and
leaves the live loan counter alone. Existing series receive no inferred boundary.
Empty-Workspace restore may include live loans and resumes a bounded series above
the highest restored loan number.

The shared New Loan form also supports recording a single earlier loan.
Live entry defaults to today's business date and allocates its number under
the existing sequence lock. Earlier entry suggests the first unused number below
the verified starting number and the last earlier-entry date for that series.
Staff may edit the earlier number and date within the series and licence limits.
The form shows the live next number throughout and offers an explicit switch
back to live entry. Earlier saves use the same current-state writer and leave
the live counter alone. Workbook import remains available for bulk entry.

## Phase 5: freeze and retire

Stop superseded creation first. Preserve read compatibility until positions
reconcile, exports/backups pass, documents remain available and rollback is proven.
Retire code/storage only through exact reviewed scopes; never bulk-delete history.

1. Rehearse on fictional data with flags disabled and then enabled for one
   Workspace. Check existing loan detail and documents, new origination, payment,
   interest confirmation, release, Loan Health and workbook exchange.
2. Verify CI on the exact PR head. Keep the PR unmerged until the owner accepts
   the preview and separately approves integration.
3. At an approved release, verify a recoverable database backup and deploy with
   current-state writers disabled. Check compatibility reads under the restricted
   runtime role before enabling one pilot Workspace.
4. Keep existing loans on their supported reads and writers until reconciled.
   Compare each candidate loan's accepted balances, status and custody before
   and after activation. Leave discrepant loans on the legacy path for review.
5. Rehearse rollback with loans written by the pilot. Preserve their balances
   and serviceability. If the prior build cannot service those rows, stop new
   writes and recover using a compatible build rather than reversing schema or
   deleting pilot records.

## Non-goals

- General-ledger accounting, event sourcing or arbitrary historical reconstruction.
- Financial-history replay through import.
- Simplifying Khata, Funding, auctions, Notify or statutory documents without a
  separate decision.
- A new framework, service, queue or configurable workflow engine.

## First implementation slice

Implement only the current-position interface, parity tests and Loan Health
adoption. Do not change writers, migrations, imports or retained evidence.

**Local checkpoint:** implemented and verified on 21 November. The selector is a
request-local adapter over existing supported readers; Loan Health consumes it.
No schema or writer changed. Next inventory and move ordinary loan/customer reads.

**Expand-only checkpoint:** migration `loans.0102` adds an empty, forced-RLS shadow
recorded-balance table and explicit per-loan parity synchronizer. No caller or
writer uses it and there is no automatic backfill. Cutover remains prohibited until
fictional/production-safe reconciliation and direct-writer tests are complete.

**Writer-foundation checkpoint:** migration `loans.0103` adds explicit payments
and atomic voiding for balances already marked `CURRENT_STATE`. It is unreachable
from product routes and refuses shadow rows. Activation, payout, closure, collateral
release and XLSX exchange remain incomplete and must not be inferred from this
foundation.

**Activation checkpoint:** migration `loans.0104` and an unreachable guarded
service activate one reviewed shadow only after locking and recomputing legacy
debt. Fresh collection interest must be explicitly accepted at the calculated
amount and is materialized into the current row. Stale reviews and integrity
warnings fail atomically. Origination/payout, closure/release, operator UI and
production cutover remain incomplete.

**Origination checkpoint:** migration `loans.0105`, an internal atomic command and
the canonical reader now support newly paid-out current-state loans. The command
retains existing Workspace/licence/numbering/product/collateral validation but
does not create approval/disbursal snapshots, loan events, repayment schedules or
payout evidence. It remains unreachable from routes. Closure/release, corrections,
operator UI, import commit and production cutover remain incomplete.

**Closure checkpoint:** migration `loans.0106` allows the existing immutable
numbered release document to represent a simple current-state closure without a
financial lifecycle event. The internal writer requires zero accepted debt and
in-vault collateral, then returns all items, closes the loan and advances the
balance revision atomically. It remains unreachable from routes. Operator UI,
import commit and production cutover remain incomplete.

**Correction checkpoint:** migration `loans.0107` and internal services let owners
replace the accepted current loan/balance or collateral details under revision
locking, validation and a compact before/after audit. Monitoring is invalidated;
stale submissions fail atomically. Custody remains a dedicated workflow. Operator
UI, import commit and production cutover remain incomplete.

**XLSX apply checkpoint:** the internal five-sheet contract now round-trips current
customers, loans, balances, collateral, payments, terminal rates and closed-loan
release references into an empty configured Workspace in one transaction. Invalid
rows and number-sequence changes roll back together. It has no merge mode or route;
fictional-workspace rehearsal, operator UI and production cutover remain incomplete.

**Gated exchange checkpoint:** an owner export/import page now exists behind the
default-off `SIMPLE_BUSINESS_EXCHANGE_ENABLED` deployment flag. Disabled routes
return 404; enabled test traffic still requires ordinary Workspace permissions and
business-write access. Production rehearsal, flag activation and cutover remain
explicitly unapproved.

**Gated owner-workflow checkpoint:** one default-off current-state UI now covers
new loan/payout, split payment, payment void, current-position correction,
collateral correction and zero-balance closure/release. New Loan uses the shared
form only when the rollout flag and Workspace allowlist both permit it. Detail
selects the servicing page from the loan's accepted balance source, including
after pilot origination is switched off. Legacy loans retain their existing
servicing path. Fictional request tests cover origination through release and
printing. A local rollback rehearsal also verified that a recorded pilot loan
can accept a payment with pilot origination off. Production flag activation,
reconciliation and retirement of superseded writers remain unapproved.

**Aggregate-read checkpoint:** one bounded current-state overlay supplies accepted
rows to borrower warning, Party history, Workspace dashboard, business overview and
portfolio summary in constant queries. Each consumer retains its recorded meaning,
legacy fallback and explicit unavailable state. Historical/as-of reports and
operation-specific servicing preparation are not reinterpreted.

**Cutover-control checkpoint:** `transition_current_state_loan` reviews and activates
exactly one legacy loan. Review creates only a non-authoritative shadow and prints
plain totals; apply requires the exact revision/fingerprint, fresh debt recheck and
explicit accepted interest when projected interest exists. There is no bulk accept.
Production deployment, migration, pilot selection and flag activation remain
separate owner-approved release actions.
