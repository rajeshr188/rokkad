---
status: active
owner: project
updated: 2026-12-30
tags: [agents, context, architecture]
related: [README.md, STATUS.md, constitution.md, plans/active.md]
---

# Agent memory

Use [AGENTS.md](../AGENTS.md) for repository instructions and the
[documentation index](README.md) to find the current contracts. Read
[Status](STATUS.md) for verified source, production and recovery evidence.
The [active work index](plans/active.md) identifies the working checkout and
protected local work. Dated releases, experiments and provider reviews are
retained evidence. Earlier revisions are retained in the recovery archive.

For the original Workspace slug routing decisions see the
[historical context](archive/context/2026-09-09/AGENT_MEMORY.md).

## Current product direction

- Follow the [parallel milestones](plans/milestone-0-consolidation.md#parallel-milestones)
  approved on 30 December. 0A integrated at 860bdc43. Use a fresh clone.
  Never merge the earlier history back into main. Keep the
  [0B checks](plans/future-work.md#milestone-0-deferrals) for production
  and rollout. The earlier PR 97 ordering is superseded.
- The [integrated baseline](plans/milestone-0-consolidation.md) includes
  optional Jewellery. Production rollout requires separate approval.
  Access requires a separate grant. Business copies must not grant access.
  The [Windows lab](implementation/development-environment.md) is synthetic
  only. The legacy dev settings can share a database across checkouts.

- [Lending rules and historical schedules](adr/2026-12-28-legacy-repayment-terms.md)
  govern loan setup. Current entry and renewal use saved pawn terms. Servicing
  reads the agreement. Keep legacy identifiers for source evidence, exchange
  profiles and legacy entry. Never seed or administer a product catalogue.

- Rokkad Cloud is an owner-operated pawn register for counter work, servicing,
  documents, monitoring and usable Business Data exchange. Rokkad Local is
  a separate Android product.
- The [current-state lending decision](adr/2026-11-21-current-state-lending-architecture.md)
  and [pawn workflow map](domain/pawn-mvp-workflows.md) govern ordinary loan
  behavior. Keep existing customer records serviceable while migrating
  compatible cohorts. Earlier SIMPLE/EXTENDED and paper workflows remain
  where their callers and evidence require them.
- The owner accepted the integrated pawn MVP after reviewing JCL. The
  [accepted rollout record](rokkad-mvp-unified-goal.md) and current
  [consolidation roadmap](plans/pawn-product-simplification.md) document
  that acceptance and the subsequent work.
- Verify the caller and its supported workflow before removing a service,
  format or template. Include dynamic registration, retained documents,
  existing customer records and disaster recovery in the check.

## Workspace and application boundaries

- The [control-plane contracts](architecture/control-plane-contracts.md) define
  Workspace identity, membership, ownership, access and entitlements. A
  profile preference cannot establish request authority. Workspace identity,
  authorized membership, commercial access and RLS must each be valid.
- Workspace-owned rows require direct ownership, forced RLS, registry coverage
  and cross-Workspace tests on the restricted role. Follow the
  [constitution](constitution.md) and [dependency policy](implementation/dependency-policy.md).
- The [Jewellery proposal](adr/2026-12-27-jewellery.md) keeps physical goods,
  agreed prices, open positions and settlements distinct. The workspace
  entitlement defaults off. Keep pawn collateral out of trading stock.
  Opening Excel admits reviewed cutover facts once. Large report downloads use
  the existing Business Data queue. Compatible encrypted owner copies preserve
  both modules. See the [acceptance register](plans/jewellery.csv).
- Party owns borrower identity, Loans owns agreements and servicing, Rates
  supplies valuation inputs, and Notify v2 owns authorized delivery. Khata
  and Funding have separate rules. Retired DEA, Girvi, Contact, Product and
  legacy Notify must stay out of supported code.

## Financial and physical evidence

- Accepted balances, recorded cash and actual custody are distinct facts.
  Record corrections through their authorized workflows with a reason,
  before/after values and actor. Preserve original issued documents and the
  evidence that supports an earlier transaction.
- Use [chronological numbering](adr/2026-11-27-pawn-series-chronology.md),
  [current lending defaults](adr/2026-11-27-current-pawn-lending-defaults.md)
  and the [financial read contract](domain/pawn-loan-financial-read-models.md)
  for tickets, settings and balance reads. New defaults do not change an
  existing agreement. Keep unavailable amounts distinct from zero.
- Historical admission, review tokens, retries, photo persistence and document
  issuance all have specific authority and lifetime rules. Keep shared draft
  and photo-rollback services in use. Respect structured eligibility codes
  and keep financial posting out of templates and form-submit guards.

## Monitoring, imports and documents

- [Monitoring](architecture/post-origination-loan-monitoring.md) consumes
  accepted position and valuation evidence. It owns assessment freshness,
  invalidation and alerts. Preserve provenance and access rules when reusing
  a saved assessment. The restricted `monitoring_status --compare-live`
  diagnostic compares calculated-metal current balances with V14 on an
  isolated copy. Do not treat excluded or missing rows as matches or
  replace scheduled processing based on a partial comparison.
  The [portfolio review](adr/2026-12-29-reuse-reviewed-position.md)
  can reuse a calculated position only after a locked source recheck.
  Simulated prices cannot supply persisted evidence.
- [Business Data](implementation/simple-business-xlsx-20261121.md) is the
  ordinary exchange contract. [Data portability](architecture/data-portability.md)
  describes supported older evidence and formats. Use the reviewed admission
  path for financial records and preserve identifiers, explicit gaps and
  links to source media.
- Preserve the saved version and artifact when reprinting. Follow the
  [printing workflow](flows/document-printing-workflows.md) and
  [statutory traceability](domain/pawn-mvp-statutory-traceability.md) for
  physical and statutory acceptance. Fictional samples prove application behavior.

## Billing, providers and private data

- [Subscription checkout](flows/subscription-checkout.md) requires verified
  captured payment before granting paid access. Preserve agreement, settlement,
  refund and recovery evidence. Stronger Workspace restrictions still apply.
- [Notify](domain/notifications.md) delivers authorized intent. Keep platform
  and Workspace senders, consent and approval separate. Verify current provider
  evidence before any retry. Preserve opt-outs and receipt history through recovery.
- Keep raw secrets, customer data and recovery keys out of command output and
  Git. Prior transfer authority applies to its specific payload and destination.

## Development, operations and preservation

- [Contributing](../CONTRIBUTING.md) and the [active work index](plans/active.md)
  define the Git workflow and retained branch/worktree custody. Keep unique
  history, all recorded stashes and compatible recovery refs.
- Use the pinned Python and PostgreSQL versions, test settings and an isolated
  test database. Use owner settings for migrations and the restricted role
  for web and workers. [Containers and CI](implementation/container-and-ci.md)
  defines the development and verification entry points. Record exactly which
  revision passed each check and distinguish local checks from hosted CI.
- Follow [development to production](flows/development-to-production.md) for
  artifact identity, backup, restore, rollbacks, handoff and routine retention.
  Read [Status](STATUS.md) for the verified host and release. The owner
  prioritizes low recurring cost. Size work from fresh measurements.
- Preserve ignored source data, recovery artifacts and data volumes until their
  custody is verified. Keep Windows inventories bounded. Verify the resolved
  workspace paths before recursive moves or deletion and use one shell.
