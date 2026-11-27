---
status: accepted-local
owner: project
updated: 2026-11-27
tags: [loans, defaults, setup]
---

# Current pawn lending defaults

The current-state Lending rules screen edits one record for each Workspace,
licence or register. A record stores only the fields selected at that scope.
Explicit values at a register take priority over its licence and the Workspace.
Missing keys inherit, including when the inherited value is zero or false.
The Workspace editor requires a complete calculation configuration and at least
one applicable metal rate. Gold, silver and bronze can be configured separately.

At a scope with an existing dated configuration, the editor loads that scope's
actual effective values. The first save makes its explicit entries current
defaults, and any fields cleared at that scope follow the parent. Unconverted
scopes continue reading their effective dated records. There is no automatic
data migration. Existing dated records remain available for legacy and historical
reads. Fees retain their existing reviewed setup while statutory charge questions
remain open.

The current-state entry and renewal paths consume the same current defaults as
their prospective quotes. The write validates the effective configuration,
serializes changes, rejects a stale edit and records before and after values.
The new table uses direct Workspace ownership, forced RLS and database scope
guards. Matching-schema native recovery includes the settings records.

The 121-test synthetic PostgreSQL run covered the authenticated setup,
readiness, quote and New Loan journey, including an inherited tenure,
explicit zero and No, reset and stale edit rejection. It also covered
renewal, matching-schema recovery, the restricted-role scope guard and
tenant registry coverage. Migration drift and documentation links passed.

Earlier entries and existing loans retain their recorded facts. The current
servicing balance remains authoritative. Capturing the remaining agreed
calculation parameters on the loan and carrying them through the workbook are
separate acceptance items in the [MVP roadmap](../rokkad-mvp-unified-goal.md).
