---
status: verified-locally-not-deployed
owner: project
updated: 2026-10-21
tags: [whatsapp, privacy, recovery, verification]
---

# Local WhatsApp personal-field removal and recovery implementation

The owner authorised local implementation and an isolated restore rehearsal after
the [design](../plans/platform-whatsapp-privacy-recovery-20261020.md). Production
deployment, outbound activation, real removal cases and public-policy adoption
remain on hold. No real customer/owner data is used for this verification.

## Implemented boundary

- Migration 0005 introduces database lineage, minimal immutable account withdrawal
  events and directly Workspace-owned PrivacyAction with forced RLS/registry coverage.
  Delivery gains an irreversible redaction timestamp. Populated privacy evidence
  blocks schema downgrade; compatible code recovery must preserve that evidence.
- Only separately held role rokkad_whatsapp_privacy can use the explicit removal
  transition. Runtime credentials cannot set/reset redaction, refill personal fields
  or forge action evidence. The maintenance role has column-level update grants;
  its Workspace ID grant permits row locking while a trigger rejects actual writes.
  Guard functions use a fixed trusted search path so temporary tables cannot
  impersonate approval evidence. Reverse migration checks enumerate explicit
  Workspace contexts rather than mistake forced-RLS hiding for an empty table.
  Provisioning is an explicit owner-only script, never part of app startup/migration.
- Read-only planning binds the case, operator, subject, exact Workspace/deliveries,
  identity fingerprints, graph snapshot, expiry and retained-evidence review date.
  Former-owner rows are assessed by recorded subject without granting successor
  access to them. A prepared encrypted decision precedes irreversible mutation.
- Removal clears Delivery recipient/name only. Source keys, consent identity,
  capture mode, attempts, provider outcomes, reservations and cost facts survive.
  Recipient hashes remain protected for late receipt matching.
  Source documents and reviewed publication text require separate assessment;
  this transition only removes the named Delivery snapshot fields. Claimed/unknown
  acceptance blocks removal. Python and database guards permanently reject new
  attempts against removed details, including after fresh enrollment.
- Account STOP/pause/disconnect events are recorded atomically with the existing
  state change. Immutable scoped ConsentEvent history supplies category-revision
  publication input. Export never restores affirmative consent. STOP does not wait
  for independent publication; global restored-enrollment invalidation protects
  the host-failure window before publication.
- Recovery verifies database lineage and the independent encrypted journal/latest
  checkpoint, requires inbound disabled and the outbound credential withheld,
  disconnects restored contacts, then replays prepared decisions idempotently.
  It never revives old sources, clears STOP or grants permission to send.
- Expired pending pairing hashes have a read-only preview and explicit cleanup
  as soon as the code has expired, allowing an eventual operator schedule to meet
  the proposed within-24-hours target. No automatic schedule is installed.

## Operator interface and custody

The management command is platform_whatsapp_privacy. Its explicit operations are
plan, initialize-journal, prepare, apply, cancel, export-withdrawals, replay and
expired-pairings. Plan and expired-pairings without --apply are read-only. The
plan can save a new protected manifest file and prints only its digest/counts.
Prepare/apply/cancel require the exact confirmed digest and an assertion that
the support case's requesting authority has been verified. These are operator
tools; no owner-facing delete button or web route is added.

Use ordinary runtime settings with the separate maintenance login for mutating
operations, never migration-owner settings. Both outbound flags must be off.
The command verifies the actual restricted non-owner database role, platform
operator and absence of an outer transaction. Secrets are file/environment inputs,
never command output. Provisioning requires owner-only migration settings and a
separately held DB_WHATSAPP_PRIVACY_PASSWORD; web/workers must not receive it.

The journal uses authenticated encryption with a separately held raw 32-byte key,
ordered entries and an authenticated latest-file checkpoint. Exclusive writer
locking, atomic replacements and readback fail closed on mismatch. A crash between
two file replacements requires operator reconciliation; no automatic repair hides
the mismatch. Recover the latest checkpoint independently: a matching older pair
alone cannot prove freshness. Merely specifying different local paths does not
establish independent custody. No production key/copy custody is provisioned here.

