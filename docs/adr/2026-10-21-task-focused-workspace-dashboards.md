---
status: accepted
owner: project
updated: 2026-10-21
tags: [dashboard, roles, monitoring, operations]
related: [../flows/business-dashboard.md, ../architecture/control-plane-contracts.md]
---

# Task-focused Workspace dashboards

The owner authorizes separation of daily work, business oversight and monitoring.
Small-business owners perform several jobs, so existing roles select a default
view while authorized viewers can switch tasks.

- Keep one dashboard route with Today, Business overview and Loan health. Default
  Owner/Admin/platform override to Business overview and other members to Today.
  Explicit choices and legacy queue links win. URL selection creates no role,
  grant, persistent preference or financial setting.
- Retain `data.view` for dashboard facts and new paginated risk worklists. Existing
  setup, refresh and communication endpoints retain their guards. No deferred
  staff-role or combined-payout work is resumed.
- Load only the selected view, with independently authorized private fragments,
  loading/error/retry and full-page fallback. Retain dates, pagination and return
  context. Dashboard GETs do not refresh assessments or create financial activity.
- Reuse canonical balances/receipt components and saved assessments. DPD bands
  are disjoint 1–29, 30–59, 60–89 and 90+ over usable current financial results.
  Counts disclose their population and link to matching worklists. They do not
  establish a regulatory NPL classification. Known shortfalls use usable coverage
  and do not net surplus from another loan.
- Keep measured risk, assessment freshness, valuation gaps and unsupported
  represented positions distinct. Optional book assurance alone is not a required
  missing transaction. Khata remains separately labelled.
- Activity uses effective transaction dates and current corrections/reversals.
  Paper entry time does not establish business processing time. Opening positions
  cannot supply missing earlier lending or collection history.
- Receipt interest, recorded interest and projected interest are not profit or
  margin. Acquire actual funding/cost/channel/target and comparable dated evidence
  before implementing margin, sales conversion or risk-migration analytics.

No new tables, workers, financial contracts or dashboard framework are introduced.
Ordinary Workspace/permission checks and command-time action authorization remain
independent of the selected view.

The owner next authorizes acting on the template-partials recommendations. Keep
the page's `queues`, `overview` and `health` boundaries as native named partials,
used by both full-page and standalone responses. Substantial sections remain
includes inside those definitions. This is presentation organization, with no new
data-loading, permission or performance claim; see the
[fragment convention](../implementation/htmx-template-fragments.md).
