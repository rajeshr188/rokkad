---
status: deployed-accepted
owner: project
updated: 2026-11-17
tags: [release, review, recovery, housekeeping]
related: [production-loan-restoration-20261116.md, setup-to-monitoring-simplification-assessment-20261116.md, ../flows/development-to-production.md]
---

# Close the retained application batch before further PawnLoan refactoring

The owner selects source/recovery custody review of the 96 unused local Rokkad
images, then review and closure of the existing application release. The
[custody receipt](local-image-custody-20261117.json) records all identities and the
eight exact local retirements. The other 88 stay held. Further historical-image
archival and deeper PawnLoan refactoring are outside this release checkpoint.

## Application scope

Use the existing `work/loan-lifecycle-followup-20261116` branch and checkout.
Review started from freshly fetched main `d1349fc8` on 17 November. The
application base is `8e5baa6b`, with the small retirement-route correction committed
as `9c1dc375`. The fictional preview on port 8003 binds 74 source snapshots to that
checkpoint while preserving its database and media.
Select the exact final commit through one combined PR; do not deploy the old
`d1349fc8` artifact using its superseded approval.

The batch restores production entry preferences, SIMPLE/EXTENDED approval and
disbursal, reversal-to-APPROVED, renewal, completed-paper evidence and document
eligibility. It retains the independent persisted-decimal LTV, compact display,
ticket contact autofit, payment/collateral and setup improvements. Business setup
owns one live summary; the dashboard keeps its dismissible reminder. Monthly-rate
changes use one reviewed writer with old-form/retry compatibility. New Workspaces
prepare one flexible bullet DRAFT, with principal part-payments and explicit
activation. Existing products, policies, financial values and history survive.

Source review confirms seven core financial service modules match production
`22bf77a2` by syntax tree: approval/lifecycle, disbursal, reversal, renewal,
workflow, recorded history and recorded collections. Sixteen independently
retained files match their preserved checkpoint bytes after line endings; three
ticket renderer/test files retain `2bc3e9af`. There are no migration-file changes
from production, nor dependency, workflow, deployment-template or release-parser
changes relative to main. This does not replace checking the actual production
migration plan immediately before promotion.

## Regression found and corrected before publication

Restoration inadvertently copied three slug Data tools wrappers that dynamically
imported removed generic importer/exporter handlers. The supported retirement
view and namespace routes were intact, so ordinary page review did not expose the
three broken aliases. The existing GET-alias regression test reproduces three
ImportErrors. Each wrapper now calls the existing retirement notice, preserving
authentication, Workspace scope, authorization, CSRF and refusal to inspect unsafe
request payloads. No generic data capability is restored.

All eight existing retirement tests pass after the correction, including old GET
and POST aliases, unchanged data, authorization, anonymous access and CSRF. The
exact disposable test database is removed after both runs; preview/dev data remain.
Static inspection resolves 350 internal import statements in changed runtime
modules without another missing local symbol. This is a bounded static check,
not proof of every dynamic import or complete runtime behavior.

The refreshed `9c1dc375` preview also passes the existing 29 desktop/mobile/
no-JavaScript checks with no page errors. Its 74 mounted snapshots match committed
source; it still uses the retained executable base, not a newly built artifact.

Recorded application acceptance remains the overlapping 788/308/480 selections
and 29 setup browser checks in [Status](../STATUS.md); these counts are not summed
and are not the full hosted matrix. Additional release review passes 39 JavaScript
interaction checks, pinned Ruff and Black over 70 changed Python files, supported
app boundaries, archive preservation and repository hygiene. The earlier Windows
formatter attempts are incomplete; acceptance uses the retained Linux image and
pinned local packages, one worker, read-only mounts and no network/download/build.

## Full-matrix caller corrections

PR 49 initially publishes `618fa8e0`. Workflow `44022034975` finds additional
foundation/boundary regressions outside the earlier selected suite. The shell
smoke fixtures still expect a second general checklist, and the end-to-end MVP
fixture still selects GOLD-BULLET after first-time setup now prepares GOLD-FLEXIBLE.
Update those fixtures to verify the selected single saved summary, lightweight
reminder, supported links and the complete flexible-product first-loan journey.
The real browser checks also catch the restored collateral link's old `Edit details`
label. Restore its retained translated `Correct details` label; do not weaken the
browser assertion or remove the action. No financial service is changed.

