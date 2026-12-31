---
status: active
owner: project
updated: 2026-12-31
tags: [status, release, housekeeping]
---

# Status

## Current position on 31 December 2026

| Scope | Last verified state |
|---|---|
| Production | [PR 88](#phase-1a-production-release---27-december-2026) is the last recorded deployment. Daily monitoring and the existing host capacity remain in use. |
| Development | [PR 105](https://github.com/rajeshr188/rokkad/pull/105) merged into `main` at `9347344f`. Production readiness remains open. |
| Repository cleanup | `chore/repository-consolidation` includes PR 105. The cleanup is separate from `main`. No deployment or pilot enablement. |

Use [active work](plans/active.md) for the release checklist and
[future work](plans/future-work.md#milestone-0-deferrals) for the evidence
needed to close each outstanding decision.

## What changed since production

- [Lending and loan records](archive/context/2026-12-31/STATUS.md#loan-unification-review---28-december-2026)
  use saved agreement terms and a shared detail page. [Counter and vault work](archive/context/2026-12-31/STATUS.md#counter-integration---29-december-2026)
  added common list controls. The [upgrade](adr/2026-12-28-legacy-repayment-terms.md)
  includes forward-only migration 0144.
- [Large collateral PDFs](adr/2026-12-30-background-collateral-pdf.md)
  use the private report worker above 100 matching loans. Include migration
  0145. [Loan health trials](plans/phase-1a1.md#loan-health-during-catch-up-on-31-december)
  still require repeatable counter and catch-up performance under load.
- [Phase 1C](archive/context/2026-12-31/STATUS.md#phase-1c-review-candidate)
  retired new separate payout selection, new Khata accounts and Funding
  origination. Delegated handovers, existing servicing, returns and
  historical readers remain available. [Test coverage](implementation/container-and-ci.md)
  includes five Loans groups and separate Billing and Rates databases.

## Phase 1 integrated on main - 30 December 2026

[Milestone 0A](plans/milestone-0-consolidation.md#parallel-milestones)
completed at `860bdc43ee2ce3c297fc654cc8632602b60b103b`. The
[verification record](archive/context/2026-12-31/STATUS.md#phase-1-integrated-on-main---30-december-2026)
covers PRs 97–99, the failed counter check and its successful rerun on
the corrected revision. Optional Jewellery remains off pending separate
approval. Current release checks must cover the exact candidate.

## Phase 1A production release - 27 December 2026

PR 88 deployed `6e7c4f7c439d96191edfa5790cb453c93b7c84dc`. The
[production receipt](archive/context/2026-12-31/STATUS.md#phase-1a-production-release---27-december-2026)
records the image, maintenance window, media inventory and recovery checks.
Backup readback needed a temporary 45-minute timeout. The original
15-minute timeout was restored. Verify a complete backup under the
configured timeout and demonstrate independent recovery before rollout.

## Repository cleanup and historical evidence

Pawn and Khata recovery share command handling and native ZIP validation.
Each service still owns its archive format, schema, database guards and
restore procedure. [Owner copies](adr/2026-12-21-business-data-ownership.md)
reuse the JSON and checksum helpers and retain their signed package format.
The [Business Data workbook](implementation/simple-business-xlsx-20261121.md)
checks for conflicting collectors and missing release details in one place.
All 91 recovery, Excel and owner-copy tests in the six selected suites
passed in an isolated PostgreSQL lab on 31 December.

Both [loan document rendering paths](../apps/tenant_apps/loans/documents/renderers.py)
now share Workspace asset and field binding checks. Print profiles retain
their signature checks. All 95 selected document tests passed locally.

The two WhatsApp entry points now
require a [shared host module](flows/development-to-production.md#whatsapp-sender-files).
The reviewed service source and subscription queue remain separate.
All 28 sender tests passed with simulated Docker and provider calls.
No deployment, sender activation or production recovery took place.

The [template cleanup](archive/context/2026-12-31/STATUS.md#workspace-template-cleanup---30-december-2026)
and [public routes and loan forms](archive/context/2026-12-31/STATUS.md#public-routes-and-loan-forms---31-december-2026)
retain existing navigation and permissions. The documentation pass
separates current release work from the [December records](archive/context/2026-12-31/INDEX.md).
The archive contains the original files, readable copies and checksums.
For the original Workspace slug decisions see the
[September routing record](archive/context/2026-09-09/STATUS.md).
