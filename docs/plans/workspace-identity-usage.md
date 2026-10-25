---
status: active
owner: project
updated: 2026-10-25
tags: [party, subscriptions, identity, usage]
---

# Workspace identity usage delivery plan

The [charging decision](../adr/2026-10-25-workspace-identity-usage-charging.md)
accepts completed-retrieval pricing with failures absorbed by Rokkad. Exact price,
spending cap and commercial publication remain unset.

## First local slice: uncharged observations

`PartySandboxKYCUsage` records one successful server retrieval per sandbox session,
with Workspace, timestamp and policy version only. Session linkage supplies actor,
Party and provider reference. PostgreSQL enforces same-Workspace parent, completed
consented source, uniqueness, immutability and frozen source identity. Session
state may still progress to address_saved/cancelled; those transitions do not
remove usage. Referenced sessions cannot be deleted through ordinary model deletion.
This is not a general retention/deletion policy; production retention and privacy
handling require separate reviewed workflows.

The existing sandbox page lists the current tester's ten latest observations for
that Party, explicitly uncharged. No price, balance, invoice, payment or commercial
entitlement changes. Existing completed tests are not retrospectively counted.
Migration `party.0006_sandbox_kyc_usage` is required before this code is used by a
running test server. Do not run tests against the reserved attended database.

## Durable tracking: next implementation prerequisite

Implement the [proposed transaction boundary](../adr/2026-10-25-kyc-interrupted-call-boundary.md)
with an exact authenticated route exception, independent of subscription access
exemptions. Keep ordinary Party pages within the standard request transaction.
Every owned SQL phase must use the restricted runtime role and explicit Workspace.

- Commit request/consent and operation intent before I/O; commit claim separately.
- Initialize, Status and Download each receive their own operation identity.
- No provider calls inside an outer database transaction; reject such invocation.
- Persist sanitized confirmed outcome or leave the committed claim uncertain.
- Recheck lifecycle, membership, consent and cancellation before exposing results.
- Keep payloads and hosted bearer URLs transient; lost responses do not authorize
  automatic redownload. Record delivery uncertainty separately from provider success.
- Implement bounded, authenticated completion acknowledgement and record how it
  establishes delivery without retaining identity content or requiring address save.
- Add evidence-based operator reconciliation only after the provider contract is
  known. Record actor/reason/outcome and preserve earlier attempts.

Tests must cover crashes before/after claim and remote success, finalization
failure, response loss, concurrent submissions, cancellation during a call,
permission revocation, expired sessions, foreign Workspace/actor references,
restricted-role RLS and adjacent routes retaining normal transaction behavior.

## Metering and capped paid pilot

Add minimal product-specific request and charge records rather than a generic
billing framework. Freeze product, currency, price version and explicit owner
authorization on each request. Lock the workspace allowance to reserve count/
amount before dispatch. Finalize at most one charge on confirmed completed
retrieval; release confirmed failures; uncertain outcomes require review.
Provider operation costs remain a separate reconciled ledger, with unknown cost
explicitly represented. Do not infer a cost from the customer charge.

An owner history page under Billing should show dated request reference, authorized
staff identity, service, completion/charge status, amount, pending age and statement
reference. Customer identity details stay within authorized Party screens. Include
itemized export, spend cap and review/dispute instructions. Finalized statements
freeze their charge membership so later usage cannot change an issued statement.
Credit corrections reference original charges; never silently edit issued totals.

Acceptance tests: save/decline same charge; failed/abandoned zero; replay zero
additional; explicit new retrieval a new quoted unit; concurrent capacity cannot
overspend; acknowledgement cannot be forged/replayed across requests; adjustments
preserve evidence; owner/staff and tenant boundaries; price changes do not reprice
history; sandbox observations cannot be charged or backfilled into invoices.

## Prepaid self-service after pilot

Reuse verified payment evidence and owner checkout patterns, with a distinct
identity-credit product that does not grant subscription days. Payment capture
credits once; top-up initiation or authorization alone credits nothing. Separate
available, reserved and spent amounts, with immutable movements and linked refunds.
No auto-top-up or recurring-mandate expansion without separately accepted terms.

## Unresolved launch gates

Surepass platform/lender eligibility, endpoint costs including repeats/failures,
reconciliation/idempotency, provider retention, production activation and pilot
wallet terms remain unanswered. Also settle customer retention, price/cap, billing
documents and prepaid terms before their respective launch stages. See the
[provider readiness record](surepass-production-readiness.md). Development may
continue with fictional fixtures; no production billing or real provider call is
authorized merely by accepting this design.
