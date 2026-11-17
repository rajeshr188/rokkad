---
status: superseded
owner: loans
updated: 2026-11-16
tags: [loans, lifecycle, recording, reversal, compatibility]
related: [2026-11-15-single-record-loan-action.md, ../implementation/approved-state-retirement-audit-20261115.md]
---


**Superseded by owner decision:** [restore production loan behavior](2026-11-16-restore-production-loan-behavior.md).
The implementation and acceptance below are retained history, not release scope.
# Record directly from draft and reverse back to draft

The owner selects the next internal consolidation batch after the dependency
audit. Keep the existing Record loan journey and financial event writers. Remove
the separately persisted APPROVED stage from new native and earlier-payout
recording and current renewal successor creation. Do not introduce another
pending state, mode switch, agreement store or workflow framework.

Within the existing atomic commands, retain Workspace/loan/number locks,
independent operation grants, signed review and quote/photo/policy drift checks.
Capture the existing versioned immutable agreement, allocate or retain the
permanent number, post the dated payout or paired renewal opening, and transition
DRAFT directly to ACTIVE. Final change-log evidence links the agreement,
fingerprint and number allocation. Failure rolls back agreement capture, number
allocation and financial effects together. Matching completed retries return
their original event; an old review cannot reissue a reversed attempt.

An already-eligible native payout reversal appends its compensating evidence and
returns ACTIVE directly to numbered DRAFT, replacing reverse-to-APPROVED followed
by a separate reopen command. Keep the existing administrator requirement,
mandatory reason and all source/dependency/custody checks. Reversal does not grant
draft-edit, payout or LTV-exception authority. Those commands still check their
own grants and writable Workspace access. Historical events, agreements, payout
snapshots, dates and number remain unchanged. Financial reversal does not assert
physical cash was returned. Recorded imports, openings, renewals and auctions
retain their existing specialized correction/reversal contracts.

An editable draft cannot issue a new official loan ticket, including fixed or
legacy rendering. Its previously issued official ticket remains retrievable as
the same verified artifact, with explicit historical-copy wording in loan details.
Fresh document projection remains prohibited. Existing collateral labels remain
inventory identification with current-custody navigation; they do not assert
financial activation. This batch adds no label eligibility or issuance authority.

Retain APPROVED as explicit compatibility for existing unpaid records, valuation
refresh, old signed requests and exact recovery. The legacy approval and payout
entry points delegate to the same agreement capture/financial writer; new ordinary
recording and renewal do not call the standalone approval transition. Keep
immutable snapshot model/field names, event kinds, basis values and old migrations.
No stored enum/column or historical row is removed and no schema migration is
required. Complete storage-state retirement remains separate until legacy writers
and semantic archive admission can be retired together. This is a bounded removal
of current orchestration, not a claim that every APPROVED reference is obsolete.

Use synthetic disposable PostgreSQL for recording, rollback/retry, concurrent
correction, operation-grant/RLS, renewal, servicing, document and exact-recovery
checks. No business database migration, production application change, push or
hosted CI is selected. Record actual acceptance and limits in [Status](../STATUS.md).
