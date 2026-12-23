---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Working at the counter

Use [browser usability audit](04-browser-usability-audit.md) for screenshots and [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md) for measured interactions. The same scale fixture at four CSS widths produced these document heights in pixels.

|Width|Home|25 loans|Loan detail|
|---:|---:|---:|---:|
|1366|933|5843|1473|
|1920|1170|5819|1473|
|768|1111|5850|1533|
|390|1143|7896|1842|

Compare the list at [390](evidence/scale-loans390.png), [768](evidence/scale-loans768.png) and [1920](evidence/scale-loans1920.png) pixels. No document overflow in those samples. Nested table scrolling still needs touch testing. Wider screens barely reduce list length. On a 768px-high laptop the list spans about 7.6 viewport heights. On a phone the first useful ticket can sit outside the initial view. Setup and batch controls can also displace the first editable row. Keep onboarding prominent only while required.

|Surface|Keep|Simplify or relocate|Check|
|---|---|---|---|
|Home and sidebar|Search, recent work and setup guidance|One Monitor entry with maturity, interest age and price risk named inside. Put settings and recovery under administration.|Ask owner to find overdue and unassessed independently.|
|Borrower and issue|Visible selected identity and article details|Place other debt beside the name. Group weights, purity, price date and valuation. Show optional detail on request.|Long names, similar borrowers, multiple articles, keyboard progression.|
|List and detail|Exact search and deep links|Compact aligned amounts on desktop, stacked identity and amount on mobile. Separate original, due today and paid-held. Keep receipt history beneath actions.|Return to the same position, zoom 200%, avoid clipped digits.|
|Pay, renew and collect|Review before irreversible steps|One primary action per state. Put allocation, concession and remaining debt together. Move discrepancy above confirmation.|Focus the first error, announce result, clear stale handover.|
|Batch and vault|Enter navigation, duplicate feedback|Keep ticket and amount visible during editing, show totals and unresolved rows near Save. Preserve operator and packet on scan feedback.|Tab and Shift+Tab, scanner Enter, late conflict, touch keyboard.|
|Reports and data|Preview, explicit generation and downloads|Group by business question. Keep date, scope, units, expiry and readiness beside the output.|Check printable margins, repeated headers and correct selected range.|

Use full ₹ values with Indian grouping, right-aligned tabular digits, explicit g and purity basis, dates with year and text alongside status colours. Prefer “Paid, awaiting pickup” to an unexplained active label and “Not assessed” to a reassuring zero. Keep financial and physical states separate. Test visible focus, keyboard order, target size, contrast, screen-reader error association and sticky controls at zoom. No accessibility certification or measured contrast claim. Avoid more cards, parallel menus and decorative charts. See [recommended user journeys](08-recommended-user-journeys.md).
