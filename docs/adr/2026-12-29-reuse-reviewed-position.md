---
status: accepted-local
owner: loans
updated: 2026-12-29
tags: [monitoring, loans]
---

# Reuse the checked position when recording a risk change

The [portfolio review](2026-12-29-portfolio-review.md) already calculates
the accepted position, collateral and classification. Repeating the work
for every changed loan made large price movements expensive. Reuse these
values within one review only. Keep the same V14 evidence, writer, alert
rules, per-loan commits and production launcher.

Read one bounded page in a read-only PostgreSQL repeatable-read transaction.
Only positions requiring publication need the source comparison. Capture
their inputs from this same database view and release it before claiming
loans. No page locks, saved cursor, long-lived cache or new table.

For an accepted metal calculation, check write access, active loan, date,
currentness and input equality under the ordinary loan and publication locks.
First publication retains the Workspace lock. Compare balances, agreement,
history, physical verification, items, applicable policy and rate evidence.
Reject simulated prices. Recalculate changed inputs or expired evidence
through the detailed reader. Keep that reader for historical positions,
appraisals, unsupported cases, failed observations and risk-notice links.
Recheck midnight and the evidence deadline after saving. A failure rolls
back the observation, events and alert changes together.

Insert one loan's transitions in a single statement. Each event keeps
its own key tied to the prior event ID. The loan lock serializes the chain,
and the database retains its uniqueness and immutability constraints.
Link alerts to the returned event IDs before commit. A failed attempt
leaves no partial chain. A replay sees the last committed position.

This decision changes how the writer gets its inputs. It grants no new
communication eligibility or permission to activate the scheduled service.
See the [acceptance record](../plans/phase-1a1.md#review-publication-cost).
