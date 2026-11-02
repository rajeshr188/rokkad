---
status: active
owner: project
updated: 2026-11-02
tags: [plans, active]
---

# Active work

## Current sequence

Code PRs36/37/38 are merged with full hosted CI. The root project is on clean
main and aligned with GitHub after code integration. The
[verified release candidate](../implementation/release-preparation-20261102.md)
passes source/image, dependencies, fresh-schema/runtime and staged restricted
read-only production acceptance. Approved targeted cleanup and an approved
fresh encrypted backup resolve the initial capacity/backup hold.

1. Obtain explicit deployment approval for the exact candidate, encrypted image/
   configuration preservation and normal pre/post operational backups.
2. After recovery verification, perform the coordinated code/static/reader switch,
   verify read-only journeys and preserve the current-image rollback path.
3. Record actual deployment and recovery/backup acceptance; no database restore,
   financial repair or provider activation is included.

The register-lending setup/import-mapping review remains paused and separate.
FW-032 c80b0d22, experiment ffa1c2e8 and preparation f881a6af stay preserved and
unmerged. No RA policy choice is applied by this release.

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
