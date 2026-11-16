---
status: verified-local
owner: loans
updated: 2026-11-16
tags: [loans, restoration, simplification, local-validation]
related: [../adr/2026-11-16-restore-production-loan-behavior.md, controlled-release-preparation-20261116.md]
---

# Production loan restoration and the next simplification discussion

## Selected result and release boundary

The owner selects production loan origination and lifecycle as the baseline and
holds the pending application release. Restore development behavior; do not roll
back production, replace financial data or rewrite history. Last verified live
source is `22bf77a2`; no fresh live query is represented by this local exercise.
Fresh Git fetch finds remote main unchanged at `d1349fc8`. Rejected checkpoint
`8a53e4a6`, separate ticket fix `2bc3e9af`, release records, stashes and the recovery
checkout remain. The restoration is an additive change on the existing branch.

## Keep, restore and remove

| Scope | Result |
| --- | --- |
| New loan entry | Restore production forms, Workspace entry preference, legacy conflict handling, source/archive routes, numbering presentation and native SIMPLE completion. |
| Workflow and lifecycle | Restore SIMPLE/EXTENDED setup, separate approval/disbursal authority, agreement capture, reversal to APPROVED, renewal and unpaid valuation reapproval. Restore documents/queue/retry behavior with their writers. |
| Abandoned presentation | Remove the added series-intent dispatcher, setup field/writer, focused-form templates, universal-form interpretation and per-loan checkbox behavior. Preserve their committed history. |
| Immediate LTV completion | Retain `56cb723f`'s persisted-decimal reload and original regression cases against the restored production workflow. |
| Numeric display | Retain compact monetary/weight/rate/LTV formatting without changing stored values or thresholds. |
| Ticket printing | Include the independent `2bc3e9af` fit correction and its tests. This fix is now part of the candidate source, not only a separate preview overlay. |
| Existing independent app work | Retain shared collateral conversion, proven unused helper removal, repayment-balance attention, earlier-receipt disclosure, separate/paginated lending and monitoring setup, collateral correction UI and generic Data tools retirement. Restore production loan-entry/workflow setup within that retained presentation. |
| CI and operations | Preserve CI selection/foundation savings, wheel-layer cleanup, release/archive verification, backup/receipt/journal source and already installed server operations. No host change or provider call occurs. |

The restoration selects 98 explicit source/test/template paths. Most return to
production. Twelve mixed paths select their previously verified independent
checkpoint instead: LTV submission/service tests, shared draft collateral handling,
paginated setup and its navigation, numeric loan detail, and settings navigation
with generic Data tools already retired, plus four test modules retaining the
existing numeric/setup assertions. Two further production test fixtures retain
compact percentage expectations, add a missing route-converter sample and verify
the existing scoped closing redirect; these do not change application behavior.
The staff guide also corrects an older series-default description to the actual
Workspace entry-path rule. Three ticket source/test files join from
the separate fix. Formatting is normalized to the pinned repository formatter;
syntax-tree equality verifies the restored Python behavior, while other source
and binary assets compare after line-ending normalization. No migrations differ.

## Local verification and review

The final selected local suite passes **788 tests in 608.533 seconds**. Coverage
includes both production workflows, source facts/preparations, agreement and
financial effects, numbering, permissions/RLS, concurrency/retry/rollback,
documents/exact recovery, historical migrations, retained LTV/display/ticket fixes
and independent setup/payment behavior. This is selected regression evidence, not
a claim that the entire hosted matrix ran. The initial 723-case sweep exposes ten
stale display/setup/route assertions and fixture omissions; their corrections are
included in the final clean run. Do not add the overlapping runs as unique tests.

Twenty-one JavaScript interaction checks pass. Authenticated desktop (1365 px),
mobile (390 px) and no-JavaScript review verify the production SIMPLE actions and
paper review/number entry, successful live policy requests, no new per-series or
paper checkbox and no page errors or horizontal overflow. Pinned Black, Ruff,
app boundaries, document links/archives and repository hygiene pass. Source parity
verifies the 98 selected restorations, three ticket-fix files and 16 full retained
independent files. The disposable test DB is retired after the final run; the
review database/media remain. Source is saved in one local restoration checkpoint;
publication/integration/deployment remain pending.

The fictional preview reuses `127.0.0.1:8003` and its existing database/media. Its
old per-series experiment settings now correctly trigger production's legacy
conflict guard until a Workspace preference is chosen. The owner fixture selects
DIRECT using the restored reviewed settings service; every loan row is unchanged.
Per-series historical rows remain; they are not reclassified or deleted. The
normal review URL is `http://127.0.0.1:8003/w/origination-review/loans/new/`.
The supported retained-series paper route uses `internal/create/` with
`include_old_series=on&series=4`. Synthetic records from the earlier experiment
remain fictional review records, not proof that a production migration occurred.
Other local applications and the recovery checkout are untouched.

No image is built. A read-only source overlay on the existing verified image is
local review evidence, not a newly accepted release artifact. No push, hosted CI,
merge or deployment occurs. After review, choose one publication scope and run
its exact-revision checks before building/selecting a new controlled release.

## Why the simplification work grew

The reviewed change history shows a process problem as well as real domain
complexity. We combined form redesign, intent configuration, state transitions,
financial command orchestration, reversal, document eligibility and old-request
compatibility. The first four do not need to change together. Follow-up fixes then
added translation and fallback branches around the new path while retaining old
readers. A smaller visible stage count did not prove a smaller implementation.
The subsequent series-first experiment again added a dispatcher and conditional
templates before establishing that it replaced enough existing machinery.

Some complexity has a current purpose: immutable financial events, historical
agreement evidence, actual source loans, permissions, collateral custody and
Workspace isolation. These requirements survive a rewrite. Imported opening
positions, known complete history and new advances also have different evidence;
making them appear identical can hide required facts. This does not justify
showing every specialist option on ordinary loan entry.

We were missing a narrow acceptance boundary: an agreed everyday journey, a list
of behaviors intentionally retained, and a concrete old responsibility removed by
each proposed change. We accepted local test success as progress even while the
owner found the product harder to use. Tests establish selected correctness;
operator acceptance and demonstrated removal establish useful simplification.

## Recommended discussion after restoration

Do not start another implementation or a fresh lending engine yet. Review the
restored daily work with the owner: new advance, existing paper admission, payment,
closure, and correction of a mistake. Identify what is actually used, what belongs
in owner-only import/recovery tooling and what has no current caller or user.

Then trace one painful operation through its existing view, command and financial
writer. Assign one owner to each responsibility. Propose one small removal or
consolidation with its exact callers and replacement behavior. Keep ordinary
Django; introduce no framework, parallel engine, preference hierarchy or migration
solely to rename an existing concept. Use one accounting/evidence interpretation
per supported origin and preserve its reader rather than duplicating it.

Acceptance should name the reduced operator decisions and duplicate branches or
writers actually removed, together with boundary tests and owner review. Do not
claim RAM, CPU or server-cost savings without measurements; installed operational
improvements have their separate acceptance. Publish batches after local review
to control CI cost. Keep stable source as the release baseline throughout.
