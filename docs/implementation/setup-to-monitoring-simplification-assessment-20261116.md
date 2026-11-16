---
status: assessed
owner: project
updated: 2026-11-16
tags: [setup, loans, monitoring, simplification, audit]
related: [project-simplification-assessment-20261113.md, ../flows/business-setup.md, ../adr/2026-11-16-focused-flexible-loan-setup.md]
---

# Remove overlapping setup responsibilities before changing lending behavior

The owner asks which parts of Workspace setup through monitoring can be removed
or simplified. This assessment inspects local source `3bba4215`, after restoration
of production loan behavior and the focused flexible-product setup batch. It
proposes work; it does not authorize application deletion or resume the held
release. No production usage inventory or fresh production inspection is claimed.
Remote refs remain cached from the restoration fetch. Keep the same task branch,
root checkout, historical refs, stashes and recovery checkout.

The owner subsequently authorizes items 1-3 below and investigation of quote age.
The local delivery at the end of this record implements that bounded scope;
the original findings and baseline measurements remain preserved here.

## Findings across the eight stages

| Stage | Excess or confusion | Recommendation | Boundary |
| --- | --- | --- | --- |
| 1. Workspace/access | General setup reminders overlap the lending setup summary. Team and WhatsApp are optional and already disclosed locally. | Keep identity/access; remove duplicate setup presentation after dashboard callers use the same lending facts. Keep optional tools out of lending prerequisites. | Membership, billing availability, authorization and RLS answer different questions and remain enforced. |
| 2. Getting started | Three navigation choices sit alongside the saved entry default and SIMPLE/EXTENDED setting; navigating does not save intent. | One overview should show saved choices and links to their existing editors. Avoid separate primary navigation for Workflow and New loan path. Retain existing forms/routes as needed. | Do not reintroduce per-series intent, a universal origination form or another wizard/state model. |
| 3. Licence/register | Lending setup and Licenses & numbering link to the same `license_list` implementation through different URLs. | Remove one navigation item; keep the old URL compatible. Present the licence/register setup together, with advanced numbering administration disclosed. | Keep licence evidence/validity, independent loan/release counters, locks and original-number reservations. Multiple licences/registers cannot be declared unused from this audit. |
| 4. Repayment type | Product catalogue administration exceeds the owner's one flexible-bullet offering. | Ordinary setup prepares only flexible DRAFT already. Put its review/enable action in the existing setup overview; retain version administration outside the ordinary path. | Ordinary entry already compacts a sole selected product. Other active products, frozen bindings and historical readers stay. No automatic activation on GET. |
| 5. Lending rules | Full configuration, generic rate change and old series-only rate change overlap. Calculation detail, scope and rounding are excessive for routine setup. | Use full configuration for first setup and one rate-only action for later rate changes. Replace the old series-only form/writer only after caller and signed-review compatibility checks. Keep advanced rules/exceptions available. | Monthly-rate rows and calculation rules have independent dates; merging their tables would change semantics. Whole-policy overrides are snapshots, not per-field inheritance. |
| 6. Prices/entry requirements | A separate Loan entry page holds only quote age and a photo requirement. Bronze and appraisal controls can appear when irrelevant to selected work. | Put these settings under optional entry requirements in the existing lending setup. Show metal/appraisal inputs when relevant; preserve errors, submitted values and no-JavaScript access. | Buying prices and monthly interest remain separate. Photo/quote-age defaults already exist. Moving controls does not require new preferences or changed financial values. |
| 7. Readiness/first loan | Two checklist systems, an unused event count, repeated summaries and a fictional example compete with selected-loan checks. | One lending summary plus optional team reminders. Keep the worked example optional. Drop demonstrably unused calculations and compute detailed portfolio diagnostics only on request. | Setup completion/dismissal is not authority to lend; selected scope/date/metal checks remain final. Keep paper agreement review and SIMPLE/EXTENDED financial commands. |
| 8. Monitoring | The form exposes scope/version/profile administration alongside warning settings. Basic setup loads detailed active-portfolio readiness even when not shown. | Basic view: maturity/overdue warnings, LTV levels and price age. Disclose profile/version/scheduling/licence exceptions. Load worker/evidence/assessment diagnostics on Loan health or explicit detail requests. | Keep warning policy separate from lending permission and frozen debt. Preserve existing amendments, schedules, fallback, appraisal evidence, snapshots and delivery checks. |

The previous batch mostly changed vocabulary, disclosure and default product
preparation. It did not consolidate the two checklist implementations or remove
the legacy rate-only writer. Hiding a form is not the same as retiring its writer.

## Concrete source-backed removal and consolidation candidates

