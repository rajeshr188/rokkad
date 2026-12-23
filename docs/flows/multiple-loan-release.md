---
status: active
owner: project
updated: 2026-12-23
tags: [loans, releases, operator-guide]
---

# Release multiple loans

## Bulk Settlement (owner)

Open **Loans > Bulk Settlement** or tick tickets in Loans and choose
**Bulk Settlement**. Search by borrower or ticket. The default is a
separate payment for each ticket. One ticket can also be opened from
its individual release screen.

1. Select up to 200 tickets across filtered pages, or paste or scan exact printed
   numbers including any leading zeros. Choose a register if a number is ambiguous.
   Duplicate or unmatched input stops the addition. Bookmark **Resume saved results**.
   For an Excel table start with an empty selection. Copy up to 200 rows without
   headings, in the order **ticket | actual interest | date**, then paste in the
   ticket box. Keep ticket numbers as text, use plain decimal amounts and dates
   formatted DD/MM/YYYY or YYYY-MM-DD. A blank amount uses the suggestion. A
   blank date uses the common date. Never use a blank amount for missing history.
   Pasting cannot confirm a handover, concession or correction.
2. Review 50 at a time. Check each borrower, packet and location. Use the actual
   date and override individual dates as needed. Recalculate before entering
   amounts. Enter moves down the interest column and Shift+Enter moves up.
   Changing pages or recalculating discards unsaved manual edits. The bookmark
   keeps the list and common date only. Recheck dates and amounts when resuming.
3. Check the full principal and fees. Compare actual interest against the
   saved outstanding amount and the suggestion through the chosen date. Choose
   **Agreed concession** only for an explicitly accepted reduction. Choose
   **Historical calculation correction** only for a verified earlier error.
   The loan history retains the decision, suggestion and accepted amount.
   Use the individual payment screen for partial payments.
4. Include only the tickets being processed. Use **Mark all selected as returned**
   only for actual returns to named borrowers. Clear the return box for any
   packets still held. Clear **Include** to skip the entire ticket. Open the
   individual loan for agent, lost-ticket, auction or other exceptional cases.
5. Review principal, interest, fees and the total. For separate collections
   leave **Received as a single payment** unchecked. Choose **Complete
   settlements** after confirming. The browser saves each ticket separately.
   Check any errors and refresh saved progress after an uncertain response.
   Review again after 30 minutes or a record or day change.
6. A paid ticket stays in custody until pickup. Reopen the bookmarked list,
   set the real handover date, verify zero collection and record the return.
   No second payment is created.

For one payment covering 2 to 20 tickets on this page, use the same date
and mark all actual returns to the named borrowers. Choose **Received as a
single payment** and optionally enter the payer and reference. Each ticket
must have a positive amount to collect. Review again after ten minutes.
Confirm once. All tickets save together or none do. Open **View single
payment and receipts** for the shared record and individual receipts.
Later pickups and mixed dates require separate processing.

Check the saved total, returns and pickups before choosing **New bulk
settlement**. On a multi-page list check each page before starting over.

For **Record historical closure**, use only a previously unrecorded
ticket with verified zero debt and a known closing and borrower return date.
Enter its register, ticket, existing customer code and evidence reference.
Review before confirming. The historical position preserves unavailable terms
and cash history. It creates no payment or physical vault event. Never use
this to clear an existing balance or guess a missing handover. Use Business
Data for richer historical records.

## Existing closing screen for staff and older records

From filtered **Loans** results, tick the loans and choose **Close / release
selected** to open the same form with those loans already selected. Selection can
span pages within the current filters. One combined payment is limited to 20 loans. **Select this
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
