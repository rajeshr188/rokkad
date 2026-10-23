---
status: reviewed
owner: project
updated: 2026-10-23
tags: [loans, directory, performance, production]
related:
  - ../domain/pawn-loan-financial-read-models.md
  - loan-directory-actions-20261019.md
---

# Production loan-list performance review

The owner requests an investigation of production loan-list loading and N+1
queries. Bounded read-only probes confirm a slow default directory query and a
separate per-loan query multiplier when current balances are enabled. No
application, database schema, persistent setting or business-record change is
part of this investigation.

This note preserves the investigation and initial local-implementation checkpoints.
The later authorized deployment is documented in the
[production release record](loan-list-production-release-20261023.md); references
below to an undeployed implementation describe those earlier checkpoints.

## Measurement boundary

The deployed web container executes the ordinary decorated `pawn_loan_list` view
as each Workspace's existing owner, with explicit matching Workspace/RLS context,
under the restricted runtime role. Every diagnostic database transaction is
read-only and rolled back. Statement/request budgets bound the probes. The three
relevant deployed source files match maintained main `b043c27c` byte for byte:
`web/pawn_reads.py`, `selectors/directory.py` and `_directory_loan.html` under
their ordinary Loans application/template paths.

Times measure authorized view execution and HTML rendering inside a separate CLI
process, including query instrumentation. They exclude HTTP middleware, the web
worker queue, network, browser rendering, static assets and private photo requests.
These are diagnostic samples, not browser load times, load tests or latency
percentiles. Cold imports/templates and varying server activity affect samples.
No raw customer values, HTML, query parameters or financial evidence are exported.

## Initial measurements

| Workspace/view | Render time | Queries | SQL time |
|---|---:|---:|---:|
| JCL, default all statuses | 2,852 ms | 109 | 2,567 ms |
| JCL, Active, balances off | 182 ms | 106 | 37 ms |
| JSK, default all statuses | 1,377 ms | 97 | 1,224 ms |
| JSK, Active, balances off | 167 ms | 94 | 33 ms |
| Lakshmi, default all statuses | 1,935 ms | 77 | 1,777 ms |
| Lakshmi, Active, balances off | 188 ms | 74 | 31 ms |
| JCL, repeated default | 2,568 ms | 107 | 2,350 ms |
| JCL, default HTMX fragment | 2,422 ms | 31 | 2,328 ms |
| JCL, Active, balances on | 887 ms | 482 | 229 ms |

JCL's existing ordinary-records-only filter, retaining all ordinary loan statuses,
renders in another sample in 247 ms / 106 queries. It omits source-only records by
explicit filter choice; it is diagnostic evidence, not a proposed silent change to
the default directory's completeness.

## Primary bottleneck: historical admission checks before pagination

`loan_directory_references` evaluates up to 501 unadmitted historical IDs before
counting/paging combined references. This avoids repeating admission checks when
few pending identities remain, but finding those identities still performs the
expensive historical query on every default request, including HTMX pagination.

For JCL, this single query takes 2,265–2,495 ms in the initial samples. It explains
about 88% of initial/repeated default render time. Basic count/page queries are
much smaller; simply reducing their query count cannot remove this bottleneck.

The Workspace has 29,512 ordinary loans, 26,664 retained archive snapshots and
29,087 import bindings at inspection. JSK has 5,643 / 3,840 / 5,350 respectively;
Lakshmi has 11,585 / 8,711 / 11,150. These counts describe retained evidence, not
active-loan or borrower totals.

A bounded JCL `EXPLAIN ANALYZE` returns 15 candidate source records after filtering
26,649 archive rows, with 26,649 primary-key loan lookups inside one database query
and about 120,743 shared-buffer hits. These database-internal loops are distinct
from an ORM query per displayed loan. The plan takes 2,871 ms in that sample.
Most referenced buffers are already cached; additional application warm-up does
not remove the work.

PostgreSQL JIT compilation contributes materially. A separate same-snapshot
comparison preserves exactly the same 15 result IDs. With JIT enabled, one fetch
takes 3,554 ms and its subsequent analyzed execution takes 5,570 ms, including
2,676 ms compiling 121 functions. With JIT disabled only inside that diagnostic
transaction, the fetch takes 1,881 ms and analyzed execution takes 1,412 ms.
The setting is not changed persistently. Different timing samples must not be
treated as a fixed improvement ratio. Disabling JIT alone leaves substantial work.

## Secondary issue: per-loan balance reads

