---
status: active
owner: loans
updated: 2026-11-17
tags: [mvp, loans, monitoring, risk, presentation]
related: [../plans/mvp-consolidation-20261117.md, ../domain/pawn-loan-financial-read-models.md, mvp-servicing-ownership-audit-20261117.md]
---

# Bounded monitoring ownership

## Result

Loan Health remains the owner of saved assessment freshness, refresh work,
portfolio filters, operational alerts, worker readiness and detailed saved
financial/valuation evidence. The Workspace dashboard continues to use one
aggregate over saved assessments and never refreshes risk during a GET. Monitoring
setup owns dated warning configuration and history; its explicit change preview is
bounded and does not become a general portfolio report.

The ordinary Pawn loan page now presents one concise live health summary instead
of three nested monitoring presentations. It retains the facts needed during
everyday servicing:

- maturity proximity, overdue amount and days past due;
- performance class and advisory severity;
- eligible collateral value or an explicit unknown;
- monitoring LTV or an explicit unknown;
- valuation availability and saved-assessment current/stale/error status;
- explanations, suggested follow-up, and links to Loan Health and the KFS.

The existing evidence disclosure remains the single loan-level explanation of
calculation, transaction and valuation availability. An independent collateral
observation remains visible when debt cannot be projected; it is still expressly
not presented as coverage or a complete risk assessment. Draft/approved loans say
that live monitoring starts after payout, and closed loans say it has stopped.

## Removed duplicate presentation

The ordinary detail no longer repeats an eight-field economic-exposure card, an
item-by-item current valuation table and a second full monitoring card. Those
details remain in their authoritative destinations: collection and release reads
own actionable amounts, the retained evidence disclosure explains loan-level
availability, collateral history owns appraisals, and Loan Health owns saved
portfolio evidence and refresh work.

No selector, policy, snapshot, source fingerprint, invalidation rule, worker,
alert, notification, auction check or financial command changed. Viewing the
ordinary loan still calculates live advisory facts but never persists a refresh or
authorizes an action.

## Verification

- 128 monitoring, valuation and transaction-review tests ran; the one changed
  presentation assertion was updated and its exact regression passed.
- Native and imported browser layout suites pass in Tabs and Classic modes.
- Django system checks pass under test settings.
- The fictional port-8004 review application continues to return HTTP 200.

## Decision

Treat Phase 5 monitoring ownership as consolidated. Preserve the current one-store
snapshot design and bounded explicit refresh commands. Do not add a scheduler,
queue, cache or parallel risk store without a measured operational need.
