---
status: active
owner: loans
updated: 2026-11-17
tags: [mvp, loans, products, policy, documents, inventory]
related: [../plans/mvp-consolidation-20261117.md, mvp-capability-inventory-20261117.md, ../domain/loans-regulatory-setup-and-policy.md, ../flows/document-printing-workflows.md]
---

# Final MVP creation-surface audit

## Selected boundary

This final consolidated pass reviews only future creation breadth for loan-product
versions, advanced lending-policy scopes/methods and configurable document layouts
and print profiles. It does not reconsider Khata or Funding/repledging. Auctions,
imports, corrections, issued documents and their readers remain supported evidence,
not retirement candidates.

## Source responsibility findings

### Product versions

`LoanProductVersion` is an immutable contract bound directly to PawnLoans. Status
can move only DRAFT to ACTIVE to RETIRED; deletion is refused. Approval, recording,
servicing, corrections, recovery and obligations read the frozen version. New
Workspaces now prepare only one flexible-partial-payment bullet draft, but the
operator catalogue and version-creation routes still support the four historical
repayment structures. Existing product/version readers and bindings cannot be
removed. Only creation of additional variants is a possible stop-create boundary,
and only after production counts show which structures and statuses are retained.

### Lending policies

Economic, metal-rate and fee policies are not optional authoring infrastructure.
They are the live effective-dated setup mechanism for interest, part-month rules,
valuation, LTV, advance interest, fees and Workspace/licence/series precedence.
Approval freezes the resolved contract, and later policy rows cannot reinterpret
an approved or active loan. A blanket stop-create boundary would prevent ordinary
business setup and valid future rate changes. The inventory therefore reports
only scope and stored enum/method cohorts, never rates, fee values or limits. Any
future narrowing of advanced methods or scopes is a product decision, not a code
cleanup inference.

### Document layouts and print profiles

Published revisions and issued PDFs are immutable evidence. Assignments resolve
separately for layouts and paper profiles; official issues retain the exact layout,
profile, hashes and saved artifact. Fixed/built-in rendering remains a guarded
fallback, while configurable authoring supports real plain/preprinted, A4/A5 and
simplex/duplex workflows. Historical layouts, assignments, issues, artifacts,
exports, integrity diagnostics and reprints must remain. Only future custom
authoring breadth could be narrowed, after counting active assignments and issued
references and obtaining an owner decision.

## Aggregate-only inventory mechanism

`check_mvp_configuration_inventory --all-workspaces` provides the required
PostgreSQL-only evidence shape. It opens one `REPEATABLE READ, READ ONLY`
transaction, enters each non-public Workspace's forced-RLS context, and merges all
cohorts before emitting one report with no Workspace identity. A scoped
`--workspace-id <id>` mode remains for fictional or explicitly approved diagnosis.

The report contains only:

- product/version status and repayment enum cohorts, plus loan-binding state;
- policy scope and method/enum cohorts without any financial value;
- layout/profile document kind, lifecycle state, assignment scope and dates;
- issued-document kind, issue kind, custom-layout/profile booleans and dates;
- counts and maximum dates.

It excludes product/layout/profile names and codes, customer/staff identity, loan
or document references, money, rates, LTV/fee values, addresses, definitions,
payloads, source snapshots, assets, paths and raw evidence.

Seven tests cover the output allowlist, cohort merge, scoped and all-Workspace
operator modes, invalid scope rejection, a real Workspace-scoped ORM query and a
two-Workspace query under a `NOSUPERUSER NOBYPASSRLS` role. The restricted test
proves each report sees only its active Workspace and the merged report contains
no Workspace identity. Ruff and Black pass. A real command rehearsal against the fictional port-8004
review database succeeded for one Workspace. It showed four product versions,
seven product-bound fictional loans, three economic-policy rows, three metal-rate
rows, one built-in official ticket and no custom layout/profile rows or assignments.
Those fictional counts validate the query shape only and are not production usage
evidence.

## Required owner gates

The next step is an aggregate-only production run, which requires explicit
production-access authorization. Its result will support—but never automatically
make—separate decisions on:

1. whether additional product-version creation should stop;
2. whether any advanced policy method/scope should remain available;
3. whether custom layout/profile authoring remains routine, specialist or
   stop-create.

No navigation, route, writer, schema, stored row, issued artifact or recovery
contract changes in this audit.