Correction `3676e837` passes all 35 local shell, MVP and native/imported browser
regressions in 128.021 seconds. The exact disposable test DB is removed; its
separate synthetic recovery baseline remains until rehearsal finishes. Pinned
Black checks all 71 changed Python files, and Ruff passes. Wait for all first-run
shards before one combined correction push; required checks must then accept the
new exact revision. Earlier green jobs are not acceptance of a changed head.

Future release selection must include the affected setup's real first-loan
caller and shell/browser contracts before publication, alongside the relevant
domain suites. The initial selected local suites did not cover these changed
callers. Do not relabel that coverage gap as a flaky CI run or relax its gates.

The completed first run also finds one outdated monitoring-warning copy assertion;
its other two loan shards, billing, Rates, portability and quality pass. Follow-up
`f5e98bd9` checks the current warning/review text and explicitly verifies that GET
preserves the exact saved policy and version count. All 17 portfolio regressions
pass locally in 22.716 seconds, and their disposable DB is removed. One combined
push updates the same PR to `f5e98bd95c5ccaceec3b3ef538f66d37211b4f86`;
workflow `44025378150` must accept that exact head. Status-only notes remain local
while it runs, avoiding another synchronization event for result documentation.
The fixed source is also prepared once as a candidate in parallel with CI, using
only `git archive` inputs and one canonical executable archive. This asserts no
CI or production acceptance. Any code change invalidates it; promotion still
requires exact-revision checks, integration/tree identity, artifact/static/recovery
acceptance and fresh maintenance approval. The synthetic baseline uses retained
production source `22bf77a2`, flexible-part-payment fixtures and its own static
assets. Its first newer-asset mismatch diagnostic is preserved, not counted as
an application failure or successful first attempt.

## Exact local artifact and recovery acceptance

Candidate source `f5e98bd95c5ccaceec3b3ef538f66d37211b4f86` builds once to config
`f035a70f4c78ef61ebb6f430353c5a5f260ecf6d5e2161e2a1f6f4497e916773`.
The canonical executable archive is 203,725,169 bytes, SHA-256
`fc5c8e8bebaa9a849cce89f502b3a249cce0b71b477d8cee5834c4106a075380`.
Removing only the newly built unused image and importing the verified archive
afresh proves recovery without relying on the builder's existing image. No
pre-existing image is removed and no second canonical executable archive is kept.

The exact image passes non-root/restricted startup, owner-role rejection,
no-context/cross-Workspace isolation and authenticated pages. Flexible-product
fixtures exercise approval, payout, same-token retry, reversal to APPROVED,
number retention and immutable original events. Encrypted synthetic transport,
owner-key decryption and independent native restore match all 459 table/sequence
fingerprints before additional probe writes. Retained production source `22bf77a2`
reads the new data without a database rewind. All 64 package versions match.

Issued ticket bytes remain identical after reversal to APPROVED; its fixed
rendering stays allowed under restored production behavior. A separate actual,
untouched DRAFT refuses ticket issuance. These are different assertions; do not
reuse the rejected DRAFT-after-reversal expectation. The first post-reversal
balance probe incorrectly expected outstanding principal after the synthetic
payout was reversed; its diagnostic remains, and the corrected zero-balance
expectation passes without an application change.

All 929 static files match the collected candidate tree
`7a57ec9643988947893737b5d9e8dfa757c0ec82d49f90969cdb3690a3a09b37`.
The 11,962,339-byte static archive has SHA-256
`65f1d25a9662f0d90a1e88e1c21cfd254571c39724c0e602ebb77c1bac96d781`.
Byte verification rejects the first empty daemon-side copy of the tmpfs static
mount. Exporting from inside a disposable collector returns the actual tree;
every file hash matches the earlier exact-image runtime. Preserve that initial
diagnostic. Standalone verification from only the two committed release tools
also passes, without a checkout, app settings or credentials.

After sealing aggregate proofs, the exact task-labelled tmpfs DB container and
ten hash-identified synthetic dumps/ciphertexts/temporary credentials are retired
(10,584,617 bytes). Keep small diagnostic/proof records and one canonical candidate
image/archive/static package under `%TEMP%/rokkad-release-review-20261117/`.
All 230 previously protected local images, ordinary dev/review data, other
containers, recovery checkout and real owner key survive. No R2 upload/expiry or
production change occurs during this local phase. CI/integration are accepted
below; fresh maintenance approval remains a separate gate.

