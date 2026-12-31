---
status: active
owner: project
updated: 2026-12-31
tags: [docs, navigation, architecture]
---

# Rokkad documentation

| Question | Start here |
|---|---|
| What is deployed and what has merged? | [Status](STATUS.md) |
| What still needs verification or approval? | [Release checklist](plans/active.md#release-checklist) and [deferred decisions](plans/future-work.md#milestone-0-deferrals) |
| Where is the project heading? | [Roadmap](ROADMAP.md) |
| Where are the December checks, release receipts and recovery records? | [December evidence index](archive/context/2026-12-31/INDEX.md) |

## Pawn lending

- The [glossary](GLOSSARY.md) defines the register, loan, custody and balance terms used in these guides.
- [Business setup](flows/business-setup.md) and [first loan](flows/first-loan-setup.md) guide the owner from Workspace configuration to issue.
- [Pawn workflows](domain/pawn-mvp-workflows.md) covers counter operations, calculations, corrections, renewal, custody, monitoring and auctions.
- [Physical vault count](flows/physical-vault-count.md) guides owners through manual ticket entry, scanning, reconciliation and discrepancy resolution.
- [Collateral and releases](flows/collateral-and-release-browsing.md), [bulk release](flows/multiple-loan-release.md), [document printing](flows/document-printing-workflows.md) and [Loan health](flows/loan-health-monitoring.md) explain the corresponding screens.
- [Tamil Nadu statutory traceability](domain/pawn-mvp-statutory-traceability.md) records supported books and documents, external operating steps and unresolved requirements.
- [Business Data](implementation/simple-business-xlsx-20261121.md) defines workbook export and import. [Release and recovery](flows/development-to-production.md) covers complete backup and restore.

## Architecture and development

- The [current implementation map](architecture/current-implementation.md) identifies the service and data authority for ordinary lending and the compatibility paths still in use.
- [Current-state lending architecture](adr/2026-11-21-current-state-lending-architecture.md) and the [constitution](constitution.md) define data ownership and financial invariants.
- [Chronological numbering](adr/2026-11-27-pawn-series-chronology.md), [lending defaults](adr/2026-11-27-current-pawn-lending-defaults.md) and [financial read models](domain/pawn-loan-financial-read-models.md) define how tickets, terms and positions are resolved. [Monitoring architecture](architecture/post-origination-loan-monitoring.md) explains derived assessments.
- [Control-plane contracts](architecture/control-plane-contracts.md) defines Workspace identity, membership, access and billing. [Dependency policy](implementation/dependency-policy.md) covers ownership and import boundaries.
- [Local setup](../README.md#local-development), [containers and CI](implementation/container-and-ci.md), [testing and migrations](implementation/testing-and-migrations.md) and [contributing](../CONTRIBUTING.md) cover development. Agents start with [AGENTS.md](../AGENTS.md) and [agent memory](AGENT_MEMORY.md).

## Progress and retained references

- [Milestone 0](plans/milestone-0-consolidation.md) connects the integration review, [Windows lab](implementation/development-environment.md), Phase 1 evidence and future financial prerequisites.

- The [simplification plan](plans/pawn-product-simplification.md) preserves the Phase 1 engineering sequence. [Jewellery acceptance](plans/jewellery-phase-1b.md#remaining-gates) covers the optional pilot.
- [Accepted pawn MVP](rokkad-mvp-unified-goal.md), [completed work](plans/completed.md), [ADRs](adr/README.md) and the [archive](archive/README.md) preserve earlier decisions and delivery evidence.
- [Khata servicing](flows/khata-account-workflow.md) covers existing accounts and custody. [Rebuild handovers](plans/loan-rebuild-handover-20261108/README.md) contain retained Django and Android specifications.
