---
status: active
owner: project
updated: 2026-11-17
tags: [mvp, navigation, usability, workspace, loans]
related: [../STATUS.md, ../adr/sidebar-navigation-source-of-truth.md, ../flows/loan-journey.md]
---

# MVP workspace and loan navigation presentation

## Boundary

This slice changes the shared server-rendered Workspace sidebar, its Settings
submenu and their visible labels. It does not change URLs, permission gates,
Workspace resolution, RLS context, loan transitions, accounting, Khata, stored
configuration or historical evidence.

The clean pre-change source is retained by
`checkpoint/mvp-navigation-before-20261117` at `111d2549`. The task branch can be
compared or restored from that exact identity without relying on an uncommitted
working tree.

## Presentation choices

Daily work now leads with Dashboard, New loan, Loans, Customers and Loan health.
The broader Party domain remains unchanged; only the ordinary lending menu uses
the word customers. Khata remains a separate daily account type as explicitly
selected for this MVP.

Collateral and release destinations are labelled as registers and sit with
Reports and Customer messages. Rates and Staff guide form the reference group.
Notify v2 remains the implementation behind Customer messages; the label describes
the owner-facing purpose rather than the internal application name.

Settings retains its existing permission-controlled links but groups them as:

- Business
- Lending configuration
- Data and operations
- Workspace lifecycle

Loan setup is labelled Lending configuration, and Loan workflow is presented
inside that group as Approval and payout workflow. The statutory workflow guide
is no longer duplicated in Settings; it remains reachable through the supported
guide and statutory workflow pages.

## Acceptance

Focused source coverage asserts the canonical routes and new labels. Ruff,
Django system checks and the focused navigation test pass. Before committing the
slice, inspect the exact rendered desktop and mobile menus, active states, role
visibility and scroll behavior in the fictional port-8004 Workspace.
