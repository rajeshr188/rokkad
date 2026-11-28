---
status: active
owner: project
updated: 2026-11-17
tags: [docs, navigation, architecture]
---

# Rokkad documentation

Rokkad is shared-schema pawn-lending SaaS built around Party, Loans, Rates and
Notify v2. Workspace-owned business data is isolated by PostgreSQL forced RLS.
Start with current guidance below. Retired accounting/ERP material is historical,
not an instruction to reintroduce it.

## Current work and decisions

- [Status](STATUS.md): authoritative current production/local/release ledger.
- [Pawn MVP roadmap](rokkad-mvp-unified-goal.md) and [active work](plans/active.md)
  track acceptance and the post-acceptance cleanup.
- [Agent memory](AGENT_MEMORY.md): durable rules and preservation boundaries.
- [Business setup](flows/business-setup.md) guides the owner through configuration.
- [17 November context archive](archive/context/2026-11-17/INDEX.md): exact originals,
  historical execution and pre-housekeeping Git identities.

### Pawn MVP references

- [Current-state architecture](adr/2026-11-21-current-state-lending-architecture.md)
  and [constitution](constitution.md) define accepted records and invariants.
- [Pawn workflows](domain/pawn-mvp-workflows.md) map the counter and owner
  journeys. [Statutory traceability](domain/pawn-mvp-statutory-traceability.md)
  records the corresponding forms, operating evidence and open items.
- [First loan setup](flows/first-loan-setup.md) guides the new counter workflow.
  [Close and release loans](flows/multiple-loan-release.md) covers same-day and
  earlier settlements.
- [Business Data XLSX](implementation/simple-business-xlsx-20261121.md)
  defines supported exchange. [Development to production](flows/development-to-production.md)
  covers release and recovery.

### Related projects and earlier deliveries

These references retain dated implementation and deferred specifications.

- [Independent Django/Android rebuild handovers](plans/loan-rebuild-handover-20261108/README.md):
  self-contained agent instructions, setup/architecture/domain/UX, staged roadmaps,
  initial status, future work and examples. Specifications prepared; application
  implementations not started. Android is standalone Kotlin/Compose with Room.


- [Portability redundancy audit](architecture/data-portability-redundancy-audit-20261107.md):
  discretionary expansion frozen; selected fixture reuse and generic Data tools
  retirement are integrated. Other recommendations retain their separate scope,
  with financial/evidence compatibility preserved.

- [Counter and monitoring production release](implementation/counter-release-20261016.md): commit 1889e488, V13/policy lifecycle/represented coverage and counter workflows deployed 17 October after full CI and recovery acceptance.

- [Repository hygiene](implementation/repository-hygiene-20261017.md): preservation manifests, offline browser fixtures, generated-file guard, compact current guidance and local retention; [original review](implementation/repository-cleanup-review-20261016.md).
- [Individual retention and branch pruning](implementation/repository-retention-20261017.md): verified Git recovery, retired merged local names/clean worktrees and recoverable build-copy reduction; important source/recovery and dirty work remain preserved.

