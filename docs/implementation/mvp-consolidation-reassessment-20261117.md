---
status: assessed
owner: project
updated: 2026-11-17
tags: [mvp, loans, notify-v2, monitoring, simplification]
related: [../plans/mvp-consolidation-20261117.md, setup-to-monitoring-simplification-assessment-20261116.md, project-simplification-assessment-20261113.md]
---

# Reassess MVP consolidation after the 17 November release

## Why the earlier assessment changed

The earlier audit was made while restoration and setup cleanup were still local.
PR 49 is now merged and source `f5e98bd9` is deployed and accepted. Production
again uses Workspace entry preferences, SIMPLE/EXTENDED approval and disbursal,
reversal to APPROVED, renewal, issued-document eligibility and unpaid valuation.
The single-record, direct-state, universal-form and per-series-intent experiments
remain preserved history, not an MVP direction.

The focused setup work is also complete: one business-setup summary, one reviewed
monthly-rate writer with a narrow paired-metal compatibility adapter, selective
portfolio diagnostics and flexible-bullet preparation are deployed. Generic Data
tools are retired, their old aliases deny use, and CI/release work has already
been consolidated. Those items must not remain listed as future MVP work.

The current source still has a broad surface: 804 Loans Python files, 173 service
modules, 68 selector modules, 253 Loans test modules, 105 Loans migration files
and 230 Loans URL declarations. Notify v2 has 40 Python files and 12 URL
declarations. These counts identify review cost, not dead code or runtime cost.
Django discovery, frozen agreements, recovery formats and issued artifacts make
literal-reference or file-count deletion unsafe.

## Current product boundary

Party, Loans, Rates and Notify v2 remain supported business apps. Within Loans,
Pawn, Funding and Khata are documented supported capabilities. The ordinary MVP
experience may focus on Pawn lending without declaring Funding, Khata, auctions,
imports or document compatibility obsolete. A production usage inventory and an
owner product decision are required before any supported capability becomes
stop-create, read-only or retired.

For ordinary Pawn lending, the minimum maintained contract is:

1. Workspace/RLS and action-specific authority.
2. Party borrower identity.
3. Licence, register/series and permanent numbering.
4. Flexible partial-payment bullet terms.
5. Effective-dated calculation, monthly interest, fee and valuation evidence.
6. Draft, approval and disbursal with immutable agreement/event snapshots.
7. Repayment, renewal, settlement, custody return and compensating reversal.
8. Canonical balance/exposure reads and obligation-based delinquency.
9. Current valuation/LTV monitoring as a projection, never financial truth.
10. Required document, notice and recovery evidence.

## Responsibility findings

### Setup is no longer the first consolidation target

The duplicate checklist, eager portfolio diagnostics, duplicate navigation and
separate paired-metal writer have already been removed or consolidated. The
remaining local readiness correction correctly preserves the authoritative
register/date/metal message and points to Lending rules. It should be integrated
as a bounded follow-up, not expanded into another setup or lifecycle redesign.

### Policy resolution is the next bounded architecture target

Current code deliberately has separate authorities for prospective lending,
completed-paper admission and monitoring. They must not be collapsed into one
meaning. The useful consolidation is narrower: inventory prospective callers,
make them consume the existing calculation/rate resolvers consistently, preserve
their structured scope/date/metal failures and remove only replaced presentation
or orchestration branches. Monitoring continues to resolve its independent
warning/valuation policy, and historical admission continues to preserve actual
paper facts.

### Servicing remains event-based and should not be rewritten

The state machine, immutable events, obligations, custody and reversal contracts
are current production behavior. Simplification should reduce duplicated views,
forms, summaries and selectors around those commands. It must not introduce a
mutable running balance, edit completed evidence, merge financial settlement with
physical return, or infer payout from a date.

### Monitoring is meaningful but presentation can stay bounded

Risk snapshots are rebuildable projections over financial, obligation,
transaction-coverage and valuation evidence. Basic setup no longer loads detailed
portfolio diagnostics. Further consolidation should keep Loan health as the owner
of assessment/worker detail, show unknown/stale/error separately and avoid a new
cache, scheduler or risk engine.

### Notify v2 is not dead, but its full generality is unproven

Loans creates notice intent and links it to Notify v2 jobs; delivery-time readiness
prevents stale financial/risk notices from being sent. Jobs, frozen recipient and
content, attempts, provider outcome and retained artifacts therefore have a real
boundary. General Sales/Purchase/Inventory/Accounting/HR domains, SMS, generic
policy administration, customer WhatsApp sending and acceptance/configuration
surfaces require production usage evidence. Platform-owner WhatsApp receipt work
is a separate control-plane system and does not prove borrower Notify v2 use.
General customer WhatsApp dispatch remains closed.

## Revised classification method

Every capability must be placed in one of four evidence-backed states:

- **Ordinary:** visible and fully supported in the routine Pawn journey.
- **Specialist supported:** operational but outside routine navigation/setup.
- **Compatibility/read-only:** no new creation, but existing evidence remains
  readable, exportable and recoverable.
- **Retire:** no callers, stored dependency, open request, issued artifact or
  recovery purpose remains; deletion has a separate retention/migration decision.

The default for Funding, Khata, auction, imports, document versions and Notify
features is specialist supported until the inventory proves otherwise. Hiding a
menu, having no active loan, or finding no literal caller is insufficient.

## Main risks in the next phase

- Reopening the rejected origination redesign under an MVP label.
- Treating production absence at one instant as historical/recovery absence.
- Merging prospective, historical and monitoring policy semantics.
- Deleting readers for frozen agreements, issued documents or saved notifications.
- Mixing the current uncommitted backup-health work into application refactoring.
- Measuring success by files removed instead of responsibilities replaced,
  operator steps reduced and authoritative behavior preserved.

The executable sequence and acceptance gates are in the
[updated MVP plan](../plans/mvp-consolidation-20261117.md).
