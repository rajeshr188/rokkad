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
