---
status: implemented-locally
owner: project
updated: 2026-10-19
tags: [loans, ltv, implementation, testing]
---

# One-loan LTV exceptions

The owner approved the [exception decision](../adr/2026-10-19-loan-ltv-exceptions.md).
Implementation is isolated in `work/origination-ux-20261018`, alongside the
routine origination improvements in the owner-authorized local commit. Nothing is deployed.

The shared resolver keeps the actual standing policy and separately returns the
effective ratio. Draft commands enforce independent exception authority; forms
disable unauthorized changes while retaining saved proposals. Ordinary editors
can still prepare a loan for the authorized final approver. Quote requests
include only the exception inputs needed for calculation and retain their
non-mutating/CSRF/response-race behavior. Per-item base-policy hints are withheld
when a loan exception is entered so they cannot contradict the full breakdown.

Approval captures the exception inside its immutable economics, with a frozen authorizer identity/time claim alongside the approval actor. Combined review binds the complete resolved exception. Saved policy
and later partial release/headroom use the effective limit. Normal reviews omit
the new null fields from their old digest shape. No monitoring-policy amendment,
payment, principal increase or historical approval is inferred from an exception.

Additive fields have paired-value and active-edit database guards. The new
permission is available in existing role settings and defaults only to Owner.
Migration grants it to existing Owner profiles while preserving other roles.
Historical payout admission refuses a new exception and accepts a matching
genuine prior native approval only through its existing cutoff/evidence gates, and new identities cannot
silently copy it. Version-9 portability carries inputs and frozen evidence;
earlier published formats remain unchanged.

## Verification and release

Verification uses the separate fictional
`test_rokkad_ltv_exception_20261019` database:

- A broad run passed 389 actual regression cases across ordinary origination,
  numbering, paper/completed payouts, exact recovery, published older bundle
  profiles, contract corrections, role semantics and RLS. Its command contained
  one invalid historical test-module label, producing a discovery error; the
  corrected `test_earlier_payout` module passes in the final run below.
- The final 84-test focused/browser run passes, including exceptional-loan
  creation/approval/payout, separate delegation/revocation, ordinary disburser
  authority, signed-review changes, per-item limits without pooling, independent
  monitoring references, retained-collateral calculations, genuine historical
  proof, source/target round trip, active-field and frozen-authorizer guards
  under a restricted role, and downgrade refusal with retained evidence.
- Two further public-download/round-trip checks ensure a loan without photographs
  still selects servicing bundle 9 and the explicit older history exporter cannot
  discard its exception evidence.
- Desktop/tablet/phone browser checks cover normal entry/editing, exception
  input/review, automatic amounts/attention and disabled unauthorized controls,
  with no overflow, duplicate IDs or script errors. Fictional artifacts are in
  ignored `outputs/ltv-exception-20261019/` and the existing routine UX folder.
- The 29 JavaScript checks pass. Ruff, pinned Black API, application boundaries,
  documentation links, generated-file hygiene and all 22 preserved originals pass.
- Owner-only migration-settings reversal/upgrade and migration drift checks pass
  on the isolated test database. Migrations are orgs 0011, Loans 0095/0096 and
  data_portability 0033. The additive database default in 0096 keeps ordinary
  inserts from older writers valid during a coordinated upgrade; exception
  financial writes still require compatible readers.

The existing fictional loopback preview database was upgraded with the nullable
inputs, Owner grant, evidence guards and restore profile. Subscription state and
financial records remain unchanged. Four authenticated page checks plus ordinary
and 90% exception quote checks pass with real CSRF protection; re-reading the
fictional draft proves the quote saved no exception. No production data changed.
The original 8127 process is not restarted. The owner authorized the local commit
on 19 October; push and production rollout remain separate tasks. Source decisions
and logs are under the existing ignored
`.tmp/origination-ux-20261018/` folder.

Standalone partial release remains disabled. Existing retained-collateral
calculations (including release-and-renew preparation) read the accepted saved
limit. A renewal successor still resolves its own current lending setup; it does
not inherit an exception. This implementation enables no new release workflow.
