---
status: accepted-for-coordinated-staging
owner: operations
updated: 2026-11-13
tags: [release, recovery, origination, ci]
related: [origination-upgrade-recovery-rehearsal-20261113.md, production-oom-and-cleanup-assessment-20261113.md, ../plans/active.md]
---

# Origination release readiness and independent recovery

## Subsequent deployed release

The [completed cutover](origination-production-cutover-20261113.md) records the
owner's later explicit approval, verified derived/actual configuration custody,
both applied migrations, unchanged financial evidence and the live main release.
Production reopened at 20:00 IST; reader/timer, public static and recovery checks
pass. Current server size is unchanged, with disk/ongoing ordinary publication
warnings reported explicitly. The accepted readiness proof below remains immutable
historical evidence. Its earlier staging-only approval flag is not rewritten to
pretend it authorized the later switch.

## Accepted checkpoint

Readiness evidence is accepted for coordinated staging, not production switch
approval. Main candidate `22bf77a2` retains its passing full CI; frozen recovery
runtime `2964af5a` / `e88a1702536a` has complete hosted coverage through the
retained full run and its successful corrected-scenario follow-up. The original
full run remains failed for its obsolete UI-caption assertion; it is not relabelled.
All 3,196 Loans occurrences and the other application suites are covered.
Verification head `7f0721aa` changes only verification/status files relative to
the frozen runtime, with explicit Git-blob equivalence proof below.

Both images and their matching static assets, current approved configuration and
the real 11:00 UTC database snapshot pass independent recovery verification.
The acceptance record is stored/readback-verified in private release custody;
SHA-256 `f99b1720db04e26115994e92903cf657d45ead56360e60ae046167ff8216e730`.
Exact key/evidence are in
`.tmp/release-readiness-20261113/readiness-acceptance-publication.json` and
`readiness-acceptance.private.json`, with small root-only receipts on production.
No large transfer copy remains there. Production application/schema, live
service identities, captured configuration and server size remain unchanged.

## Scope and source

This follows the accepted inventory isolation and four-file local-copy expiry.
It verifies release/recovery sources, off-host custody, actual configuration and
a real database recovery. Production stays on `rokkad:rc-20261102-ce1c552c`,
image `0556cb6cec01`; main remains `22bf77a2`. No application switch, production
migration, resize or additional historical cleanup is included.

