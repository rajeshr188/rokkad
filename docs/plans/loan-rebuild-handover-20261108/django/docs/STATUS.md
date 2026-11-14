# Current status

Updated: 2026-11-08
Implementation state: NOT STARTED
Source identity: record after creating the independent repository.
Active milestone: P0 — reproducible foundation.
Active task: verify isolated target; create pinned setup and calculator test harness.

## Delivered

Only the handover specification, roadmap, UX/domain rules and 16 JSON examples.
No Django project, migrations, executable setup scripts, database, browser UI or
application tests have been created or run by this packet.

## Acceptance and evidence

No application acceptance IDs passed yet. Initial packet links/JSON/arithmetic
may be verified separately; that is documentation evidence, not application testing.

## Decisions/open points

Architecture and synthetic profile are selected defaults. Exact dependency patch
pins and local container/tool availability must be recorded during P0. No product
decision currently blocks starting. Real-world lending terms remain outside demo.

## Next actions

1. Create P0 files/scripts and lock dependencies; verify fresh PostgreSQL setup.
2. Implement pure calculator/read models against all JSON cases.
3. Record actual commands/results and start P1 only when P0 gate is met.

## Update this checkpoint each session

Record active task/acceptance IDs, source/dirty work, delivered behavior, changed
entry points, exact check commands/results, screenshot/artifact paths, defects,
environment blockers and next 1-3 actions. Never replace unknowns with success.