The directory hydrates only page-selected loans and already joins borrower,
licence and series, prefetching number sequences and collateral. Basic row loading
does not show an N+1 increase: a 10-row Active page and the ordinary 25-row page
both issue 106 queries after initialization.

Enabling amounts invokes `get_servicing_position` separately for every active row.
Its continuation, recorded balance, policy/origin, accrual and event readers repeat
many scoped queries. A CLI-only paginator override compares small pages without
changing the deployed web process or production page size:

| JCL Active page | Balances off | Balances on |
|---|---:|---:|
| 1 row | 108 queries | 121 queries |
| 10 rows | 106 queries | 256 queries |
| 25 rows, initial probe | 106 queries | 482 queries |

The first cold request has two extra initialization queries. The 10-row increase
is 150 queries; the 25-row increase is 376. This confirms roughly 15 additional
queries per displayed active loan, varying with saved contract/history. Some
search/borrower-filtered views enable amounts automatically under the existing
view rules, so this cost is not limited to manually ticking the balance checkbox.

## Additional fixed/setup work

The full JCL default page issues about 76 more queries than its HTMX results
fragment. The full view calls `get_pawn_draft_readiness`, which builds the detailed
setup checklist, resolving economic policies and three metal rates per series;
the shell/context also contributes repeated commercial/access/navigation reads.
This overhead varies with configured series, rather than displayed loan count.
It is measurable query noise but consumes only tens of milliseconds of SQL in
these samples, far less than historical admission checks.

## Recommended implementation order

1. Optimize the exact historical exclusion/admission query before pagination.
   Preserve namespace/system/source identity, latest-snapshot selection, legacy
   bindings, admitted closed positions, invalid-binding visibility, filters,
   ordering and complete exports. Compare equivalent set-based joins/exclusions
   and expression evaluation using the actual restricted-role plan. Prefer a
   query rewrite before introducing a stored projection or cache. Keep the 15
   genuinely pending JCL source records visible. Do not infer admission from an
   FK alone. Assess a narrowly scoped compilation option only with measured
   evidence; no global PostgreSQL tuning was applied here.
2. Reduce directory setup work to the readiness facts its New loan banner needs,
   using existing policy semantics and request-local reuse where appropriate.
   Keep detailed checklist work on setup screens and final command validation.
3. Batch page-scoped financial inputs for requested current balances, retaining
   the canonical servicing arithmetic and explicit unknown/incomplete evidence.
   Keep current date, corrections, unposted eligible interest and Workspace
   isolation intact. Deferred balance loading can improve first render but must
   not disguise an unchanged query multiplier as a database optimization.
4. Add meaningful regression checks: flat query growth for ordinary rows,
   bounded growth for financial reads, exact historical-directory/export parity
   and adversarial cross-Workspace checks. Re-measure production after a separately
   authorized release. Browser/network/photo measurements are a subsequent layer
   if perceived loading remains slow after the confirmed server bottleneck.

Private diagnostic scripts and sanitized measurements are retained under
`.tmp/loan-list-profile-20261023/`. The initial investigation makes no production
changes; the subsequent local default-view change is recorded below.

## Active default implemented locally

Following the owner's request, `work/loan-list-active-default-20261023` defaults
the loan-list view to `state=ACTIVE` when no status is supplied. The existing
directory selector then skips historical admission checks. This changes the
initial view rather than optimizing the historical query itself.

Explicit `state=` selects All statuses and remains explicit in quick-view links,
pagination, filter-chip removal, exports and the validated counter return link.
Drafts, Awaiting payout and Closed keep their ordinary status filters. Clear all
returns to the Active default. Source-only bookmarks (`records=historical` with
no status) retain all source records. Search and export use the current status;
searching other statuses requires choosing All statuses or the desired status.

Regression fixtures that intentionally exercise the combined directory now
explicitly request All statuses. New checks cover the default full/HTMX views,
absence of historical admission reads, explicit All statuses/Drafts, source-only
bookmarks, export scope and return-link preservation. No migration, financial
calculation, access policy or production setting is changed. Not deployed.

Validation passes 142 affected checks: 141 directory/export/draft/navigation tests
in 128.998 seconds and the admitted closed-position list/export case in 1.653
seconds. Black's sequential API verifies all eight changed Python files; Ruff,
application boundaries, documentation links and diff whitespace checks pass.
An initial run finds three test expectations tied to the old default/query-string
ordering or unrelated recent-activity content; those assertions are corrected
before the passing rerun. Production remains unchanged by this implementation.