### Production custody preparation: 20 October

This continuation prepares the operator handover below. It does not lift the
release hold or provision a production key, maintenance login or storage
credential. Rajesh Rathod is the proposed custodian; support@rokkad.com is the
case contact, not a place to send recovery keys. The existing database-backup
key and token keep their original scope and must not be reused implicitly.

Concrete proposed destinations for release review are workstation staging under
%LOCALAPPDATA%/Rokkad/whatsapp-privacy (resolve and verify outside OneDrive first),
operator-only host secrets under /etc/rokkad-private/whatsapp-privacy and working
journal/checkpoint under /var/lib/rokkad/whatsapp-privacy. A dedicated private R2
bucket named rokkad-whatsapp-privacy is the proposed independent-copy destination;
availability, access scope and publication/readback remain unverified. These paths
and bucket are proposals, not existing or provisioned resources. The latest
checkpoint witness would also be saved in the owner's protected password-manager
record, separate from host/object-store recovery, after each verified publication.
No password manager is opened or changed by this preparation.

The maintained database-backup publisher captures the web container environment
and an explicit deployment-file list, rather than arbitrary /etc directories.
This source inspection supports keeping privacy secrets outside the web/runtime
configuration; recheck the actual deployed backup job and any other snapshots at
installation. Source inspection alone does not prove exclusion from all copies.

| Artifact | Prepared custody requirement | Acceptance still needed |
| --- | --- | --- |
| Journal encryption key | New cryptographically random raw 32-byte key, distinct from the database age identity, Meta token and database password. Workstation staging outside Git/OneDrive; access restricted to the current Windows user and SYSTEM. | Generate into a verified protected destination. Owner saves and reopens password-manager and encrypted offline copies; reconstruct each to exactly the same 32 bytes without printing them. |
| Maintenance database credential | Separate rokkad_whatsapp_privacy login, using the reviewed provisioning script after migration 0005. Operator-only configuration, absent from web/worker environments. | Release authorization, exact role/grant readback and separate credential custody. No production provisioning has run. |
| Encrypted journal and checkpoint | Single protected writer directory; journal.bin and checkpoint.json as distinct files, key held separately. Eventual Linux directory 0700 and files 0600. | Choose the real host/path and inspect backup inputs so the journal key and maintenance credential cannot enter ordinary database/runtime backups. No directory is installed. |
| Independent recovery copy | After each journal change, copy encrypted bytes and authenticated checkpoint to private off-server storage and download/read back both. Retain the prior verified pair until the successor is verified. | Review exact destination and narrowly scoped access. The existing backup bucket/token is not automatically approved for this purpose. No remote publisher or expiry rule is installed. |
| Latest-checkpoint witness | Latest authenticated checkpoint plus lineage, sequence, journal SHA-256 and publication time, in separately recoverable custody; advance after verified publication only. | Recover independently of the restored host/snapshot and compare with the downloaded pair. Two local paths, or an older matching remote pair alone, cannot prove freshness. |

Use the existing command interface, not ad-hoc SQL. After a current-source release
and maintenance role are authorised, initialize against the actual production
PrivacyIdentity lineage with --journal, --checkpoint and --key-file. Do not invent
a lineage from a local fixture, initialize against the current unmigrated
deployment, overwrite an existing pair or place a key value on a command line.
Record only non-secret custody references and verification times in operations.

Before real removal, export withdrawals for explicitly reviewed Workspace coverage,
prepare the exact reviewed manifest, then independently publish/read back its
prepared decision and advance the latest-checkpoint witness before apply. After
apply, publish/read back completion and update the witness again before reporting
the case complete. The command's local authenticated readback does not certify
remote custody; the operator must establish that gate. Unverified publication,
latest-witness recovery or either key copy leaves the case pending. STOP continues
to apply immediately even when publication fails.

