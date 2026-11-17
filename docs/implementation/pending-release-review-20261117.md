---
status: reviewed-local-publication-pending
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
Remote main was freshly fetched on 17 November and remains `d1349fc8`. The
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

## Production readiness and remaining release gates

Read-only inspection on 17 November confirms production source `22bf77a2` and
engine image `e4b32e6f2ee0`. Web, monitoring and report readers agree. Backup health
is OK; verified local HTTPS returns 200. The runtime database role has neither
superuser nor BYPASSRLS privileges, uses a read-only probe and sees 165 forced-RLS
tables. Free server space is about 34.9 GiB, above the 8 GiB preflight reserve.

The installed host preflight is older than the current reviewed source. The
current read-only check ran through SSH stdin without installation or service
change. Stage the accepted release tools and their helper together before target
artifact verification. This preflight verifies neither a new artifact nor CI and
does not authorize deployment. Repeat time-sensitive checks at promotion.

Finish the corrected preview review, publish one accepted final revision and run
its required checks. Merge only after exact-revision acceptance; a main push may
also trigger its configured checks. Build once outside production from the
accepted full commit; verify the archive, target config/layers, static binding and
recovery. Use a fresh maintenance window and deployment approval. Old rollback
anchors and the compatible recovery checkout remain protected. Review current
backup/timer/receipt-reader states, preserve a fresh recovery point and promote
all affected readers together. Record actual deployment acceptance separately.

Private logs, source manifests and guarded one-off operators remain in the dated
ignored task directories. Credentials, environments, media, database contents and
private archives are excluded from source publication. No extra branch, worktree,
hosted run, provider change or application deployment is created by local review.
