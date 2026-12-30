---
status: active
owner: project
updated: 2026-12-30
tags: [consolidation, verification]
---

# Readiness for a shared financial foundation

[Milestone 0](../plans/milestone-0-consolidation.md) / Assessment only, no posting or new apps.

**NO-GO for implementation.** A local rehearsal alone cannot establish the common base. First obtain an accepted, merged and checked
combined revision under [0A](../plans/milestone-0-consolidation.md#parallel-milestones).
Requirements approved on 30 December. Phase 2.0 can follow completed 0A
while 0B production checks continue. Implementation needs separate
approval. Keep both operating products optional consumers of any later
financial service. No ledger dependency in a loan or stock workflow.

## What was retired

The [DEA decision](../adr/2026-06-24-dea-document-voucher-journal-lifecycle.md)
combined vouchers, GL pairs and subledgers. The later standalone kernel
lived in the tenant accounting package at `0e847b22`. It used ordered
batches, frozen classifications, balanced pairs, reversals and a guarded
facade. The [retirement decision](../adr/2026-08-16-retire-accounting.md)
intentionally removed all three approaches. `8f10e4cb` separated delivery
and operational evidence, `1e2cf57f` removed apps. Keep
`apps/tenant_apps/test_architecture_boundaries.py` and the
[constitution](../constitution.md). Earlier pilot and database rebuild
directions are historical. The [current lending decision](../adr/2026-11-21-current-state-lending-architecture.md)
makes accepted state and recorded payments authoritative. Replaying old
events cannot reconstruct every current movement.

## Source register

Reviewed against main 02c69736 plus Jewellery 934726b2 and the combined rehearsal.
Paths relative to `apps/tenant_apps`. Use `loans/selectors/loan_cash.py` and
`loans/selectors/owner_reports.py` to distinguish recorded cash from gaps.

| Operation | Primary source and financial limit |
|---|---|
| Payout | `loans/services/current_state_origination.py` and CURRENT_STATE_ORIGINATED change metadata. Principal splits into net cash, advance interest and deductions. Skip cancelled issuance, preserve unknown older evidence |
| Principal, interest, charges | `loans/models/current_state.py` and `current_state_payments.py`. Recorded PawnLoanPayment date, status, split, allocation and void metadata. Recognize actual interest cash once. Advance/deducted fees differ from later receipts. Calculated dues are not receipts |
| Redemption and bulk release | PawnLoanRelease valuation snapshot payment_id must match one recorded payment by scope, loan, date and components. Zero possible. No second receipt for release, batch, handover or document |
| Renewal | `current_state_renewal.py`, linked PawnLoanRenewal, successor payout disabled. Use signed net after old dues and deductions. Resolve missing split on negative amounts |
| Auction | PawnLoanAuction confirmed remittance or receipt at sale entry, gross less costs. Check payment matches. Track surplus, deposits, claim and money-order returns separately |
| Corrections | `current_state_corrections.py`, `current_release_corrections.py` and older PawnLoanEvent snapshots, allocations and reversal links by profile. A balance edit, cancellation or void alone proves no refund |
| Purchase and sale | `jewellery/services.py`, Document key, fingerprint, day, actor, Party and source, TradeLine and Position by side and unit. Sale receivable and purchase payable can remain unsettled |
| Sales and purchase returns | `jewellery/exceptions.py` reduces outstanding then creates opposite credit. Require a separate tender for cash refund |
| Advances, supplier payments and customer receipts | `jewellery/balances.py`, Tender direction and date, Allocation per debt, explicit or excess advances. Count tender once. Applying credit does not move money again |
| Exchange and metal | Separate purchase and offset. Keep measured/accepted fine quantity, purity, unit, title, rate fixing, StockChange and custody separate from INR and from one another |
| Jewellery correction | Linked evidence can revise an unissued INR tender and unwind allocations. Downstream posted corrections would require linked reversal and replacement, never silent overwrite |

Party supplies identity. Keep per-source dues, advances and unit-specific
balances separate. No automatic netting across customers, suppliers, metals
or pawn accounts. `data_portability/owner_copy.py` can regenerate public IDs
and remap payment links on restore. Neither raw PK nor public UUID alone
is a cross-copy deduplication contract. Never consume a restored historical
transaction as new cash. Exercise restore lineage, retry and reconciliation
before enabling any downstream writes.

## Decision before development

**Financial requirements approved on 30 December 2026.** These are requirements for a future
opt-in foundation. No accounts, migrations or postings exist as a result.

1. **Choose a start date per Workspace.** Confirm opening cash and bank
   balances per account immediately before that business day. Keep the
   dated source and approver. Preserve earlier loans, advances and dues as
   operational history. Do not replay them as fresh movements. A payment
   after the start date on an older loan still counts. Historical import
   would need its own opening reconciliation before activation.
2. **Count money once.** Use the actual settlement day, direction, INR
   amount and confirmed account for each part of a payment. Mixed cash and
   bank parts must add to the confirmed total. Principal, interest, fees
   and allocations explain the amount. They cannot add extra cash.
   Keep metal, offsets, withheld amounts and unpaid dues separate.
3. **Show missing evidence.** A payment method alone may not identify a
   bank account. Flag missing accounts, inconsistent totals and unknown
   amounts for review. Never default them to cash or zero. Keep ordinary
   servicing available. Report the known total and unresolved items so
   an incomplete day cannot be marked reconciled.
4. **Preserve identity and corrections.** Keep the Workspace, source
   lineage, action, revision, split and evidence link. Retrying the same
   request must return the same result. Reject conflicting reuse. Record
   actor, time and reason for changes. Reverse and replace a recorded
   movement with links under lock. Keep closed periods unchanged and
   request review for adjustments. A real refund needs separate evidence.
5. **Reconcile after restore.** Match source lineage even if local IDs
   change. Keep restored history out of new receipts. Confirm opening plus
   inflows less outflows equals closing for each account. Match source
   totals, reversals, pending items and transfers across export and restore.
   A transfer between two accounts in one Workspace has opposite legs and
   zero net external flow. Reject cross-Workspace assignments and reads.

### Acceptance examples for Phase 2.0

All amounts below are fictional INR. These examples illustrate the approved
requirements. The current selectors provide only part of the evidence.

| Case | Expected result |
|---|---|
| Start with 5,000 cash. Receive 10,000 on an older loan, split into 8,000 principal and 2,000 interest | One receipt. Closing cash 15,000. A linked release or retry adds zero |
| Receive 3,000 cash and 7,000 by bank against one 10,000 debt | Two account amounts, one receipt total. An unknown bank account leaves that part pending |
| Lend 10,000 with 250 interest and 100 fees withheld | Pay out 9,650. No separate 350 receipt. An inconsistent payout requires review |
| Renew with 1,200 top-up and 300 total offsets, or no top-up with the same offsets | Pay out 900 in the first case. Receive 300 in the second, keeping any missing allocation unresolved. Equal top-up and offsets give zero cash |
| Auction gross 11,000 less 500 costs, confirmed net remittance 10,500 and debt split 10,000 | Count 10,500 once. Track 500 surplus separately until disposition. A mismatched remittance requires review |
| Jewellery supplier transfer recorded as 50,000 then corrected to 45,000 | When already recorded downstream, reverse 50,000 and record 45,000 once. Reopen 5,000 of dues. No invented refund |
| Apply an advance, return goods for credit, exchange metal or restore a copy twice | No new INR movement without a separate confirmed settlement. Reconcile balances and preserve original evidence |

During the rehearsal eight direct synthetic checks of the existing loan cash selectors
covered net, inconsistent and cancelled payouts, positive, zero and negative
renewals and matching or inconsistent auction remittances. The Jewellery
correction test checked reopened dues of 3,000 and 2,000 and a repeated
confirmation. These checks do not establish future posting behavior.

Retain ordinary Django transactions, restricted runtime roles, forced RLS,
registry coverage and isolation tests. No new infrastructure is justified.

The separate local Cashbook prototype was reviewed read-only
(`ledger/models.py` and its roadmap). Reuse examples for openings, two-sided
same-Workspace transfers excluded from ordinary receipts/payments, archived
accounts, reviewed imports and statement checks. Avoid copying its owner-only
model, SQLite assumptions, mutable entries, middleware, migrations or data.

## Later worktrees

After the approved integration and exact-revision CI, record the combined main
SHA. In a clean primary run `git fetch --no-prune origin`, check main and
`git merge --ff-only origin/main`. Confirm the reviewed SHA again. Once Phase 2.0 implementation is authorized,
create only `git worktree add -b work/phase-2-financial-foundation .worktrees/foundation <accepted-main-sha>`.
After the contract, implementation, reconciliation tests and merged foundation
are accepted, repeat the verification. Use the **same new main SHA** for all
three commands below. Reserve separate lab databases, media and ports.

```powershell
git worktree add -b work/phase-2-cashbook .worktrees/cashbook $foundationMain
git worktree add -b work/phase-3-accounting .worktrees/accounting $foundationMain
git worktree add -b integration/finance .worktrees/finance $foundationMain
```

Cashbook owns movements, account balances and transfers. Accounting will
need separately approved journal, period and reconciliation policy.
Coordinate contract changes in the foundation first, rehearse both consumers
together and test each independently. No future branch was created.
