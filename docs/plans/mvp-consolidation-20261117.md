---
status: active
owner: project
updated: 2026-11-17
tags: [mvp, loans, notify-v2, monitoring, simplification]
related: [../implementation/mvp-consolidation-reassessment-20261117.md, active.md, ../ROADMAP.md]
---

# Consolidate maintained Rokkad around the MVP

## Outcome

Maintain the existing production application while making the ordinary Pawn
journey small and keeping specialist/history capabilities explicit. Do not build a
new lending engine. Remove a responsibility only when an existing authority
replaces it and current/historical/recovery consumers are accounted for.

The ordinary MVP journey is: configure lending, create/select Party, draft,
approve, disburse, receive principal/interest, renew or settle, return collateral,
print required documents and monitor maturity/DPD/value/LTV. SIMPLE and EXTENDED
remain supported production presentations of the same guarded lifecycle.

## Phase 0: close the current working set

1. Keep the four uncommitted backup-health/retention files as a separate task.
2. Integrate the pushed policy-readiness checkpoint only in the next intentional
   application batch; do not buy CI solely for result prose.
3. Integrate the deployed release record with a normal documentation checkpoint.
4. Preserve the production/rollback anchors, two local environments, compatible
   recovery checkout, stashes and unique experiment refs.

Gate: every file is classified as uncommitted, committed local, pushed, merged or
deployed; application work begins from one named clean checkpoint.

## Phase 1: produce a read-only capability inventory

The repository/maintained-evidence pass is complete in the
[source inventory](../implementation/mvp-capability-inventory-20261117.md). It
classifies capability boundaries without claiming production use. The restricted
aggregate production pass below remains pending.

Collect aggregate counts and last-use/status evidence without customer identities
or amounts:

- Pawn loans by state, origin, product, policy method and servicing operation.
- Funding and Khata records/actions.
- Auctions, renewals, partial releases, imports, corrections and paper admission.
- Licence/register scopes, fee/rate overrides and calculation variants.
- Issued document schemas, layouts, print profiles and retained artifacts.
- Monitoring policies, snapshots, schedules, errors and transaction coverage.
- Notify event types, policies, templates, batches, jobs, channels, attempts,
  artifacts and provider outcomes.
- Recovery/export formats and stored rows that require each reader.

Produce an evidence table with `ORDINARY`, `SPECIALIST`, `STOP_CREATE`,
`READ_ONLY`, `RETIRE_CANDIDATE` or `UNKNOWN`. An empty active-loan count does not
establish retirement.

Gate: no capability changes state without source callers, stored-data dependency,
open-request/retry compatibility and recovery evidence.

Owner scope update, 17 November: skip Khata and leave it as-is. Khata is no longer
an inventory or consolidation target in this plan; its existing creation,
servicing, navigation, financial/custody evidence, documents, exports and recovery
remain supported. A new owner decision is required before reopening that scope.

Also skip Funding/repledging in this MVP. It is intentionally not enabled now but
is required for a later release. Preserve its dormant lifecycle, custody, reversal,
reader, test and recovery contracts; do not inventory, activate or retire it in
this plan. Later enablement has a separate release and acceptance boundary.

## Phase 2: consolidate prospective policy readiness

Map every prospective lending caller to the existing calculation and metal-rate
resolvers. Standardize structured scope/date/metal failures and the Lending rules
destination. Remove only replaced messages or orchestration branches.

Status: complete for the bounded setup/readiness responsibility. The readiness
endpoint preserves canonical resolver guidance, and the compact requirements and
detailed checklist now share one private dated series-policy/rate resolver. Domain
configuration absence uses `PawnEconomicPolicyError`; unrelated failures are no
longer silently treated as incomplete setup. Direct-entry hints, appraisal,
transaction economics and saved-agreement summaries remain separate consumers
because their inputs and failure contracts differ.

Keep separate:

- completed-paper actual-term admission;
- monitoring valuation/warning policy;
- immutable approved/disbursed agreement snapshots;
- buying-price freshness versus monthly interest.

