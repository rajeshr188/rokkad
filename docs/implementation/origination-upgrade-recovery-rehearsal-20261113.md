---
status: rehearsed
owner: project
updated: 2026-11-13
tags: [release, recovery, migrations, origination]
related: [release-process-assessment-20261113.md, production-capacity-review-20261113.md, ../plans/lean-development-production-20261113.md]
---

# Origination upgrade and recovery rehearsal

**Later readiness checkpoint:** the initial source/archive below remains
preserved. Subsequent [release verification](release-readiness-20261113.md)
freezes recovery runtime `2964af5a` / `e88a1702536a`, proves its repeated
rehearsal and independent off-host image/static/configuration recovery, and
records actual real-backup restoration. Verification-only source `f6219ca0`
differs from that runtime source only in one test module and branch status;
its full hosted acceptance is tracked separately. These are recovery releases,
not feature branches to merge into main.

## Result and scope

The isolated synthetic upgrade and recovery rehearsal passed on PostgreSQL
16.15. It proves the two pending migrations' effects, a compatible application
fallback after new activity, and exact database recovery to the pre-upgrade
point. It does not approve production promotion, establish production restore
duration, or validate Nanode capacity.

Production was queried read-only through its restricted role for migration
records, schema metadata and Workspace workflow eligibility. Its image remains
`0556cb6cec01`; live container identity, start time and restart count were
unchanged. Four of six stored Workspace rows currently meet orgs 0014's
automatic-default rule. Exact IDs and existing values remain in the ignored
private scope receipt and must be checked again at cutover.

No customer dump was copied. The disposable PostgreSQL container had no host
port, used an internal Docker network, fictional credentials and synthetic data.
External payment, mail, WhatsApp and storage effects were blocked. The shared
development and local preview databases were untouched.

## Source and artifacts

| Purpose | Source | Local engine image identity |
| --- | --- | --- |
| Deployed-code baseline | `ce1c552c59e864d2d160edebdf66135c340b2780` | `88906372cbe15ee8be24444cd9a93539e4f4b32476059220bde5dc5073a03c4b` |
| Candidate | `22bf77a2a74f19678ac2bfae3cb5eed896bbc922` | `590239d22d9aad1bbffac27f0a97df82c4264580944a21cc513661cfdd6ec53a` |
| Compatible recovery | `653c93a415fd641ffeafbcb08ad980fc97e5d5d3` | `af765dcde11804d43fe3a26ad4ae477d27c92310328ec59e4e8fbaf5f08c9e21` |

The baseline's local engine ID differs from production's `0556cb6cec01` ID.
The existing source/runtime/filesystem binding is recorded in the
[previous preparation](release-preparation-20261102.md) and
[deployment](integrated-release-deployment-20261105.md); these identities are
not interchangeable archive hashes. The new candidate and recovery images were
built outside production from clean committed source with revision labels.

The recovery source is on local branch
`work/release-recovery-compatibility-20261113`, based on the deployed source, in
`.worktrees/release-recovery-20261113`. It backports removal of the profile
density feature and includes the same accounts 0004 / orgs 0014 migrations and
SIMPLE model default. Its remaining lending code is the deployed version. It
retains the earlier loan entry presentation and earlier completion flow; it does
not provide all of main's UI simplifications. It preserves migrated Workspace
choices instead of reversing them. This branch is a recovery release source,
not a feature branch to merge into main.

The two tested images are preserved together in an application-only archive:

- Local path: `.tmp/release-recovery-20261113/candidate-and-recovery-images.tar.gz`.
- Size: 431,807,297 bytes.
- SHA-256: `d9038c60384a9c6075da16fd428021ed2c522377307c8193d933201f49fd1b75`.
- All 31 digest-named archive members verify. Docker loading and the two image
  identities/revision labels verify.
- The archive contains no production secrets or customer data. It has not been
  published to the private off-host release store or staged on production.

## Baseline comparison

The synthetic baseline has the exact production migration set and PostgreSQL
version. Schema comparison covers 234 tables, 2,470 columns, 1,538 constraints,
1,364 indexes, 231 triggers, 165 RLS policies and 186 functions.

The raw catalogs are not byte-identical: 26 columns retain different historical
ordinal positions, and 32 constraints plus four index predicates deparse
constant varchar-array-to-text casts differently. Inspection and narrowly scoped
normalization establish equivalent definitions. Object names, all other column
attributes, operators and expressions are retained in the comparison. Table RLS
flags, policy expressions, triggers and function definitions match directly.
No production schema adjustment was made or inferred from these representations.

