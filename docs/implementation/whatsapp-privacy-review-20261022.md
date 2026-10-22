---
status: verified-locally-production-held
owner: project
updated: 2026-10-22
tags: [whatsapp, privacy, integration, preservation]
---

# WhatsApp privacy checkpoint and current-main review

The owner authorizes reviewing and checkpointing the remaining local WhatsApp
work, reconciling it with current main and establishing a clean maintained
checkout. This does not resume production deployment, privacy maintenance,
policy adoption or outbound sending. Earlier retention and pilot choices retain
their documented limits.

## Preserved source and integration

The root checkout's 24 original changed/new source and document files are saved
in a checksum-verified exact-byte archive under ignored
`.tmp/whatsapp-review-20261022`. Commit `2676f2af`, on
`work/whatsapp-privacy-checkpoint-20261022`, captures all 24 paths. The root tree
is clean. Original older review worktrees, template artifacts and private
key/recovery evidence remain intact.

Integration uses `work/whatsapp-privacy-review-20261022` from main `2339cc9a`,
which already includes the separately deployed dashboard, closing and printing
work. The earlier pairing/replay prerequisite from `c02f9a44` is included with
its reviewed app/template changes and relevant WhatsApp documentation. Existing
main registry entries and recovery guidance are retained; outdated shared Status
content from the source checkpoint does not replace current delivery records.
A separate clean `main` checkout is available at
`.worktrees/maintained-main-20261022`, advanced only by fast-forward.

The older original review sources are also captured without changing their
contents: 43 origination files at `a5a5f7e3` on
`preserve/origination-review-20261017-20261022`, and 29 closing files at
`bdd82d9f` on `preserve/closing-review-20261017-20261022`. Both trees are clean.
Their Git blobs match the original files after ordinary line-ending normalization;
independent archives retain the exact original bytes. No source branch, file or
document is removed or pushed. These are historical preservation checkpoints,
not new implementations to merge or deploy.

Retirement stays selective. Those two trees contain ignored QA logs, patches and
screenshots, so committing their source alone is insufficient authority to remove
the directories. The template designer's 12 output PDFs and eight DOCX/PDF
reference artifacts are retained for individual comparison. The old Girvi
checkout's seven deletions are left unchanged. No bulk cleanup or branch pruning
occurs during this review.

## Review and verification

The feature keeps platform-owner messaging separate from customer/Loans data.
Normal runtime still cannot redact deliveries. The distinct maintenance role,
column-limited transition, forced RLS, immutable action/source/capacity evidence
and permanent send blocks remain the existing accepted local design. Journal
publication is attended and requires independent latest-receipt custody; local
tests do not establish production publication or recovery readiness.

Review reproduces an application/cancellation race: a cancellation committed
after the initial journal read did not prevent removal. The new regression fails
against the original source. Application now rechecks cancellation after taking
its existing scope locks. Cancellation takes the same Company, Contact and
Delivery locks, rejects committed removal and requires an exact prepared scope.
It is idempotent. No journal wire format or schema change is needed for this fix.
Three restricted-role regressions pass, followed by a real two-connection test
which observes the cancellation blocked by the applying transaction and verifies
that no cancellation can be appended after removal commits.
Fresh verification uses only an isolated internal Docker network, new fictional
PostgreSQL databases, a read-only source mount and mocked provider IO. Production
credentials, customer databases, real journal keys and external object storage
are not accessed. The twelve fake-store publication/recovery tests pass on both
Windows and Linux. Integrated Django and static checks are in progress; earlier dated results
remain evidence rather than current-head acceptance.

Windows Black CLI subprocesses stall during this review. Only the verified
formatter processes and their workers are stopped; formatting checks use the
pinned Black library sequentially with the repository's Python 3.14/88-column
mode and AST equality verification. Existing producer,
backup and unrelated agent processes are untouched.

An attempted push of the preserved checkpoint is rejected by automatic approval
review because the owner approved local checkpoint/review but did not explicitly
approve exporting this privacy/recovery payload to GitHub. No push is performed
by this task. Finish the concrete local review before requesting approval for
the exact commits and existing private repository. No alternate transfer is used.

Migration `platform_whatsapp.0005_privacy_recovery` remains undeployed. Review
and commit do not provision the production maintenance role or initialize its
lineage/journal. Remote journal readback, independent latest-checkpoint custody,
new-host recovery, release/rollback and explicit activation acceptance remain
separate. No real removal request, public retention promise, provider send or
production restart follows from this checkpoint.

## Completed local verification: 22 October

The integrated feature is committed at `62fe8d24`. All **220 WhatsApp tests**
pass in 942.172 seconds, including the four new cancellation
regressions and the earlier pairing/replay prerequisite. The corrected full-suite
command uses the project's `--top-level-directory .`; the first invocation's
six relative-import errors were a discovery-wrapper error, not application
failures. Its diagnostic is retained separately.

All five tenant-registry/forced-RLS metadata checks pass. The original privacy
work omitted the registry tests' expected-count update; they now explicitly
include `PrivacyAction` and keep the global identity/outbox outside the owned
registry. The database metadata check covers all 159 registered tables.

The twelve fake-store publication tests pass separately on Windows and Linux.
Ruff, pinned sequential Black for 17 changed Python files, new-source import
checks, 16 CI-selection/hygiene cases, tracked import boundaries and repository
hygiene pass. Django system checks, migration drift and installed dependency
identity pass. The CI foundation suite now includes the twelve operator tests
under root with generated fixture keys and a fake store. No real object-store
configuration or provider credentials are used.

A fresh fictional rehearsal starts from the current isolated migrated schema,
takes a snapshot before withdrawals, ownership transfer and removal, then restores
it to a separate database. Two removals replay across two Workspaces, a second
replay makes zero removals, restored pairing is invalidated, STOP survives and
source identities remain intact. No provider requests or production changes
occur. All local proofs and original archives stay under the ignored dated task
directory; real key/custody evidence is not read or changed.

The root, maintained-main and historical preservation checkouts are clean.
The reviewed feature remains separate from main and production. GitHub push,
draft-PR creation and remote CI await explicit approval for the reviewed private
source/setup-documentation payload. The raw/historical checkpoints remain local.
No production migration, provisioning, retention adoption, restart or sending is
authorized by completing these checks.
