---
status: active
owner: loans
updated: 2026-11-29
tags: [loans, collateral, releases, navigation]
---

# Finding collateral and releases

In a current-state Workspace, open **Loans** and choose **Collateral** or
**Releases**. In the legacy layout, both links are in the Work sidebar.
Both pages use 25 records per page. Search and filters are combined; column headings
sort the results. Search, sorting and pagination retain query parameters in the URL,
so a filtered page can be bookmarked. Clear returns to the unfiltered list. HTMX
updates the list without replacing the navigation; ordinary GETs work without it.

## Collateral

Search by item description, the printed CI identifier (or full UUID), loan number,
borrower name or Party code. Filter by metal, custody, loan status or storage location.
A storage filter includes its child locations. Draft and cancelled loans remain
searchable: read the loan status alongside custody when assessing physical holdings.

Open an item to reach its existing loan section, including photos, weights, purity,
appraisal and storage information. The loan page also links to its release records.
On an active loan, authorized staff can open **Add photograph** on the
**Collateral** tab. Choose a file or use the camera/webcam and preview the
image before selecting **Save photo**. Rokkad adds the image to that item's
gallery and returns to the same item.

## Releases

Releases is the single sidebar destination. **All releases** is the complete
per-loan history; **Grouped submissions** is the secondary view of submissions
saved together. **Help with closing** opens the staff guide. The prominent
**Close / release loans** action requires release permission and write access.
Its searchable selector contains active loans with outstanding collateral only.
These release tools do not appear in the Collateral directory toolbar.

Search by release number, loan number, borrower name or Party code. Filter by full
or partial release, inclusive effective-date bounds, and recorded/reversed status.
Invalid filters display errors rather than silently returning an unfiltered result.

Open a release to see its settlement breakdown, original recorder/time, item return
timestamps, current custody, and release memo PDF. A reversal banner preserves the
original record and explains that the loan holds current balances and custody.
Loan and release details put the back link and **Previous** and **Next**
above the record heading. Loan links stay within the series. Release
links navigate by release date and use any filters carried from the
release list. **Back to releases** restores that list's filters, sort
and page.
Start a new release from the shared closing action or the active loan's detail page,
using the same permissions and validation. Browsing never alters loan or release evidence.

All lists, filter choices and details belong to the current Workspace and require
Loans viewing permission. Direct links do not bypass membership or RLS.
