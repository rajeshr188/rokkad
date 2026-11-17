---
status: implemented-locally
owner: project
updated: 2026-11-18
tags: [loans, usability, servicing, mvp]
related: [../STATUS.md, ../AGENT_MEMORY.md, ../flows/loan-journey.md]
---

# Routine loan-detail usability slice

## Reversible boundary

The owner authorized the first three recommendations from the fresh non-technical
business-owner review. The exact pre-change checkpoint is local branch
`checkpoint/loan-detail-usability-before-20261118` at `0ec78a05`.

This slice changes presentation and action prioritization only. It does not alter
repayment, interest, release, approval, payout, correction, document, accounting,
authorization, RLS or evidence-writing commands.

## Selected behavior

1. Tabs is the single enhanced loan-detail layout. The visible layout chooser and
   browser preference are removed. Complete server-rendered Classic remains the
   automatic no-JavaScript/error fallback.
2. The enhanced action bar presents one state-aware primary action and one
   **Actions** menu. Printing is available from Actions and the Documents tab;
   corrections live with History rather than competing with daily work.
3. When interest periods await finalization, **Review interest before payment**
   becomes the primary action. The collection card calls its figures current
   recorded amounts, states that they are not a final quote and links to interest
   review. Unknown or unfinished interest is never presented as zero final debt.
4. Active loans have a compact **Daily position** summary for recorded amount,
   maturity, days overdue, collateral count/value, current LTV and last recorded
   payment. Unavailable evidence remains explicitly unknown.
5. The enhanced detail uses four business sections: Overview, Payments,
   Collateral, and Documents & history. Existing hashes still reveal the
   consolidated destination.
6. Recording provenance, correction support and technical evidence disclosures
   live under Documents & history instead of competing with routine Overview.
7. The Actions menu is grouped as Loan servicing, Customer & communication,
   Advanced operations, and Records & corrections. Workspace recovery backup is
   removed from this per-loan menu but remains supported from its operations page.
8. Approved loans describe the normal two-step path: review current valuation,
   then record the actual payout to activate the loan. Earlier-payout recording
   remains a secondary recovery action.
9. At mobile widths the primary action and Actions menu remain in a compact sticky
   bar, without changing any action endpoint or confirmation boundary.

## Local acceptance

Ruff, JavaScript syntax, Django system checks and template compilation pass.
Authenticated Chromium acceptance against the fictional `origination-review`
Workspace passes at 390 px for active, draft and approved loans. It verifies the
state-specific primary actions, Actions-menu contents, hidden layout selector,
interest warning, four-tab structure, active Daily position, grouped actions,
approved payout sequence, sticky mobile action bar, Documents-owned print section
and absence of horizontal overflow.

The focused Django assertion was updated. Its execution is currently blocked by
a pre-existing disposable-test-database migration stall reproduced under both the
host test environment and the isolated Docker database owner. The process was
stopped without changing fictional application data.
