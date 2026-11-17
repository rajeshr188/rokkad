---
status: accepted-local
owner: project
updated: 2026-11-17
tags: [loans, mvp, products, consolidation]
related:
  - 2026-09-24-automatic-draft-loan-products.md
  - 2026-11-16-focused-flexible-loan-setup.md
  - ../implementation/mvp-final-creation-surfaces-audit-20261117.md
---

# Limit MVP product creation to flexible partial payment

## Decision

The MVP may create and activate only `FLEXIBLE_PARTIAL_PAYMENT` product
versions. Installment, single-payment bullet and periodic-interest bullet
versions remain stored and readable, but their future creation and activation
are closed. Existing active versions are not retired automatically; existing
loan bindings, servicing, schedules, frozen terms, exports and recovery readers
remain unchanged.

The ordinary setup action and the operator recovery command prepare only the
flexible draft. Direct catalog services enforce the same boundary. The setup
page labels retained non-flexible drafts as historical compatibility and does
not offer activation or next-version creation for those product families.

## Evidence

The owner approved this boundary after an aggregate-only, transaction-read-only
production inventory across six Workspaces. All 8,429 product-bound loans use
flexible partial payment. The other three structures have six draft versions
each and zero loan bindings. Policy breadth and configurable printing remain
supported because the same inventory demonstrated current production use.

## Consequences

This is a prospective stop-create boundary, not data retirement. No migration,
row rewrite, schema removal or historical reinterpretation is authorized. The
private four-definition bootstrap remains only as an internal compatibility
fixture for tests of retained historical behavior; no user or operator route
invokes it without the flexible-only option.

Reintroducing creation or activation of another repayment structure is a later
product/release decision requiring its own acceptance evidence.
