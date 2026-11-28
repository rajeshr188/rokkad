---
status: active
owner: project
updated: 2026-11-28
tags: [loans, releases, operator-guide]
---

# Release multiple loans

From filtered **Loans** results, tick the loans and choose **Close / release
selected** to open the same form with those loans already selected. Selection can
span pages within the current filters and is limited to 20 loans. **Select this
page** never selects every matching page. Changing filters clears the selection.
Ineligible selections are explained before continuing; final review still checks
the current loan state. **Print collateral labels** is a separate selected-loan
action and does not release collateral.

Open **Loans → Close / release loans**, or **Close / release loan** on an active
loan to start with that loan selected. Search official loan numbers in
**Search and select loans**. Results show the borrower and original loan amount.
Select up to 20 active loans with outstanding collateral in the current business.
Loans can belong to different borrowers and licences. Set **Actual settlement
date** to the day payment and handover took place, then choose **Continue to
review**. A same-day release of one current-state loan opens its individual
release form.

The **Record a settlement already completed (legacy loans)** option is available
where the legacy workflow is enabled. It reviews up to 50 independent
settlements on one date and retains the recorded payer and recipient or
unconfirmed custody. Unconfirmed handover retains the last-known storage and
the paper-closed state. Current-state loans use the actual settlement date in
the ordinary release review.

For simple native loans, closing includes unsaved completed interest periods in
the quote and finalizes them automatically only when the closing is confirmed.
This includes periods fully covered by upfront interest, which add no extra cash.
There is no separate accrual step for these full closings. Original saved terms
and the actual settlement date determine the amount; review alone saves nothing.

Review each loan's principal, interest, fees, exact settlement and collateral photos/
identifiers. An active loan can still be blocked by compound-interest accrual
prerequisites, financial integrity, physical verification or custody rules.
Resolve the stated blocker, or remove the loan. No full batch total is presented
while a selected loan is blocked.

For a current-state loan, verify the named borrower's identity and pawn ticket.
Use the individual release link for an agent, missing ticket or other exception.
Where a legacy release allows another collector, record their name, relationship
and how you confirmed their authority to collect.

Confirm receipt of the settlement and collateral handover, then choose
**Complete selected releases**. On the simplified bulk form in PR #63, use
**Add a payer name or payment reference (optional)** to record shared details
when applicable. The application rechecks all selected loans and completes
them together. A changed or expired review requires fresh confirmation. An
identical retry returns the original batch. Each loan keeps its own release
receipt.

**All releases** includes standalone and grouped releases, including partial and
reversed records. **Grouped submissions** shows only submissions saved as a group;
a standalone current release does not create a synthetic group. **Help with closing**
opens the staff guide, with owner-only completed-recording controls linked there.
Existing history URLs continue to work.

Grouped history shows the original recorded amount, payer and collector for each loan,
with links to individual release details and receipt PDFs. Receipts include only the
collector for their own release. Existing custom layouts can use `release.batch_id`,
`release.paid_by`, `release.collector_name`, `release.collector_relationship` and
`release.collection_authorization`; published layouts are not modified automatically.
Later individual reversals are labelled in the batch without rewriting its history.

If someone will collect later, remove that loan and handle it separately. This workflow
does not introduce deferred collection, partial collateral release, renewal or automatic
notifications. Users without loan.release can view existing records when they have
data.view, but cannot search for or complete a new release batch.

Batch search, review, confirmation and completion links retain the current Workspace
through named routes. HTMX history restoration returns the full selection page.
