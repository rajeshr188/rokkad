---
status: accepted
owner: project
updated: 2026-12-21
tags: [loans, simplification, monitoring, portability, audit]
related: [../constitution.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state lending architecture

## Decision

Earlier agreements may have known principal, item rates and an accepted
balance while their original calculation rules remain unavailable. Preserve
that distinction with a nullable admission date, fixed at insert. Migration
0137 leaves existing rows untouched. A null rules value alone cannot qualify
an ordinary loan for the exception. Keep original payout, custody and
payment evidence independent. Never map unavailable rules to current
defaults, a dummy product or the terms of another agreement.

Rokkad is an owner-operated digital pawn register, calculator, monitoring assistant,
document system and portable store of the business's accepted records. It does not
need to reconstruct or independently prove the complete financial past.

Current accepted loan, payment, collateral, rate and valuation records drive
ordinary business behavior. Authorized owners may correct them through explicit,
atomic actions. A lightweight before/after change log records who changed material
facts and when; that log is for accountability and diagnosis, not a second ledger
or the source of financial balances.

Payments remain first-class business records, while the accepted current balance
row is operational truth. Normal payment actions atomically add a payment and
reduce that row. An authorized owner may replace a mistaken accepted balance only
through an explicit correction that records concise before/after values, reason,
actor and time. Interest and fees follow the same current-row contract. Collateral
custody changes remain explicit user actions with actor and time.

Monitoring remains a first-class capability. It consumes current loan position,
current collateral valuation, current rates and maturity/default rules. A saved
assessment is a replaceable calculation result with freshness/error state, not
immutable financial evidence. Relevant changes invalidate it and allow recalculation.

The supported customer exchange is one documented XLSX workbook with ordinary
relationship keys and sheets for customers, loans, collateral, payments and rates.
Import validates types, references, identifiers and totals, then applies the whole
workbook atomically to an empty prepared Workspace. It does not merge, update
existing business rows, retain the uploaded workbook as evidence, stage a review
package, reconstruct historical actors or replay a financial event graph.

Workspace isolation, authorization, database transactions, backups, issued
documents required for business use and safe import validation remain mandatory.

## Rejected complexity

The target architecture does not require manifests/checksums for ordinary business
exchange, immutable source-identity graphs, signed reviews, evidence classification,
opening-position versus complete-history admission, source profiles, financial
replay, historical actor reconstruction or version-matched application recovery
packages. These existing facilities are not deleted merely by this decision.

## Transition

Existing production records and evidence remain readable during transition. The
first implementation establishes one canonical current loan position populated
from existing supported readers. Ordinary screens, reports and monitoring move to
that boundary before writers are simplified. New direct writers then replace old
responsibilities one workflow at a time. Old creation paths stop before storage or
readers are retired. Reconciliation, backups and owner review gate every destructive
retirement decision.

Khata, Funding, auctions, Notify and regulatory document retention do not silently
inherit this simplification. Their scope requires a separate decision. Applicable
recordkeeping obligations must be confirmed before evidence or issued documents
are removed.

## Consequences

- The product becomes easier to operate, explain, export and maintain.
- Arbitrary historical as-of reconstruction is not a target capability.
- Corrections change accepted operational truth and remain visible in a modest
  audit trail rather than compensation graphs.
- Monitoring quality depends on current records and explicit freshness, not on
  immutable transaction provenance.
- Earlier ADRs remain historical explanations but are superseded wherever they
  require evidence-heavy ordinary Pawn behavior contrary to this decision.
