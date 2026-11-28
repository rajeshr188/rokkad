---
status: active
owner: project
updated: 2026-09-10
tags: [dashboard, counter, loans, workspace]
related: [first-loan-setup.md, ../domain/pawn-loan-financial-read-models.md]
---

# Daily counter dashboard

The Workspace dashboard opens daily work for users with `data.view`.
Current-state lending shows overdue payments, payments due today and schedule
review in the daily queues. When drafts or approved loans remain from the
previous workflow, open **Older unfinished loans** to review their records. Earlier
Workspace workflows show the draft and disbursal queues directly.
Selecting a queue opens its oldest items first, 20 loans per page.

| Queue | Source | Next action |
|---|---|---|
| Drafts to review | Current DRAFT loans | Open loan to continue or review |
| Awaiting disbursal | Current APPROVED loans | Review the existing disbursal form |
| Payments due today | Unpaid schedule obligations dated today | Open repayment form |
| Overdue payments | Unpaid schedule obligations dated before today | Open repayment form |
| Schedule needs review | Missing/empty active schedule or allocation findings | Review loan evidence |

A warning links to Schedule needs review whenever affected loans are excluded
from payment counts and amounts. Valid payment rows remain available.

Payment queues cover ACTIVE loans only. The same loan may appear in both payment
queues for different unpaid obligations. Canonical schedule selection and
allocation folding respect effective dates, terminations, and reversals. Fully
paid obligations and future obligations do not enter today's queues. Schedule
amounts contain principal and contractual interest, not unscheduled fees or a
payoff quote; the existing repayment flow determines collection behavior.

Search opens the existing loan list using borrower name, Party code, or loan
number. Borrower browsing and New loan stay prominent. Setup remains available
to authorized administrators below counter work and in Settings.

The view checks the explicit Workspace access policy before invoking the queue
selector. The selector also checks the active database Workspace context and
filters Workspace-owned rows. It performs no mutations. Destination forms retain
their existing authorization, lifecycle, validation, and CSRF requirements.

Current counts require reading the Workspace's draft, approved, and active loans
and active repayment schedules. Pagination limits display, not this calculation;
related schedule evidence now loads in batches. Memory and calculation work still
grow with portfolio size.

See the [reliability and query baseline](../implementation/dashboard-reliability.md)
for measured costs and batching validation.