1. `_status_from_any` in [setup_checklist.py](../../apps/onboarding/services/setup_checklist.py)
   has no callers in the searched maintained Python source. Remove after the
   normal final caller check; it owns no current behavior.
2. `WorkspaceSetupMetrics.transaction_count` is populated by counting
   `PawnLoanEvent` but is not read by the general checklist or its templates.
   Only its collector/definition and checklist tests reference that metric.
   Remove this metric/query and update those tests. Do not remove the separate,
   actively used transaction-coverage counts in dashboard/risk selectors.
3. [Setup navigation](../../templates/loans/setup/_navigation.html) exposes two
   links to the licence list. [The numbering wrapper](../../apps/orgs/web/slug_routes.py)
   delegates directly to `license_list`. Remove the duplicate link, not the
   compatibility URL or its access checks.
4. `PawnSeriesInterestForm`, the `series_rates` POST/review kind and
   `create_pawn_series_interest_rates` overlap `LendingRatesForm`/`rates`.
   The latter supports Workspace/licence/register scope and optional selected
   metals. The old path currently writes gold and silver together; its audit,
   atomicity and retry behavior must be preserved. Search currently finds its
   maintained writer call in `confirm_economic_change`; tests and already-open
   forms/signed reviews also require a compatibility decision before removal.
5. `build_workspace_setup_checklist` and `build_business_setup` are both live.
   The [Workspace setup view](../../apps/orgs/web/workspace_settings.py) builds
   both, and [dashboard composition](../../apps/orgs/services/dashboard_selectors.py)
   still uses the former. Consolidate their presentation/callers before deleting
   the old checklist. Preserve optional team reminders, active-customer guidance,
   display dismissal/reopen behavior and authorization.

## Read-only local query observation

Measured existing selectors on the retained fictional port-8003 database, using
the restricted review runtime and `CaptureQueriesContext`. These are per-call
query counts for that fixture, not production timing, CPU, memory or capacity
benchmarks. No policies, loans, sessions, jobs or production data were changed.
The private task record is `.tmp/setup-to-monitoring-audit-20261116/query-counts.json`.

| Call | Queries |
| --- | ---: |
| General checklist | 7, including one unused loan-event count |
| Lending checklist without portfolio diagnostics | 53 |
| Lending checklist including portfolio diagnostics | 73 |
| Business setup, including saved entry preference | 74 |

The Workspace setup view also builds the seven-query general checklist, beyond
the business setup call and its other work. Its detailed portfolio data is only
rendered on the terms/review steps, yet `build_business_setup` always requests it.
The licence-list view also always requests portfolio readiness. A collapsed HTML
disclosure does not defer its database work. Eliminate unused calls first; measure
the remaining series/metal policy lookups before considering request-local reuse
or batched reads. No cache server, new framework or materialized setup state is
needed for this first cut. Keep command-side validation fresh and authoritative.

The [economic review state digest](../../apps/tenant_apps/loans/services/economic_policy_reviews.py)
also reads whole Workspace policy/licence/register collections. This is a later
profiling candidate, not safe dead code: it rejects stale financial reviews.
Any narrower fingerprint needs explicit dependency and concurrency acceptance.

## What is optional versus actually unused

The owner confirms only flexible bullet is offered. This establishes product
focus for that business; it does not prove no other Workspace, retained loan,
import, recovery package or agreement uses the other schedule definitions.
[Schedules](../../apps/tenant_apps/loans/services/repayment_schedules.py),
obligations, servicing and portability have real product-dependent branches.
Removing unused catalogue choices is much smaller than removing those readers.

Use a scoped read-only inventory before retiring creation support: count active
and draft versions, linked loans by product/state, schedules, retained imports
and recovery contracts across the affected Workspaces; likewise inventory dated
licence/register policies, fees, overrides and workflow choices. Zero current
active loans alone does not establish no historical dependency. Do not upload
customer details as audit evidence.

Other optional controls can leave the normal view without deleting their data:
custom ticket layouts/print profiles, document-charge configuration, product
version administration, advanced interest/rounding rules, scheduled policy
amendments, licence exceptions and technical worker diagnostics. The monitoring
profile name participates in saved identity/snapshots; it can be generated or
preserved behind an advanced editor, not erased as an unused database column.
Appraisal freshness is irrelevant when a selected method uses only metal quotes,
but remains needed for methods that require appraisal.

## Recommended bounded order

1. **Remove proven waste and duplicate navigation.** Drop the unused helper and
   onboarding event metric; collapse duplicate/secondary setup links. Keep route
   compatibility. This is a small deletion batch without migrations.
2. **Make basic setup inexpensive and consistent.** Stop requesting detailed
   monitoring diagnostics on pages/steps that do not use them. Replace the
   parallel general setup summary through its actual dashboard/settings callers,
   retaining optional reminders. Compare queries and readiness output before/after.
