---
status: active
owner: project
updated: 2026-11-02
tags: [plans, active]
---

# Active work

## Current sequence

The owner authorizes completing integration and release-candidate verification:

1. Baseline PR36 and cleanup PR37 are merged after full hosted CI and exact-tree
   verification. Preserve the [cleanup acceptance](../implementation/project-cleanup-20261031.md).
2. Publish, verify and merge the bounded imported closed-loan display correction.
3. Align local main, freeze the integrated candidate and verify source, image,
   dependencies, migration/runtime compatibility and focused read-only journeys.
4. Present the concrete candidate for owner approval before deployment.

The register-lending setup/import-mapping review is paused and remains separate.
FW-032 c80b0d22, experiment ffa1c2e8 and preparation f881a6af stay preserved and
unmerged. No release step authorizes a production financial correction or send.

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
