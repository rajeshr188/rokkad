---
status: accepted
owner: loans
updated: 2026-12-01
tags: [loans, monitoring, performance]
related: [2026-11-21-current-state-lending-architecture.md, 2026-10-16-monitoring-evidence-instant.md]
---

# Reuse usable calculated metal value across assessment dates

Rokkad targets a small single host. Saved assessments still refresh for
balance, maturity, overdue and alerts. Repeat assessment of an unchanged
pledge should be able to reuse its calculated value and valuation evidence.

Keep the reuse proof in the existing risk snapshot. It binds a successful,
positive calculated metal value to its Workspace, loan, licence, agreement
policy, effective monitoring policy and relevant rate and collateral sources.
Item identity, metal, weight, purity and custody are compared directly.
The feature applies to loans with accepted current balances and usable
calculated values without approved appraisal evidence. Older snapshots
acquire the proof through an ordinary refresh.

Recheck freshness against the new local date and reject reuse at a scheduled
evidence deadline. When a source changes or the proof is missing or
unreadable, recalculate through the existing selector. On a hit, apply
the current exposure to the saved collateral value and run ordinary risk
classification and alert transitions. Keep the existing per-loan concurrency
checks, midnight expiry and retry behavior.

The change requires no new tables, process or financial writes. It does
not decide whether monitoring will eventually run as a scheduled job on a
Nanode. Verify resource use for the full stack before moving production.