For a low-volume pilot this is an attended procedure. Automated export, publication
monitoring and a maximum tolerated publication delay remain unresolved; manual
preparation is not continuous recovery coverage. Eventual acceptance needs a
replacement isolated host, independently recovered key/latest witness and downloaded
pair, with callbacks off and outbound token withheld. Re-run replay idempotency,
STOP and stale-enrollment checks before adopting a production retention process.
The earlier local rehearsal does not satisfy owner-custody/new-host acceptance.

### Local key preparation after the next continuation

The owner requested continuation after the custody/billing readiness review.
A distinct raw 32-byte journal key is now generated under the proposed Windows
LocalAppData custody directory, outside Git and OneDrive. The ordinary shell runs
as a sandbox identity; the actual owner Windows identity was verified separately
before generation. Both directory and key file have protected ACLs granting full
control only to that owner and SYSTEM. Creation refuses an existing destination
and any reparse-point ancestor. Exact-byte readback and an AES-GCM authenticated
encryption/decryption round trip pass without printing the key.

The owner initially reports both copies saved and checked, then immediately
clarifies that help is needed storing the recovery-key copies. Treat independent
key-copy custody as pending; the earlier response is not acceptance. The owner
chooses Google Drive when asked about available storage. Do not expose the key
in chat or automate a password manager. This does not establish
independent journal/latest-checkpoint recovery acceptance.
No production lineage is initialized or plaintext key uploaded,
role provisioned, bucket created or publication schedule installed. Protected
metadata and the provisioning script are retained privately under
.tmp/whatsapp-billing-readiness-20261020; the key itself is not in that directory.

The Google Drive connection identifies rajeshrathodh@gmail.com. A new Rokkad
Recovery folder is created at My Drive root; metadata readback reports shared=false
and only that account's owner permission. The later encrypted upload is verified
below. Folder creation does not grant anyone new access.

A local owner-run console helper is staged privately beside the task evidence.
It rechecks the owner identity/protected key ACL, uses the existing official age
v1.3.2 executable after matching its SHA-256 to the previously verified release
archive, and prompts for a passphrase directly through age's local console.
The passphrase is not an argument, saved input or chat message. A second prompt
decrypts into memory and requires an exact match to the original 32 bytes before
an encrypted .age upload copy and non-secret receipt can be staged. It preserves
existing files and refuses conflicting output/receipt bytes. The actual key never
enters the task folder; only verified encrypted bytes may do so.

Owner/ACL preflight and an actual interactive encrypt/decrypt round trip with a
fictional key pass. The owner subsequently reports Encrypted copy ready; the real
helper receipt confirms decrypt-to-original acceptance without saving a passphrase.
The staged 214-byte passphrase-encrypted file matches that receipt's SHA-256.
At 20:03 IST on 20 October, its Google Drive upload, exact target-parent/owner-only
permission readback and downloaded byte-for-byte/SHA-256 comparison pass. No
plaintext key or passphrase is uploaded or accessed by that readback. Separate
passphrase custody and the offline copy remain unconfirmed. User instructions
require keeping the recovery
passphrase separately, such as on safely stored paper, never beside the encrypted
Drive file. Google Drive is an online copy and does not satisfy the offline-copy
requirement. No existing backup identity is reused to wrap this key. Folder ID
and private local handover paths are retained in task evidence.

The owner reports no USB drive and asks for an alternative. A sealed paper
recovery card is proposed for this small key, generated/displayed only locally
and verified by reconstructing the original 32 bytes before acceptance. It must
contain recoverable key data, not just the Drive passphrase. Keep it physically
protected away from the computer; never place key contents in chat, task logs,
screenshots or a cloud print service. No paper card or new plaintext representation
is created by this recommendation. Another independently protected online copy
can add redundancy but does not become an offline copy. Storage-method selection,
actual preparation and owner custody/recovery verification were pending at that
proposal checkpoint; later paper-card acceptance is recorded below.

