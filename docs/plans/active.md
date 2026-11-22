---
status: active
owner: project
updated: 2026-11-21
tags: [plans, housekeeping, release, simplification]
---

# Active work

[Status](../STATUS.md) owns source/delivery identities. This plan contains only
selected remaining work. The [17 November snapshot](../archive/context/2026-11-17/INDEX.md)
preserves the old execution history and superseded directions without keeping
rejected experiments or expired release windows active.

## Current sequence: current-state lending transition

1. **Checkpoint the decision without changing runtime behavior.** Review the new
   [ADR](../adr/2026-11-21-current-state-lending-architecture.md), constitution,
   roadmap and [transition plan](current-state-lending-transition-20261121.md).
   Preserve the unrelated shelved-prototype documentation edits as a distinct
   concern. This checkpoint changes no schema, writer, import or production data.
2. **Inventory the exact ordinary Pawn dependency graph.** Map current balance,
   payment, collateral, monitoring, report, document, import and recovery readers/
   writers. Separate ordinary Pawn from Khata, Funding, auctions, Notify and
   statutory retention. Confirm applicable retention obligations before selecting
   any stored evidence for retirement.
3. **Introduce one canonical current-position read boundary.** Adapt existing
   supported records first. Prove parity for native, paper/opening, corrected and
   closed examples. Do not create another stored balance or change writers.
4. **Move Loan Health and ordinary product reads.** Monitoring consumes current
   position, current valuation/rates and maturity/default rules. Saved assessments
   remain replaceable freshness/error results, never financial posting evidence.
5. **Replace writers one responsibility at a time.** New loan/payout, payments,
   adjustments, closure/release and supported correction become authorized atomic
   current-state actions with explicit payment/custody records and lightweight
   before/after audit. Stop each replaced creation path after reconciliation.
6. **Deliver the XLSX business contract.** Export first, then validated preview and
   atomic import for customers, loans, collateral, payments and rates using stable
   Rokkad IDs. Do not reconstruct historical actors or replay lifecycle events.
7. **Freeze and retire only through exact reviewed scopes.** Preserve legacy reads,
   issued documents, backups and rollback until reconciled. No blanket data or code
   deletion follows from the architecture decision.

The first implementation slice is only the current-position interface, parity
tests and Loan Health adoption. It does not change production writers, migrations,
imports or retained evidence.

## Superseded 17 November sequence retained for transition context

The numbered sequence below is no longer the selected product direction. Its
release identities, completed acceptance and retained-work warnings remain useful
context; its evidence-heavy next steps are not authority for new work.

1. **Close the current working set without mixing responsibilities.** Release
   `f5e98bd9` is deployed and
   accepted on production. Exact source/image/static, HTTPS, restricted RLS,
   zero migrations, pre/post backups and restored timer states pass. Keep current
   and compatible rollback anchors through the next observation checkpoint. The
   backup-health telemetry is committed separately from application work.
2. **Integrate the release record efficiently.** Keep the documentation-only
   outcome on the existing task branch until its next intentional integration;
   do not buy a hosted run solely for result prose. Update clean main normally and
   retire this task branch only after its unique documentation and local-file
   checks. The port-8003 review remains until its owner-review purpose ends.
3. **Integrate the bounded prospective policy-readiness change.** The generic
   message is replaced locally with canonical register/date/metal guidance and
   the Lending rules destination. Forty-five readiness, paper and monitoring
   boundary tests and local checks pass. Keep its scoped checkpoint in the next
   intentional application publication; do not create another resolver or restart
   the lifecycle redesign.
