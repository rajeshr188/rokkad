---
status: released
owner: project
updated: 2026-10-18
tags: [loans, origination, numbering, release]
related: [approval-numbering-20261017.md, business-lending-terms-20261017.md, closing-navigation-review-20261017.md]
---

# Origination, numbering and navigation release

The owner authorized committing, pushing and releasing the reviewed local work.
The candidate includes Business lending terms and narrow amendments, independent
New loan entry preferences, permanent numbering at first approval, the bounded
paper reference simplification, one Releases navigation and searchable closing
loan/Party relationship selectors. Drafts cannot print loan tickets. Existing
issued numbers, frozen agreements and current monitoring rules remain intact.

Preserve unrelated WhatsApp work, dirty source checkouts and JSK WH02306. This
release does not authorize customer corrections, policy amendments, subscription
changes, outbound messages or provider activation.

## Compatibility and promotion gates

Loans 0093/0094 and data_portability 0032 require matching web, worker and scheduled
reader code. Profile-5 setup packages retain independent preferences; previous
published profiles retain their meanings. There is no loan/number backfill.

Require exact committed-source CI, migration rehearsal and restricted-role checks,
pre/post encrypted backups using the existing approved R2 job, exact application
recovery, separate static assets and read-only production acceptance. Pause writes
and scheduled readers for owner-only migrations and the coordinated switch.
Before reopening, verify existing identities, agreements, policies and financial
positions. An application-only rollback is unsafe after unnumbered drafts or
profile-5 receipts exist; recovery must retain the matching database/application
boundary and must never silently discard later business transactions.

## Evidence

The initial local broad snapshot ran 2,806 tests with failures. All 45 distinct
failing cases pass together on final-code reruns. Separate final checks pass 38
print/document tests and 12 page checks, 17 allocation/concurrency/migration tests,
and seven frozen export-contract tests. Earlier setup/navigation integrations and
their overlapping selections are recorded in the linked implementation notes.
The authenticated loopback review uses fictional data and restricted runtime
credentials; its database and scratch artifacts are excluded from the release.

Release source, exact CI, production preflight, recovery, backup, migration and
promotion results are recorded below.

The initial candidate is `ce1b14fe` (formatting baseline `80c2712b`). Its Linux
boundary suite found one stale sidebar assertion for Completed closures. The
follow-up checks one Releases destination and continued data-view authorization;
all five local preference/navigation tests pass. Formatting is separate again.

The schema-only production rehearsal identified a legacy ownership mismatch:
`public.portability_business_package_guard()` belongs to the bootstrap role,
whereas ordinary production migrations use `rokkad_prod_owner`. Promotion must
align this one invoker-security function with the existing migration owner and
verify that ownership alignment alone preserves its definition. Application
runtime authority is unchanged. The rehearsal uses schema and migration metadata
only, with zero customer rows, and checks upgrade/reverse/re-upgrade before release.

The exact-source `b8bad4dd` CI run completed 2,813 Loans tests with one stale
assertion: the owner preflight expected a composite foreign-key error when moving
a parent loan between Workspaces. Loans 0094 now rejects that move earlier through
the stronger parent-identity trigger. The assertion follows that guard; independent
adversarial tests still exercise the composite references. No application or
migration behavior was relaxed. That checkpoint required a new complete exact-source
run; the passing result is recorded below.

## Production acceptance (18 October, Asia/Kolkata)

Released source `4d291dba1a7f9a039909c2823f008f30f5b907e9`, image
`sha256:2749a74ac0c6f1f70caa7603b5bdf4b566f70ac712e3201e2407199c970ccb0c`. All seven [exact-source CI jobs](https://github.com/rajeshr188/rokkad/actions/runs/39058849960)
pass, including a clean complete 2,813-test Loans run. Eight local risk-evidence
guard tests also pass on a fresh matching schema. Earlier failed CI and local
reconciliation checkpoints above remain historical evidence, not release passes.

Three ordinary owner-only migrations applied: Loans 0093/0094 and data_portability
0032. The schema-only production rehearsal copied zero customer rows and passed
upgrade/reverse/re-upgrade, runtime startup, grants and model-drift checks. In
addition to aligning the legacy invoker-security function owner, the migration
owner received SELECT on the legacy bootstrap-owned business-package receipt table
for its downgrade guard. Runtime privileges and RLS bypass authority were not
widened; the existing owner role retains its pre-existing migration authority.

The production write pause lasted 250.299 seconds. Existing loan, agreement,
event, collateral, Party, numbering, policy, subscription and package-receipt rows
were compared by count/digest before and after migration and acceptance, entirely
on the server, and were unchanged. The new preference table was empty at reopen.
No financial correction, transaction, policy amendment or outbound message was
created by this release. JSK WH02306 and unrelated source work remain preserved.

Web and monitoring match all 1,977 runtime files; four scheduled readers share the
compatible image/static assets and all six timers resumed. Thirty restricted
read-only screens across three Workspaces, five public hashed assets, HTTPS,
startup and model/schema checks pass. Fifteen shared-snapshot financial/settlement/
policy/grace comparisons pass; individual records stayed on the host. Risk V13 and
servicing bundle 8 remain unchanged; independent preferences use setup/package 5.

The exact encrypted application image was downloaded, decrypted transiently with
the existing local recovery key, verified including OCI blob/index digests, and
reloaded on the same server. The private key stayed local; transient plaintext
was removed. Existing encrypted pre/post database/config backups to the approved
R2 destination passed download, retention and recovery-acceptance checks with
unchanged destination/policy. No production database restore was performed.

Before reopening, migration reversal was guarded by absence of nullable drafts,
preferences and profile-5 receipts. After reopening, retain compatible code/schema
for forward repair; never automatically downgrade or restore over later business
activity. The prior application image and recovery evidence remain retained.
See the [de-identified deployment proof](origination-numbering-release-20261017.deployment.json).