The owner subsequently selects the paper-card method. A local owner-run helper
and command-window launcher are prepared in the private task folder. Before key
access the helper requires an interactive console and the existing verified
owner/SYSTEM-only ACL preflight. It displays the original 32-byte key as eight
ordered groups of eight hexadecimal characters, with format HEX-32-v1 and a
short SHA-256 check. It writes no key text or card document. The owner must
handwrite the card, hide its visible display, then re-enter all groups through
hidden console prompts. Echo-input fallback is rejected.

Reconstruction must match the original key byte-for-byte and decrypt a fresh
authenticated probe successfully. Only after the owner types STORED to attest
sealed storage away from the computer does the helper save a non-secret receipt,
including the key's SHA-256 binding and verification time. Wrong/invalid groups,
noninteractive execution, an existing receipt or unconfirmed storage fail closed
without a new acceptance. Clearing the visible screen is not a secure wipe of
terminal history; the owner is instructed to close the terminal after success.

Eight fictional-key checks pass, covering reconstruction, format rejection,
wrong-key rejection, authenticated recovery, receipt contents, missing storage
confirmation, existing-receipt preservation and noninteractive rejection. Static
Python correctness checks pass. The real helper is not executed by the agent;
no real key/card text is read or displayed through tools. The launcher and helper
are ignored private operational files, not an application or production change.

The owner subsequently reports Paper card stored. The real receipt at 20:51 IST
on 20 October confirms eight handwritten groups reconstruct the original 32-byte
key, authenticated recovery passes and sealed storage away from the computer is
attested. A separate owner-identity/ACL preflight and in-memory SHA-256 comparison
bind that receipt to the current protected original key; no key value is printed,
saved or uploaded. Non-secret acceptance evidence is retained privately as
paper-card-accepted.json.

The selected key-copy arrangement is now accepted: protected workstation original,
verified passphrase-encrypted Google Drive copy and verified offline paper key
with owner-confirmed physical custody. Separate Drive-passphrase custody remains
unconfirmed, but the verified paper key supplies an independent recovery route
without that passphrase or Google access. This accepts key copies only. Production
lineage initialization, maintenance-role provisioning, independent encrypted
decision-journal/latest-checkpoint publication and new-host recovery acceptance
are still pending. No production change, policy adoption or messaging permission
follows from paper-card acceptance.

## Verification and remaining operational work

Verification uses a dedicated internal Docker network, fictional PostgreSQL 16
databases and a read-only source mount. A dummy environment file excludes normal
business/provider credentials. Tests mock provider IO. The complete WhatsApp run
passes **211 tests in 1229.856 seconds**, including the initial 25 privacy cases
and the existing enrollment, source, transport, callback, diagnostic and pilot
control regressions. Later guard/command refinements are covered by the focused
and final affected reruns below rather than claimed as a second full-suite pass.

All 29 focused privacy checks pass in 275.216 seconds. Four final affected cases
pass in 47.830 seconds after adding legacy STOP baselining and preserving receipt
conflicts in redacted history. These cover the existing receive-only deployment's
STOP markers without new outbox events, late conflicting receipts, publication
deduplication and immediate cleanup of expired codes without touching live codes.
The focused database is separate from the full regression database. Its cloned
pristine schema receives the candidate's exact refined guard functions; fresh
complete migration acceptance is independently established by the restore source.

An actual pg_dump/pg_restore rehearsal passes using two fictional Workspaces and a
snapshot predating STOP, ownership transfer, another-number pairing, category
withdrawal and payload removal. The journal/key/checkpoint are outside the database
snapshot. After restore, two eligible payloads are removed; a second replay removes
zero. Contacts are disconnected at a revision higher than the independent decision
journal, legacy sources remain capture-only, STOP is present and authenticated
preview links are absent. No provider request occurs. The original snapshot's
ownership is preserved: privacy replay does not invent missing ownership/business
transactions after the backup cutoff.

After fixing trusted function lookup, a further new restore target receives the
final guard definitions and passes the same replay/idempotency checks; its final
read-only verification also passes after the presentation refinement. Private
logs, the fictional dump, aggregate summaries and source hashes are retained under
.tmp/whatsapp-privacy-20261020. This is local technical acceptance, not production
key/copy custody, a new-host failover test or live-provider acceptance.

