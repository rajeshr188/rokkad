---
status: reviewed-receive-only-released-sending-held
owner: project
updated: 2026-10-22
tags: [whatsapp, review, pilot, release]
related:
  - whatsapp-privacy-review-20261022.md
  - ../implementation/whatsapp-jcl-pilot-release-20261022.md
---

# PR 12 technical review

The owner requests agent-led technical review after publication of
[draft PR #12](https://github.com/rajeshr188/rokkad/pull/12). Review targets exact
head `d7f07e8c0f4caf7cc2868398e86a6df21fd12389`, based on main
`2339cc9a867f7fe9b2eedd951f44343bfdfc564d`. The local candidate is clean and
matches that published head. GitHub reports it mergeable, draft and unmerged.
That is the review checkpoint. The owner subsequently approves merge and the
receive-only rollout, which is now verified at `b043c27c`; see the
[release record](whatsapp-receive-only-release-20261022.md). Sending remains held.

## Result

No additional blocking defect is found in the reviewed changes. The code is
ready for a merge decision and a separately approved receive-only code/schema
rollout. This review does not authorize merge, production maintenance, retention
policy adoption, outbound activation or a real message.

The earlier CI-discovered cancellation race is fixed at the reviewed head:
cancellation takes the existing Company, Contact and Delivery locks, then rejects
an immutable committed removal before reading completion's journal/checkpoint
publication. Cancellable cases still require the authenticated prepared manifest.
The real-connection concurrency case and the deterministic partial-publication
regression both pass.

## Scope examined

- Enrollment form/service/view/template correspondence: revision-bound requests,
  stale refresh rejection, canonical owner authority, CSRF and account context.
- Privacy service, journal and operator command: exact manifest/lineage binding,
  scope freshness, cancellation/apply ordering, conservative restored enrollment,
  STOP/outbox export, idempotent replay and failures that keep messaging disabled.
- Migration 0005 and credential provisioning: forced RLS, registry coverage,
  narrow maintenance updates, immutable action/identity evidence, invoker
  authority, explicit search paths and populated downgrade protection. Runtime
  credentials receive no maintenance-role membership from this release.
- Dispatch, preview and receipt changes: removed details cannot send or be
  restored through enrollment; original source uniqueness, attempt/reservation
  evidence and late receipt correlation remain intact.
- Publication/recovery helper: bounded authenticated artifacts, conditional
  create-only uploads, readback, exclusive restore targets, private operator paths
  and independent latest-receipt custody. Publication remains attended.
- Build/CI changes, seven native pilot-flow tests and release instructions:
  approved two-parameter mapping, setup-only cohort, one attempt, INR 10 cap,
  unknown/rejected acceptance and disabled outbound controls.

Semantic comparison distinguishes application changes from formatter-only edits.
No Loans, payment, billing-access or borrower-notification logic changes in this
PR. Existing dashboard, printing and closing integration is retained.

## Verification used

[Exact-source CI](https://github.com/rajeshr188/rokkad/actions/runs/39738314982)
passes all eleven selected checks at the reviewed head. This includes 975
WhatsApp/portability cases and 3,137 Loans cases across three shards, plus
foundation/image, boundary, billing, rates, Python quality and the aggregate gate.
The deliberately skipped documentation-only job is not counted as a passed job.

The existing local acceptance records 42 passing privacy/pilot cases and nine
passing final-image cases, including both cancellation regressions and all seven
pilot cases. The final image's 2,067 packaged files match the clean reviewed
commit; outbound flags are false and its outbound token is absent. Local tests
use fictional databases and mocked provider IO. Existing green tests are not
rerun merely to repeat this review. No production or provider access is needed
for this technical review.

## Release limits

The first rollout must apply migration 0005 through the owner-only settings,
align runtime grants and keep all readers compatible. Preserve the current
sender binding, pairing and inbound credentials. Keep intent creation and
dispatch false and the outbound token absent. Do not confirm a setup request
during receive-only review: its immutable capture consumes that enrollment's
setup source. GET/status review remains safe.

Production journal/key/maintenance provisioning and truthful operational-policy
adoption remain separate from this code rollout. Further recovery drills are not
part of this review. Later activation still requires one explicit pilot day,
current tariff/provider checks, the agreed JCL/setup-only attempt/spend limits
and separate approval for the one send. Local tests and this review do not prove
real provider acceptance. Retain the privacy-aware rollback boundary in the
[release guide](../implementation/whatsapp-jcl-pilot-release-20261022.md).
