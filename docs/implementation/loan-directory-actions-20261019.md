---
status: active
owner: project
updated: 2026-10-19
tags: [loans, directory, closing, collateral, ux]
---

# Selected loan actions from the directory

The owner approved selecting loans from filtered results and opening existing
workflows on 19 October. Implementation is local in
`work/origination-ux-20261018`, alongside the preserved origination UX/LTV work.
No production records, policies or subscriptions have changed.

## Staff experience

Each ordinary loan that supports a permitted batch action has a labelled checkbox.
Drafts, cancelled loans and source-only records have no unusable selection control.
The contextual action toolbar counts
selected loans and offers **Close / release selected**, **Print collateral
labels**, and **Clear selection**. **Select this page** selects at most 20 loans;
it never means all matching pages. If a page exceeds the limit, the unchecked
loans and an explicit limit message remain visible. Retained source records
awaiting admission have no operational selection checkbox.

Selection survives pagination and reloads within the same filtered results.
Actual filter changes clear it. A compact, tab-local session-storage record
contains only IDs (including advisory eligible-ID subsets) and a filter digest,
keyed by Workspace and user; no names,
contacts or amounts are stored. Disabled/corrupt storage falls back to in-memory
selection. Without JavaScript, individual page checkboxes and the POST actions
still work, with ordinary server validation. Automatic search disables actions
while results are loading. Filter initialization events do not count as an edit.

Closing verifies the selected loans are active with outstanding collateral and
opens the ordinary [closing flow](../flows/multiple-loan-release.md) with those
IDs preselected. It preserves a validated filtered-list return link and leaves
current/completed mode blank for an explicit choice. The list action does not
calculate, confirm or post a release. The existing closing services retain all
saved-contract, date, quote, custody, source-evidence and final authority checks.

Labels open one PDF in a new tab, with one existing 100 x 60 mm complete-collateral
label per loan. Loans need an issued number and collateral; drafts and cancelled
loans are refused. Approved, active and closed loans can use their recorded
collateral identity. Existing QR targets, complete descriptions/quantities,
separate metal totals, readable-fit refusal and per-item PRINT audit records are
preserved. Audit hashes identify each original per-loan label PDF, as before;
the combined download is a transport container. No print-success claim or new
physical identity is inferred from downloading it.

## Boundaries and verification

Both actions use an ordinary CSRF-protected POST, the active Workspace context,
explicit existing action permissions, a maximum of 20 distinct positive IDs,
and server-side eligibility checks. Release requires `loan.release`; labels
retain the existing `data.view` authority. Direct service calls also check actor
and Workspace context. Foreign/missing IDs produce a generic unavailable-selection
error without disclosing their identity. Ineligible local loans are named rather
than silently skipped. Return links remain restricted to the current Workspace.

Label issuance locks loans in stable order and wraps all existing render/audit
calls and PDF assembly in one transaction. A later failure rolls back all new
label audit rows and returns no partial PDF. No new table, migration, permission,
financial command, batch lifecycle, dependency or portability profile is added.
Existing single-label endpoints are unchanged.

All 118 targeted and related regression checks pass on the isolated fictional
`test_rokkad_ltv_exception_20261019` database. Targeted checks cover the handoff
and both closing modes without financial writes, mixed/stale/oversized/duplicate
selections, missing and foreign IDs, viewer versus release authority, revoked
membership, CSRF, return-link safety, restricted-runtime label issuance, PDF
page size/content, and atomic audit rollback. Related directory, export, closing
and existing collateral-media tests run with the same source. Four existing
directory JavaScript checks, Ruff, pinned Black, application boundaries,
documentation links, all 22 preserved originals, repository hygiene and diff
whitespace checks also pass.

The offline browser check exercises actual HTMX pagination, cross-page POST
payloads, reload persistence, filter reset, the 20-of-25 page limit and separate
user/Workspace storage at desktop/tablet/phone widths, with overflow, duplicate-ID
and script-error checks. Fictional PDF/PNG captures and metrics are ignored under
`outputs/directory-actions-20261019/`; logs are under the existing ignored
`.tmp/origination-ux-20261018/` task folder. The combined label pages were rendered
for visual inspection. Physical printer/feed acceptance remains a separate check.

This work is committed locally and not deployed. Release preparation must preserve the
other local origination changes and use their compatible schema boundary.
The refreshed loopback preview is available at
`http://127.0.0.1:8128/w/local-origination-review/loans/internal/`.
Its real-CSRF smoke check opens the ordinary closing selection with an existing
fictional active loan preselected, no initial mode and no financial writes.
The existing direct/paper editor, terms and non-mutating amount checks still pass.

## Loan-list UI refinement implemented locally

After the review below, the owner authorized its recommended order. Status views
now highlight the actual selection with `aria-current`; approved rows, filter
choices and chips consistently say **Awaiting payout**. The directory and selected
command share one pure coarse-eligibility helper. Existing page-prefetched
collateral supplies the hints without extra per-loan balance/history queries.
Closing still requires an active loan with outstanding collateral; labels still
require an issued number, recorded items and an approved/active/closed state.
These rules, current permissions and Workspace context are rechecked on submission.

The enhanced browser shows the action bar only after selection and keeps it sticky
while scrolling. Empty selection leaves a short page-selection control; unsupported
selections disable the affected action with a reason. Selected IDs and eligible-ID
subsets survive paging/reload within the same user/Workspace/filter scope. Visible
rows refresh the hints from current server facts. Stored hints may age and never
authorize an action, silently drop selected loans or bypass command validation.
Without JavaScript the ordinary page checkboxes and server-validated form remain.

