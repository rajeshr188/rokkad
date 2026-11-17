---
status: superseded
owner: loans
updated: 2026-11-16
tags: [loans, series, origination, user-review]
related: [2026-11-15-unified-new-loan-original-details.md, 2026-11-16-direct-loan-recording-and-reversal.md]
---


**Superseded by owner decision:** [restore production loan behavior](2026-11-16-restore-production-loan-behavior.md).
The implementation and acceptance below are retained history, not release scope.
# Declare series intent once and show its focused loan form

The owner rejects the universal form and subsequent per-loan paper checkbox as
bulkier and less usable than production. The selected direction is: declare how
a series is used, then supply the appropriate form with essential fields. This
supersedes the earlier routine intent-selection presentation, while preserving
the agreed recording, reversal, historical evidence and recovery contracts.

Series configuration offers exactly **Make new advances** (`DIRECT`) or **Record
existing paper loans** (`PAPER`). Store the explicit series-scoped choice in the
existing `LoanEntryPreference`, under existing setup authorization and audit.
There is no new table, migration, package, worker or preference hierarchy. Read
only the exact series choice for routine entry; old Workspace/licence defaults
do not infer it. An unconfigured series requires owner configuration before the
new form opens. Already-open older setup forms can omit the additive field
without clearing an existing choice; current setup screens require it.

Normal New loan uses the existing Workspace slug route. Select a series first;
when it is the only series, select it automatically. Its recorded intent opens:

- New advance: customer, date, collateral/weights, principal and any policy-required
  appraisal. The official number is generated; original-paper fields are absent.
- Paper recording: customer, original number/date, actual collateral/principal
  and agreed item rates. No generated-number alternative is shown. Actual source
  and cash/proceeds rules remain; recording does not invent a new cash handover.

Keep product/reference details, tenure, photos, explained exceptions and optional
historical activity behind their existing disclosures. Required missing facts
and errors remain visible. Remove the per-loan intent checkbox, duplicate summary
sidebar and counter/navigation strip. The configured form does not load the old
mode-expansion script. Both presentations still call the existing services and
use one creation identity, Save draft and Record loan. Essential source validation
and independent operation/LTV grants remain authoritative.

The selected series travels in its explicit action URL and bound form. Every
ordinary POST locks the Workspace before reading the saved intent and recording;
setup writes use the same lock order. A changed series/intent refuses unsaved
submission with 409 instead of reinterpreting old input. A completed matching
submission recovers its original result even after a later configuration change.
Changing a series choice never changes existing loans, agreements, payouts,
numbers or historical source meanings. Stopped/unavailable direct series remain
unavailable for new advances; retained paper series keep original-fact admission.

Retain the existing guarded direct-create/source/archive URLs and issued request
shapes for compatibility. They are not advertised as separate ordinary entry
choices. New-loan navigation goes through series selection. Existing drafts,
imports and specialist recovery keep their saved evidence and current commands.
Do not mass-reclassify historical data from a series's present setting.

The replacement is local for owner review. The prior release artifact and approval
remain separately recorded; this decision does not change that artifact or approve
this replacement for production. Reassess the chosen origination presentation
before promotion rather than silently shipping rejected or unreviewed form work.
See [Status](../STATUS.md) for acceptance, exact source and publication state.