- [Everyday counter improvements](implementation/everyday-counter-improvements-20261016.md): delivered truthful amounts/assurance, navigation, shared reads, list/entry usability and daily Dashboard activity; [original review](implementation/everyday-counter-workflow-review-20261016.md).
- [Loans architecture hardening](implementation/loans-architecture-hardening-20261016.md): deployed policy lifecycle/review, readiness, optional cohort assurance and staff work views; [worker scheduling follow-up](plans/future-work.md#fw-004-launch-scale-loan-monitoring-capacity) remains deferred. The [original audit](architecture/loans-architecture-followup-20261016.md) retains the findings and delivery order.
- [Monitoring portability and JCL coverage follow-up](implementation/monitoring-portability-followup-20261014.md): dated package v3/coverage findings; package 4 is in the current release. Appraisal/book gaps remain separate.
- [New-user journey refinement](implementation/new-user-journey-refinement-20261014.md): approved contact/authentication handoffs, guided setup and phone improvements, verified locally; production/provider acceptance remains separate. The [earlier audit](implementation/new-user-journey-audit-20261014.md) retains the original findings.
- [Combined loan monitoring correction](plans/combined-loan-monitoring-20261011.md): revalidated risk safeguards, independent current valuation policy and explicit recurring assessment rollout.
- [Portability completion](plans/data-portability-completion-20261010.md): current file restoration, capability coverage and ordered fresh-Workspace transfer work, based on the [10 October review](architecture/data-portability-review-20261010.md).
- [Fresh business package](implementation/fresh-business-package-pc05.md): private operator export, rollback review and atomic restore into an empty unactivated destination, with explicit coverage and exclusions.
- [Wider portable loan graphs](implementation/portable-graphs-pc06.md): explicit funding, storage/corrections, retained zero-item checkpoints, source-only licence/quote evidence and operational continuation verification.
- [Unified loan recording](flows/unified-loan-recording.md): accepted real-time/paper-entry design and [tracked delivery](plans/unified-loan-recording.md); independent paper entry, servicing, supported corrections, native recovery and recorded-origin auction; current release identity is in Status and real-book limits remain explicit.
- [Release Khata and paper-first recording together](flows/khata-and-paper-first-release.md): scoped commit, merged migration dependencies, separate staff acceptance and joint rollout/recovery.
- [Roadmap](ROADMAP.md) and [Future work](plans/future-work.md): shelved ideas and resume conditions.
- [Khata requirements](plans/khata-agreements.md): confirmed rules and remaining scenario/release gates.
- [Khata foundation](implementation/khata-foundation.md): local backend implementation, tests and remaining servicing work.
- [Khata opening](implementation/khata-opening.md): local custody, approval, photos, valuation and staged-withdrawal backend.
- [Khata interest collection](implementation/khata-interest-collection.md): frozen monthly charges, annual/monthly dues and oldest-due receipts.
- [Khata agreement changes](implementation/khata-agreement-changes.md): approved limit/rate activation, exact interest splits and financial reductions.
- [Khata custody and settlement](implementation/khata-custody-settlement.md): grouped exchanges, hard-LTV reduction returns, closing interest and pending physical handovers.
- [Khata corrections](implementation/khata-corrections.md): bounded receipt compensation, unhanded exchange cancellation and dependency/authorization safeguards.
- [Khata integration](implementation/khata-integration.md): borrower/dashboard/portal summaries, read-only account screens and preserved private documents.
- [Khata operator and recovery](implementation/khata-operator-and-recovery.md): complete supported command forms, private photos and native recovery evidence.
- [Khata servicing and recovery flow](flows/khata-servicing-and-recovery.md): operator reviews and exact-identity offline restore.
- [Khata labels and pilot flow](flows/khata-labels-and-pilot-review.md): individual/combined physical labels, saved reprints and authenticated custody scans.
- [Khata release review](implementation/khata-release-review-20261002.md): local delivery evidence, supported scope and remaining named-pilot gates.
- [Khata test candidate](implementation/khata-test-candidate-20261002.md): frozen source preparation and disposable full database/media recovery rehearsal.
- [Khata image/local pilot](implementation/khata-image-pilot-20261002.md): verified Linux image, 372 regressions, persistent localhost review and remaining hosted/hardware gates.
- [Khata test-pilot acceptance](flows/khata-test-pilot-acceptance.md): owner-selected new test workspace, operator scenarios and 100 x 60 mm paper/QR checks.
- [Khata balances and documents](flows/khata-balances-and-documents.md): register filters, balance semantics, custody and exact reprints.
- [Khata technical design](architecture/khata-technical-design.md): proposed schema, numbering, workflows, permissions and verification cases.
- [Project architecture review](architecture/2026-09-09-project-review.md): original findings and follow-ups.
- [Constitution](constitution.md), [control-plane contracts](architecture/control-plane-contracts.md)
  and [ADRs](adr/): domain invariants and accepted architecture.
- [Dependency policy](implementation/dependency-policy.md): supported ownership/import boundaries.

## Business and operator flows

- [Origination consolidation](implementation/loan-origination-consolidation-20261014.md): mixed existing registers, common agreement capabilities and corrections, two-Party transfer and risk parity.
- [Post-origination monitoring architecture](architecture/post-origination-loan-monitoring.md): developer source map, metrics, evidence dimensions, refresh/alerts and implemented limits; owner reference is linked inside Loan health and Financial health.
- [Khata account workflow](flows/khata-account-workflow.md): complete staff journey, worked examples, collateral identification and developer source contracts.
- [Paper-first operator guide](flows/paper-first-operator-and-release.md): independent numbered loans, actual dated receipts/renewal/closure, book review and recovery.
- [Origination source/staff review](implementation/loan-source-staff-acceptance-lo05.md): real opening, paper, direct and closed-loan comparison sheet with the owner walkthrough and pending acceptance record.
- [Khata collateral usability](implementation/khata-collateral-usability.md): combined receiving/photos, paginated private browsing and searchable exchange groups.
- [Retained loan lifecycle](flows/loan-journey.md) documents the older draft,
  approval and disbursal workflow.
- [Set up your business](flows/business-setup.md) and [first-loan setup](flows/first-loan-setup.md).
- [Dashboard task views and metric definitions](flows/business-dashboard.md): Today, Business overview and Loan health; [local implementation/acceptance](implementation/dashboard-task-views-20261021.md).
- [Django native partials and HTMX](implementation/htmx-template-fragments.md): page-owned fragment boundaries, shared includes, context/navigation contracts and measured performance work.
- [Enter, correct and withdraw metal prices](flows/metal-rate-entry.md).
- [Reassess collateral and review freshness](flows/collateral-reassessment.md).
- [Review loan health, amend monitoring limits and enable refresh](flows/loan-health-monitoring.md).
- [Choose simple or extended loan workflow](flows/loan-workflow-choice.md).
- [Browse collateral and releases](flows/collateral-and-release-browsing.md).
- [Release multiple loans](flows/multiple-loan-release.md).
- [Document layouts, exact overlays and print profiles](flows/loans-document-layout-operator-guide.md).
- [Pawn-loan financial read models](domain/pawn-loan-financial-read-models.md)
  and [regulatory/economic setup](domain/loans-regulatory-setup-and-policy.md).
- [Party](domain/party.md), [Notifications](domain/notifications.md),
  and [subscription checkout/recovery/reviews](flows/subscription-checkout.md).

## Development and operations

- [Current synthetic development baseline and local consolidation](implementation/development-baseline-20261114.md):
  verified isolated Compose preview, local Git delivery state, CI-cost hold and one exact duplicate expiry.
- [Completed worktree retirement and retained progress](implementation/worktree-retirement-20261114.md):
  two remaining checkouts, verified recovery, uncommitted/stash preservation and historical variants to review.
- [Worktree footprint and retirement assessment](implementation/worktree-retention-assessment-20261113.md):
  measured local sizes, exact keep/retire candidates and recovery requirements.
- [Development/deployment assessment](implementation/release-process-assessment-20261113.md)
  and [lean future procedure](plans/lean-development-production-20261113.md):
  verified gaps, routine release sequence and prioritized implementation slices.
- [Containers, CI and runtime startup](implementation/container-and-ci.md).
- [Testing and migrations](implementation/testing-and-migrations.md).
- [Workspace operator commands](implementation/loans-operator-commands.md).
- [Action permissions](implementation/action-permission-review.md).
- [Private media](implementation/private-media-access.md).
- [Cache configuration and optional Redis](implementation/cache-configuration.md).
- [Document integrity and physical acceptance](implementation/loans-configurable-document-operations.md).

## History and interpretation

[Context snapshots](archive/context/README.md) preserve the previous long status,
memory, roadmap and obsolete current guides. [Archive](archive/README.md) contains
older app plans, migration investigations and retired Girvi/DEA/Contact material.
[Completed work](plans/completed.md) and [legacy backlog](plans/backlog.md) are
historical reference, not automatic current priorities. Old docs may still refer to
files or apps that no longer exist. Prefer the current contracts and active plan.

Keep this index curated. Run `python scripts/check_current_docs.py` after changing
current entry links; the CI check intentionally does not validate every archived
historical claim or external URL.

- [Browser verification](implementation/browser-layout-verification.md), [original reference assets](archive/reference/README.md) and [preserved context](archive/context/2026-10-17/INDEX.md).
