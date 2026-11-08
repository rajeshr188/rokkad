---
status: active
owner: project
updated: 2026-11-07
tags: [plans, active]
---

# Active work

## Current sequence

The latest integrated loan-entry change is on main at `8aad3d19` (PR #41).
The active isolated follow-up is `work/form-submit-guard-20261108`, based on
that commit. It adds shared native/HTMX pending-request feedback, with explicit
opt-outs for downloads and the dedicated New loan draft controller. It does not
change financial commands or make server actions idempotent. The origination
worktree remains preserved separately; this cross-app guard is a distinct review.

The integrated [loan origination simplification](loan-origination-simplification-20261105.md)
is on main as `3ce25989`. The active [scoped entry-default visibility
slice](loan-entry-default-visibility-20261107.md) is on
`work/origination-entry-default-visibility-20261107` from that main head. Keep
origination code and documentation changes in this worktree. The New loan
payout-history path is being consolidated to one Workspace-wide default.
Ordinary entry has no per-loan path switch; license and register scopes remain
available for numbering and economic terms. The default remains separate from
actual approval and payment facts.

Focused post-refactor checks passed: 119 Django tests on a unique disposable local
database and 5 browser-controller tests. New loan, Edit draft and completed-payout
screens were reviewed at 1440px desktop and 390px phone widths. PR #40 is merged;
its latest exact-head hosted run 42329829079 passed all required checks, including
all three Loans shards and portability. Main's separate operational and release
records remain in the root checkout and are not copied into this feature branch.

The Workspace entry-path follow-up keeps the default in lending setup; the New
loan form no longer repeats it. Completed-payout entry uses a distinct heading,
with no per-loan switch. Lending setup (10 tests), routine entry (33 tests) and
origination review (13 tests) passed (56 total) before the latest
presentation-only change. Desktop live review of both Workspace routes and setup
controls was completed on the current worktree at
`127.0.0.1:8001` against the isolated test database.
The browser tab on `127.0.0.1:8000` still serves the older checkout. The shared
local database's `business_phone` schema gap remains untouched.

The register-lending setup/import-mapping review remains paused and separate.
FW-032 c80b0d22, experiment ffa1c2e8 and preparation f881a6af stay preserved and
unmerged. No RA policy choice is applied by this feature.

## New loan completion

The active origination increment adds one explicit New loan action for the simple
Workspace workflow: save, approve and record the actual payout in one transaction.
The payment date and an affirmative payment confirmation are required. Save draft
stays available, and the separate workflow remains a Workspace choice. Migration
0014 makes SIMPLE the default for new workspaces and updates existing workspaces
without an audit record for an owner workflow change; audited selections are kept.
See [workflow choice](../flows/loan-workflow-choice.md) and [Status](../STATUS.md).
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
