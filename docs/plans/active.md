---
status: active
owner: project
updated: 2026-10-21
tags: [plans, active]
---

# Active work

## Completed repository cleanup

FW-024 is [completed](completed.md#fw-024-repository-hygiene-and-reviewed-retention-2026-10-17).
Exact revision `693031a7` passes all six CI groups, including 2,695 Loans tests.
Original documents and reviewed Git/source recovery are retained. Routine artifact
retention remains maintenance; the canonical-main transition is now completed as
recorded in [Status](../STATUS.md).

## Current sequence

The [21 October future-work review](future-work.md#current-review-21-october-2026)
supersedes the older origination integration sequence. Production `c1ae606e`
includes unified preparation/closing, indexed monitoring due work/retries and
owner reports with large monthly/summary background preparation. Maintained
`main` is the default; repository cleanup/main transition are complete.

The selected task, FW-023's read-only backup health check, is complete locally following the
space-related backup interruption and separately approved recovery. Its bounded
local implementation/tests and read-only host acceptance are recorded in
[the implementation](../implementation/backup-health-20261021.md). Wider storage
growth, operator installation/scheduling/alert routing and protected old restore
points remain operational follow-up. No unattended service is activated.

The closing picker/default is committed at `1dd4c014`, with the historical
handover correction already complete in production. Dashboard/performance
[PR #8](https://github.com/rajeshr188/rokkad/pull/8) and guided printing
[PR #5](https://github.com/rajeshr188/rokkad/pull/5) remain separate integration
and acceptance work. The printing physical gate, local WhatsApp privacy work,
provider acceptance and FW-025/FW-026 are not resumed by selecting the backup
check. [Status](../STATUS.md) owns subsequent source/release updates.

## Work that remains separate

The combined counter, represented-position, monitoring-hardening and loan-servicing
releases are [completed](completed.md) and [deployed](../implementation/counter-release-20261016.md).
Their prior detailed sequencing and acceptance limits remain in the
[archived active plan](../archive/context/2026-10-17/plans/active.md).

- JSK WH correction is [released](../implementation/jsk-wh-original-rate-release-20261017.md).
  Its [verification](../implementation/jsk-wh-interest-verification-20261016.md)
  and [cohort/evidence plan](jsk-wh-original-rate-correction-20261017.md) retain
  source/cash-history limits and the owner's hold-uncertain-balances decision.
  Repository work is not authority for a new correction or inferred receipt/refund.
- [FW-004 worker capacity](future-work.md#fw-004-launch-scale-loan-monitoring-capacity)
  retains measurement gates and the owner pause on large local runs.
- Platform-owner WhatsApp requires [PW-05 live acceptance](../implementation/platform-whatsapp-pilot-pw05.md).
- Subscription monetization follows its [rollout](subscription-monetization-rollout.md)
  and provider-acceptance gates.
- Identity verification, remaining statutory/print acceptance, source-specific
  correction gaps and launch-scale work remain in [future work](future-work.md).

[Status](../STATUS.md) owns current source/release identities. A historical local
implementation note does not override the current production release record or
confirm every physical/customer-source scenario.
