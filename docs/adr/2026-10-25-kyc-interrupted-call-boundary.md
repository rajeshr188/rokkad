---
status: proposed
owner: project
updated: 2026-10-25
tags: [party, identity, transactions, rls, provider]
---

# Durable boundaries for KYC provider calls

## Problem

The accepted attended self-test calls Surepass within the request's outer
Workspace transaction. A successful remote call followed by a local rollback
can erase the attempt record. Row locks, an uncertain state and disabling HTTP
retries do not make this crash-safe. Provider idempotency and billing guarantees
are still unconfirmed. See [readiness](../plans/surepass-production-readiness.md).

## Proposed implementation

Keep ordinary Party reads/writes inside the existing request Workspace context.
Introduce a narrowly named, authenticated KYC orchestration boundary that resolves
the explicit Workspace but does not enclose the whole provider operation in one
transaction. This needs an explicit middleware/control-plane contract amendment
and adversarial tests; do not close a middleware-owned transaction from a view,
disable RLS, invent an implicit Workspace, or run as the database owner.

The orchestrator must refuse invocation inside an outer transaction. It uses the
restricted runtime role and opens fresh workspace_context units for each phase:

1. Reserve: authorize actor/Workspace/Party, collection consent version/purpose,
   provider mode, expiry and outstanding uncertainty. Commit one operation intent.
2. Claim: lock the intent, reauthorize, atomically change reserved to dispatched,
   record the attempt identifier and commit. Only the winner may transmit. A
   failure here means no request may be sent. No automatic lease-based takeover
   of dispatched work is allowed.
3. Call: one bounded provider call outside every DB transaction. No sensitive
   payload/token/URL logging. Send an idempotency key only when the provider's
   supported contract is documented; a local UUID alone proves nothing remotely.
4. Finalize: enter fresh Workspace context and lock intent/session. Record a
   confirmed sanitized outcome or uncertainty. Recheck consent and actor/lifecycle
   before displaying identity or issuing a review token. Cancellation winning
   during the network call causes returned identity to be discarded.

Use distinct per-operation records for initialize, status and download. Unique
constraints and forced RLS bind every row directly to its Workspace and session/
Party. Source metadata cannot migrate between customers on a merge. No raw identity,
hosted bearer URL or credentials are stored in this ledger.

The provider result is returned to the synchronous caller only after outcome
commit. Initialize's hosted link and the downloaded review remain transient. A
crash after successful finalization but before delivery loses that transient
result; it must not silently repeat a chargeable call. A customer-approved fresh
session may follow an explicit reconciled decision, not an automatic retry.

## State and reconciliation rules

Reserved without a committed claim can be cancelled safely. Dispatched without a
confirmed outcome is unknown even after process death or timeout. Expiry and
customer withdrawal are not evidence of provider failure. Reconciliation must
record actor, reason, provider evidence reference, known remote outcome and the
decision whether a new operation is permitted. Never rewrite the prior attempt or
assume status/download calls are free. Access revocation can stop further use,
but cannot undo a request already sent to the provider.

Do not expose a production reset/retry command until provider reconciliation and
minimum evidence requirements are known. Claim safety prioritizes avoiding
duplicate transmissions; it can leave an unsent call blocked after a process
crashes between claim commit and network send. That is an honest unknown outcome.

## Current delivery versus proposal

Implemented now: recorded uncertain sandbox sessions block new tests even after
expiry; stopping an uncertain session retains that block. Explicit local stop
invalidates further check/save operations and records a minimal audit event.
Stopping does not claim remote cancellation or deletion.

Not implemented by this decision: orchestration middleware changes, per-operation
ledger, durable claim/outcome sequence or provider reconciler. Production remains
disabled. The existing preview/save acceptance is preserved; do not claim
exactly-once charging or crash-safe dispatch from the sandbox controls.
