---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, monitoring, current-state, transition]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current loan position compatibility slice

The first transition slice adds a request-local `CurrentLoanPosition` selector over
the existing supported financial inputs, exposure and delinquency readers. It
provides current principal, recorded/projected interest, fees, total exposure,
due/overdue amounts, DPD, maturity, custody summary, completeness and warnings.

The selector is read-only, Workspace-bound and date-bound. It stores no balance,
posts no money and changes no writer, migration, import, model or production data.
Existing native, paper/opening, correction and closed-position rules remain behind
the compatibility boundary.

Loan Health risk calculation and snapshot refresh now consume this position. The
snapshot continues to retain its existing output/provenance contract and current
transaction-coverage behavior. Prepared positions reject a different loan, date or
Workspace without source queries.

The ordinary active-loan detail read now also prepares this same position from its
already shared financial, exposure and delinquency reads. Existing template context
for recorded balance, collection position, exposure and delinquency is unchanged;
the new `current_position` context exposes their canonical relationship without
another source read or calculation.

Verification:

- Ruff passes for all changed Python files.
- Django system checks pass under test settings.
- `test_monitoring_efficiency`: 11 tests pass, including current-position parity,
  no-query reuse and Workspace/date rejection.
- risk, completeness, monitoring-input, live-risk and presentation suites: 41 tests
  pass.
- counter workflow/detail suite: 36 tests pass, including recorded versus current
  collection amount parity.
- No migration is added.

The next bounded slice should finish the field-level inventory before moving
borrower/customer aggregates. Those reads currently include collection-interest
and monthly-attribution semantics that must not be silently replaced by recorded
debt. Direct writers, XLSX import and retirement remain out of scope until read
parity is established.