The title/New loan, search, status views and compact results toolbar now precede
aligned desktop rows/stacked phone cards. Repeated generic opening instructions
are replaced by an explicit Open/Review link. The existing permission-gated payment
link sits with row actions. Principal at entry, current balances, collateral,
source-only claims and unconfirmed handover remain distinct. Photos are retained;
decorative initials beside a checkbox are omitted on phone to save width. Row-checkbox
labels and action buttons retain 44 px touch targets.

Filters use one panel. Applied chips remove their own filter and reset pagination;
removing licence also clears dependent series. Search and other filters are kept.
Borrower links explicitly describe viewing that borrower's loans. The current
balance toggle is associated with the search form from the results toolbar and
continues working after HTMX replacements without clearing selection. Calculation
remains optional and limited to active rows on the displayed page; no all-result
financial aggregation is added. The as-of date is shown beside the results.
Excel explicitly includes all matching pages, independently of checkboxes. Visible
range and pagination appear at the top and bottom. Detailed source-search/help and
paper-book progress remain available under secondary tools.

On the same fictional local preview, the first loan moved from about 913 to 535 px
down the desktop document and from about 1,226 to 710 px on phone (both include the
rehearsal banner). The desktop draft sample row fell from 206 to 155 px. Actual row
heights depend on names, collateral and visible balances; no truncation of names
or fixed height is used to force density.

Verification uses the separate fictional `test_rokkad_ltv_exception_20261019`
database. The 120-case regression run covered directory actions, unified records,
filtered Excel/financial summaries, both closing modes and collateral media. Its
119 other cases passed; one new test used an over-specific HTML assertion for the
empty status option. The assertion now checks the single field choice regardless
of selected-attribute rendering. The final three-case focused run passes that
case, filter removal and the expanded real-HTMX browser exercise on final source.
The browser checks 1365/1024/390 px, active/approved/draft presentations, no
overflow/duplicate IDs/script errors, eligibility, balance on/off after swaps,
selection persistence/reset/20-of-25 cap, and sticky-toolbar visibility near the
last loan. Captures/logs stay in the existing ignored artifact folders. Four
directory JavaScript checks pass. Ruff/pinned Black (51 changed Python files),
2,746 documentation links, supported-app boundaries, repository hygiene, whitespace
and all 22 preserved-document checks pass. The final loopback smoke check verifies
the new controls, approved/draft eligibility and the existing direct/paper/terms
and advisory-amount screens without saving financial or label records. No migration
or new endpoint/framework is added.

## Loan-list UI review, 19 October

The owner requested a UI review, not implementation. This review covers the latest
local list, including the uncommitted selected actions, source templates/readers
and a signed-in browser using fictional data. Production was not inspected or
changed. The page and its services remain unchanged by this review.

At a 1,600 x 675 desktop viewport, the first loan starts about 913 px below the
document top; at 390 x 844 it starts about 1,226 px down. These observations include
the local rehearsal banner. The ordinary sample cards are about 206 px high on
desktop and 278 px on phone. There is no phone horizontal overflow in this sample,
but staff must scroll past several explanatory/control blocks before seeing loans.

Recommended order, requiring a subsequent implementation instruction:

1. **Correct visual state and action feedback.** Quick-view links have no selected
   styling/`aria-current`; Active keeps its primary-outline class even when Awaiting
   payout is chosen. Use one consistent selected-state treatment and the same staff
   wording in the view, filter chip and row (for example, Approved - awaiting payout).
   Selecting an approved sample enables Close/release even though the service requires
   an active loan with outstanding collateral. Show coarse per-action eligibility
   before submission, retain authoritative server revalidation and never silently
   skip ineligible IDs. Draft/cancelled rows currently cannot use either implemented
   batch action; avoid inviting an unusable selection.
2. **Reduce the controls above results.** Keep title/New loan, search and status
   views prominent. Move paper-book progress and detailed source-search instructions
   into secondary help/tools. Put result count, Export all matching loans and the
   amount-display control in a compact results toolbar. Show the action toolbar
   after selection and keep it reachable while scrolling, especially on phone;
   retain a short selection hint and page-select control when empty. Preserve the
   20-loan limit and explicit across-page scope.
3. **Make loans easier to scan.** Prefer aligned compact desktop rows and stacked
   phone cards using the same content, rather than adding configurable table modes.
   Put checkbox/reference/borrower/status together, date/principal on a short line,
   and the existing collateral summary underneath. Remove repeated generic "Open to
   review..." prose in favour of a clear permission-appropriate Open/Review action.
   Keep the complete collateral particulars on the detail page. Preserve unknown
   source facts and unsettled handover warnings rather than colouring them complete.
4. **Clarify filtering and balances.** Use one expanded filter area instead of
   nested Filters/More filters; expose applied filters with individual remove links
   and Clear all. Make the borrower-name link's "view this borrower's loans" purpose
   explicit. Retain optional page-scoped balance reads, distinguish principal at
   entry from current principal/interest/fees and unavailable totals, and show the
   balance date near those values. Do not calculate all-page totals on each search.
   Show the visible result range and pagination near both ends of longer results.

Existing strengths to preserve: debounced search, searchable borrower selection,
URL-bound filters, exact filtered Excel scope, collateral previews, explicit
unknown balances, CSRF/permission checks and source-only records without operational
actions. No new grid framework, monitoring calculation or financial lifecycle is
needed for these presentation improvements. Sorting options can follow only if
needed, using the same ordering contract for the list and its export.
