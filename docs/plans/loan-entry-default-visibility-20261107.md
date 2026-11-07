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

## Follow-up: simplify the creation and review screens

The owner then asked to remove Guided and Compact everywhere. The account setting,
shared shell controls, saved profile field, endpoint, JavaScript and CSS were
removed; migration 0004 drops the obsolete profile column. One consistent default
presentation now applies throughout the application. The routine editor uses one
column and hides its duplicate side summary, section navigation, and running
principal bar.

The entry form removes the second display of standing metal rates because each
collateral item already shows its own applicable rate. The borrower debt panel
keeps the total and any incomplete-balance warning visible, with the component
breakdown and basis behind a disclosure. On review, key agreement terms remain
visible; borrower contact details, full calculation rules, term provenance,
post-payout document guidance, and the repeated loan/collateral summary start
collapsed. The review retains explicit separate approval and payout actions.
The save-and-review action now states that it saves a draft before opening the
review, and the success message directs the user to continue from review without
implying payout is the next required action.

This follow-up is display and copy only. It does not change workspace payout
defaults, permission checks, loan terms, validation, numbering, approval, payout,
or immutable evidence.

Manual browser review is complete at desktop width and a 390px mobile viewport,
including an existing saved draft and its agreement review. The single New loan
presentation has no Guided/Compact selector, keeps customer and loan fields in a
clear sequence, and leaves Save draft and review reachable at the bottom on
mobile. Optional photograph and item-rate controls remain collapsed. At 390px,
the item detail and weight fields use paired columns; labels and controls fit,
though the fields are compact. The saved agreement review keeps key terms and
amounts visible, starts calculation/provenance and repeated details collapsed,
and keeps approval separate from payout. Its collateral-rate table is dense at
390px and needs horizontal scrolling; a stacked mobile item summary is a useful
follow-up. The resolved payout-path card appears on each new loan and offers
“Change for this loan” as an optional override to the configured default, not a
required question. No blocking UI problem was found.
