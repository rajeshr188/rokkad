---
status: accepted
owner: loans
updated: 2026-10-21
tags: [loans, dashboard, reports, performance]
related: [2026-10-21-background-owner-summaries.md]
---

# Reuse validated financial inputs within one read

The owner approves measuring and improving dashboard/report reads before adding
maintained financial projections. Current production measurements expose an
opening-correction N+1 in the dashboard overview and repeated immutable opening
validation across adjacent monthly reporting dates. These are current concrete
costs; a new financial table or cache is not the first remedy.

Use the ordinary event relation cache in the bounded overview batches. Opening
corrections must see the complete loaded event collection, including actor and
Workspace identity, while the displayed financial fold and malformed-row checks
retain their existing effective-date cutoff. Do not lose correction validation
or introduce deferred field queries by narrowing the loaded fields too far.

Allow a monthly report to prepare one loan's balance inputs once, validate its
opening identity, hashes, immutable provenance and event order once, and reuse
that input for its adjacent dated balances. Every dated balance calls the same
canonical arithmetic as the independent reader. Earlier unavailable history and
date-specific over-settlement remain errors independently at each date.

The prepared input is operation-local and Workspace-bound. It is never stored on
a model, saved to a database, shared across requests, or used as a posting input.
Source rows must not change during its use; prepared background reports retain
their repeatable-read transaction. A fresh read validates fresh source evidence.
Financial writers continue using the independent canonical calculation.

Dashboard health may group by the existing currentness/eligibility predicates
and combine a bounded set of aggregates. Keep one SQL statement so counts,
amounts and freshness share a source snapshot. Reuse existing predicates rather
than implementing different risk eligibility rules. No assessment is refreshed
by a GET and unknown evidence cannot become a usable amount.

Do not add a maintained balance or queue projection until measurements after
these changes establish a remaining need. Such a projection needs its own source
revision, date, correction/reversal invalidation, reconciliation, rebuild and
tenant-isolation contract. Temporary prepared reports and risk assessments cannot
silently become that financial authority. Large historical statements retain
their existing asynchronous delivery boundary.

See the [implementation and measurements](../implementation/loan-read-performance-20261021.md).
