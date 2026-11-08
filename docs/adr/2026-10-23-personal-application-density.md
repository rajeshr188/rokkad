---
status: superseded
owner: project
updated: 2026-10-23
tags: [accounts, loans, presentation, preferences]
related: [../plans/future-work.md, ../architecture/control-plane-contracts.md]
superseded_by: [2026-11-07-remove-application-density-choice.md]
---

# Personal application density

The owner accepts the local lifecycle recovery/New loan presentation and resumes
FW-031, including final review, corrections, servicing, release and handover.
The preference must survive signing in on another device without changing any
financial workflow or another user's view.

Store a constrained `guided`/`compact` value on the existing account-owned
`UserProfile`, defaulting to Guided. The generic dynamic-preferences runtime has
been retired; do not revive it for one enum. An authenticated, CSRF-protected
POST updates only the current user's density column. It accepts no target actor,
Workspace, membership or financial setting. Account settings provides the normal
form, including without JavaScript. A shared switch saves through the same route
without navigating away or replacing business form controls/files.

Render the saved value in the shared HTML shell. Compact reduces spacing across
authenticated app layouts and collapses only explicitly marked optional guidance.
Native details/summary keeps explanations available to keyboard and screen-reader
users. Required fields, errors, balances, settlement/payout facts, custody evidence,
source uncertainty, blockers and confirmations remain visible in both views.
Density is not a permission, commercial-access decision, financial input or print
profile. Existing commands and scoped checks remain the same.

The earlier user-keyed browser preference is retired without silently promoting
a New-loan-only choice to an account-wide preference. There is no local-storage
fallback or second mode overriding the server. Failed saves retain the previous
view and entered facts. An explicit switch updates the current page; other open
pages take the saved choice on their next navigation/reload. No live polling,
cross-tab synchronization framework or per-screen override is needed.

Accounts migration 0003 adds the field and database constraint. It is global
personal state, not a Workspace-owned table or a servicing-bundle change. The
account and Workspace identity/authority contracts remain separate.

**Superseded 7 November 2026:** The owner requested one consistent application
presentation and removal of the Guided/Compact choice everywhere. Migration 0004
drops the preference field; see the replacement decision linked above.
