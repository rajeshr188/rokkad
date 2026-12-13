---
status: active
owner: project
updated: 2026-12-12
tags: [architecture, loans, workspace]
---

# Current implementation

This map describes the local consolidation candidate at `795f75c9`, based
on main at `d9916f39`. Production was last verified at `cddee020`.
Use [Status](../STATUS.md) for release evidence and the
[consolidation roadmap](../plans/pawn-product-simplification.md) for open
acceptance. The [constitution](../constitution.md) and
[control-plane contracts](control-plane-contracts.md) define invariants.

## Responsibilities

| Component | Owns |
| --- | --- |
| Django and the control plane | Workspace identity from the request, membership, action authorization, lifecycle, and commercial access. |
| Tenancy and PostgreSQL | Transaction-local Workspace context and forced row-level security for Workspace-owned data. |
| Party | The customer identity and contact details referenced by Loans. |
| Loans | Licences, registers, ticket numbers, loan agreements, current balances, payments, custody, corrections and issued documents. |
| Rates and Monitoring | Rates supply valuation evidence. Loans owns portfolio assessments, which can be invalidated and recomputed. |
| Notify and delivery workers | Notice delivery and its evidence. Loan actions commit their business state independently. |
| Business Data and operations | Business Data handles the supported workbook. Operations handles encrypted database, media and application recovery. |

Views bind request scope and validate input. Services perform authorized,
transactional writes. Selectors assemble read-only positions and reports.
Templates present the supplied results.

## Changes to ordinary lending

| Change | Entry point and authority |
| --- | --- |
| Edit lending defaults | [The defaults service](../../apps/tenant_apps/loans/services/current_lending_settings.py) resolves Workspace, licence and register inheritance and saves reviewed overrides. Issued agreements retain their recorded terms. |
| Issue a new ticket | [Current-state origination](../../apps/tenant_apps/loans/services/current_state_origination.py) writes the issued loan and accepted balance. [Numbering](../../apps/tenant_apps/loans/services/chronological_issuance.py) supplies and validates chronological identity on converted registers. |
| Record an earlier loan | [Paper entry](../../apps/tenant_apps/loans/web/recorded_history.py) reviews original facts and retained evidence. The paper valuation reference preserves its source date. |
| Receive or void a payment | [The payments service](../../apps/tenant_apps/loans/services/current_state_payments.py) updates the accepted balance with the actual payment or void evidence. |
| Correct accepted facts | [The corrections service](../../apps/tenant_apps/loans/services/current_state_corrections.py) checks the current revision and records the actor, reason and before/after facts. |
| Close or renew | [Closure](../../apps/tenant_apps/loans/services/current_state_closure.py) records settlement and custody. [Renewal](../../apps/tenant_apps/loans/services/current_state_renewal.py) preserves the source loan and records its successor and terms. |
| Read balances | [Operational position](../../apps/tenant_apps/loans/selectors/current_position.py) and the [loan summary](../../apps/tenant_apps/loans/selectors/loan_summary.py) share accepted-balance validation. Reports dated before the position cannot recover amounts from that row. |

See [financial read models](../domain/pawn-loan-financial-read-models.md) for
calculation authority, [Monitoring](post-origination-loan-monitoring.md) for
assessment freshness, and [release and recovery](../flows/development-to-production.md)
for the deployment and restore sequence.

## Compatibility still in use

- Counter-based registers remain live until their paper slots and reservations
  are reconciled. Each converted register preserves issued references and
  dates. Release document sequences remain separate.
- Unconverted lending scopes still resolve dated defaults. Fees and product
  selection retain their reviewed policies. Earlier loans retain their
  original dated and recorded evidence.
- Older loan cohorts still need their supported servicing and correction
  readers. Retire a path only after identifying its last caller and verifying
  migration and recovery on a representative copy.

## Legacy origination dependencies

Current-lending Workspaces reject the legacy draft edit, split, replacement,
approval, reopening, payout review and payout recording routes. The same
guard covers the owner workflow selector and the legacy origination correction
that creates a replacement draft. With current lending switched off, those
routes still have callers.

Retiring those routes alone would leave shared service dependencies. The
retained unpaid-approval valuation review still updates the draft and reuses
legacy approval. Legacy renewal also calls the approval service. Check those
cohorts separately before removing draft, approval or disbursal services.
Historical document reads and reprints continue to use saved evidence.
