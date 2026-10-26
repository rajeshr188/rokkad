---
status: accepted
owner: project
updated: 2026-10-26
tags: [adr, whatsapp, receipts, workers, rls]
related: [2026-10-14-platform-whatsapp-delivery-boundary.md, 2026-10-20-platform-whatsapp-privacy-recovery.md, ../implementation/whatsapp-owner-experience-20261026.md]
---

# Reconcile owner-message receipts independently of sending

## Context

The 26 October JCL setup message is accepted by the scheduled sender. Later
authenticated delivery/read receipts require an operator to reconcile its exact
source before history reflects them. Owner pages remain read-only. The owner
approves the next implementation increment: visible setup review/results and
routine receipt reconciliation in a fresh worktree.

## Decision

Add one bounded management command for an explicit Workspace. Run it with the
restricted runtime role, outside caller transactions/Workspace context. Select
at most 100 non-capture deliveries having an unmatched authenticated receipt
bound to an existing attempt's provider ID, sender IDs, original reserved
recipient hash and allowable provider time. The reservation is existing immutable
evidence; no new global tenant lookup or schema is needed.

Select within that Workspace's RLS context, close it, then reuse the existing
`reconcile_delivery` service for each selected source in its own durable transaction.
The native matcher repeats recipient/identity/time checks and preserves monotonic
delivery/read facts, retained failures and pricing evidence. Concurrent runs use
the existing delivery/attempt locks and unique receipt link.

Receipt matching needs no sending token, template readiness, current opt-in,
active pilot date or current owner. Late evidence remains useful after STOP,
ownership changes or window expiry. The worker never creates sources/attempts,
recovers interrupted claims, retries or invokes a provider. The existing exact
source command remains available for attended investigation, including historical
attempts without a reservation binding.

Provide disabled systemd service/timer templates, one named Workspace per instance.
Installation/enabling follows a reviewed compatible application release; merging
the code does not install a timer or widen any sending permission.

## Consequences

Owners can refresh history without an attended per-delivery reconciliation after
the receipt worker is deployed and enabled. GET and authenticated ingestion retain
their existing boundaries. Sending dates, recipients, budgets and category consent
remain independent. No migration, new credential or borrower integration is added.
