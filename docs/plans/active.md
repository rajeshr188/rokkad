---
status: active
owner: project
updated: 2026-11-07
tags: [plans, active]
---

# Active work

## Current sequence

The only active feature work in this checkout is the [loan origination
simplification](loan-origination-simplification-20261105.md), on
`work/origination-simplification-20261105` from main `f5c09a1b`. Keep all
origination code and documentation changes in this worktree. The feature remains
unintegrated. Its common editor and purpose-switching state adapter already cover
the overlap between prospective and completed entry; keep their validation and
confirmation commands separate.

Focused post-refactor checks pass: 119 Django tests on a unique disposable local
database and 5 browser-controller tests. The rendered New loan, Edit draft and
completed-payout editor were reviewed at 1440px desktop and 390px phone widths;
all fit their viewports without horizontal overflow, and no UI change was needed.
Per the owner's direction, hosted CI was run after the workflow and
documentation cleanup. PR #40 run 42326157422 passed all required checks,
including all three Loans shards and portability. The PR remains draft and
unmerged for final integration review. Main's separate operational and release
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
