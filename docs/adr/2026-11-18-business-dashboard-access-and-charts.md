---
status: accepted
owner: project
updated: 2026-11-18
tags: [dashboard, authorization, loans]
related: [2026-10-21-task-focused-workspace-dashboards.md, ../flows/business-dashboard.md]
---

# Business dashboard access and charts

Business overview requires both `data.view` and `dashboard.business.view` for
the full page and standalone fragment. The owner extended that stored grant
to Workspace financial totals, including Today's recorded payout and receipt
totals for counter reconciliation. Owner and Admin are the eligible Workspace
roles. Role settings cannot delegate the grant to staff. Migration `orgs.0016`
removes earlier delegations within each Workspace's RLS context. The platform
administrator override follows the existing Workspace access policy.

Apply the grant to aggregate Pawn reports, prepared report generation and
retrieval, Loan health money figures, and Khata register, collections and cash
totals. Workspace-wide financial exports, including filtered loan-directory
workbooks and native backups, also require their existing export permissions.
Keep per-record worklists, daily transactions and individual borrower statements
under their existing permissions. Staff who can read the underlying records
can still calculate totals independently.

Business overview leads with outstanding principal, period receipts, and known
overdue cases. The first charts reuse the active ordinary-loan principal groups
and current-assessment overdue counts. Each overdue bar links to the matching
worklist. The period chart uses seven-day buckets from the selected start date
and shares the existing transaction validation and reversal handling. Buckets
with unusable amount evidence show Unavailable. No chart refreshes an assessment.
