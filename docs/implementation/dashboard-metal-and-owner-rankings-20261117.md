---
status: active
owner: project
updated: 2026-11-17
tags: [dashboard, reports, loans, ltv, usability]
related:
  - ../domain/pawn-loan-financial-read-models.md
  - ../STATUS.md
---

# Dashboard metal metrics and owner rankings

The Business dashboard now reports active ordinary loans by collateral metal. A
loan with one recorded metal belongs to that metal; a loan with multiple metals
belongs once to `Mixed metals`; a loan without items belongs to `Unspecified`.
This prevents duplicating a mixed loan's full debt under every metal.

Principal outstanding uses the canonical recorded balance fold. Collateral value
and LTV use only usable, current saved risk assessments. The displayed portfolio
LTV is weighted: aggregate economic exposure divided by aggregate eligible
collateral value. If any loan in a bucket has an unavailable balance or assessment,
the affected money or coverage metric stays unavailable rather than presenting a
partial amount as a complete total. Khata is outside this report.

The loan directory accepts only documented sort choices and applies the selected
order to the combined ordinary/source-record reference set before pagination. The
same filtered selector supplies full Excel exports, so screen and export order stay
aligned. Unknown loan dates sort after known dates.

The Operational reports screen adds a bounded owner ranking view. It shows the ten
highest and lowest borrowers by active-loan count and known principal owed, plus
the ten largest active loans by original principal, current principal, current
economic exposure, usable collateral value and current LTV. Unknown balances and
coverage are counted and disclosed, then omitted from money rankings rather than
treated as zero.
