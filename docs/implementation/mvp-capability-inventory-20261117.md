---
status: source-inventory-complete
owner: project
updated: 2026-11-17
tags: [mvp, inventory, loans, notify-v2, evidence]
related: [../plans/mvp-consolidation-20261117.md, mvp-consolidation-reassessment-20261117.md, ../plans/future-work.md]
---

# MVP capability inventory: source and retained evidence pass

## Scope and limits

This first Phase 1 pass uses current source, maintained documentation and retained
aggregate evidence. It does not query production, inspect customer identities or
amounts, mutate a database, call a provider or establish actual recent operator
use. `UNKNOWN_USAGE` therefore means inventory required, not dead code.

The current surface contains 804 Loans Python files, 173 service modules, 68
selector modules, 253 Loans test modules, 105 Loans migrations and 230 Loans URL
declarations. Notify v2 has 40 Python files and 12 URL declarations. These counts
measure review surface only.

## Classification

| Capability | Source/evidence finding | Current state | Next evidence |
| --- | --- | --- | --- |
| Pawn draft, approval and disbursal | Deployed production lifecycle; SIMPLE/EXTENDED, immutable snapshots, numbering and retries are current behavior. | `ORDINARY` | Preserve exact transition/authority acceptance. |
| Flexible partial-payment bullet | Selected new-Workspace product; existing other product bindings remain. | `ORDINARY` | Count linked loans/product versions before stopping other creation choices. |
| Lending rules and rate readiness | One writer is deployed; canonical register/date/metal guidance is preserved. The two setup selectors share one dated series-policy/rate helper; distinct appraisal, transaction, historical and saved-agreement consumers retain their own contracts. | `ORDINARY` | Preserve this boundary while simplifying the ordinary Pawn presentation. |
| Repayment, full settlement and custody return | Canonical event/obligation/custody services and ordinary UI exist. | `ORDINARY` | Preserve financial/custody/reversal tests. |
| Renewal | Full preview/write/reversal services and current production restoration contract. | `ORDINARY_SUPPORTED` | Aggregate recent/current renewal presence; no removal is proposed. |
| Monitoring and Loan health | Current risk snapshots, invalidation, worker scheduling and UI are maintained; launch-scale capacity remains unproven. | `ORDINARY_PROJECTION` | Count current/stale/error/unassessed and scheduled backlog without amounts. |
| Completed-paper recording and paper servicing | Current entry and servicing contracts preserve actual historical facts. | `SPECIALIST_SUPPORTED` | Count origin/recording profiles and active retained agreements. |
| Opening position and history import | Extensive models, writers, tests and recovery/export contracts exist; current customer records may depend on them. | `SPECIALIST_COMPATIBILITY` | Count stored imports by profile/state and recovery format. |
| Closed/archive admission and corrections | Retained evidence and ordinary closed readers depend on these paths. | `SPECIALIST_COMPATIBILITY` | Count stored archive/admission/correction rows and issued copies. |
| Auction and statutory notices | Guarded auction completion/reversal, notices, handover lists and statutory UI exist. Exact settlement is supported; shortfall/surplus remains limited. | `SPECIALIST_SUPPORTED` | Count auction states, notices, handovers and last activity. |
| FundingLoan/repledging | Complete create/activate/repay/return/reverse/close writers, models, tests and operator templates exist. The owner confirms it is intentionally not enabled in this MVP but is required for a later release. | `FUTURE_RELEASE_RETAINED_DISABLED` | No MVP inventory or retirement action; later activation requires separate release acceptance. |
| Khata | Models, writers, reports, dashboard/Party integration, documents, recovery and primary sidebar link exist. The owner explicitly selected leaving Khata as-is on 17 November. | `SPECIALIST_SUPPORTED_OWNER_RETAIN` | No MVP inventory or consolidation action; reopening requires a new owner decision. |
| Product variants beyond flexible bullet | Readers, obligations and frozen loan bindings are active compatibility contracts. New Workspace setup no longer prepares them routinely. | `COMPATIBILITY_STOP_CREATE_CANDIDATE` | Count active/draft versions and linked loans across all states/import/recovery profiles. |
| Advanced lending policy scopes/methods | Dated Workspace/licence/register policies and frozen snapshots are real. Routine need beyond current defaults is unknown. | `SPECIALIST_UNKNOWN_USAGE` | Count rows and linked/frozen methods by scope, never financial values. |
| Required loan documents | Ticket/release/receipt/statutory artifacts and issued hashes are current evidence. | `ORDINARY_AND_SPECIALIST` | Count issued kinds/schema/profile; preserve exact reprints. |
| Layout/print-profile authoring | Versioned compatibility and physical workflows exist; usage is not established by source. | `SPECIALIST_UNKNOWN_USAGE` | Count active assignments, issued references and last authoring activity. |
| Loans notice intent | Repayment/overdue/auction/risk/operational notice services create source-linked intent. | `ORDINARY_SUPPORTING` | Count intent kinds/statuses and linked jobs. |
| Notify v2 delivery kernel | Jobs, frozen recipients/content, attempts, artifacts, explicit batch dispatch and Loans delivery-time readiness are live code. | `SUPPORTED_UNKNOWN_USAGE` | Count jobs by channel/status, attempts/artifacts and last activity. |
| Notify generic domains/policies/batches | Generic Sales/Purchase/Inventory/Accounting/HR vocabulary and administration exceed demonstrated Loans needs. Batch UI is globally visible. | `STOP_CREATE_CANDIDATE_UNKNOWN_USAGE` | Count event types/templates/policies/batches with jobs before narrowing. |
| Notify SMS | Code/tests exist; FW-034 provider work is explicitly deferred. | `DISABLED_CANDIDATE` | Confirm zero jobs/provider acceptance before removing creation/UI. |
| Workspace customer WhatsApp | Configuration, controlled acceptance and webhook code exist; maintained status says customer dispatch remains closed and prior JCL attempts were rejected/consumed. | `CLOSED_COMPATIBILITY` | Count retained configuration/jobs/receipts; do not resend or reactivate. |
| Platform-owner WhatsApp | Separate control-plane enrollment/subscription/service system with deployed receipt reconciliation. | `SEPARATE_SUPPORTED_SYSTEM` | Exclude from Notify v2 retirement inference. |

