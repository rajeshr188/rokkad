---
status: accepted
owner: project
updated: 2026-10-25
tags: [party, subscriptions, identity, usage, billing]
---

# Workspace charging for completed identity retrievals

## Decision

The owner accepts one workspace charge for a completed address retrieval, even
when staff declines to save the address. Rokkad absorbs failed/abandoned retrieval
costs and accounts for these in eventual pricing. Saving, editing or viewing a
saved address is not another retrieval. Duplicate submissions never create a
second charge. A separately requested fresh retrieval is a new unit, with its
price disclosed beforehand. The identity add-on is separate from subscription
fees and does not automatically extend an existing recurring payment mandate.

This is an accepted product policy, not an approved price, tax treatment,
production launch, customer consent or provider commercial agreement.

## Completion, uncertainty and cost

Provider success is distinct from making a usable result available for review.
If processing succeeds but result delivery is uncertain, hold the commercial
decision for reconciliation; never automatically charge or repeat a download.
Local rendering alone is not evidence that the browser received a response.
The production design must define authenticated, idempotent result acknowledgement
or an equivalent reviewed delivery mechanism without retaining the raw document.
The acknowledgement must not require saving the address. Until that mechanism
is implemented, retrieval counts are not invoice authority.

Keep execution, delivery, customer charge and provider cost states separate.
Surepass's HTTP status or wallet debit does not decide what the workspace owes.
Unknown provider cost is unknown, not zero. Provider costs on failures are
Rokkad's costs, with no retrospective customer charge. Reconciliation needs actor,
reason and evidence; expiry is not proof of failure. Adjustments append linked
credits/corrections rather than rewriting original charge evidence.

## Ownership and records

Party owns the consented request and provider operations; subscription billing
owns commercial offers, usage charges, invoices and payments. A production charge
must reference exactly one workspace/request/product and a frozen accepted price
version. A uniqueness constraint must enforce one original charge per retrieval.
Use integer minor units or Decimal money, never floating-point money. Include
explicit provider mode and currency. No sandbox observation can become billable
through a later price change or automatic backfill.

Workspace-owned business records require non-null direct ownership, forced RLS,
parent constraints, registry coverage and restricted-role tests. Billing receives
only the source identifiers and commercial evidence it needs through an explicit
service boundary. Do not copy Aadhaar number, photo, XML, name or address into
usage or financial records. Customer consolidation must preserve source identity.
Do not use daily UsageMetrics snapshots as the financial source of truth.

## Commercial rollout

1. Record uncharged observations and implement durable request/operation tracking.
2. Validate provider charges and delivery/reconciliation using the accepted own-
   account test scope; new real calls require an explicit attended test.
3. Publish a reviewed price and owner-approved spending cap for the JCL pilot.
   Produce itemized monthly statements and collect separately authorized payments.
4. Add prepaid self-service after pilot evidence supports pricing and policy.

Owners enable paid usage and set limits. Staff use existing permissions plus the
explicit identity allowance; general Party edit permission alone is not future
paid-spend consent. Reserve capacity under a lock before dispatch so concurrent
staff cannot exceed the limit. Pending amounts are visible with a review deadline
and escalation; they must not silently expire into retry authorization. Reaching
the identity limit blocks new identity requests, not unrelated lending operations.

Rokkad's Surepass funding and each workspace's allowance are separate. Top-up
payments need verified capture and idempotent crediting; refunds and expiry rules
must be published before prepaid launch. No shared cross-workspace balance.

## Delivery status

The first implementation adds one immutable, uncharged sandbox observation per
successful server-side retrieval, linked to the existing session and visible in
that tester's recent history. It contains no price or invoice linkage. Failed and
pending retrievals create no success observation; existing session states remain
operational evidence. Save/decline/cancel cannot erase a completed observation.

These observations share the current request transaction. A rollback can erase
them after a remote success, and a committed response can still fail to reach the
browser. They are deliberately unsuitable for billing or complete provider-cost
reconciliation. No historical backfill is performed. The
[durable-call boundary](2026-10-25-kyc-interrupted-call-boundary.md) remains proposed
and is a production prerequisite. See the
[delivery plan](../plans/workspace-identity-usage.md) for the remaining work.
