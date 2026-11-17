---
status: superseded
owner: loans
updated: 2026-11-16
tags: [loans, valuation, recording, compatibility]
related: [2026-11-16-direct-loan-recording-and-reversal.md]
---


**Superseded by owner decision:** [restore production loan behavior](2026-11-16-restore-production-loan-behavior.md).
The implementation and acceptance below are retained history, not release scope.
# Return refreshed unpaid legacy approvals to ordinary recording

The owner selects the remaining bounded lifecycle consolidation as local follow-up
work. The accepted `d1349fc8` production artifact remains unchanged and separately
authorized for deployment after closing, from 22:00 IST on 16 November.

An updated-valuation confirmation for an eligible retained native APPROVED loan
with no financial events now returns the numbered loan to DRAFT and updates its
unpaid intended date/terms. It creates no replacement approval or payout. Continue
through the existing signed Record loan review, which captures the final agreement
and activates the loan under the existing independent grants and current checks.
Preserve principal, item/photo identity, permanent number, LTV exception/reason
and old agreement/document evidence. Already-paid and imported facts continue
through their supported source-specific admission; never redate paid history.

Keep the existing actor/Workspace/date-bound valuation token, quote/photo/policy
drift checks, unpaid confirmation, Workspace-before-loan locks, edit/approval
grants and LTV-exception authority. Compare resolved policy/quote/economic evidence
again after updating the draft; mismatch rolls back state, terms and audit.

The existing RETURNED_TO_DRAFT change log carries the valuation review digest,
actor and prior approval/date as its completion receipt. This uses no new state,
table, column or hidden workflow flag. Repeated/concurrent confirmations return
the saved result without reapplying old facts, including after ordinary recording.
Recognize completion digests already stored in legacy approval snapshots, so an
old applied request cannot reopen or reprice its loan after upgrade or recovery.

Replace the valuation UI's reapproval/print/separate-disbursal instructions with
draft preparation followed by the shared Record loan review. Retained APPROVED
counter rows remain reachable through loan detail, with explicit legacy wording;
they no longer receive a separate direct-disbursal queue shortcut.

Retain the legacy approve/reopen/disburse service entry points, existing signed
requests, immutable agreement model/FKs and historical vocabulary. No supported
legacy record or archive is removed; exact recovery `/1` still admits retained
APPROVED records and preserves both old and new completion receipts. Full state
retirement requires a later semantic archive/admission decision. Do not replace
these compatibility responsibilities with an alternative pending state or engine.

Verify real PostgreSQL recording/retry, failure rollback, current evidence and
grants, restricted-role isolation, old completion receipts and exact archive
round-trips locally. Keep commits scoped and publication/hosted CI batched.
