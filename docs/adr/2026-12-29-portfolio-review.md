---
status: accepted-local
owner: loans
updated: 2026-12-29
tags: [monitoring, reports, recovery]
---

# Live balances and observed exceptions

Use the [Phase 1A.1 acceptance record](../plans/phase-1a1.md) for the
release gate. The owner accepted periodic review as the implementation
direction on 29 December 2026. The existing production launcher remains
in effect until a separate pilot decision. The earlier scheduling
experiment remains at 25873c99.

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
processing. The [checked position](2026-12-29-reuse-reviewed-position.md)
can supply the calculation after its inputs pass this recheck. A change after the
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

### Minimum state and compatibility

The normal screen reads 11 named columns plus the implicit primary key
from the existing observation after filtering for scope, contract and
date. It also reads open alert kinds and severities. No extra projection,
cursor or next-check calculation is necessary. The following is the
field review of LoanRiskSnapshot, including the implicit key.

| Fields | Why they exist and what the pilot needs |
| --- | --- |
| id, workspace, loan | One protected event anchor per loan. The composite guards, unique key and forced RLS preserve the identity across updates and restore. The comparison selects loan_id and filters on workspace_id. |
| policy_identity, flags, days_past_due, performance_class, severity, action_hint | Previous policy, maturity and LTV warnings, DPD band, classification and action. risk_jobs compares all six. risk_transitions and risk_alerts retain the previous condition and the open work even when an alert does not express the full condition. |
| exposure, collateral_value, ltv_ratio | Three comparison inputs. Detect changed accepted debt, coverage becoming known or unknown and exact deficit sign. The rounded ratio alone cannot prove a shortfall. Saved compatibility reads and risk_valuation reuse require dated values. |
| status | Last comparison input. Exclude errors from normal screening and distinguish unavailable, stale and current support. |
| as_of_date, assessed_at, updated_at | Prevent future evidence and backdating, display the recorded observation and preserve the daily claim order. None is a heartbeat for an unchanged loan. |
| due, overdue, days_to_maturity, explanations | Duplicate live results for supported loans. Keep at publication for the existing V14 contract. benchmark_monitoring_load checks the due split, risk_portfolio totals overdue, monitoring_comparison checks the exact countdown and saved detail presents explanations. No requirement to recopy these on a quiet day. |
| source_provenance | The contract and next-effective evidence gate the pending query. assessment_evidence validates recorded versus projected money, blockers and coverage. risk_valuation checks the source key. Historical transaction and appraisal bases must remain attributable. The screen never hydrates this JSON. |
| assessment_fingerprint, input_fingerprint | Event identity, changes and confirmed notice evidence use the assessment fingerprint. The input digest records which source revision the writer examined. No production filter needs that stored digest for screening. Publication compares freshly computed sources on both sides of the lock. |
| error_message, failure_count, refresh_due_at | Explain failures and postpone repeated failed work. Successful midnight and evidence hints and the periodic repair of hints support the daily launcher. The pilot only consults the timestamp for ERROR backoff. |

Only the operating contract requires a complete first V14 publication.
The material decision needs previous conditions. The mandatory event FK
requires identity, not every financial field. Both the daily fallback
and saved consumers treat a successful V14 row as complete. Writing nulls
or a second format would silently change those guarantees or require
another reader path. Preserve the single writer and the original row.
This is a compatibility minimum, with no claim that every byte is
intrinsic to periodic review.

The review bypasses schedule repair and daily selection. It still uses
the existing freshness predicate to avoid work and to recheck a claim.
An applicable rate change must invalidate saved evidence transactionally
while current readers, notices and the publication lock depend on that
fence. A scan by itself cannot protect a reader between commit and scan.
After pilot acceptance, retire daily selection, successful due hints and
their repair together when the last daily scope moves. Keep failure retry,
source serialization and evidence expiry until every saved consumer is
accounted for. Preserve rollback by release and matched recovery material.

### Observation limits

The owner selected current-condition review within 15 minutes during normal
operation on 29 December 2026. Flag missed reviews. A scan taking longer
than 15 minutes completes with a nonzero command status. Detect missing
starts and late dispatch independently from completed scan receipts.
Use the existing [host health check](https://github.com/rajeshr188/rokkad/blob/9347344f0fc3db8d34f3e5ff2b5bde35cf5e01e9/docs/flows/platform-console.md#bounded-portfolio-review-rehearsal)
to compare timer and service state with a private persistent receipt.
The five-minute rehearsal cadence leaves ten minutes to finish ordinary
work, including startup. Recovery starts immediately. Exceptional delays
remain subject to measured host limits and owner agreement.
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
