---
status: complete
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
after payout. Set one entry path for each Workspace. Do not make staff answer a
routing question on every loan or retain a one-loan override in ordinary entry.
License and register scopes continue to govern numbering and economic terms.

Any Workspace default is only a navigation preference; it is not proof of payment
and does not change financial authority or confirmation. Existing scoped defaults
and portable package data remain unchanged. Until the owner saves a Workspace
default, consistent existing scopes can supply the one Workspace route; a mixed
configuration blocks ordinary creation and requires explicit Workspace setup.

## Acceptance

- The New loan page identifies the Workspace path in a compact inline note,
  without a large card or per-loan switch.
- The summary distinguishes preparing a loan with payout pending from recording
  facts after a payout already happened.
- The setting is available in Workspace lending setup only.
- License and register preferences remain preserved for their non-entry purposes.
- Existing drafts do not acquire a new choice, and pending approval/payout,
  completed-payout admission, numbering, permissions and evidence stay unchanged.

## Progress

The initial implementation showed the resolved mode in a visible card and kept
an optional one-loan switch. The direction was then clarified: the entry path is
Workspace-scoped, matching the real JCL/JSK versus Lakshmi operating patterns.
This follow-up removes the switch and makes stale route parameters ineffective.
Existing preferences remain intact; consistent legacy paths supply a single
Workspace route until an owner saves the new default. Mixed paths are blocked.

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
and keeps approval separate from payout. Its collateral-rate table was dense at
390px and needed horizontal scrolling. It now switches to stacked collateral
rows below the medium breakpoint, showing the same item facts; the desktop table
remains unchanged. The New loan card now states the Workspace's path and no longer offers
a per-loan override. No blocking UI problem was found during the previous visual
review; the updated card and Workspace setting still need a live visual check.

## Workspace setting visibility

The setup page now shows the current Workspace New loan path before the detailed
terms review, with a direct link to change it. Setup navigation and the compact
New loan path note link owners to the same Workspace setting. The setting copy says staff
do not choose a path on each loan and clarifies that the preference is not payment
evidence. Conflicting legacy paths are shown as a setup issue rather than as a
per-loan choice. The setting form is initialized from the resolved Workspace path.

The lending setup suite (10 tests), routine entry suite (33 tests), and origination
review suite (13 tests) pass on the isolated test database. A live desktop review
of the current worktree now runs at
`http://127.0.0.1:8001` against that isolated test database. Both Workspace
defaults were reviewed in the actual New loan form, and the setting summary,
navigation link and single Workspace dropdown were reviewed in lending setup.
No setting or loan was saved during review. The old `127.0.0.1:8000` preview
continues to serve the older checkout. The shared local development database is
missing the existing `orgs_company.business_phone` column; no migration was run
against it. After owner feedback that the New loan path card still took too much
space, it was replaced with a compact “Workspace payout: Pending · Change”
status. Production JCL uses a compact per-loan payout disclosure; this link opens
the Workspace default, preserving the approved Workspace scope. The existing browser session has
expired and the preview redirects to sign-in, so this last layout adjustment
still needs an authenticated visual check. The local server is running; no loan
or Workspace data was changed.

The completed-payout screen's introductory helper was shortened to “Enter the
agreed loan details. Review or save a draft.” Its section navigation and all
review/save/approval/payout actions remain unchanged.
