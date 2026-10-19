---
status: implemented-locally
owner: project
updated: 2026-10-19
tags: [loans, origination, ux, testing]
---

# Routine origination experience

The owner approved the read-only origination UX review and its implementation
order. This is presentation consolidation over existing Django services, without
another entry workflow or new financial configuration.

## Delivery order and behavior

1. **Borrower debt and original facts.** The borrower widget uses the existing
   servicing position reader, including eligible pending interest, just like
   Party and export summaries. It includes khata interest consistently in both
   the interest column and total. Unknown loan positions withhold the complete
   total; recorded-debt-only agreements disclose their limitation. Reads post
   nothing. Paper date, number and source reference are grouped together and
   explicitly checked against the original record. Editable next-number
   suggestions remain non-consuming; final review retains counter warnings.
2. **One editor presentation.** New direct loans and saved drafts share the
   routine form and collateral controls. Editing posts to the existing update
   adapter, retaining item/photo identities. Save and review saves the same
   draft and opens combined review only with the existing SIMPLE-workflow and
   approval/disbursal grants. Automatic Loan amounts and Recalculate do not save. Ordinary new-form
   idempotency tokens are not reused for editing.
3. **Clear collateral and next actions.** Item details, weight/purity and
   principal/rate have distinct groups. Optional photograph, appraisal and
   interest exceptions use disclosure; required values, retained exceptions and
   errors remain visible. Existing photographs remain available. Earlier draft
   dates prompt date review without assuming a completed payment. Recording an
   already completed payout remains a contextual, permission-gated action.
4. **Concise mobile and owner setup.** Desktop uses the sidebar summary; mobile
   uses a compact entered-principal bar instead of a duplicate bottom sidebar.
   Full agreement and payout review remain in the main content. Number previews
   are secondary to the explicit approval-time allocation rule. View terms as of
   describes a read-only lookup; Applies from remains for amendments. New loan
   screen preferences describe the entry purpose without implying payout access.

## 19 October: contextual valuation and automatic amounts

The owner approved replacing the standalone Check amounts action. Direct New
loan and Edit draft now show one Loan amounts block below collateral on every
viewport. It automatically requests the existing `resolve_pawn_draft_economics`
calculator after a short pause, once scope/date and financial collateral fields
are present. Principal, monthly interest, upfront interest, deducted fees and
estimated net payout come from the server. Item valuation/LTV and configured fees
are available in a disclosure. No formulas moved to the browser or templates.

A bounded, CSRF-protected, uncached POST read uses the existing draft/collateral
forms, scoped series selection and ordinary create/edit grants. Saved item-rate
overrides are loaded from the selected draft for staff who cannot override them;
client values cannot grant override authority. The quote sends no photographs,
customer/contact fields or submission tokens. It creates no draft, allocation,
approval, payout or ledger entry. Save/Review still validate all actual fields
and photos, and approval still checks current eligible prices/evidence.

Relevant edits immediately remove old amounts. States distinguish incomplete,
calculating, calculated and needs attention. Debouncing, aborts and a request
revision plus field snapshot prevent older or detached-form replies from appearing.
A small Recalculate control retries without submitting or replacing the form, so
selected photos and the unsaved-edit guard remain. Its ordinary preview POST is
retained after the save actions as a no-JavaScript fallback, so Recalculate
cannot become the implicit keyboard submit action. Review loan remains primary
where already authorized; Save draft/Save changes remains the alternative.

Appraisal-only lending hides the metal-price status and per-item price suggestions,
and displays **Loan limit is based on the staff appraisal** beside the appraisal
field. Market-price suggestions cannot automatically fill a staff-only appraisal;
server guidance also omits misleading missing-price warnings for this method.
Price-based lending shows a compact status in the collateral valuation area, automatically expanding
missing, stale, setup or network problems. Series/date changes refresh guidance.
Existing draft-versus-approval freshness rules remain unchanged. Paper entry
continues its original-agreement review; it never reapproves historical payout
against current prices.

## Boundaries

