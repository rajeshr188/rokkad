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
