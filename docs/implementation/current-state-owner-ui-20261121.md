---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, current-state, ui, transition]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state owner workflow UI

The transition branch now has one small owner workflow over the accepted current
rows. When enabled, the ordinary **New loan** route records and pays out a numbered
loan with one or more collateral rows and an accepted balance in one atomic action.
Current-state loan detail owns split principal/interest/fee payments, payment void,
complete position correction, collateral correction and zero-balance closure with
the required numbered release memo and custody return.

The UI does not create approval/disbursal snapshots, repayment schedules, payout
evidence or financial lifecycle events. Forms carry the current balance revision;
stale submissions fail in the service. Corrections retain only concise before,
after, reason, actor and time. Existing monitoring invalidation and the canonical
current-position reader remain the downstream boundary.

`CURRENT_STATE_LENDING_ENABLED` defaults false. While false, the new routes return
404 and the existing create/detail behavior is unchanged. When true, the existing
New loan entry delegates to the current-state form, and ordinary detail links for
loans already carrying a `CURRENT_STATE` balance redirect to the simple detail.
Legacy loans keep their existing detail and writers.

Service authorization is independent of the page. Origination retains create and
disburse checks; recording a payment now explicitly requires `loan.repay`; voiding
a payment requires `workspace.settings.manage`; corrections and closure retain
their edit/release checks. The feature still requires normal Workspace identity,
membership, business-write availability and forced-RLS database isolation.

The enabled fictional owner journey renders both pages and completes origination,
position correction, collateral correction, payment, void, replacement payment,
closure and custody return. A separate test proves the route is hidden by default.
No production flag, data, route behavior or deployment was changed.
