---
status: local-validation
owner: loans
updated: 2026-11-15
tags: [loans, origination, ltv, regression]
related:
  - ../adr/2026-10-19-loan-ltv-exceptions.md
  - loan-ltv-exceptions-20261019.md
---

# Immediate completion and persisted LTV decimals

The owner reported that two new JCL loans with an explicit LTV extension failed
direct SIMPLE completion with “Loan policies changed. Review the updated summary
before confirming.” Saving the same proposal as a draft, then reviewing and
disbursing it, succeeded.

## Evidence and local reproduction

Read-only production inspection confirmed the running source revision
`22bf77a2a74f19678ac2bfae3cb5eed896bbc922`, image `e4b32e6f2ee0`, SIMPLE workflow,
and two ACTIVE completed loans. Database inspection used forced read-only
transactions and statement/lock timeouts. A bounded identifier lookup was followed
by JCL-scoped economic extraction for the two requested loans. No
production data, processes, privileges or configuration were changed.

The exact retained economic inputs were reproduced with synthetic customer and
collateral identities. Customer identities, documents and photographs were not
copied. The private allowlisted extract and diagnostic receipts are outside the
OneDrive repository, under the task's local Temp directory. Tests remap database
identifiers; they do not restore a production database or reuse production users.

| Economic input | Larger case | Smaller case |
|---|---:|---:|
| Loan date | 2026-11-14 | 2026-11-14 |
| Principal | 500,000.00 | 9,000.00 |
| Gold gross/net weight, grams | 56 / 56 | 1 / 1 |
| Purity | 75% | 75% |
| Pure-gold buying quote per gram | 13,950.00 | 13,950.00 |
| Calculated and appraised value | 585,900.00 | 10,462.50 |
| Standing / exceptional LTV | 80% / 90% | 80% / 90% |
| Exceptional maximum principal | 527,310.00 | 9,416.25 |
| Monthly interest / months in advance | 2% / 1 | 2% / 1 |
| Deducted fixed document charge | 10.00 | 10.00 |
| Net disbursed | 489,990.00 | 8,810.00 |

The private reproduction uses the retained exception reason. The versioned
regression uses a synthetic reason. Both use a three-month tenure, lower of
calculated value and appraisal, simple interest, full-month partial periods,
15-day cutoff, 0.5 lower fraction, no minimum first month, 12-period capitalization
interval, per-accrual-period rounding and 0.01 currency quantum. Quote age is seven
inclusive local calendar days; photographs are optional. The active product is
flexible partial payment, no amortisation, flexible frequency, principal-reducing
extra payments, tenor 1–12 months, three grace days and RBI-GOLD-V1 contract.

The saved approvals establish the successful inputs and frozen terms. The failed
HTTP request was not retained in those records; this investigation does not claim
to have recovered its exact original request body. It recreates the reported
failure using the successful loan inputs and ordinary equivalent LTV form values.

## Cause and smallest correction

`submit_and_complete_new_loan` creates a draft and immediately issues a signed
review from the returned in-memory model. Saving a Django decimal does not
replace that object's input representation with PostgreSQL's fixed scale.
`0.90` therefore remains `0.90` in memory, while a fetched loan has `0.900000`.

The final combined command locks and reloads the loan. Its policy contract
serializes those equal decimals differently in `maximum_ltv_ratio` and
`ltv_exception.approved_ltv_ratio`. The ordinary persisted-input/economic digest
is unchanged, but the complete policy-contract digest differs, causing the
reported message. The separate draft/review path starts from a fetched model and
avoids this mismatch. A six-decimal immediate form value also avoids it, which
explains why ordinary one-step tests without an exception missed the defect.

Refresh the newly persisted loan inside the existing atomic command, before
issuing its internal review. Keep signature binding, authority checks, full
policy comparison, stale-review rejection, row locks, idempotency, numbering and
media rollback unchanged. No schema, standing policy or historical approval
changes are needed. Runtime cost is one small row refresh per new immediate
completion; no new framework, worker, cache or service is introduced.

## Validation and delivery boundary

Before the correction, local HTTP regression tests reproduce the exact message
for both principal amounts with `0.9` and `0.90` (four failing subcases). Both
six-decimal immediate submissions and both saved-draft/review cases succeed.

All 56 selected project tests pass, covering origination review, LTV exception
authority and frozen evidence, draft submission, recovery, rollback/retry,
numbering concurrency and restricted-role guards. The two additional private
checks pass separately: production-source execution reproduces the failure, and
fixed execution matches each retained approval's complete economic payload after
remapping identifiers. Their diagnostic confirms an equal ordinary digest and
differences only in the two LTV string fields. An initial comparison fixture held
its product's pre-activation in-memory status; that fixture was refreshed and its
two checks rerun successfully. This is 56 passing project cases plus two passing
private checks, not a claim that the earlier mixed run was green.

Syntax, exact-file Black/Ruff, whitespace, all-current documentation links,
preserved archives and repository hygiene checks pass. These checks use normal
migrations and test settings in disposable,
loopback-only PostgreSQL tmpfs clusters with a separately provisioned restricted
role. Existing local business databases are not used. Task containers and test
databases are removed after execution.

The fix is local commit `56cb723f`, originally isolated from main `5d88750b`, then
included with audit `6bf6f692` on `work/pawn-simplification-batch-20261114` through
local merge `2731ab23`. A final private rerun on 15 November passes both checks
with separate register/licence mappings, original validity dates and exact
allocated loan references, matching each complete retained economic payload after
ID remapping. The recovery checkout and historical progress remain retained.
No push, PR, hosted CI, main integration or deployment is selected. Include the
fix in the next deliberate combined publication with exact-revision checks.