## Checks completed

| Synthetic workflow case | Before | Migration result |
| --- | --- | --- |
| Automatic separate default, no workflow audit | EXTENDED | SIMPLE; one new system audit |
| Audited no-change separate selection | EXTENDED | Preserved |
| Audited simple selection | SIMPLE | Preserved |
| Already-simple automatic default | SIMPLE | Preserved |
| Suspended Workspace with automatic separate default | EXTENDED | SIMPLE; one new system audit |
| Separate default with only an unrelated preference audit | EXTENDED | SIMPLE; one new system audit |
| Audited change from simple to separate | EXTENDED | Preserved |

The migration's historical limitation remains: an explicit no-change selection
that was never audited is indistinguishable from an automatic default.

The following integration checks passed using the actual application images:

- Upgrade changed only the expected four tables: profile field removal,
  Workspace workflow values, preference audits and migration records. All other
  230 table fingerprints were unchanged. Other profile/Workspace fields and
  prior preference audits were preserved. No loan payout was created by migration.
- The unmodified deployed-code image failed its profile query with PostgreSQL
  `42703` after upgrade, proving that image-only rollback is incompatible.
- The candidate and compatible recovery images passed restricted-role startup.
  A runtime connection using the database owner was rejected.
- Database RLS denied cross-Workspace reads, updates and inserts; a non-member
  browser request redirected to the Workspace selector. Attempted mutation of
  completed loan event evidence was rejected.
- Both entry paths, existing loan detail and account settings rendered under
  the restricted role. The compatible recovery image also opened the newly
  completed native loan.
- The candidate's real one-step command created one synthetic native approval
  and one payout. Replaying its submission returned the same loan without a
  second payout. Switching to the compatibility image preserved all subsequent
  Loans/Party/Rates/portability fingerprints, loan identity and photo bytes.
- Restoring the 2,093,518-byte custom-format baseline backup into another
  database reproduced every baseline table and sequence value, original density
  choices, workflows and audits; the original application then passed startup
  and scoped screen/access checks. The later native loan is intentionally absent
  from that earlier backup, demonstrating the post-write data-loss boundary.
- On a separate clone, reversing orgs 0014 left its workflow changes and audits
  in place. Reversing accounts 0004 recreated Guided values and did not recover
  the original Compact choice. Reverse migration is not exact recovery.
- Both new images passed dependency consistency and migration-state drift checks.
  Rerunning candidate migrations added no audit/payout or financial changes.

The migration command took 6.425 seconds, including container/application startup.
The synthetic baseline restore took 34.543 seconds. These are small-fixture
measurements, not a production maintenance or restore-time estimate.

Two early harness assertions were corrected to match intended behavior: denial
uses the explicit selector redirect, and a pre-release backup excludes later
loans. No application fix arose from these assertion corrections. Raw attempts
and final receipts remain under ignored `.tmp/release-recovery-20261113/`.

Documentation validation passed for 3,242 local links across 945 files, together
with scoped tracked-document whitespace checks. The full application suites and
hosted checks were not rerun as part of this bounded rehearsal.

After artifact verification, only this rehearsal's labeled database container,
data/media volumes and internal network were removed. Tested images, source
archives, the synthetic backup and receipts remain locally recoverable.

## Production decision and next work

The engineering recovery gate is satisfied for these two migrations. Keep the
live server at its present capacity while preparing the release. The remaining
production gates are:

1. Resolve available staging space and explain current OOM behavior through the
   exact cleanup/capacity slice; retain protected artifacts and backups.
2. Complete hosted release checks for the selected sources, including the new
   compatibility branch's historical presentation-check expectations. Main's
   recorded passing CI remains separate from this new branch's acceptance.
3. Preserve and independently recover the selected images, real configuration
   and static assets in the approved off-host custody; verify the current real
   backup and its recovery acceptance.
4. Prepare coordinated writer/timer drain, bounded migration locks, final
   pre-change backup, all reader bindings and acceptance criteria.

Before reopening customer writes, a failed release may use the final quiesced
backup and original image through the tested restore procedure. After writes
resume, use a tested compatible image with the current database/media or a
forward fix. Do not reverse business defaults or restore an earlier database
as an automatic rollback. The compatibility image's older entry presentation
must be disclosed in the concrete release proposal.

No production migration, write, cleanup, deployment, resize, push or merge was
performed. Main remains `22bf77a2`; pre-existing root documentation and other
worktrees remain preserved.
