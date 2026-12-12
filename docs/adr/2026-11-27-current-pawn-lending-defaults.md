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
The current setup checklist resolves fees once per licence for its date, and
the worked example reuses that result. New Loan and renewal still resolve
fees when quoting, and a loan retains its recorded deductions after issue.
One PostgreSQL query selects the applicable fee per code after licence
validation. Eligible licence fees take precedence over Workspace defaults,
with effective dates and historical recording cutoffs applied before selection.
The worked example and loan quotes turn those fee records into the same
calculation inputs.
The combined draft payout review resolves the quote once and uses its policy,
rates and fees for both the displayed agreement and the signed review.
Confirmation resolves the inputs again under the existing transaction and
rejects changed evidence.
Setup, current entry and renewal share one lookup for the applicable
flexible product version in the Workspace. The primary product takes
precedence. Another flexible product qualifies when it is the only eligible
fallback. The renewal service selects the version for review. Confirmation
checks the signed version before calculating the successor quote, and an
exact completed retry returns the saved successor. Existing agreements keep
their saved product version and calculation inputs.
Paper-entry suggestions use the same active-product filter for their date
and still require a unique compatible choice. Draft split and replacement
use the same filter for new destinations. A completed split retry can use
the exact saved product version after retirement.

The current-state entry and renewal paths consume the same current defaults as
their prospective quotes. For today's entry, the resolver checks the retained
configuration at unconverted scopes in the same lookup. A missing calculation
rule or metal rate stops the quote or issue with a setup error. Earlier loan
dates still use the dated policy path.
The dated calculation rule and metal-rate readers share the same register,
licence and Workspace precedence. Each selects the applicable row in a single
policy query after scope validation, retaining the effective-date and
recorded-before filters used to reproduce earlier agreements.
The current-defaults fallback loads only the latest eligible policy per
unconverted scope and the latest eligible rate per metal in that scope.
The resolved values retain their existing order for pending renewal reviews.
The write validates the effective configuration,
serializes changes, rejects a stale edit and records before and after values.
Current settings validate in the shared calculation policy directly. Imported
payout snapshots use the same calculation checks and validate their saved
snapshot version when loading.
The current-defaults editor, dated rules editor and earlier-agreement form
reuse the same input field definitions. Each form applies its own defaults
and missing-value rules.
The new table uses direct Workspace ownership, forced RLS and database scope
guards. Matching-schema native recovery includes the settings records.

The 121-test synthetic PostgreSQL run covered the authenticated setup,
readiness, quote and New Loan journey, including an inherited tenure,
explicit zero and No, reset and stale edit rejection. It also covered
renewal, matching-schema recovery, the restricted-role scope guard and
tenant registry coverage. Migration drift and documentation links passed.

## Agreed interest calculation rules

New current-state loans and renewal successors carry the calculation rules
used at entry on the loan row. The saved rules include the interest method,
first-month minimum, partial-month method, rounding and agreed advance periods.
Slab and compound agreements also carry the applicable cutoff, fraction or
capitalization interval. The item allocations and rates yield the principal
and the weighted monthly percentage. Currency rounding applies to charges.

Earlier entry accepts a complete set of original rules when available and
can leave the rules unknown. The Loans sheet carries named columns for these
values. Blank columns and older workbooks preserve unknown rules. The validator
rejects incomplete supplied rules and invalid values before applying the workbook.
Exact native recovery continues to require the matching schema.

The 130-test PostgreSQL run passed the authenticated issue, earlier-entry,
renewal and payment journeys, mixed-metal weighting, workbook validation and
restore, matching-schema recovery and restricted-role isolation. Migration
drift, application boundaries and documentation links passed.

The current servicing balance remains authoritative. An agreed advance period
records a loan term. New Loan and renewal also save the advance interest and
fees deducted from proceeds. Earlier entry can record either known amount.
A blank amount retains unknown, while an explicit zero records no deduction.
The Loans sheet carries both amounts. Outstanding fees and interest are
accepted balance figures with their own dates.

For older Rokkad loans, workbook export can read the original deductions from
a matching unreversed disbursal. It carries calculation rules forward only
from a matching native version 2 policy and payout. Reviewed activation can
store the same verified facts and records the source snapshot ID. Earlier
calculation profiles retain their original servicing path and evidence.
Phase 3 still needs to apply advance coverage and payments against the
accepted balance when estimating payoff. See the [MVP roadmap](../rokkad-mvp-unified-goal.md).

The 98-test synthetic PostgreSQL regression run and 16 focused tests passed.
The focused run verified reviewed activation from actual legacy disbursal
snapshots, historical entry, workbook export and restore, and positive upfront
deductions alongside independently recorded outstanding balances.

The live or full-page New Loan quote signs the displayed amounts, applicable
calculation rules, valuation, operator and form reference. The save compares
that signature against the exact calculation used for the loan before writing
the loan or storing photos. A missing or changed review presents the current
amounts for another confirmation. Retrying an already recorded submission
returns its existing loan. Earlier agreement entry uses its entered payout
facts and accepted balance.

Six focused PostgreSQL journeys passed for stale and cross-form review refusal,
ordinary and chronological issuance through release, LTV confirmation, and
concurrent issue and retry. The initial 83-test run found three test flows that
needed the correct form or a fresh review for a second loan. Those three passed
on rerun. Seven JavaScript tests passed, including clearing the confirmation
when the quote changes.
