---
status: active
owner: project
updated: 2026-12-24
tags: [loans, usability]
---

# Product Design review

Used the OpenAI Product Design index, user-context preflight (no saved references) and audit skill for screenshot-led review and follow-up. The ideate skill produced three ImageGen explorations of mobile settlements after the Chromium comparison. Product Design is a skill-guided review, with no independent human reviewer.

## Integrated Standard · 24 December 2026

Used Product Design index and audit guidance before and after the Chromium
journeys. Consulted ideate guidance. Alternatives were evaluated against
working screens without generating new design mockups. No human sign-off
is implied. The local acceptance walkthrough pairs the previous dashboard
and setup with the current screens at 1280 and 390 px, plus 1440 and
390 px first-loan captures. Its synthetic examples include register changes,
branding, alignment, overflow, recovery and the two-job checklist.

The previous choice of setup paths obscured the effective register and
the route to a first sample. Chose a populated form and explicit review
over another wizard or a designer. Kept advanced choices collapsed.
Separate print jobs avoid mixing label and ticket media. After review,
restored the return path to first-loan setup and aligned the Tamil sample
article with the photo. Mobile stacks settings above the sample. The full
PDF remains necessary to check backs and cut placement. Desktop and mobile
completed the [tested journeys](../../implementation/standard-ticket-integration.md).
Owner timing and actual driver behaviour still need hands-on review.

## Loan ticket printing

The [offline comparison](../../product-review/printing/rokkad-ticket-printing-usability-review.html)
pairs the original assessment with P0 and P1 Chromium screens. Product Design
index, user-context preflight and audit were used for the follow-up. The earlier
ideate explorations informed the current-settings dashboard, guided setup and
advanced alignment path. The review rejected editable loan facts in setup and
extra headings or logos on preprinted stock. Keeping PDF previews on demand
avoids a render on every keystroke.

At 1280 x 820 the paper selector and sample now share the first viewport.
At 390 x 820 the setup page fell from 2,347 to 1,655 px. The first iteration
clipped the selected paper wording. Shorter labels now show the sheet count.
Mobile still needs scrolling for the sample. Changing register hides the
old sample until Show settings loads the chosen register. Rechecked the
loan document actions, artwork, guide suppression, cancellation and earlier
published pair restoration. Physical alignment and screen-reader acceptance
remain pending.

### P2 follow-up on 24 December

