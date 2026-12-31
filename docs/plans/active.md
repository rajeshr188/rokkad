---
status: active
owner: project
updated: 2026-12-31
tags: [plans, release, recovery]
---

# Active work

[Status](../STATUS.md) distinguishes merged source, the cleanup branch and
the last verified deployment. [Milestone 0A](milestone-0-consolidation.md#parallel-milestones)
closed the development baseline. Development can continue while the
following production checks remain open.

## Release checklist

Use the [0B acceptance criteria](future-work.md#milestone-0-deferrals)
for the evidence required to close these checks. Follow the
[release procedure](../flows/development-to-production.md) for sequencing.

- [ ] **Backup and recovery.** Verify publication, readback and retention
  within the normal timeout. Demonstrate four-hour backup coverage and a
  complete independent restore within two hours, including matching media,
  configuration and runtime. Retain the original database and media together.
- [ ] **Upgrade.** Rehearse [0143 and forward-only 0144](milestone-0-consolidation.md#migration-and-recovery-gate)
  on an approved populated copy. Include [0145 and the private report worker](../adr/2026-12-30-background-collateral-pdf.md).
  Keep the matching rollback image and assets available.
- [ ] **Performance.** Repeat the [whole-server checks](phase-1a1.md#next-milestone)
  under concurrent jobs. Measure counter and dashboard latency, monitoring
  catch-up and alert delivery. Keep daily monitoring and current capacity.
- [ ] **Operator acceptance.** Verify the counter, vault handover and blind
  count with a physical scanner, keyboard and spoken screen reader.
- [ ] **Release revision.** Verify the full checks, mixed Workspace behavior
  and tested image for the exact approved main revision. Rebuild expired
  artifacts through the full workflow. Obtain separate deployment approval.

## Separate decisions

- Keep [Jewellery](jewellery-phase-1b.md#remaining-gates) disabled until
  owner workflows and hardware pass review and enablement is approved.
- Run the [read-only identity audit](../implementation/loan-identity-audit.md)
  before any source reconciliation. Further Phase 1C removals need proven
  replacements or reconciliation.
- [Financial requirements](../implementation/finance-readiness.md) are
  approved. Cashbook and Accounting implementation need a separate decision.

## Working set

Use a fresh clone of verified main and follow the [Git workflow](../../AGENTS.md).
Earlier checkouts are for recovery only. Do not pull the replaced history
into the active clone or push from a recovery checkout, even by explicit URL.
Transfer only reviewed changes onto clean ancestry.

Keep all five recorded stashes, unique local work, release refs, the PR 87
rollback image and matching static assets, the PR 88 recovery evidence,
and the PR 93 benchmark. The [December handoff](../archive/context/2026-12-31/plans/active.md#git-handoff)
and [protected work inventory](../archive/context/2026-12-31/plans/active.md#retained-separate-work-and-constraints)
identify separate branches, experiments and recovery copies. Preserve
[recovery custody](../implementation/worktree-retirement-20261114.md)
and [storage holds](production-storage-retirement-20261115.md).
Keep private copies unpublished and paused load runs on hold.
