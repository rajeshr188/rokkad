---
status: current
owner: product
updated: 2026-11-13
tags: [loans, origination, servicing, usability]
related:
  - ../STATUS.md
  - ../plans/active.md
  - ../flows/loan-journey.md
---

# Loan origination and servicing usability review

## Scope and method

This review covers the maintained loan flow on `main` at `22bf77a2`: New loan,
draft editing, loan list, loan detail, repayment, current full release, and
recording a settlement already completed. The local preview uses an isolated
test database and synthetic records. Desktop and 390px mobile layouts were
visually inspected in a headless Chromium browser. The separate current and
completed close/release review screens were opened through read-only GET steps;
no financial form was submitted and no production state was accessed.

The requested Chrome window was displaying a Google Sheet, which was left
untouched. At the user's direction, Computer Use inspected the app in its VS
Code embedded browser after the user signed in. The live pass reviewed New loan,
loan detail, repayment in both entry modes, loan list (including the empty Drafts
filter and advanced filters), current full release through its final review, and
the completed-settlement entry screen. The app was styled at the approximately
700px preview-pane width, with no visible horizontal page overflow. The loan
detail displayed a success banner for an existing synthetic loan. No save,
payment, payout, or release action was taken. The earlier headless Chromium
review supplies 1440px desktop and 390px mobile coverage.

Headless captures used temporary local copies of Bootstrap and Hyperscript
because the sandbox blocks external CDN requests. Application CSS and the 34
local New loan assets loaded from the refreshed local static collection. This
does not verify CDN reachability in the user's ordinary browser.

## Findings

### Highest-value simplifications

1. **Make repayment labels and help follow the selected entry mode.** The live
   “Receive and record now” screen displays “Actual paper receipt date,” a
   book/page reference, paper fee guidance, and exact-receipt-time guidance.
   Selecting “Record a payment already received” leaves the same field layout.
   Use mode-specific labels and show paper-specific fields/help only where the
   workflow needs them. Keep the amount, correct actual date, allocation preview,
   and positive confirmation required for the selected mode. The preview and
   confirmation protect the distinction between receiving money and recording
   a past receipt.

2. **Reduce competing information on loan detail.** The first screen combines
   monitoring status, accrual status, recommended action, several action
   buttons, collection totals, people/recording history, correction readiness,
   paper checks, assessment evidence, frozen quotes, and repeated agreement
   terms. Keep the current amount due and the next useful action prominent;
   group related alerts into one actionable status area. Collapse personal
   contact details, recording history, evidence, and duplicated contract facts
   until requested. Do not hide an actionable blocker or change its authority.

3. **Shorten the missing-rate guidance on New loan.** Keep the missing-price
   state, affected metal, Recheck action, and path to Rates visible. Put the
   longer explanation and recovery instructions behind a disclosure so they do
   not dominate the mobile entry form. Keep the existing approval guard intact.

### Additional opportunities

- The New loan form is a long mobile page. Required facts are grouped
  coherently, and product/date/tenure defaults are summarized with explicit
  change controls. At the live VS Code pane width, a top section-jump row and
  entered-principal summary help orient the operator; the paired collateral
  fields fit the pane. Retain those summaries, but review whether detailed
  setup guidance can be shortened. Keep Save draft and the explicit one-step
  completion action reachable after validation.
- Loan list search, status filters, New loan, Open, and Record payment are
  easy to locate. Keep the direct list route as the normal Loans destination;
  avoid adding another landing step.
- Loan detail tabs scroll horizontally on mobile, but the off-screen tabs have
  little visible affordance. Add a subtle continuation cue or another compact
  way to reach Documents, History, and Follow-up.
- Current full release provides a clear three-step order: review the exact
  settlement, match physical collateral, and confirm actual collection and
  handover. The mobile sequence is tall and repeats the loan summary after the
  action form; collapse the repeated summary on phones if a targeted review
  confirms it remains available when needed.
- Already-completed closure asks for the actual closure date and optional
  source reference, and explains that no money is collected again. Keep this
  route distinct from collecting payment and returning collateral now. Make
  the administrator-exception field appear only when policy requires it, if
  the current validation flow permits that presentation change. At the live
  700px pane width, date, reference, and exception fields sit in three cramped
  columns with wrapped labels; use a narrower breakpoint for stacking.
- Current full release clearly separates the amount, physical item match, and
  actual collection/handover confirmation. Its completed-settlement option
  clearly says not to collect money again. Preserve these distinct meanings.
- The loan list keeps search, status filters, New loan, Open, and Record payment
  easy to find. Advanced filters are collapsed by default. The empty Drafts
  result explains how to clear filters or search again.
- The live New loan page's section links and entered-principal summary improve
  orientation; its paired collateral fields fit the preview pane. Keep those
  cues. The page remains long on a phone, so simplify secondary explanations
  before adding more navigation controls.
- The current VS Code local preview is styled. Essential Bootstrap styling
  still depends on an external CDN in the shared layout, so restricted-network
  environments can lose Bootstrap styling even when application static files
  load. Consider local assets as a separate presentation-reliability task.

## Recommended next slice

Make one presentation-only servicing change: conditionally show repayment
labels and help according to the selected payment-entry mode. Review the ordinary
and paper paths at desktop and mobile widths. Preserve existing commands, amount
allocation, actual-date semantics, permission checks, and evidence requirements.
Do not combine this with model, migration, calculation, or payout-rule changes.

## Review limits

This is a UI review, not a workflow correctness audit. No tests were run. The
review used one synthetic active loan, so it does not cover many-item,
multi-loan, exception, or permission-denied states. The final completed-closure
confirmation and other write actions were not submitted or reviewed. The
production application was not accessed. Screenshots remain in the ignored
local `.tmp/local-review-20261113/` directory and are not project artifacts.