Maintained-source Ruff, sequential changed-file Black equivalence/stability,
tracked and new-file import boundaries, model/migration drift, current local
documentation links and whitespace checks pass. No dependency changes are needed.
The owner chose to hold deployment: no image is promoted, migration applied to a
business database, production role provisioned, policy published or message sent.
Any future release needs a fresh current-source image, reviewed owner-only 0005
migration and restricted web/worker credentials; the old pairing-fix image is not
a release candidate for this work.

The 30-day diagnostic target still requires an exact operational artifact inventory
and reviewed file removals; no broad recursive cleanup is implemented. Evidence
holds/review dates need human follow-up. Independent production custody, publication
monitoring/scheduling, backup exceptions, policy wording/adoption and a current-source
release remain separate work. A successful local rehearsal cannot certify any of
those operations or authorise JCL messages.

Both task-specific containers are stopped after acceptance. Their fictional
databases, snapshot and private evidence are retained; no volume, production
recovery artifact or unrelated container is removed. The working-tree candidate
is not committed, pushed or deployed by this request.

## Attended off-server publication prepared on 21 October

[The operator publisher](../../scripts/publish_whatsapp_privacy_journal.py) adds
`publish`, `verify` and `restore` without Django/database authority or provider IO.
It authenticates the local journal/checkpoint, conditionally creates immutable
encrypted objects, downloads both objects, checks their exact hashes/sizes and
authenticates the recovered journal. Conflicting objects are never overwritten.
Only a genuine missing-object response permits creation; access failures fail closed.
No mutable remote latest pointer, expiry, deletion, scheduler or web route is added.

Each publication produces a purpose-separated HMAC receipt binding bucket, lineage,
sequence and both object names/hashes/sizes. The operator must preserve the **latest
receipt independently**, with the case outcome, before mutation/completion gates.
The receipt contains linkable operational metadata and belongs in protected custody.
The tool cannot establish freshness from an operator-supplied old receipt: a valid
older pair and older receipt still verify. Do not fetch an arbitrary receipt from
the same failed host/object store and call it the independently known latest state.
Lost/uncertain latest custody requires case reconciliation with sending disabled.

Proposed production storage is a dedicated private R2 bucket
`rokkad-whatsapp-privacy`, with a new bucket-scoped credential held separately from
the ordinary database-backup credential. Neither bucket nor credential is created
by this preparation. Restrict the token to required object read/create operations
where supported; this tool never requests deletion. Actual R2 conditional-write
compatibility, access restrictions and remote recovery remain unverified.

The Linux CLI requires root and rejects shared/writable or symlinked parent paths,
nonregular input files and readable-by-others files. Provision root-owned 0700
directories separately, for example `/etc/rokkad-private/whatsapp-privacy` for
credentials/key and `/var/lib/rokkad-whatsapp-privacy` for journal/checkpoint/receipts.
All ancestor directories must be root-owned and not writable by other users.
The JSON config has exactly `bucket`, `endpoint`, `access_key_id`,
`secret_access_key`; endpoint is the account's R2 HTTPS endpoint. Use 0600 files,
distinct paths and the verified existing raw key, never an invented lineage or
new key replacing the accepted copies. Do not place these secrets in web/worker
environment files, image layers, ordinary backup packages or repository files.

After separately approved provisioning, the attended sequence is:

1. Initialize the actual production lineage/journal through the reviewed Django
   command with separate operator authority. This preparation initializes neither.
2. Export pending withdrawal decisions; publish the encrypted journal using
   `python scripts/publish_whatsapp_privacy_journal.py publish` with explicit
   `--config`, `--key-file`, `--journal`, `--checkpoint`, `--receipt` and `--lineage`.
   Choose a new receipt path for every publication. Protect and independently copy
   that receipt, then verify the independent copy and remote artifacts with `verify`.
