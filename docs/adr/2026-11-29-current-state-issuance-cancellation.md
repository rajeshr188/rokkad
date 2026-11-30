---
status: active
owner: project
updated: 2026-11-29
tags: [loans, corrections, numbering, custody]
---

# Cancel an issuance entered by mistake

An authorized Workspace administrator can cancel an unchanged new
current-state issuance after confirming that no money was paid and each
listed item was never taken into custody. A genuine advance or pledge
requires a separate transaction review. Historical records and loans with
later servicing, custody or related operations retain their own workflows.

The command locks the loan, balance and collateral. It compares the saved
issuance and the reviewed balance and custody revisions. It accepts a retry
of the same completed confirmation. The loan becomes Cancelled and its
accepted balance becomes zero. The incorrect vault status is corrected to
With customer. No collection, refund, release or physical return is recorded.

Keep the original number, agreement, photos and payout assertion. The
append-only cancellation is tied to the original issuance and contains
the confirmations, reason, actor and before/after facts. The cash daybook
recognizes it as a zero-cash correction, and the pledge book labels the
number as cancelled. The issued ticket is available as its original
verified artifact. An unprinted cancelled ticket cannot be newly issued.
Business Data retains the cancelled loan and its reserved number. Exact
Workspace backup retains the original artifacts and audit evidence.
