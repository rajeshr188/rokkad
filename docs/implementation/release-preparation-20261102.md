---
status: deployed
owner: project
updated: 2026-11-05
tags: [release, loans, cleanup, production, backup]
related: [../STATUS.md, project-cleanup-20261031.md, icons-color-mode-release-20261027.md]
---

# Integrated release preparation, 2 November

The owner authorizes integration of the completed closing baseline, project
cleanup and closed-source readability fix, alignment of local main and release-
candidate verification. Production deployment requires a later explicit approval.
The register-lending design and earlier origination experiments remain separate.

## Deployment completed, 5 November

The owner subsequently reviews the local application and explicitly approves the
concrete deployment/recovery/backup scope. The [deployment record](integrated-release-deployment-20261105.md)
confirms exact image/configuration recovery, coordinated cutover, canonical and
financial parity, public acceptance and both remotely verified operational
backups. The remaining-gates section below is the original 2 November preparation
checkpoint, now fulfilled; it is not a new approval request.

## Scope and source

- PR36: completed simple native interest evidence is saved atomically during full
  closing; preserve saved rules, retries and reversal boundaries. Merged 7881e17e.
- PR37: verified unused source/dependencies and documentation organization.
  Merged 5d027bca after retargeting; its merge tree equals the tested tree.
- PR38: show retained closed-loan amount, inline/normalized jewellery and source
  groups without promoting stored values to original principal or settlement cash.
  Review head ce1c552c59e864d2d160edebdf66135c340b2780, merged as
  34bb81e608c6dcf1a9b72f368776d1c4e1d46903. Its exact tree equals the reviewed head. Both embedded and compact closed-source formats remain.

There are no migration-file changes from deployed source ba2443cb. The actual
production runtime reports no pending migrations. No new RA rounding/valuation
rule, product conversion, reimport, financial correction or provider activation
is part of this release.

## Frozen local candidate

- Tag: rokkad:rc-20261102-ce1c552c
- Image: sha256:88906372cbe15ee8be24444cd9a93539e4f4b32476059220bde5dc5073a03c4b
- Labelled source: ce1c552c59e864d2d160edebdf66135c340b2780
- Packaged source: all 2,129 files match their committed SHA-256 values.
- All 63 surviving runtime pins match; django-mptt and django-js-asset are absent.
- Preserved image archive: 235,174,018 bytes; SHA-256
  5c77c71886e527fd6d1506de8190dadadbecb3a6642b5047835b97af775572c7.
  Reloading the archive reproduces the exact image ID. It contains application
  source/runtime packages, not production configuration or business data.

The candidate uses the ordinary Dockerfile from clean committed source. Its
standard allowlist excludes development/operator helpers previously carried by
source overlays. The scheduled-unit/helper inspection found no references to
those omitted /code/scripts paths. Host-installed helpers and their separate
configuration remain unchanged; this is not authority to remove them.

## Completed local acceptance

- 81 selected integration checks pass on the combined source.
- 141 closed/archive/owner-report/closing checks pass inside the exact image.
- Fresh isolated PostgreSQL migrations, schema drift, restricted runtime startup,
  owner-startup rejection with tenancy.E020 and static collection pass.
- Source binding, runtime dependency pins and pip consistency pass.
- Python quality, 719 current-document links and all 26 historical originals and
  reading copies pass at integration preparation.
- The closed-page source rendering passes at desktop, 390 and 320 pixels with
  expandable groups, no overflow and no browser errors. All requests are
  intercepted; unrelated external hyperscript is blocked in this offline check.

Local dummy configuration produces the expected email, debug-toolbar and HTTPS
warnings; these are not acceptance of production mail/TLS configuration. Tests
use only task-owned fictional databases. Overlapping counts are not added.
Full hosted CI passes at exact PR38 head ce1c552c (run 41415794915).

## Production capacity and backup recovery