3. **Retire the duplicate register-rate path.** Make `rates` the ordinary route;
   preserve explicit dual-metal writes where requested, atomicity, audit and
   signed-review/retry behavior. Remove replaced form/template/service branches
   after their callers and compatibility interval are accounted for.
4. **Finish presentation through the existing screens.** Group settings as
   Business, Licence/numbering, Lending rules and Monitoring. Fold repayment-type
   enablement and entry requirements into their relevant overview, while existing
   subroutes can remain. No new setup engine or origination redesign. Percentage
   inputs can be made human-friendly in a separate tested form adapter; do not
   reinterpret fractional wire values or signatures during this deletion batch.
5. **Only then select usage-proven capability retirement.** Stop exposing or
   creating unneeded extra products/features if inventory permits. Retain the
   financial/historical reader subset and recovery until separately justified.

Items 1-3 are the strongest next engineering batch; item 4 is an owner review of
the resulting screens, not an instruction to rebuild a wizard. Batch local
verification and publication to avoid repeated hosted CI. Check setup/dashboard
semantics, no-implicit-write behavior, scope/date/metal readiness, permissions/RLS,
rate-change atomicity/retry/stale-review rejection and desktop/mobile/no-JS access.
Code size and query reductions are measurable benefits; removing a few catalogue
rows will not materially reduce hosting cost.

Retain current approval/disbursal/reversal, completed-paper recording and import
evidence, licence validity, immutable agreements, dated rule history and tenant
boundaries. These responsibilities remain required even in a smaller interface.
Do not reopen the rejected lifecycle redesign under this audit.

## Authorized local delivery

Removed the old general checklist classes/metrics/collectors, including the unused
loan-event count and uncalled helper, and its task-rendering partial. Settings now
build only `build_business_setup`; the dashboard displays an authorized reminder
link and reads its existing user/Workspace reminder state. It does not calculate
a second checklist. Existing complete/dismiss/reopen records and controls remain;
optional team links and active-borrower guidance remain. The dashboard reminder
may remain visible after setup is configured until dismissed or marked complete.
No new completion model, cache, migration or borrower rule is introduced.

Removed the duplicate Lending setup navigation item while retaining both route
contracts and access guards. Basic setup and the licence list retain cheap
monitoring-policy coverage but no longer request/render portfolio diagnostics.
Loan health retains the existing full evidence, assessment and worker view.

Removed `PawnSeriesInterestForm`, its separate view/template review path and
`create_pawn_series_interest_rates`. `LendingRatesForm` and the reviewed rate
commit path now own monthly-rate changes at all supported scopes. The minimal
old-POST adapter requires the original series/gold/silver fields and retains their
exact signed values and kind. Both review kinds share one locked atomic writer,
scope/date/actor audit, stale-review checks and audit-token retry identity.
There is no newly exposed old editor. Existing policy rows and approved terms are
unchanged. An invalid second metal or writer failure rolls back the entire pair
and its audit; a completed retry returns original IDs without another revision.

On the same fictional preview data, the Business setup selector now performs 54
queries instead of 74 and no longer adds the separate seven-query general
checklist. The licence checklist performs 53 instead of 73. The dashboard's
former seven-query setup collector is gone; it keeps the reminder-state read and
its existing unrelated dashboard work. These are bounded selector observations,
not measurements of complete request latency or production CPU/RAM savings.

### Why quote age remains

Quote age limits stale buying-price evidence used to value gold/silver/bronze
collateral. Without it, a forgotten high price could support new lending after a
market fall. It is unrelated to monthly interest. The existing implementation is
a read/date comparison, not a scheduler, another backup or an expiry/delete job.
It cannot guarantee an unchanged market price inside the permitted interval.

The owner-selected prospective fallback stays seven inclusive local calendar
days; zero requires today's effective quote. Existing owner settings remain.
Future quotes and changed/withdrawn/replaced quote identities keep their guards.
Rates supports recording a new price or explicitly confirming an unchanged price
after checking it. Appraisal-only decisions do not need metal quotes. Completed
paper recording retains actual historical facts; existing loan debt does not
change when an evidence-age limit is reached. Monitoring separately assesses
current evidence under its own freshness settings. Keeping these uses separate
prevents warning changes from rewriting lending agreements. No age limits,
approval signatures, debt calculations or financial writers outside rate setup
are changed by this batch. Entry requirements now explain the purpose plainly.

Local acceptance and Git identity are recorded in [Status](../STATUS.md). Preserve
the port-8003 fictional review, its data/media and recovery/source anchors; do not
publish or deploy the held application candidate through this checkpoint.
