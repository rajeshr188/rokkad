---
status: proposed
owner: project
updated: 2026-12-30
tags: [jewellery, stock, workspace]
---

# Jewellery inside the Workspace

The original development base was 6e7c4f7c. The earlier f9aa2b90
production observation is historical. See [Status](../STATUS.md) for
release and recovery evidence. The December 22 handover allows independent pawn releases.
Keep the pilot disabled until separate approval. Use a dedicated local Postgres
16 database and synthetic files. Pull merged changes only through main.

[Generic inventory](../domain/inventory.md) is retired. Pawn custody cannot
supply own stock, receipt before billing or approval ownership. Keep one
Jewellery app with direct descriptions, measured quantities and stock lineage.
Trade terms, stock changes, obligations and actual tenders have independent
dates. Lock the affected rows, retain source allocations and protect every
relationship with forced RLS and matching Workspace keys. No accounting.

Reuse [access](../architecture/control-plane-contracts.md), active Party
identity, existing workspace navigation and the signed, encrypted owner copy
in apps/tenant_apps/data_portability/owner_copy.py with its worker and private
file handling. Rates supplies optional references only. Its karat labels cannot
establish the agreed assay, grade, touch or conversion. Save exact terms.
Owner demo uses named parties, measurements up to six places, exact per-mille
grades, paise half-up and final allocation remainder. Oldest eligible source
first with override. Slips need owner review before operational use.

Use the [acceptance register](../plans/jewellery.csv) for trade, settlement,
exceptions, opening, reports and integration. Before enabling any workspace,
verify the proposed merge tree, migration on populated data, independent
restore, combined workload and physical counter results. Keep existing capacity.
If a pilot fails, disable entry and preserve all admitted evidence for recovery.