The initial read-only check found 4.85 GiB free, below the existing 5 GiB
staging/backup stop, with CRITICAL backup health. Its latest local timestamp was
1 November and remote-completion evidence was 29 October. No staging or live
switch occurred below that floor.

The owner explicitly approves exactly eight inspected unused image removals in
call_51e189a8e6144f88ae68c8208f70f29a. Reference checks cover containers, current
and immediate rollback images and 12 scheduled-reader configuration/helper files.
Only those eight IDs are removed, without force or parent pruning. No containers,
volumes, media, source folders or backups are targeted. Free space rises to
9.11 GiB and live reader identities/restarts remain unchanged. The exact deletion
list and before/after proof are in the ignored cleanup receipts.

An attempted backup restart is rejected by automatic approval review because its
sensitive transfer/destination was not explicitly authorized. It does not run.
The owner then explicitly approves one fresh age-encrypted database/runtime-
configuration backup to the existing private R2 bucket rokkad-production-backups,
operational/v1/, with download/checksum verification, in
call_1cc2e75208b7412d87d6a2061446fe74. The unchanged existing service succeeds;
production-20261102T091700Z.dump is rehashed locally and its matching encrypted
remote-download receipt verifies. Health returns OK; no destination, encryption
recipient or retention policy is changed. This is not a new restore drill or
permission to overwrite production data. The existing routine retention runs
as configured. Free space after the backup is approximately 10.16 GiB.

## Host staging and identity binding

The verified application-only archive is copied to the existing host under its
private release directory. It contains no production database/configuration.
The imported host ID is
sha256:0556cb6cec012d669c5439fb9bde8eb54e4f932049b02a76f7e58803cb8f42ed,
while the local engine ID is 88906372cbe1. The initial strict ID assertion stops
staging. A separate comparison then proves identical full inspected runtime
configuration, architecture/OS, creation metadata and every filesystem-layer
digest. The host also verifies every one of the 2,129 packaged source hashes.
Both IDs, the verified archive hash and the identity-comparison proof are retained;
no image is rebuilt to hide the discrepancy.

The host image is frozen for subsequent production acceptance/promotion under
its actual ID above. Separate volume
rokkad-integration-static-20261102-ce1c552c59e8 contains its hashed static files.
Restricted read-only preflight reports no pending migrations. All three live
readers remain on the 27 October image 6e68a524941f, with their original start
identities and static bindings; no application switch or provider action occurs.

## Completed staged production acceptance

The exact host artifact passes 31 read-only loan screens across all three
workspaces, including H02892's retained amount/inline description while original
principal stays unknown. Fifteen financial samples, saved monitoring policies and
access/grace evidence match the existing application on a shared repeatable-read
snapshot. Provider calls are blocked; no financial action, session save, policy
change or production migration occurs. Actual live container identities, image
bindings, restart counts and start timestamps remain unchanged.

Candidate and rollback compose inputs validate. Prepared copies coordinate three
long-running readers, four scheduled mail readers and existing sender-image pins.
The installed files, sender policies/deadlines and recipient choices are unchanged.
No prepared input is installed. All operational wrappers unchanged by this source
release remain on the host; they are not copied from excluded image helper paths.

## Remaining release gates

1. Keep this release record and local main aligned; documentation does not change
   any of the candidate's 2,129 packaged source hashes.
2. Present the exact candidate and coordinated cutover/rollback plan for explicit
   deployment approval, including encrypted candidate/configuration preservation
   to the existing private releases/v1/ destination and normal pre/post operational
   backups to operational/v1/ before promotion.
3. Only after approval and recovery verification, coordinate web/monitoring/reports,
   scheduled mail and existing worker-image pins. Preserve recipient choices,
   expired windows and disabled customer/test gates. No database restore or
   financial repair is proposed; rollback uses the retained 6e68a524941f reader.

Detailed local receipts remain ignored under .tmp/integration-release-20261102/;
no production secrets, customer exports or dumps belong in this document.