Gate: current precedence, dates, signatures, retries and loan values are unchanged;
the earlier 45 readiness/paper/monitoring boundary tests and the six focused
directory/readiness tests pass.

## Phase 3: make the ordinary Pawn journey task-focused

Use existing commands and reduce presentation around them:

Status: in progress. The first detail-page slice removes the separate Classic and
Tabs header implementations. One canonical server-rendered header now owns the
loan reference, state, dates, series navigation and borrower summary; Classic
remains the no-JavaScript fallback and Tabs continues to move that same block in
the browser. The second slice gives ordinary primary/secondary actions one shared
server-rendered partial and removes the duplicate close/release button shown for
an imported opening loan. The audit retains both the collectible servicing
position and finalized recorded balance because they answer different financial
questions. The third slice makes the existing Evidence behind these amounts
disclosure the sole detail-page owner of optional book-reconciliation status,
explanation and review/navigation controls; recorded-paper source facts and
unavailable-history warnings remain separate. No layout preference, command,
selector or lifecycle rule was removed. The fourth slice removes the redundant
Classic-only sticky summary from ordinary detail, keeps the canonical header as
the owner of identity/principal/rate and leaves tenure/licence/product with the
original-terms card. Action/confirmation forms retain their contextual summary.
Native/imported desktop, mobile, Tabs, Classic and no-JavaScript browser checks
pass. The selected ordinary-detail presentation consolidation is complete; next
start Phase 4 with a read-only map of repayment and full-release read/writer
ownership before selecting any orchestration change.

The Workspace `/loans/` launcher is also retired: with PawnLoan as the sole
supported customer-loan workflow, that URL now opens the existing loan directory
and the established New loan action remains the creation entrypoint. The deleted
choice page owned no authorization or business behavior.

- Entry: customer, register, date, collateral, principal, interest, deductions,
  payout and the applicable SIMPLE/EXTENDED action.
- Detail: identity, amount due, held collateral, next action and one actionable
  blocker; provenance/history remains available but secondary.
- Servicing: receive payment, renew, close/return collateral and correct/reverse.
- Setup: retain the deployed Business/Licence/Lending rules/Monitoring grouping.

Do not add another chooser, workflow engine, state, stored preference or financial
calculation in templates.

Gate: desktop, mobile and no-JavaScript paths preserve action-specific authority,
idempotency, immutable events, custody and document eligibility.

## Phase 4: consolidate reads and servicing orchestration

For each ordinary action, name one writer and one authoritative read model. Remove
duplicate selectors, review composers or view orchestration only after all callers
use the owner. Keep compatibility adapters narrow and named.

Status: source audit complete. The
[ordinary servicing ownership audit](../implementation/mvp-servicing-ownership-audit-20261117.md)
maps repayment, full release, renewal, recognition/capitalization and reversal.
Each action already converges on one atomic writer. Paper, batch, correction,
renewal-aggregate and mistaken-closure adapters preserve distinct signed, dated,
custody or dependency evidence and remain required. The audit rejects replacing
small action queries with the much heavier detail loader or adding optional
prepared-container APIs without a measured problem. No financial path is removed
by this phase. Continue to bounded monitoring ownership in Phase 5.

Required invariants:

- payment allocation remains fee/interest/principal aware;
- current balance is derived from events, never a mutable field;
- closure requires settlement plus terminal custody;
- reversal is compensating, authorized, reasoned and dependency-aware;
- renewal preserves source/successor agreements;
- unavailable/unknown evidence never becomes zero.

Gate: focused financial/custody/reversal tests, restricted-role RLS tests and exact
retry/concurrency cases pass before deleting a replaced branch.

## Phase 5: keep monitoring bounded

Loan health owns current assessment, worker and evidence detail. Everyday screens
show maturity, overdue/DPD, valuation freshness, unknown coverage, LTV severity and
assessment freshness. Setup shows warning configuration, not portfolio scans.

Do not introduce another scheduler, queue, cache or risk store. Preserve source
fingerprints, transactional invalidation, current/stale/error distinctions and
bounded explicit Workspace turns.

Gate: monitoring remains projection-only and cannot create financial, appraisal,
auction or borrower-message facts.

