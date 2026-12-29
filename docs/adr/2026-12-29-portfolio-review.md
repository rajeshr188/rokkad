---
status: proposed
owner: loans
updated: 2026-12-29
tags: [monitoring, reports, recovery]
---

# Live balances and observed exceptions

Use the [Phase 1A.1 acceptance record](../plans/phase-1a1.md) for the
release gate. The earlier scheduling experiment remains at 25873c99.

Accepted principal, interest and fees, contractual dates, custody, physical
verification, policy and quote revisions are the inputs. Keep the narrow
directory and simulation projection for whole-book reads. Compare it with
the detailed live calculation. Never add estimated payoff to accepted debt.
Keep historical and appraisal evidence in their own dated readers.

For an explicit pilot, scan the active book once in key order, in small
pages. Compare live DPD band, maturity and other flags, performance, action,
severity, policy, exposure and shortfall condition with the last observation.
Write through the existing locked writer on exceptions. An incomplete read
cannot close work. Recheck committed evidence under the same locks as daily
processing. A page read is only a screening decision. A change after the
read belongs to the next observation. Do not advance an assessment date
or create notification intent on a read.

Treat the move between full coverage and a positive shortfall as material.
Use the coverage calculation's exact deficit, since a stored LTV ratio can
round to one. Record the two observed conditions on the LTV band event.
If the band stays the same, record the crossing in one risk event. Neither
the size of an existing deficit nor an unavailable value proves a crossing.
Restored full coverage alone need not clear a policy breach.

Keep one initial assessment. Even a performing loan needs a prior policy
and condition to distinguish first observation from a later breach or
change of policy. The immutable event has a mandatory protected reference
to that row. Open alerts alone omit warning bands and previous policy.
Reuse the same row when the condition changes. New tables, deadline proofs
and an additional event store are unnecessary. Retain full refresh for
incompatible loans, failed assessments and existing notice evidence.
Keep today's evidence requirement for explicit communication review.
The date of the last recorded observation can legitimately be old.

The owner selected current-condition review within 15 minutes during normal
operation on 29 December 2026. Flag missed reviews. A scan taking longer
than 15 minutes completes with a nonzero command status. Detect missing
starts and late dispatch independently from completed scan receipts.
An outage or a move and reversal between observations can hide an
intermediate condition in either architecture. Retain quote,
payment and correction histories. They cannot establish every intervening
combination of custody, debt, policy and evidence. Never backdate a cure.
Measure worst-case repricing and restart delays separately before pilot.
After interruption repeat the scan, checking failures and skipped claims.
Preserve previous events, work identities and contact receipts.

Keep the daily command as the deployment default until acceptance. Replace
the unused quiet pilot, avoid importing the material deadline engine and
preserve the old release for rollback. No competing writers per Workspace.
Keep heavy generation on the restricted report command and encrypted backup
on its separate host timer. Neither may block risk review on a global lock.
Keep existing service limits until a whole-host rehearsal supports a change.
