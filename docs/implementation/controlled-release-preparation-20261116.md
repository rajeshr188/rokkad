---
status: held
owner: project
updated: 2026-11-16
tags: [release, ci, recovery, operations]
related: [../flows/development-to-production.md, release-workflow-rehearsal-20261116.md]
---


**Release held by owner direction (16 November).** The owner selects
[restoration of production loan behavior](../adr/2026-11-16-restore-production-loan-behavior.md).
Do not promote this candidate under the earlier 22:00 IST approval. Its artifact,
checks and approval record remain historical custody; a revised release requires
review of the restored source and fresh final-revision acceptance.
# Prepare the combined loan release

The owner selects combined review, required checks and integration before further
application simplification. The owner explicitly approves final deployment
**after closing on 16 November 2026, at or after 22:00 IST** (16:30 UTC).
Keep this authorization; do not request the same approval again.
The earlier overnight window has ended. No application
deployment, provider send or production financial write occurs in this preparation.

## Source and CI

[PR 48](https://github.com/rajeshr188/rokkad/pull/48) merges with an expected-head
guard and preserved history. Final head `b0f4a12fcfeccdba8514a6a9c57ae866a36db43b`
passes [all selected PR checks](https://github.com/rajeshr188/rokkad/actions/runs/43807047263):
eight database jobs, quality/selection and the aggregate result. Loan shards
report 1,162 + 1,096 + 1,008 = 3,266 tests. The eight database selections report
5,197 reported cases, including any skips; this is a summed count, not unique cases.
The documentation-only job is correctly skipped. No submitted reviews or inline
review threads are present at integration.

Merged main is `d1349fc852ca2ed0106969009e045489ffe93889`, tree
`4dfc54189a76627a7da41e492b15c1e788002c69`, identical to the accepted PR head.
The clean local main fast-forwards normally. Its
[automatic main run](https://github.com/rajeshr188/rokkad/actions/runs/43809511060)
passes all eight database jobs, quality/selection and the aggregate gate, finishing
at 05:42:35 UTC (11:12:35 IST). Exact-run acceptance is retained locally. Source
and artifact acceptance are complete; promotion is authorized in the window above.

The first PR revision passes pins/Ruff/Black but its lean quality job finds a
test-fixture SDK dependency. Reproduce with site packages disabled; explicit fake
SDK modules preserve failure-path assertions without adding dependencies or
weakening checks. All 94 operator cases then run successfully with one unavailable-
age skip, and exact discovery passes nine root-owned retention tests. Existing
concurrency cancels the superseded run. No blind rerun or new hosted CI job is
introduced. The separate real encrypted restore remains the crypto evidence.

## Exact local candidate

Build once outside production from merged main through `release_artifact.py`.
The source comes from `git archive`, with the committed Docker allowlist. Its
manifest/config/descriptor/ordered-layer bindings and actual Docker import pass.

| Binding | Value |
| --- | --- |
| Source | `d1349fc852ca2ed0106969009e045489ffe93889` |
| Platform | `linux/amd64` |
| Image config digest | `sha256:26bdff65bf2ab023886217076b3c6dd9b66d2a30b60e522b80cc29e87bebe1e8` |
| Local builder/loaded engine ID | `sha256:26bdff65bf2ab023886217076b3c6dd9b66d2a30b60e522b80cc29e87bebe1e8` |
| Archive SHA-256 | `4b040d25f843e36997ce5110d2f39fff924677e8ee0bbc294d69e302a2df51b9` |
| Archive bytes | `203473523` (194.05 MiB) |
| Image virtual bytes | `444164723` |
| Collected static manifest SHA-256 | `c330e30058118629116d86a1be080dfe0a23fc2dd4230c6ae43a321bf06854c2` |

The canonical archive/manifest remain under local
`TEMP/rokkad-combined-pr-review-20261116/artifacts/COMMIT_SHA/`. The image is tagged
`rokkad:release-d1349fc852ca2ed0106969009e045489ffe93889`. Retain this artifact;
do not rebuild it on the server or substitute a mutable tag for verification.
The server's target engine ID is established by its actual verified load; it is
not assumed equal to the local engine ID or config digest.

Local metadata compares 444,164,723 virtual bytes for this candidate with
525,201,594 for the retained deployed-source image `590239d22d9a`: about 15.4%
smaller. This measures image contents, not reclaimed host blocks or runtime RAM.
Keep rollback layers until their recovery hold can be retired safely.

Exact-image checks pass against synthetic data in a loopback-only tmpfs PostgreSQL
container: non-root UID 10001, restricted role, positive own-Workspace reads,
hidden foreign/no-context rows, DRAFT -> ACTIVE recording, idempotent retry,
eligible reversal to DRAFT and unchanged original event evidence. Authenticated
loan pages, login and version-correct JS assets return 200. Issued-ticket copying
after reversal preserves exact bytes; new draft issuance is refused. Owner-role
startup is rejected. All 64 installed package versions match the real recovery
rehearsal; their digest is
`5b539b71300afe962e18ec3c5b446d6563313dc025c7a8ceac93882b4736832e`.

The first local HTTP probe requests a nonexistent asset name. Its failed log is
retained separately; the corrected probe uses `/static/js/loan-entry.js` on the
same image/database. This is a probe correction, not a green first attempt or a
rebuilt image. After acceptance, the exact task-labeled database/web containers,
tmpfs data and four synthetic environment files are removed. Proof records and
the canonical candidate remain outside Git; ordinary developer data is untouched.

The [earlier encrypted independent restore and deployed-source rollback](release-workflow-rehearsal-20261116.md)
remain separate evidence: all 459 table/sequence entries match after restore.
The candidate's non-test image inputs equal that rehearsal source `892379d5`;
only the correction-test fixture differs inside the image allowlist. This is
source-equivalence evidence, not a new encrypted restore of production data or
proof of every possible old financial write.

## Complete deployed-to-candidate scope

Production still runs source `22bf77a2a74f19678ac2bfae3cb5eed896bbc922`, engine ID
`sha256:e4b32e6f2ee09405e2246b993b529171972d541fdbc3dc89b5e880a7f56f8368`.
The application release includes previously accepted PRs 46/47 as well as PR 48:

- Persisted-LTV immediate-recording and numeric-display fixes.
- Unified ordinary/original-details entry, collapsed optional tenure, removed
  obsolete mode cache/helpers and shared collateral conversion.
- Progressive earlier-receipt fields and separate lending/monitoring setup with
  paginated histories.
- Retired unused generic model Data tools while retaining supported transfer and
  Party workflows.
- Direct internal recording/renewal, native reversal to DRAFT, and preserved
  financial evidence, independent permissions and issued historical documents.

The deployed-to-candidate inventory has 269 changed paths, including documentation
and formatted tests. No migration file differs. Runtime package parity and the
whole current CI matrix cover the combined tree. An earlier merge does not prove
those application changes were deployed. Host receipt/backup/resize optimizations
already installed remain distinct from this pending application promotion.

## Preserve actual production bindings

Read-only preflight at 04:57 UTC passes: all three app readers use the old image
and same static binding, HTTPS returns 200, backup health is OK, restricted DB
role has no superuser/bypass privileges, 165 tables have forced RLS, and
37,550,292,992 bytes are free. Refresh immediately before promotion; this is not
post-release acceptance.

The 05:43:10 UTC refresh passes again with unchanged app start times/identities,
backup health OK, HTTPS 200, restricted role/165 forced-RLS tables and
37,540,536,320 free bytes. No production application or configuration change occurs.

A later read-only resource snapshot has 2,378,764,288 bytes (about 2.2 GiB)
available RAM; web uses 447.9 MiB and PostgreSQL 167.1 MiB at that instant.
Use a fresh observation before bounded staging; this snapshot is not daytime
capacity acceptance for a smaller server plan.

Preserve the stable deployment root, settings overlay and actual
`127.0.0.1:8001 -> 8000` web binding. Keep current monitor/report commands, app
user, limits and DB-connected network. The generic Compose template's host port
8000 is not a replacement for these reviewed live bindings. Current app readers
mount settings and static read-only, without a local media volume; retain their
R2 media behavior rather than create an empty media replacement.

The TLS proxy has an older separate static mount. Its on-disk adapted Caddy
configuration contains reverse proxies and no file-server handler. Verify public
candidate static bytes through the real route. Preserve the live database and
TLS proxy despite their rehearsal names; no proxy/database recreation or DNS/TLS
change is selected. Exact reader IDs, mounts/networks, timer states and five
operator-file hashes are retained privately as drift guards, without transferring
environment values or customer records.
The adapted `rokkad.com` application route targets `127.0.0.1:8001`; preserve the
separate legacy and certificate-challenge routes as well.

## Authorized promotion in the approved window

1. Confirm it is after closing and no earlier than 22:00 IST on 16 November.
   Recheck source/artifact acceptance, staging reserve, backup health, roles,
   readers, static bindings and current timer/service states. Abort unexplained
   drift, missing recovery resources or unexpected migrations.
2. Stage the selected archive and both matching release-tool files; verify the
   bytes, graph and actual target engine identity. Collect static once from that
   same image and verify its manifest/bytes with the effective production settings.
   Review the effective Compose change, allowing only the planned app image and
   release-static bindings. Preserve ports/settings/commands/network/limits and
   exact encrypted rollback configuration/image/source custody.
   Use the stable root's `releases/COMMIT_SHA/` directory and candidate static
   volume `rokkad_production_static_d1349fc852ca`; refuse unexpected existing
   contents instead of overwriting a hold. Retain the current reader static
   volume `rokkad-origination-candidate-static-20261113` for rollback.
3. During the selected window, pause admission and previously active app-writing
   timers, drain work and stop affected monitoring/report readers. Preserve exact
   prior timer/send states. Coordinate the existing lock and verify a fresh
   quiesced recovery point through the single backup pipeline. The maintenance
   admission gate must preserve certificate/legacy routes and leave the current
   web container running for backup metadata capture; stopping it first makes
   publication fail closed. Reopen admission only after release verification.
4. Check the owner-only migration plan. None is expected; review any unexpected
   plan before proceeding. Runtime processes retain restricted credentials and
   no migration-owner environment.
5. Recreate web/monitoring/reports against the verified candidate image/static
   identity. Verify startup/schema, public TLS/static bytes, authorized read-only
   owner/staff journeys, isolation and worker progress. Preserve DB/proxy services.
6. Retention acceptance is bound to the runtime image. Rebind it only after the
   candidate recovery evidence is accepted, preserving recipient/custody/policy
   fields and its exact old value for rollback. Verify a fresh post-switch backup;
   publication correctly refuses pre-restart snapshots for the new runtime.
7. Restore only previously active timers/send states. Verify backup completion,
   receipt/report/monitor progress and no new OOMs. Create no test loans, payments,
   official documents or provider sends in production.
8. Retain a sanitized deployment receipt, one tested compatible rollback bundle
   and protected release/key/history holds. Review exact obsolete copies only
   after observation and verified recovery coverage. No bulk cleanup or new
   historical archival batch is selected.

## Stop and recovery

Stop for identity/role/static drift, incompatible migrations, failed recovery
coverage, financial/isolation errors, broken HTTPS/static, stalled jobs or
unacceptable memory pressure. Before reopening writes, restore original app
image/static/Compose and runtime-bound acceptance, then recheck readers and timer
states. Keep the original image/static usable.

After customer writes resume, image rollback preserves the live database. Never
restore a pre-release database over later transactions. If compatibility is
uncertain, pause writes and use reviewed forward recovery. Preserve immutable
financial evidence and independent operator permissions throughout.

## Git and publication

The fully merged `work/pawn-simplification-batch-20261114` branch is retired
locally/remotely after zero-unique-history and checkout checks, with an atomic
expected-SHA guard on remote deletion. All commits remain in main. The clean
recovery checkout, historical/release refs and three stashes are retained.
Keep this preparation on local branch `work/controlled-release-preparation-20261116`
and batch publication of its scoped documentation checkpoint with the eventual
deployment receipt. Documentation-only follow-up uses the existing conservative
selector; no result-only app CI run is needed now. Final deployment is approved
after closing today, 16 November, from 22:00 IST. This recorded approval does not
install an automatic deployment trigger. Execution and verification need an active
agent session in that window, with fresh preflight/drift checks; no further
confirmation of the same approved release is required.

The freeze applies to this accepted commit/artifact. Local development can
continue on a separate follow-up task branch, preserving this release record;
new work is reviewed and published as its own batch without changing this artifact.
