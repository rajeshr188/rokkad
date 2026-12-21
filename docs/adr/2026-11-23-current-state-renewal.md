---
status: accepted
owner: project
updated: 2026-11-23
tags: [loans, renewal, collateral, current-state]
related: [2026-11-21-current-state-lending-architecture.md, 2026-08-05-pawn-loan-release-and-renew-only.md]
---

# Current-state renewal

JCL requires renewal before opening the pilot. Its isolated staging copy
shows seven renewals in the preceding 90 days. All seven were top-ups with
the outstanding principal carried forward, every pledged item retained, and
successor advance interest and fees deducted.

## Pilot contract

The owner selected the observed top-up workflow with all collateral retained
for the first JCL pilot.

Issue a new loan under its own number and terms. Close the old loan, link the
two contracts, and transfer retained collateral and its vault location to the
successor. Verify current eligibility and valuation before committing. Track
the old-to-new item relationship so staff can find the pledge from either
ticket. The original ticket remains an issued document of the old contract.

The renewal review shows the old accepted principal, interest and fees and the
new advance, interest, and charges. Carry the old principal into the successor;
record the top-up as new lending and account explicitly for interest and fees
settled at renewal. Show what the counter collects or pays out before the
operator confirms. Record actual cash separately from principal carried
forward. Use the existing calculation and rounding rules for successor advance
interest and deductions.

Commit the two loan positions, payment or settlement entries, custody transfer,
number allocation and renewal link atomically. Recheck the reviewed balance
revision and collateral before saving. A retry must return the same renewal.
Print the successor ticket and keep both loans navigable. Record an explicit
actor and time. The current-state writer does not create synthetic repayment,
approval or disbursal events to satisfy the legacy schema.

## Acceptance

- Rehearse the observed JCL top-up with all collateral staying in the vault.
  Reconcile principal, interest, fees, net cash and both tickets.
- Prove stale balance or custody, permission failures, and incomplete writes
  leave both loans and numbering unchanged. Prove retries do not duplicate
  the successor or payment.
- Existing legacy renewals remain serviceable through the legacy path. Other
  current-state renewal variants and reversal are outside the initial scope.

Approval of the pilot is separate from implementation and rehearsal.

## Extension approved 21 December 2026

A zero top-up may refinance exactly the remaining principal. The existing
current renewal link closes the source and opens a new numbered agreement.
Record outstanding interest as a separate genuine receipt before review.
Keep the existing successor economics and explicit confirmation for any
real charges. Principal carried is never a payment or payout. Collateral
stays held once. Require verification of local rules, borrower evidence
and document suitability before live use. Existing positive top-ups and
legacy renewals retain their previous behavior.