Applied the Product Design audit skill to the Chromium review and overlay
editor before and after changes at 1280 and 390 px. The [P2 walkthrough](../../product-review/printing/rokkad-ticket-printing-usability-review.html#p2)
shows both comparisons and fictional standard and Tamil output. Keeping
branding in a collapsed panel beside the paper choice avoids an extra
wizard step. A live link to Business Profile could change published tickets,
so each opted-in draft takes a snapshot. Preprinted forms require a separate
check because a static image prints even when a guide is suppressed.

The first pass selected an unavailable image for shops without a logo and
gave the offsets as much prominence as the source. The final phone check
showed upload selected and manual size and position collapsed. Frame labels
now have a darker background. Chromium confirmed fine movement, restoring
the saved position and focus transfer to X. Both viewports fit without
horizontal scrolling. The phone still requires vertical scrolling. For dense
layouts use the numeric controls and check both halves on paper. Physical
keyboard, screen reader and fluent-reader checks remain open.

### Consolidation assessment

The [six journeys and 14 annotated screens](../../product-review/printing/consolidation-assessment.html#owners)
use a fresh Chromium run and Product Design audit. Keep the effective
settings summary. Show compatible paper choices before review and explain
which faces are already printed. Restoring a saved design still requires
selecting its paper. Retain explicit selection when prior pairing is
uncertain. No application changes were made for this assessment.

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

## Additional counter review

The screenshots use synthetic data. For unchanged layouts the two captures check continuity, with record IDs and times allowed to differ.

|Task|Laptop before / after|Phone before / after|Review and decision|
|---|---|---|---|
|Open shop|[Before](evidence/dashboard-screensbefore-1366.png) / [After](evidence/dashboard-screensafter-1366.png)|[Before](evidence/dashboard-screensbefore-390.png) / [After](evidence/dashboard-screensafter-390.png)|Keep search and daily queues visible. Automatic full portfolio calculation would compete with counter lookups. Setup reminder is dismissible.|
|Identify debt|[Before](evidence/detail-screensbefore-1366.png) / [After](evidence/detail-screensafter-1366.png)|[Before](evidence/detail-screensbefore-390.png) / [After](evidence/detail-screensafter-390.png)|Original issue and remaining debt have different meanings. Label principal left and recorded interest and show the calculation convention near the quote.|
|Settle or retain|[Before](evidence/close-screensbefore-1366.png) / [After](evidence/close-screensafter-1366.png)|[Before](evidence/close-screensbefore-390.png) / [After](evidence/close-screensafter-390.png)|Keep separate dated quote, collection and release choices. The phone action area needs a physical keyboard and thumb test.|
|Place and count|[Before](evidence/vault-screensbefore-1366.png) / [After](evidence/vault-screensafter-1366.png)|[Before](evidence/vault-screensbefore-390.png) / [After](evidence/vault-screensafter-390.png)|Keep paid stock and no-location filters visible. Collapsing them would obscure custody exceptions. Check long ticket wrapping on devices.|
|Simulate prices|[Before](evidence/risk-screensbefore-1366.png) / [After](evidence/risk-screensafter-1366.png)|[Before](evidence/risk-screensbefore-390.png) / [After](evidence/risk-screensafter-390.png)|Keep Compare explicit. Six inputs fill a phone viewport and some long choices truncate on desktop. Avoid requests per keystroke and keep the scenario on return.|

For issuance the original scale fixture correctly showed the setup gate due to mixed chronology. After separating historical records, [desktop borrower search](evidence/practice-new.png) and [phone exposure](evidence/practice-newphone.png) showed the party code, register, suggested number and exposure. Keep exposure in the same page so staff can cross-check identity. These two images are different steps, not a height comparison. The signed payout review now describes the basis.

## Product Design ideation and critique

The three mobile explorations used the current synthetic phone screenshot, the existing teal Bootstrap language and the 390 by 844 target. They were design hypotheses, separate from observed browser evidence.

1. Keep the stacked ledger with visible collection and a separate unchecked return. Reject the fixed footer, which could cover controls on small screens.
2. A one-ticket queue would expose less at once but require repeated navigation. Reject its wording about returning money. The borrower hands money to the lender.
3. Exception filtering might help long lists. Defer it because editing or submitting hidden selected rows is risky. Reject any second money-return control. Preserve the named borrower's physical return decision.

Screen observations do not establish WCAG compliance. Test screen reader announcement order, focus, scanning, zoom and the on-screen keyboard during acceptance.

## Owner follow-up

The Product Design audit skill guided a second Chromium review at 1366 and
390 pixels using synthetic records. The earlier [phone review](evidence/bulk-after-reviewphone.png)
covers the settlement rows. The intake form had required exact numbers or
a trip to Loans. Keep search above manual entry and tuck the Excel format
under a disclosure. A separate picker page would interrupt list building.
The first phone pass clipped long choices. After wrapping the choices and
limiting the list height, both [phone](evidence/owner-select390.png) and
[desktop](evidence/owner-select1366.png) kept the selections readable.
Two loans selected by borrower retained separate pickup decisions.

On [Edit](evidence/owner-edit1366.png), remove the redundant Product field
and keep the add action beside the articles. [New rows](evidence/owner-added390.png)
can be removed before save. Keep later pledges separate to avoid implying
a second payout. Place [label printing](evidence/owner-label390.png) in
Actions to preserve space for routine loan tasks. Confirm physical output
with the owner's printer.

## Settlement completion

Product Design audit follow-up in the VS Code browser and synthetic Chromium.

1. [Review](evidence/settlement-review390.png) and save two tickets. The
   original completed form retained disabled rows, showed zero collected
   and placed success below the confirmation. A banner alone would leave
   the conflicting total. The owner screen was inspected privately.
2. [Partial save](evidence/settlement-partial390.png) shows only confirmed
   money and leaves the rejected ticket available. A simulated conflict
   and retry verified the count and total.
3. [Phone](evidence/settlement-saved390.png) and [desktop](evidence/settlement-saved1366.png)
   now lead with saved amounts and custody. The focused heading replaces
   the submission controls. Start new bulk settlement clears the selection.
   A separate pickup link retains paid tickets still held. The second pass
   corrected the currency symbol and remaining eligible count. Screen reader
   announcement order still needs manual verification.

## Bulk Settlement

The Product Design audit skill guided the follow-up on current owner workflows.

1. The [prior review](evidence/settlement-review390.png) required choosing a
   separate route before selecting loans. A payment-type selector at the
   top would preserve this extra decision.
2. Keep ticket search and interest review together. The [desktop](evidence/unified-03-bulk-review.png)
   and [phone](evidence/unified-03-bulk-phone.png) reviews show one optional
   checkbox next to the total. The first pass lacked the breakdown. Added
   principal, interest and fees. Keep reference and payer hidden until needed.
3. Confirming the [group](evidence/unified-04-saved-batch.png) retains
   one receipt per ticket. Chromium verified the handover guard, both
   receipts and starting again. The 390 px check covered layout only.
   Physical keyboard and screen reader testing remain open.
