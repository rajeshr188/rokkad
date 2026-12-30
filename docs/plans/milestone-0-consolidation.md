---
status: active
owner: project
updated: 2026-12-30
tags: [consolidation, verification]
---

# Milestone 0 consolidation

## Parallel milestones

The owner approved parallel development and production readiness on
30 December 2026. Use a fresh clone of the rewritten main branch.
Keep original recovery references and inventory records private.

- **0A is complete.** PRs 97, 98 and 99 merged. The [verification record](../STATUS.md#phase-1-integrated-on-main---30-december-2026)
  identifies the full checked main SHA and the PR and post-merge runs.
  Use this code baseline for the next approved development step.
- **0B covers production.** Retain the [deferred checks](future-work.md#milestone-0-deferrals).
  No approved independent recovery set is available. Keep daily monitoring,
  the existing host size and the current pilot restrictions. Obtain separate
  operational acceptance and rollout approval.

## Development evidence

The local rehearsal confirmed 4,402 distinct Django tests across revisions,
including 3,339 Loans cases. Eighteen focused synthetic checks included seven
browser journeys. Those results do not certify any later revision. The
[hosted matrix](../../.github/workflows/workspace-checks.yml) passed on
the corrected proposal and the resulting main revision. The [Windows lab](../implementation/development-environment.md)
is limited to synthetic fixtures.

A copy of a mixed workspace must keep one Party identity, retain authorized
loan servicing and isolate Jewellery access. A Jewellery grant cannot imply
that Loans are disabled. Do not offer a Jewellery-only mode until an explicit
workspace setting hides and blocks every loan entry point without stranding
existing books. Verify real printers, labels, scanners and counter workflows
before rollout.

The [financial requirements](../implementation/finance-readiness.md) are
approved. Financial implementation and any deployment need separate approval.
Keep Cashbook and Accounting dependent on a reviewed common foundation.

## Migration and recovery gate

[Agreed terms](../adr/2026-12-28-legacy-repayment-terms.md) governs the
upgrade. 0143 freezes structure, amortisation, frequency, extra payment,
grace and version, preserving unknowns. **0144 is forward only.** Reject
inconsistent, missing or foreign sources. Preserve identifiers and linked
older profiles 1-5. Restore old native ZIPs to the matching application
and schema first. Pause imports, queues, workers and web writes. Verify
the encrypted checkpoint and matching private media. Use owner-only
migrations on an approved populated isolated copy. Compare terms, balances,
allocations, openings, reprints, manifests and RLS. Rebuild web and workers
together. Before new writes recover from the matched checkpoint if needed.
After writes require compatible forward recovery. Never downgrade in place.