3. For a removal case, prepare the exact reviewed scope, publish/readback and
   independently acknowledge the prepared-decision receipt **before apply**.
   After apply, publish/readback and independently acknowledge the completion
   receipt before reporting the case complete. These are attended operator gates;
   the database apply command does not enforce remote publication automatically.
4. If publication/custody fails, hold the case and sending. STOP still takes effect
   immediately in the database; export lag remains visible operational work.
   This version has no installed schedule or monitoring integration.
5. For recovery, obtain the latest receipt from independent custody and the key
   through a verified recovery route. Run `verify`, then `restore` to two absent
   target paths. Existing targets are refused; a partial disk failure leaves
   evidence requiring review. Follow the existing isolated database replay flow,
   invalidate restored enrollments and require fresh choices. Artifact restoration
   alone performs no database replay and grants no sending permission.

Twelve fictional fake-store tests pass on Windows and again inside the candidate
Linux image. They cover immutable-write races, corruption, denial, missing objects,
receipt/key/lineage substitution, bounds, stale-snapshot substitution and refusal
to replace existing evidence. A Linux root CLI round trip additionally verifies
publish/verify/fresh-target restore, 0600 output modes and non-root rejection.
Networking is disabled throughout; this is local filesystem/process isolation,
not an independent-host or real-cloud recovery acceptance. The real custody key
and production credentials are not used.
An actual default app-user container process also refuses the operator CLI before
opening any input. Django system checks and model/migration-drift checks pass
against only the retained fictional database on the isolated internal network;
that task database is stopped again afterward. Maintained/new-source import
boundaries, Ruff, sequential Black, 143 local documentation links and whitespace
checks pass. No schema migration or business-data mutation is performed by these
configuration/drift checks.

## Frozen local release candidate, 21 October

The staged image is `rokkad:whatsapp-privacy-staged-20261021`, image ID
`sha256:012dff8a71cdb0b86a801f79c232b6a30f50389cb460fae43c4928ffdc751896`.
Its 2,012 packaged source files match manifest SHA-256
`4257ee848d9b44b2aee9c7d7f284f3955ca0cf29d6abfb022d2a1a12d50ed60e`.
Revision label is `workingtree-4257ee848d9b44b2`, based on local Git
`2635d64211f8140cc3c032672093f9d1db99d72f`; it is explicitly an uncommitted
working-tree snapshot. The privacy source hashes match the earlier accepted
database/replay test artifacts; the full database suite is not claimed rerun.

Build uses the cached runtime image
`sha256:ed40df2bc0326e97c0bff5f1d3222cbc92d7ceca9be766b868707a980f0d7956`.
Requirements and lock contents match that image after normalizing line endings.
All `/code` content is replaced with the frozen allowlisted source; this is not an
overlay of a few files onto an old application release. No dependency install or
networked build step is used. The clean multi-stage build remains unverified for
this candidate; local source replacement does not establish fresh dependency or
current-production compatibility. The maintained Docker allowlist now also includes
both privacy operator scripts. No secrets, `.env`, key or private evidence are
included in the frozen application tree.

Private source manifest, build recipe, aggregate acceptance and logs remain under
`.tmp/whatsapp-release-20261021`. Promotion still requires a fresh read-only
production baseline, review/commit of the complete candidate, owner-only migration
0005, separately provisioned restricted maintenance authority, independent journal
custody/remote readback and an approved release/rollback procedure preserving any
privacy evidence. The earlier pairing-only release's zero-migration assumption
does not apply. Production migration, restart, provisioning, activation and sends
remain on hold; no real removal case or retention-policy adoption is performed.

## Current-main checkpoint: 22 October

The original remaining source is preserved at `2676f2af`, then reconciled with
current main in feature checkpoint `62fe8d24`. The review fixes cancellation/apply
ordering, verifies the complete 220-case WhatsApp suite and a fresh fictional
restore, and preserves earlier source/QA artifacts. See the
[review and acceptance record](whatsapp-privacy-review-20261022.md). GitHub
publication awaits explicit approval; migration 0005 and production/sending holds
remain. The 21 October frozen image above is historical, not this integration
candidate or production compatibility acceptance.
