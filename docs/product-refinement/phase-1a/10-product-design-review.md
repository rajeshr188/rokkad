---
status: active
owner: project
updated: 2026-12-23
tags: [loans, usability]
---

# Product Design review

In progress. Used the OpenAI Product Design index, user-context preflight (no saved references) and audit skill for screenshot-led review and follow-up. Consulted the ideate brief. No generated concepts or independent reviewer. The alternatives below are layout options within the existing Bootstrap register.

## Loan register

1. Open the synthetic register with setup outstanding. At f445dc85 the range appeared twice. The floating action obscured the first total on the phone. Compare [laptop before](evidence/register-before-1366.png) and [phone before](evidence/register-before-390.png).
2. Keep the setup warning, balances and top pagination. Removing the top pager would require scrolling 25 rows. Place navigation beside the title on wide screens and group the range and paging controls. Move the global shortcut into normal flow on this screen. It now requires scrolling, while New loan and Bulk settlements stay at the top.
3. The first pass still repeated the total and left the phone title alone. Retain the result heading for assistive technology and use the visible pager for multi-page counts. Let phone actions fit beside the title when space allows.
4. Check [laptop after](evidence/register-final-1366.png) and [phone after](evidence/register-final-390.png). First record moved from 582 to 414 CSS px at 1366 by 768 and 692 to 578 at 390 by 844. Four complete laptop records and one complete phone record fit. The total is unobstructed. Screenshots cannot confirm screen reader announcements.
5. Chromium exercised five widths, a unique ticket search, payoff navigation, back, sorting and no matches. Keep the existing debounced HTMX search and ordinary GET fallback.

## Interest settings and servicing

1. [Desktop](evidence/setup-before-1366.png) and [phone](evidence/setup-before-390.png) showed a long read-only summary before editable defaults. A dropdown would hide the alternative. Two labelled radios compare both next-month amounts and apply to the workspace only. Collapse the secondary monitoring explanation on the defaults tab.
2. [Desktop choice](evidence/setup-after-1366.png) and [phone choice](evidence/setup-after-390.png) show the controls after scrolling to the field. Chromium switched both ways, saved original principal and verified reload. The phone labels wrap without clipping. Long scope navigation still precedes the form. The comparison uses a fixed illustration locally to avoid network traffic. Both amounts remain in the HTML without scripts.
3. Open payment on [desktop](evidence/pay-before-1366.png) or [phone](evidence/pay-before-390.png). The breakdown did not explain how principal affected the following month. Put the agreement beside the action instead of requiring a separate rules lookup. Compare [desktop](evidence/pay-after-1366.png) and [phone](evidence/pay-after-390.png). The payment button remains visible on the sampled phone. Check actual keyboard overlap on hardware.

## Independent settlement

1. Paste 50 exact tickets. [Desktop before](evidence/bulk-before-review50.png) required three pages. On [mobile before](evidence/bulk-before-reviewphone.png) collection and handover were off the right edge.
2. Avoid one giant 200-ticket confirmation. Review 50 at a time with separate writes, explicit handover, numbering exclusions and existing progress recovery. Move secondary keyboard instructions behind a disclosure. Label the stacked fields on small screens.
3. [Desktop after](evidence/bulk-after-review50.png) fits 50 in one review. [Phone after](evidence/bulk-after-reviewphone.png) fits a 341 px table in 341 px. Different synthetic ticket IDs were used. The tradeoff is a long phone page (19,042 px). Review totals skips the rows, so inspect each handover before marking returns.
4. Chromium processed 20, 50, 100 and 200 in 13.78, 29.60, 60.89 and 127.74 seconds. The 50 case includes screenshot capture. Four confirmations and three page advances replace ten confirmations and nine advances for 200 (20 clicks including Add and review vs 50). The mixed batch excluded six payment-only and one held row. An interrupted submission resumed with two of three left. Verified 373 distinct receipts and releases across the clean groups and retry. No claim about operator speed.

## Register HTMX

The date sort now refreshes the results fragment, retaining the filter form. Chromium changed order by keyboard, checked focus and fragment headers, reloaded the sorted URL and paged to the next set. Same request replacement group as search. Ordinary Apply filters remains available.
