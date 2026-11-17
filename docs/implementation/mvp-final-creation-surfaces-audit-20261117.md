---
status: evidence-complete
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

## Production aggregate, 17 November 2026

The owner authorized the final aggregate-only production run. The reviewed
one-shot operator was rehearsed against the fictional review database, then piped
through SSH stdin into the existing production web container without installing a
file or changing a service. It asserted `REPEATABLE READ, READ ONLY` before querying
six Workspace RLS scopes and emitted one merged report. No production row,
configuration or provider state changed.

### Products

- 27 active catalogue identities have 27 versions.
- Every product-bound production loan uses `FLEXIBLE_PARTIAL_PAYMENT`: 1,509
  active, 514 closed, 12 cancelled and 3 draft loans on active versions, plus
  4,617 active and 1,774 closed loans on retained retired versions.
- The three other repayment structures have only draft versions: six installment,
  six single-payment bullet and six periodic-interest bullet. They have zero loan
  bindings.
- Three flexible drafts remain alongside three active and three retired flexible
  versions.
- 39,196 older loans are unbound to a product version. They are historical/
  compatibility evidence and cannot be inferred into a product or rewritten.

This supports one narrow owner decision: stop future creation and activation of
installment, single-payment bullet and periodic-interest bullet while preserving
their drafts/readers and all flexible/historical bindings. It does not support
deleting product models, versions or unbound loans.

## Approved product boundary

The owner approved that narrow decision on 17 November. The local implementation
allows only flexible partial-payment version creation and draft activation. The
ordinary setup action and operator recovery command prepare only the flexible
draft; direct service calls reject the other structures; retained catalogue cards
remain readable without activation or next-version actions. Retirement remains
available for already-active versions, and no stored row or existing loan is
changed. The boundary is local only and has not been deployed.

Twenty-seven focused catalog/setup tests pass. Adjacent operator-command,
Workspace-creation and setup-action checks also pass, together with Ruff,
changed-file formatting, current-document links and migration-drift checks.

### Lending policies

Production contains 12 active economic policies, 22 active metal-rate rows and
four active fixed-fee rows. Workspace and Series scopes are both used. Economic
cohorts include ordinary and paper entry, and one Series uses the non-default
`STARTED_WEEKS` part-month method. The latest economic-policy activity is 17
November. The live writer, scope precedence and supported methods must remain;
there is no evidence-backed policy reduction.

### Documents

Production contains 1,268 official issues. Of these, 1,265 loan tickets reference
both a custom published layout and a custom published print profile; the remaining
three use built-in output. There are two active and five historical inactive
Workspace layout assignments, two active Workspace print-profile assignments,
seven published layout revisions, two published profile revisions and no draft or
retired revisions in the aggregate. Layout authoring/assignment activity is as
recent as 16 November and official issuance as recent as 17 November. Custom
authoring, assignment, immutable revisions, artifacts, diagnostics and reprints
remain production-supported; there is no evidence-backed document reduction.

The aggregate exposed no Workspace identity, product/layout/profile names or
codes, loan/document references, customer/staff identity, money, rates, LTV/fee
values, definitions, payloads, source snapshots, assets, paths or raw evidence.
