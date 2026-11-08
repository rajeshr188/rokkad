---
status: accepted
owner: project
updated: 2026-11-07
tags: [accounts, presentation, preferences, ui]
related: [2026-10-23-personal-application-density.md, ../STATUS.md]
---

# Remove the Guided/Compact application-view choice

## Decision

Use one consistent application presentation. Remove the Guided/Compact selector
from workspace and management shells and account settings. Stop applying saved
per-user density choices to spacing and disclosure defaults. Keep useful details
accessible through ordinary page structure and explicit disclosures, selected for
the workflow rather than a global mode.

## Implementation

Remove the account profile preference, setter endpoint, context processor,
JavaScript, density stylesheet and account setting. Migration 0004 drops the
obsolete profile column and its check constraint. Remove template references to
the preference. Keep the independently configured color mode and loan-detail
navigation preference unchanged.

For the New loan journey, retain the ongoing focused simplification: one-column
entry, no duplicate side summary, and supporting review information behind
disclosures. Keep approval and payout actions separate and preserve their business
meaning, permissions, saved terms and evidence.

## Consequences

All users receive the same default presentation; prior saved density choices no
longer affect the UI. No data is converted because the preference has no business
meaning. The profile column is removed by a normal Django migration. This changes
presentation only and grants no authority.