The separate compatible recovery branch is published as
`work/release-recovery-compatibility-20261113`. Its initial runtime compatibility
commit is `653c93a4`, based on deployed source `ce1c552c`. Follow-up `40ba6c12`
removes the obsolete `accounts.test_density` CI label and aligns appearance
acceptance with the removed preference. Run
[43418380882](https://github.com/rajeshr188/rokkad/actions/runs/43418380882)
found one boundary fixture that assumed the former EXTENDED model default.
Commit `2964af5a` takes main's existing one-line fixture setup: start EXTENDED,
attempt forbidden SIMPLE requests, then prove the saved value stays EXTENDED.
It does not weaken assertions or alter application/permission behavior.

The second full hosted run was
[43420268834](https://github.com/rajeshr188/rokkad/actions/runs/43420268834).
It passed non-Loans application jobs, but was cancelled after the complete
reference scan found two additional Loans UX tests calling the removed density
route. Those tests are being aligned with main's single-view and viewer-denial
checks before another hosted run. The frozen runtime remains `2964af5a` /
`e88a1702536a`; subsequent verification-only source must be bound explicitly by
proving its tree differs only in that test module and the branch status note.
Do not relabel the frozen image as built from the later verification source.
The first superseded same-branch run was cancelled by existing concurrency controls.
All 42 focused tests now pass against the frozen recovery image with the
corrected verification modules. Verification commit `f6219ca0` is published;
the final full run is
[43423577870](https://github.com/rajeshr188/rokkad/actions/runs/43423577870),
now complete with one obsolete caption assertion failure; every other job and
test passed. Its source tree differs from artifact source
`2964af5a` only in `apps/tenant_apps/loans/tests/test_origination_ux.py` and the
branch's `docs/STATUS.md`. All 3,441 other Git blobs and modes match, covering
application, templates, static files, migrations, build and dependencies. The
unchanged source-map SHA-256 is
`ce81c2e195287f01cde9e3eda74e6e0c52648169f4926fc03cdd29404fd1b70a`.
The frozen image keeps its truthful `2964af5a` source label; this validation-only
binding avoids rebuilding/retesting unchanged runtime content for a test fix.
Exact evidence: `.tmp/release-readiness-20261113/validation-source-binding.json`.

### Explicit hosted follow-up of the sole full-run failure

Full run `43423577870` discovered 3,196 Loans occurrences. Shard 2 ran 1,020 tests
with exactly one failure: `PawnDraftUiTests.test_staff_can_create_view_and_correct_a_draft_only`
expected the former universal "Review loan" caption. Under the intended SIMPLE
default, the authorized owner correctly receives "Review and disburse". The
maintained main test already removes that obsolete caption assertion. Recovery
verification commit `7f0721aa` takes exactly that one-line removal; every draft,
photograph, financial and permission assertion remains unchanged.

The full run remains recorded as **failed**. Its other 3,195 Loans occurrences
and the remaining application suites passed. A complete local run of the
affected scenario also passed against the frozen image. The explicitly targeted
hosted follow-up is
[43428919977](https://github.com/rajeshr188/rokkad/actions/runs/43428919977),
completed successfully at exact verification head `7f0721aa`. Its log confirms
one complete scenario executed and passed; dependency/quality, schema migration,
restricted startup and owner-rejection gates also passed. Acceptance combines the full-run evidence
with this entire corrected scenario; it must not call the original run green.

The recovery branch's manual-only `draft-review-caption` option runs that fixed
scenario with normal dependency, migration, runtime-role/startup and quality
gates, using a distinctly named targeted result. PRs, pushes and default manual
dispatch still select the complete eight-job matrix. The 13 existing selector
and full-class shard-allocation safeguards pass locally. This verification-only
workflow change is not integrated into main and introduces no product setting.

Compared with the frozen runtime source, final verification changes exactly two
test modules, this workflow and the branch status note. All 3,439 other Git
blobs/modes match; source-map SHA-256 is
`4ab9740f026d4de870f40965482d04154efdee1f2f89edc850c6d9242681d706`.
Compared with full-run source `f6219ca0`, the sole test-file difference is the
one-line obsolete caption assertion removal. No application, templates,
static assets, migrations, build or dependency change is hidden by this binding.
Proof: `.tmp/release-readiness-20261113/targeted-validation-source-binding.json`.
Main's separate recorded run `42451930545` passed all selected application suites;
it is not treated as acceptance of the new recovery source. No merge is intended
for this recovery-only branch. Existing root changes and other worktrees remain.

## Actual configuration and static recovery accepted

Automatic approval review initially rejected configuration export because it
includes runtime passwords/service tokens and explicit payload/destination
authorization was not established. No export ran at that rejection. A read-only
scope recorded 127 file paths and hashes, 25 units and 929 static assets. The
user then explicitly approved both this encrypted configuration transfer and
the selected encrypted all-Workspace database backup recovery.

The current configuration/static package is preserved in private
`rokkad-production-backups`, under `releases/v1/` for live image `0556cb6cec01`,
outside hourly expiry. It contains actual settings/compose/release and runtime
environment, systemd fragments/drop-ins, the inventory helper, other host
readers, their service tokens/bindings, Caddy configuration, database connection
support and existing static files. Dedicated backup credentials and the private
age identity are excluded. Live containers and source file hashes stayed stable
through capture.

- Encrypted bytes: 10,794,135.
- Cipher SHA-256: `65f794213f8678a4d50e3e58c72d70393a9c0a0784519188fbccdebfd832858b`.
- All 1,059 package members match after full remote readback, local download and
  decryption using the existing key. This includes all 929 static files.
- Plaintext configuration/archive bodies were handled in memory; no plaintext
  secret configuration was written into the repository. The private key never
  entered production.

Exact object/member/path hashes are in ignored
`.tmp/release-readiness-20261113/configuration-accepted.private.json`, with a
root-only host receipt under
`/var/lib/rokkad/operations/release-readiness-20261113/`.
This preserves the current configuration; it is not the yet-uninstalled
candidate configuration or a substitute for final coordinated reader bindings.
The approved 127-file set is a scoped configuration snapshot, not an exhaustive
host/provisioning backup. In particular, transitive backup-operator helpers and
new-host credential/bootstrap custody remain separate; the existing copies are
protected. No assertion of complete new-host recovery is made.

## Real database recovery accepted

The explicitly approved snapshot is 13 November 11:00 UTC (16:30 IST), retrieved
from its existing private `operational/v1/` object. This is a comparison to that
snapshot, not to a live database that may receive subsequent transactions.

- Cipher bytes: 268,732,664; SHA-256
  `39062e80bf1046494aa2e4daa32c28f34fc678fb8b4388d57536b132580f6978`.
- Custom-format dump bytes: 268,612,259; SHA-256
  `cb4a43dacf650c5e80c2399f0267585fccb02ae72778b774b942e906f0783153`.
- Remote and local ciphertext hashes, streamed decrypted dump hash, and the
  backup's configuration member hashes match their recorded manifest.
- Owner-only restore into a fresh local PostgreSQL container succeeded in
  133.860 seconds. All 234 table fingerprints, 2,046,039 rows and 225 sequences
  match the restored snapshot. Comparison including restore took 205.978 seconds
  on this local machine; it is not a production maintenance-window estimate.
- Snapshot COPY rows were reduced to counts and order-independent SHA-256
  sum/XOR fingerprints in streams. No customer rows were printed or exported
  as plaintext repository files.
- `rokkad_prod_runtime` is neither superuser nor BYPASSRLS. No-context Party
  reads hide rows; checks for all six Workspace contexts hide foreign rows.
- The Docker network was internal, with no published database port. Roles used
  fictional local passwords; production role passwords/privileges were not
  copied. Restored objects used the isolated owner through `--no-owner`.
- After success, only this task's labeled container, data volume and internal
  network were removed. Restored customer data no longer remains in that volume.

Private evidence is
`.tmp/release-readiness-20261113/actual-restore-accepted.private.json` and
`snapshot-fingerprints.private.json`; the encrypted source remains recoverable.
This is actual byte/logical restore and restricted-role read acceptance. The
synthetic image rehearsal separately covers upgrade, browser readers, immutable
event protection, real one-step completion/retry and post-write image fallback.
It does not claim customer-media download, new-host operational activation,
message delivery, billing or end-to-end failover acceptance.

## Backup service readback failure recovered

The final production check caught the regular 12:00 UTC job's failed remote
readback (`ResponseStreamingError`). Its local 271,371,977-byte dump, checksum
and catalogue remained valid; publication failure correctly prevented expiry.
This was separate from the already-accepted 11:00 snapshot restore above.

The unchanged scheduled backup service was retried at 12:19:11 UTC. It genuinely
completed its dump, encrypted remote-byte verification and normal configured
completion/retention cycle; the service returned success. The existing policy
expired two covered local copies and one ordinary remote point, while preserving
all uncovered history and release/orphan holds. No policy/configuration changed.

That retry initially left the failed 12:00 snapshot as one additional protected
uncovered point. A narrowly scoped retry of its publication then passed full
dump/catalogue, unchanged-configuration and encrypted remote-byte checks at
12:24:35 UTC. It did not rewrite either latest pointer or run expiry. The latest
accepted point remains 12:19:11 UTC; normal future retention can recognize the
12:00 point's newly verified coverage. The original 59 uncovered historical
points were not deleted or backfilled. The last applied retention report recorded
60 uncovered points before this one-point publication recovery.

At the 12:22:49 UTC acceptance check, backup health was `OK`, public HTTPS was
200, all five live service identities and 127 configuration file hashes were
unchanged, and web OOM kills remained 15. Free space was 9,803,378,688 bytes
(9.130 GiB); this task left no transfer file over 1 MiB on production.
The inventory timer remained active and unchanged. Private receipts retain the
original filtered failure, completed retry and recovered 12:00 publication.
Investigate bounded stream-read retries/operational alerting as a separate small
reliability change; no such code or monitoring rollout occurred here.
The next normal 13:00 UTC cycle also completed successfully. At 13:04:55 UTC,
latest local point was 13:00 and matching remote completion evidence was
13:01:40; health was OK, HTTPS 200, free space 9,790,427,136 bytes (9.118 GiB),
web OOM count 15, and all service/configuration checks still matched. This
settled the normal-cycle follow-up after the manual recovery.

## Final artifacts and remaining gates

Rebuilt recovery image `0eb8a81a4af8` for `40ba6c12` passed all 11 synthetic
rehearsal checks: seven workflow cases, equivalent deployed schema, 230 unchanged
tables, original-image rejection, exact pre-release restore, post-write native
payout/photo fallback and migration retry. Its image pair archive has SHA-256
`18ef8031c3742b20385ea18f1e31af9ef5f72bcf545dd8625c2215d49db67b69`.
That intermediate artifact is separate from final `2964af5a` acceptance.
Final exact-source recovery image `e88a1702536a`, source `2964af5a`, now passes
all 11 synthetic acceptance checks as well. Its pair with candidate
`590239d22d9a` is 431,806,346 bytes, archive SHA-256
`457c51106313e36b6afd8b0f0f60b1a7ffd61c7d72c72b03985ccbbff809631a`;
all 31 digest-named members and both loaded image identities verify locally.
Independent image custody now passes full remote readback, local decryption,
all 31 member hashes and both exact locally loaded identities. The encrypted
object's SHA-256 is
`b54dd378e409f4c77d557e4e2660b77dd3646820a4da2159cba9c0d6c0f2b1f5`.
Receipt: `.tmp/release-readiness-final-20261113/image-custody-accepted.private.json`.
Hosted coverage is accepted through the explicit full-run/corrected-scenario
combination described above;
do not promote the intermediate `40ba6c12` image on the strength of the later run.

Matching static sets were collected from each exact final image in disposable
local containers with networking disabled and no database access. Each contains
921 files. Both packages are frozen, preserved in encrypted private R2 release
custody, downloaded and locally decrypted; all member/file hashes match.
Candidate static archive SHA-256 is
`273cc9086371e377a1a133f441a8f27e6aca10b8107777515dda9664a1ed8ce8`;
recovery static archive SHA-256 is
`fa6ce1f0d11a97fe528a8aa985a841b46f628888eff8cc984133b36ae3579fb0`.
Production static volumes were unchanged. Receipt:
`.tmp/release-readiness-final-20261113/static-custody-accepted.private.json`.
An in-memory inspection of the approved configuration confirmed that its
`prod_r2` wrapper changes only default media storage and inherits the same
static backend used for these frozen sets; no secret body was printed or
written into the repository for this check.

The first verified image/configuration/backup transfer's five task-created server
copies were removed after full hashes, local acceptance and retained-object
checks; only audit receipts remain there. This restored free space to about
9.09 GiB before final image staging. The five final task-created image/static
transfer copies were also removed after independent acceptance, fresh hashes
and retained-object checks. Free space at that check was 8.88 GiB during normal
hourly backup activity. No historical recovery copy,
operational dump or Docker image/volume is part of this transfer cleanup.

## Coordinated switch preparation

The read-only reader inventory identifies five protected live services and 25
systemd service/timer definitions, including inactive historical one-shot units.
A unit's historical fragments can reference many old images; those references
are not its effective current binding. Resolve the effective command/helper and
preserve fragment hashes before preparing a change. Do not restart old deployment
one-shots or activate previously inactive customer senders.

| Reader or artifact | Next-slice preparation |
| --- | --- |
| Web, monitoring, reports | Bind the same selected immutable image, restricted runtime environment and correct static set; retain their existing commands and limits |
| Four platform-mail services | Freeze effective dispatch, feedback, recovery and health commands/drop-ins; preserve grants, claims, retry controls and current enabled state |
| WhatsApp setup/service/subscription/receipts | Inspect exact helper/binding pins and current enabled state; preserve tokens, reviewed grants, queues, receipts and disabled gates |
| Storage inventory | Keep actor 9, separate 512 MiB/0.5 CPU container and unchanged timer; it derives image/environment from live web, so recheck after the switch |
| Backup completion/acceptance | Keep existing policy/key and uncovered points; renew accepted runtime/configuration evidence without enabling expiry from an unaccepted image |
| PostgreSQL and Caddy | Protect the historical rehearsal-named live services/volume; plan temporary maintenance routing without treating either as retired |
| Candidate/recovery static sets | Use their own verified 921-file sets with matching images; retain current original static for pre-reopen database recovery |

Prepare a dry-run manifest and exact proposed file changes before asking for
application-switch approval. Stage/load verification must account for the known
local/server image-ID serialization difference by checking archive/configuration,
revision and filesystem/source identities; never silently substitute an image.
The maintenance sequence must stop new writes, drain in-flight requests/jobs and
pause relevant writers/timers before the final quiesced backup. Do not kill an
unknown-outcome provider action and call it drained. Verify restricted readers,
bounded owner-only migration settings, lock/statement timeouts, expected schema
and four-of-six eligibility scope again immediately before migration. Migration
does not create payouts. Preserve audited choices and existing financial rows.

Hosted coverage and independent image recovery are accepted. Before proposing
a production switch, freeze the candidate and compatible
recovery bindings for every long-running/scheduled reader and static assets,
prepare writer/timer drain, bounded owner migration/locks, a final quiesced
backup, smoke tests and a deliberate reopen/recovery decision. Recheck eligible
Workspace defaults immediately before cutover. Keep the current server size.
Before writes reopen a failed switch can restore the final quiesced backup;
after new activity use the compatible image or a forward fix with the current
database/media. Reversing migrations or restoring an earlier backup is not an
automatic post-write rollback.
