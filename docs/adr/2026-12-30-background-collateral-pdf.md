---
status: proposed
owner: loans
updated: 2026-12-30
tags: [loans, performance, reports]
related: [2026-10-21-background-owner-summaries.md, ../plans/phase-1a1.md]
---

# Prepare large collateral exposure PDFs on the report worker

The 2 GB rehearsal at fc7be674 timed out on a direct collateral exposure
PDF with 9,000 fictional loans. Two more attempts failed during repricing.
The single web worker stalled concurrent ticket searches for up to 38.86 s.
CSV completed in under one second in three separate checks after catch-up.

Keep the paginated report, CSV, Excel and small PDF routes. For more than
100 matching active loans, offer **Prepare PDF** using the
[existing private report worker](2026-10-21-background-owner-summaries.md).
The earlier 100-loan workload is the conservative starting point for
immediate PDFs. Keep the 10,000-row limit. Never truncate a report.
Opening an old large download link returns to its filters. Only an explicit
CSRF-protected POST requests work.

Migration 0145 changes the allowed report sections on the existing forced
RLS table. Each workspace still has a single pending slot for summaries
and the collateral PDF. Require data view and report export access for
preparation, generation, publication and retrieval. Keep the private actor
and workspace binding. Use the canonical filtered report in one read-only
snapshot. Release it before PDF layout. Build tables in groups of 200 rows
to bound the number of live formatted cells. Keep the existing font,
headings, amount formatting, source notes and page breaks within tables.

The worker stores the finished PDF as base64 in the existing temporary
result field with its digest. The authorized download verifies that result
and returns the bytes. A fresh request is needed for newer records. Access
expires after 24 hours and normal worker cleanup clears expired payloads.
This adds transient database and backup volume. Measure that cost and queue
wait under repeated exports. No separate file store, public URL or bucket
policy is introduced.

Pause old workers at upgrade and use matching web and worker versions.
Do not reverse the new constraint while retained collateral jobs exist.
Never downgrade the forward-only lending conversion in 0144. Production
activation requires the [release checks](../plans/phase-1a1.md#next-milestone).
