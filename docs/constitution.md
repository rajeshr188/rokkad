---
status: active
owner: project
updated: 2026-11-21
tags: [constitution, architecture, loans]
related: [AGENT_MEMORY.md, adr/2026-08-16-retire-accounting.md]
---

# Constitution

These are the non-negotiable principles for Rokkad.

1. Loans is an operational lending system, not a general-ledger accounting system.
2. Current accepted Loans records drive ordinary balances, servicing and reports.
3. Payments and collateral custody changes remain explicit business records.
   Authorized corrections may update accepted operational truth atomically.
4. Original principal, recorded payments and explicit owner adjustments explain
   current principal; unexplained editable balance totals are not authoritative.
5. Material corrections retain a lightweight before/after change record with
   reason, actor and time. That audit is not a second financial ledger.
6. Party is the canonical counterparty identity for Loans.
7. Workspace/tenant isolation must be preserved.
8. Notification delivery is downstream of Loans-owned notice intent and never
   determines loan state.
9. [Live loan health](adr/2026-12-31-live-loan-health.md) uses current rates,
   eligible valuations and the applicable financial position on demand.
   Historical risk assessments cannot establish current amounts or authorize delivery.
10. Architecture decisions that change these principles require an ADR.
11. Workspace isolation, authorization, atomic writes, backups, safe validated
    exchange and required issued-document retention remain mandatory.
