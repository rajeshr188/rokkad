---
status: accepted
owner: project
updated: 2026-11-18
tags: [dashboard, authorization, loans]
related: [2026-10-21-task-focused-workspace-dashboards.md, ../flows/business-dashboard.md]
---

# Business dashboard access and charts

Business overview requires both `data.view` and `dashboard.business.view` for
the full page and standalone fragment. The new stored role grant defaults to
Owner and Admin. Owners may delegate it through role settings. Platform
overrides use the existing Workspace access policy. Today, Loan health, and
report/export endpoints retain their own permission checks.

Business overview leads with outstanding principal, period receipts, and known
overdue cases. The first charts reuse the active ordinary-loan principal groups
and current-assessment overdue counts. Each overdue bar links to the matching
worklist. The period chart uses seven-day buckets from the selected start date
and shares the existing transaction validation and reversal handling. Buckets
with unusable amount evidence show Unavailable. No chart refreshes an assessment.
