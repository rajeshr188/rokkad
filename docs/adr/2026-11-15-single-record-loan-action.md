---
status: superseded
owner: loans
updated: 2026-11-16
tags: [loans, origination, lifecycle, compatibility]
related: [2026-10-23-authorized-staff-loan-completion.md, 2026-10-20-loan-preparation-and-payout-timing.md, ../implementation/loan-origination-lifecycle-review-20261115.md]
---


**Superseded by owner decision:** [restore production loan behavior](2026-11-16-restore-production-loan-behavior.md).
The implementation and acceptance below are retained history, not release scope.
# Record an ordinary loan through one final action

The owner explicitly defines recording an ACTIVE ordinary loan as the declaration
that its payout occurred. They authorize implementation in verified increments.
There is no additional payout checkbox or independent approval/disbursal stage
in the ordinary journey: enter facts, inspect the summary, **Record loan**.
Save draft remains available. Recording does not initiate a bank transfer.

## Current increment

Retire SIMPLE/EXTENDED as an ordinary operator choice and stop creating standalone
approvals through the HTTP approval endpoint. The old endpoint must not reinterpret
an approval-only request as permission to record a payout; redirect to review
without mutation. Retain owner authorization on the retired settings URL and
reject attempts to select EXTENDED without changing configuration. Existing
schema values and exported settings remain compatibility evidence, not a switch
that adds stages to ordinary new recording.

New **Record loan** submits the existing creation identity and loan date to the
atomic completion command. The loan date supplies its payout date; do not ask for
a second copy of the same date. The action itself confirms completed payout.
Existing `complete` form submissions and issued signed reviews retain their
original validation. Saved drafts can be reviewed and recorded in one final
action; editing a draft remains independently authorized.

Preserve current create/edit, view, approval, payout and LTV-exception operation
grants at the command boundary. A future permission-name consolidation must not
grant financial authority to data-entry-only staff. No role changes occur here.
Ordinary Record loan commitments cannot be future-dated; completed retries retain
their original outcome.
Keep current valuation/quote/photo/licence checks, frozen calculator/rate/fee/
exception terms, actual dated payout, obligations, numbering locks, exactly-once
retry, transactional rollback and external photo compensation.

## Compatibility and subsequent schema work

The initial increment retains approval-linked immutable snapshots and internal
atomic approval/payout calls. APPROVED remains readable for old archives,
specialist corrections and reversals; the ordinary recording command never
returns a newly created loan in that intermediate state. Existing approved loans
retain their guarded completion/recovery route. Historical completed-payout,
opening, renewal and closed-position evidence is not converted to native lending.
Keep existing issued tokens, permanent numbers and official documents.

Removing APPROVED from storage and replacing the internal snapshot/transition
contract is a subsequent verified schema increment, not assumed achieved by this
first cut. It must replace the current reversal-to-APPROVED outcome, support old
exact recovery and prove financial/monitoring/custody parity. Do not delete or
rewrite historical approvals to remove a current navigation stage.

## Inventory and release boundary

A forced-read-only aggregate production inventory on 15 November finds six
Workspaces, all SIMPLE, no APPROVED loans, and two unnumbered DRAFT loans with no
approval, unreversed payout or official PawnLoan document issue. Role rows were
inspected only as aggregate grants; effective owner/default authority is still
determined by WorkspaceAccess. No identities, financial amounts or media were
extracted. Private receipts remain in local Temp. These observations are a point
in time and require a fresh pre-release pending-state check.

The earlier verified simplification batch remains preserved in local history.
This decision authorizes local implementation and tests, not push, PR, hosted CI,
main integration or deployment. No business database migration or production
mutation is selected. Use a disposable PostgreSQL test cluster and restricted
runtime/adversarial roles; keep the recovery checkout and historical refs.

The [implementation and acceptance record](../implementation/single-record-loan-action-20261115.md)
records the verified first increment and its remaining storage compatibility.