## Production readiness and remaining release gates

Read-only inspection on 17 November confirms production source `22bf77a2` and
engine image `e4b32e6f2ee0`. Web, monitoring and report readers agree. Backup health
is OK; verified local HTTPS returns 200. The runtime database role has neither
superuser nor BYPASSRLS privileges, uses a read-only probe and sees 165 forced-RLS
tables. Initial free server space is about 34.9 GiB, above the 8 GiB reserve;
after candidate staging the repeated preflight passes with about 34.0 GiB free.

The installed host preflight is older than the current reviewed source. The
current read-only check ran through SSH stdin without installation or service
change. The accepted release tools/helper are now staged together and independent
target artifact verification passes. The host preflight itself verifies neither
a new artifact nor CI and
does not authorize deployment. Repeat time-sensitive checks at promotion.

PR 49 is merged as `5201b75756d6db62fd52f4ea931507801cebffdd`; its tree equals the
exact accepted artifact source `f5e98bd95c5ccaceec3b3ef538f66d37211b4f86`.
PR workflow `44025378150` and automatic main workflow `44028747657` both pass their
required result gates. The first failed run is retained evidence; no manual
rerun, skip marker or relaxed check is used. Source changes stop after the combined
correction push. Result documentation stays on the same task branch.

Nine allowlisted code/image/static/tool/proof files (215,851,860 bytes) are staged
over authenticated encrypted SSH at the stable root's `releases/<full-source>/`.
Every transfer hash matches. No customer data, credentials or owner key are
uploaded. Production verification returns engine ID
`e52c137086c25e3de8cbeed1eca20719e0e754e72584de7e37ab28e39c13488f`, bound to original
config `f035a70f4c78` and ordered layers. Use that verified engine binding.

One new unused volume `rokkad-release-f5e98bd95c5c-static` contains all 929 accepted
files. A non-root restricted read-only probe under actual `production_settings`
checks the static manifest and finds zero pending migrations. It verifies that
runtime aliases contain restricted credentials, and removes its transient `/run`
environment file. No migration is applied and no customer row is exported.

The staged production Compose preview changes exactly three image bindings and
the existing static-volume alias target. All other effective environment,
settings, network and service fields match the original. Its exact rollback copy
is preserved mode 600 on the server; the live file remains unchanged. Do not use
the generic template to add a local media volume: this host uses R2. The proxy's
legacy static mount initially looked like a consumer, but route inspection shows
no file-server handler, and verified HTTPS asset bytes match Django's web volume.
No proxy restart or TLS change is needed. Current reader IDs/start times are
unchanged after preparation; traffic still uses production source `22bf77a2`.

The owner explicitly approves this exact `f5e98bd9` promotion after 22:00 IST on
17 November (16:30 UTC), with a fresh backup and the verified rollback retained.
At approval capture it is still before that window; no promotion or automatic
scheduling occurs. Resume the agent in the approved window; the same scope does
not need another approval. Superseded `d1349fc8` remains held. Old rollback
anchors and the compatible recovery checkout remain protected. Review current
backup/timer/receipt-reader states, preserve a fresh recovery point and promote
all affected readers together. Record actual deployment acceptance separately.

Private logs, source manifests and guarded one-off operators remain in the dated
ignored task directories. Credentials, environments, media, database contents and
private archives are excluded from source publication. No extra branch, worktree,
discretionary hosted run or provider change is added. Production preparation
creates only the staged artifacts, verified unused image/static volume and
configuration preview/rollback records; it does not activate the new application.

## Deployment outcome

The owner subsequently moved the window forward and authorized immediate
promotion. Source `f5e98bd9` deployed at 09:08 UTC on 17 November and passed full
production acceptance at 09:14 UTC. No migration is applied. Exact image/static,
HTTPS, restricted RLS, zero pending migrations, pre/post remote backups, reader
restart/OOM state and restored timer outcomes pass. The known suppressed mail-health
bounce remains unchanged. See the [deployment record](integrated-release-deployment-20261117.md).
