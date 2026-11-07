---
status: in-progress
owner: loans
updated: 2026-11-07
tags: [loans, origination, user-flow]
---

# Make the scoped New loan default clear

Continue from main `3ce25989` on
`work/origination-entry-default-visibility-20261107` in the existing origination
worktree.

## Decision

JCL and JSK normally prepare loans before payout; Lakshmi normally records loans
after payout. Use each Workspace's configured default for the common route. Keep
licence and series overrides for mixed processes within a Workspace. Do not make
staff answer a required routing question on every loan.

The existing resolver already applies series, then licence, then Workspace
preferences. The entry page should show that resolved path clearly and retain an
optional **Change for this loan** action. Any default or one-loan override is only
a navigation preference; it is not proof of payment and does not change financial
authority or confirmation.

## Acceptance

- The New loan page clearly identifies the active path as its configured default
  or as a one-loan choice.
- The summary distinguishes preparing a loan with payout pending from recording
  facts after a payout already happened.
- The override is optional and explains that it applies to one loan only.
- Register, licence and Workspace precedence stays unchanged.
- Existing drafts do not acquire a new choice, and pending approval/payout,
  completed-payout admission, numbering, permissions and evidence stay unchanged.

## Progress

The routine entry override summary now describes the resolved mode in a visible
card. Expanding it explains the scoped preference and gives explicit per-loan
options. The focused routine-entry regression passed in disposable database
`test_rokkad_origination_entry_visibility_20261107_01`. Browser review remains.