4. **Execute the evidence-gated MVP consolidation plan.** The source capability
   inventory and bounded prospective setup-policy consolidation are complete. The
   first ordinary-detail slices now give Classic/no-JavaScript and Tabs one shared
   server-rendered header and one shared action partial. The duplicate imported-
   opening close/release button and redundant Loans application-choice page are
   removed; the Workspace Loans root opens the directory directly. The collection
   position and recorded balance remain separate by design. The canonical evidence
   disclosure now owns optional book-reconciliation presentation and links. The
   duplicate Classic detail sidebar is removed while action forms retain their
   contextual summary; browser coverage passes for Tabs, Classic, mobile and no-
   JavaScript. The Phase 4 source audit confirms one existing writer per ordinary
   repayment, release, renewal, recognition and reversal action; evidence adapters
   remain necessary and no artificial loader/prepared-input layer is added. Next
   Phase 5 now keeps Loan Health as the saved assessment/refresh/evidence owner and
   reduces ordinary detail to one live health summary without changing selectors,
   snapshots or policy. Phase 6 is now evidence-backed and implemented: the owner
   approved the Notify boundary, and a transaction-read-only aggregate production
   inventory across six Workspaces found only retained failed WhatsApp acceptance
   evidence and one enabled integration—no batches, policies, artifacts, email
   jobs or webhook receipts. Generic admin is inspection-only; Workspace WhatsApp
   setup/test creation is closed; Loans notice creation, webhook/Party verification
   compatibility and all historical readers remain. The owner explicitly excludes
   Khata from further MVP consolidation and keeps it as-is. Funding/repledging is
   intentionally disabled and retained for a later release, outside this MVP audit.
   Auctions, imports, document versions and Notify capabilities remain supported
   until source/data/recovery evidence and an owner decision change their state. Follow the
   [reassessment](../implementation/mvp-consolidation-reassessment-20261117.md)
   [inventory](../implementation/mvp-capability-inventory-20261117.md) and
   [plan](mvp-consolidation-20261117.md). No fresh rewrite, cache/queue, new
   framework or configuration layer without a concrete current need.

   The final consolidated source audit now covers only product-version creation,
   advanced policy scope/method breadth and configurable layout/print-profile
   authoring. Existing bindings, frozen financial terms, assignments, issued
   artifacts, readers and recovery remain. A tested aggregate-only command is
   ready; production execution and any stop-create classification require owner
   approval. See the [final creation-surface audit](../implementation/mvp-final-creation-surfaces-audit-20261117.md).

   The authorized production aggregate is now complete. It proves policy scope/
   method breadth and custom document authoring are active production contracts,
   so both remain. All product-bound loans use flexible partial payment; the three
   other structures exist only as zero-binding drafts. The owner approved stopping
   their future creation/activation while preserving every stored draft, active
   historical configuration, loan binding, servicing path and reader. The local
   flexible-only boundary is verified and pushed in draft PR #50; it is not merged
   or deployed. Exact-revision CI is intentionally cost-deferred until final review.

## Housekeeping finish line

The first checkpoint is locally complete: concise current guidance with four
exact archived originals, seven verified local names retired (42 to 35), two
checkouts/three stashes retained and the dev/review/shared-Docker map recorded.
That original checkpoint made no application or Docker/data deletion. The follow-up
source/recovery review is now bounded and complete: all 96 unreferenced Rokkad
images inspected, eight archive-covered local images expired and the other 88
retained. See the [exact receipt](../implementation/local-image-custody-20261117.json).
Unknown-source/recovery holds stay protected while the existing release proceeds;
do not expand archival work to resolve every hold first. Application review,
caller corrections, PR integration and exact artifact staging now pass. The
remaining selected release work is controlled promotion and acceptance above.

- Current Status/Memory/plan/roadmap are concise and consistent; historical source,
  approvals, evidence and linked anchors remain recoverable.
- One active checkout plus the required recovery checkout. Every removed ref has
  a recorded identity and verified retained ancestry; unique history and stashes
  survive. No blanket reset/stash/clean/prune.
- Dev/review environments have explicit owners, sources, ports and data custody.
  A global Docker reclaimable figure is not an expiry plan. Other projects and
  unknown-source images/data remain outside a deletion scope.
- Scoped documentation/tool checks and source-preservation verification pass.
  Report local-only, pushed, merged and deployed states explicitly. Keep Git
  publication batched; do not turn housekeeping into another CI project.

## Integrated application batch; deployed and accepted

- [Production behavior restoration](../implementation/production-loan-restoration-20261116.md):
  familiar entry/workflow/lifecycle plus retained independent fixes; 788 selected
  local tests. Rejected experiment commits remain preserved history.
- [Focused flexible-product setup and cleanup](../implementation/setup-to-monitoring-simplification-assessment-20261116.md#authorized-local-delivery):
  one setup summary, selective portfolio reads, one reviewed rate editor/writer,
  old-form compatibility and quote-age explanation. Final 480 selected tests and
  29 browser checks pass; no financial defaults/data are overwritten.
- [Release tooling rehearsal](../implementation/release-workflow-rehearsal-20261116.md):
  archive compatibility correction and independent recovery acceptance. This is
  not authorization to deploy the rejected application artifact.

These counts overlap. Publication/integration, both required CI runs and production
promotion/acceptance are complete. The release record remains branch-scoped for
the next intentional documentation integration.
Extra product/scope/calculation retirement requires a read-only usage inventory;
zero current active loans does not prove no historical/recovery dependency.

## Retained separate work and constraints

Preserve the three old stashes, FW-032 `c80b0d22`, experiment `ffa1c2e8`, preparation
`f881a6af`, other unique variants and compatible recovery `7f0721aa`. Existing
[recovery custody](../implementation/worktree-retirement-20261114.md) stays protected.
Django/Android rebuild handovers are specifications only. Provider, commercial,
physical/regulatory, historical correction and capacity acceptance remain in
[future work](future-work.md) and their linked plans. Do not resume paused load
runs or discretionary portability expansion. Protected historical storage holds
remain subject to their [exact retention review](production-storage-retirement-20261115.md).