Status: complete for the current MVP boundary. The
[bounded monitoring ownership review](../implementation/mvp-monitoring-ownership-20261117.md)
keeps Loan Health as the saved-assessment, refresh, worker, alert and detailed
evidence owner. The ordinary detail now shows one concise live health summary and
the existing independent evidence disclosure, rather than duplicating exposure,
item valuation and assessment cards. Dashboard aggregation and monitoring setup
already respect the intended boundary. No risk calculation or persisted fact
changed. Continue to the evidence-gated Notify v2 reduction in Phase 6.

## Phase 6: reduce Notify v2 to demonstrated responsibilities

Keep the minimum delivery boundary: Loans intent, frozen recipient/content,
scheduled job, delivery-time readiness, attempt/provider outcome, artifact where
required and idempotent retry.

From the Phase 1 inventory, stop exposing or creating unused non-loan domains,
channels, generic policies, renderers or customer-WhatsApp administration. Keep
platform WhatsApp separate. Preserve historical jobs, attempts, artifacts and
issued notice identity before considering schema removal.

Gate: payment/correction/borrower/risk changes still block stale delivery;
delivery never determines loan state; existing evidence remains readable and
exportable.

Status: source responsibility audit complete; implementation awaits the required
scope decision and aggregate production evidence. The new PostgreSQL-only
`check_notify_v2_inventory --all-workspaces` command provides the privacy-bounded
repeatable-read, read-only merged report required for that production check; its fictional local
rehearsal returned an empty report and is not production evidence. The
[Notify v2 responsibility audit](../implementation/mvp-notify-v2-responsibility-audit-20261117.md)
confirms the Loans delivery kernel and identifies generic non-loan domains,
unsupported channels/renderers, unrestricted admin creation and uncreated batch
breadth as stop-create candidates. Workspace WhatsApp cannot be deleted as a unit:
customer dispatch is closed, but authenticated callbacks also support Party phone
verification. Preserve all historical readers and evidence while the owner selects
the intended MVP administration boundary.

## Phase 7: stop creation before physical deletion

For every selected capability:

1. remove routine navigation;
2. reject new creation through all routes and aliases;
3. retain readers/export/recovery;
4. observe a compatibility interval and repeat the inventory;
5. make a separate retention and migration decision for stored rows/tables.

This applies especially to products, policy variants, import profiles, document
versions, notification channels and provider configuration.

Gate: no accepted customer record, issued document, delivery evidence or recovery
bundle depends on code proposed for physical removal.

Status: Notify has entered this compatibility interval. Khata is retained as-is
and Funding is retained disabled for a later release. The final consolidated audit
limits remaining questions to product-version creation, advanced policy
scope/method breadth and configurable document authoring. The tested
`check_mvp_configuration_inventory --all-workspaces` command supplies an anonymous,
repeatable-read/read-only aggregate; production execution and each stop-create
decision await explicit owner authorization. No existing reader or writer is
changed by the audit.

Production evidence is now complete. Policy configuration and custom document
authoring are active and remain supported. Every product-bound loan uses flexible
partial payment; the other three repayment structures are zero-binding drafts.
The only remaining Phase 7 scope gate is an owner decision on stopping future
creation/activation of those unused product types while retaining all stored
drafts, historical bindings, unbound legacy loans and readers.

## Phase 8: release one bounded batch at a time

Each batch names the responsibility removed, replacement owner, preserved behavior
and exact checks. Run affected local tests while iterating, then the required
exact-revision matrix once on the coherent candidate. Build and promote one
verified artifact through the existing release flow. Merge and deployment remain
separate decisions.

## Measures of success

- Fewer routine screens/actions and duplicate authorities.
- One setup summary, writer and read owner per fact/action.
- Lower setup/detail query counts where measured.
- Fewer enabled creation choices, based on production evidence.
- Preserved RLS, financial, custody, document, notice and recovery contracts.
- Reduced code only where an owned responsibility was actually removed.

File count, hidden navigation, idle RSS and one point-in-time zero count are not
MVP acceptance measures.
