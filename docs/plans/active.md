---
status: active
owner: project
updated: 2026-11-07
tags: [plans, active]
---

# Active work

## Current sequence

The integrated [loan origination simplification](loan-origination-simplification-20261105.md)
is on main as `3ce25989`. The active [scoped entry-default visibility
slice](loan-entry-default-visibility-20261107.md) is on
`work/origination-entry-default-visibility-20261107` from that main head. Keep
origination code and documentation changes in this worktree. The scoped New loan
default already follows register, licence, then Workspace; this slice makes the
resolved route easier to see while keeping per-loan overrides optional and factual.

Focused post-refactor checks passed: 119 Django tests on a unique disposable local
database and 5 browser-controller tests. New loan, Edit draft and completed-payout
screens were reviewed at 1440px desktop and 390px phone widths. PR #40 is merged;
its latest exact-head hosted run 42329829079 passed all required checks, including
all three Loans shards and portability. Main's separate operational and release
records remain in the root checkout and are not copied into this feature branch.

The register-lending setup/import-mapping review remains paused and separate.
FW-032 c80b0d22, experiment ffa1c2e8 and preparation f881a6af stay preserved and
unmerged. No RA policy choice is applied by this feature.

## Work that remains separate

- New deployment requires candidate verification and explicit owner approval.
- JCL Workspace WhatsApp needs effective Meta authorization/review before any new,
  separately approved test. The 27-29 October window is expired; do not resend.
- [Billing](subscription-monetization-rollout.md) retains renewal/failure/settlement
  acceptance after its verified first payment and public monthly activation.
- [Identity usage](workspace-identity-usage.md) retains durable delivery, commercial,
  retention and production/paid-metering gates.
- D00062 correction, broader workflow adoption, Khata/regulatory/physical-print
  acceptance and monitoring capacity retain their existing scope and deferrals.
  Preserve the owner pause on large local load runs.

[Status](../STATUS.md) owns source/release distinctions. [Future work](future-work.md)
retains ideas and acceptance tasks; [completed work](completed.md) retains delivered
increments. Historical implementation is not proof of current production state.
