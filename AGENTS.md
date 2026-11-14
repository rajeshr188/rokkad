---
status: active
owner: project
updated: 2026-11-14
tags: [agents, codex, copilot]
related: [docs/AGENT_MEMORY.md, docs/STATUS.md, docs/constitution.md, docs/adr/, docs/domain/]
---

# AGENTS.md

This file is the operating contract for Codex, Copilot, and other AI coding agents working in this repository.

## Required Reading Order

1. Always read [docs/AGENT_MEMORY.md](docs/AGENT_MEMORY.md) first.
2. Always read [docs/STATUS.md](docs/STATUS.md) before planning work.
3. Check [docs/adr/](docs/adr/) before changing architecture.
4. Read [docs/architecture/control-plane-contracts.md](docs/architecture/control-plane-contracts.md) before changing Workspace resolution, membership, ownership, authorization, lifecycle, billing, entitlements, or data-plane integration.
5. Check [docs/domain/](docs/domain/) before changing business logic.
6. Check [docs/constitution.md](docs/constitution.md) when a change touches accounting, posting, reversals, or tenant isolation.

## Project Summary

Rokkad is a shared-schema SaaS pawn-lending application. Its supported business
apps are Party, Loans, Notify v2, and Rates. PostgreSQL forced RLS isolates
Workspace-owned rows under a restricted runtime role.

## Documentation Rules

1. Update [docs/STATUS.md](docs/STATUS.md) after meaningful changes.
2. Add new ADRs when making important architecture decisions.
3. Do not create random markdown files in the project root.
4. Put documentation in the correct `docs/` folder:
   - Architecture decisions: `docs/adr/`
   - Business/domain explanations: `docs/domain/`
   - User and system flows: `docs/flows/`
   - Implementation notes: `docs/implementation/`
   - Current/future/completed work: `docs/plans/`
   - Superseded or historical docs: `docs/archive/`

## Git Workflow and Working-Set Discipline

The owner expects agents to recommend the correct Git step at every meaningful
stage, rather than rely on the owner to remember commit, push, pull and cleanup.

1. At task start, inspect the branch, working changes, existing task branches and
   worktrees, and local/remote integration state. State when remote information
   is cached. Account for unfinished work before creating another branch or folder.
2. Use one coherent task branch and one working checkout for a single active task.
   Add a worktree only when isolation from existing/concurrent work is needed.
   Keep a compatible recovery checkout while it has a current recovery purpose.
   Historical/checkpoint refs are exceptions to the small active working set;
   never delete unmerged history merely to meet a branch-count target.
3. At a coherent verified checkpoint, recommend the scoped commit and its purpose.
   Before switching tasks or ending a session, identify anything uncommitted or
   local-only and give it an explicit retained state. Do not hide unrelated work
   through blanket stash/reset/clean operations or stage all changes indiscriminately.
4. Before push/PR/merge, review the exact diff, exclude secrets/generated/private
   artifacts, run the relevant checks, and state the intended branch/target.
   Honor existing authorization; do not ask again for already authorized actions.
   Recommend a PR and passing exact-revision checks before integration.
5. After integration, recommend updating a clean main checkout through a normal
   fast-forward and retiring completed task branches/worktrees after the existing
   recovery/local-file/process checks. Preserve dirty work, unique history and
   required release anchors. Do not use force pulls, history rewrites or pruning
   as routine housekeeping.
6. At every handoff, distinguish uncommitted, committed locally, pushed, merged
   and deployed states, and state the next concrete Git action. A merge or pull
   does not deploy; an ignored output folder is not a substitute for versioned code.

See [Contributing](CONTRIBUTING.md) for the practical stage checklist. This is an
active agent responsibility; it does not claim GitHub protections or deployment
automation are configured.

## Coding Rules

Rokkad follows the KISS principle: prefer the simplest design that correctly
enforces the domain rules. Reuse ordinary Django and existing project patterns;
do not introduce frameworks, indirection, abstraction layers, or configurability
without a concrete current need. Simplicity must not bypass accounting,
immutability, authorization, audit, or tenant-isolation requirements.

Before implementing meaningful work:

1. Inspect existing models, URLs, views, templates, services, and tests.
2. Propose or choose the smallest coherent change.
3. Keep accounting logic out of templates.
4. Keep posting logic out of views.
5. Prefer services, commands, facades, and selectors for business workflows and cross-app behavior.
6. Add or update tests for posting rules, lifecycle transitions, accounting effects, and boundary changes.

## Migration Rules

- Use ordinary Django migrations through the owner-only settings module:
  `python manage.py migrate --settings django_project.settings.migration`.
- Web and worker processes must use the restricted runtime database role.
- Tests use `--settings django_project.settings.test`; adversarial RLS DML must
  execute under a restricted role.
- New Workspace-owned tables require direct non-null ownership, forced RLS,
  registry coverage, and isolation tests.

## What Not To Do

- Do not build disconnected modules.
- Do not create journal entries manually for every user action.
- Do not hide source-document relationships.
- Do not mutate posted accounting entries.
- Do not mix workspace/global data accidentally.
- Do not make inventory, commodity, and accounting inconsistent.
- Do not reintroduce retired accounting, DEA, Girvi, Product, Contact, or legacy
  Notify dependencies.

## Documentation Steward Responsibilities

Whenever meaningful work is performed:

- `docs/STATUS.md` tracks current progress and risks.
- `docs/AGENT_MEMORY.md` tracks stable project understanding.
- `docs/adr/` tracks important decisions.
- `docs/domain/` tracks business knowledge.
- `docs/flows/` tracks user and system journeys.
- `docs/implementation/` tracks technical details.
- `docs/plans/` tracks active, future, and completed work.

Documentation must evolve with code. Never leave documentation stale.