## Source concentration findings

The presence of complete writers and tests prevents source-only deletion claims:
FundingLoan appears across 36 source files and seven test files; KhataAccount across
22 and eight; auction across 23 and six; renewal across 38 and seven; historical
imports across 39 and sixteen; document layouts across 45 and nineteen; risk
snapshots across 42 and twenty-five; NotificationJob across 23 and fourteen.

Conversely, complete implementation does not establish MVP priority or actual use.
Khata is the clearest example: it has primary navigation and dashboard integration,
but its maintained future-work record still says no production activation. Notify
generic domains and customer WhatsApp likewise have substantial code without
evidence of ordinary borrower delivery.

## Safe aggregate production inventory contract

The next pass may use only the established restricted/read-only path and must
return counts, enums/statuses and maximum activity dates. It must not return names,
loan numbers, phone/email, message bodies, amounts, collateral descriptions,
provider payloads, file paths or raw JSON evidence.

Required aggregate groups:

1. PawnLoan state, product code/version status, origin profile and event kinds.
2. Renewal, auction, release, import/admission/correction row counts and last dates.
3. Funding/repledging is excluded from this MVP inventory by owner decision; retain
   it disabled for a later release.
4. Khata is excluded from this inventory by owner decision; do not query it for
   MVP consolidation without renewed authority.
5. Policy rows by type/scope/method and product bindings, without values.
6. Document issues by kind/schema/profile and active layout/profile assignments.
7. Risk snapshot status, schedule/backlog counts and last successful assessment.
8. Loan notice kind/status and linked-job coverage.
9. Notify event/template/policy/batch/job counts by domain/channel/status, attempt
   and artifact counts, and maximum activity dates.
10. WhatsApp integration/run/result/receipt counts only, with no identifiers.

Any query needing broader authority or exposing a small cohort that could identify
a customer stops for review. Results become evidence for an owner decision; they
do not automatically change a capability classification.

## Current conclusion

The bounded prospective policy-caller consolidation is complete. No broad
Loans/Notify deletion is justified by the source pass. Next simplify the ordinary
Pawn presentation/read ownership; the production aggregate pass remains the next
inventory action once its exact read-only mechanism and output shape are reviewed.