No schema, posting, agreement formula, monitoring policy, authorization, scope,
source evidence, physical-cash meaning or collateral-handover rule changes.
Drafts still cannot produce loan tickets. Paper admission, import admission and
direct approval remain different evidence adapters over ordinary servicing.
Historical source facts are not inferred from today's setup or prices. Required
reference errors are visible even though monitoring details are secondary.

## Verification

The 19 October follow-up passes a final integrated 172-test Django/browser run
(`live-amounts-verified.log`), covering direct draft actions, prices, original paper
entry, borrower positions, permission/scope/CSRF boundaries, saved overrides and
canonical calculator parity. No quote creates a loan or consumes a number.
Responsive interaction checks at 1365/1024/390 pixels verify automatic updates,
cleared-field invalidation, retry, retained newly selected photos, appraisal-only
visibility, unsaved edits, no overflow, duplicate IDs or browser script errors.
The 29 JavaScript checks include out-of-order/aborted/detached response protection,
network/auth failure, private-field exclusion and price-method switching. Full
Ruff and pinned Black API checks pass for all 14 changed Python files, together
with documentation links, import boundaries, hygiene and all preserved originals.
The final local 8128 preview passes four page checks and a real CSRF-protected
read-only quote against the existing fictional draft. No production changes.

The earlier 18 October implementation passed on the isolated
`test_rokkad_origination_ux_20261018` database:

- 218 broader Django regressions, including draft editing/photo preservation,
  ordinary/paper entry, permissions, numbering, current borrower/Party/export
  parity across four origins, historical evidence and completed payouts.
- A final 74-test focused run after concise-copy/disclosure refinements, including
  both offline browser scenarios and the inherited financial review/retry tests.
  A further 47-test draft/replacement run passes after removing duplicate edit
  links and making creation/retry guidance consistently say Edit draft.
- 22 JavaScript checks for borrower response races, preflight, submit/retry,
  unsaved edits and direct/paper collateral row behavior.
- Browser captures at 1365, 1024 and 390 pixels: direct entry, draft editing,
  errors, agreement review, lending terms, paper entry/default/review/list/detail.
  No horizontal overflow, duplicate IDs or browser script errors. Normal borrower
  and valuation fragments are captured from actual scoped Django reads before
  Playwright starts, then replayed offline with their request identities. Error
  links open the relevant disclosure and focus the control. Editing, dates,
  collateral addition/removal and unsaved-departure protection are exercised.
- Full Ruff, pinned Black 26.10.1 API checks for all ten changed Python files,
  application boundaries, generated-file hygiene, documentation links and all
  22 preserved document originals. Black CLI multiprocessing stalled on this
  Windows environment; the same pinned formatter ran directly without workers.

Fictional browser evidence is under ignored `outputs/origination-ux-20261018/`;
paper checks also use the existing counter harness. Logs are under ignored
`.tmp/origination-ux-20261018/`. No migrations or dependencies were added.

## Local review

The separate preview runs the new worktree source at `http://127.0.0.1:8128` with
the existing fictional `local-origination-review` Workspace and local demo account.
It uses the restricted runtime role against the existing fictional rehearsal
database, locmem cache/mail and loopback-only hosts. It shares the earlier demo's
session identity; the original port 8127 preview remains untouched. The launcher
and logs are ignored under `.tmp/local-origination-ux/`. No prepare/migrate or
financial-recording command was run to start this preview.
Authenticated HTTP smoke checks pass for direct entry, paper entry, Edit draft
and lending terms. The preview was restarted on the final tested source.

The owner created a separate local `test-jcl` Workspace, which has no subscription
or access grant. `BILLING_ALLOW_TRIAL_START=False` in the inherited local settings
hides public trial enrollment; creating a Workspace alone does not start a trial.
The seeded `local-origination-review` demo has a current 14-day trial ending
31 October 2026 and full access, so that demo's smoke checks did not cover fresh
Workspace trial enrollment. Enable the normal selected public trial in explicit
local-only configuration before testing that onboarding path; do not bypass the
commercial middleware or invent accepted trial consent. The normal access banner
does not show a persistent badge for a healthy trial until it approaches expiry.
This diagnostic did not change any subscriptions.

This work is local. Production and JSK WH02306 are unchanged.
