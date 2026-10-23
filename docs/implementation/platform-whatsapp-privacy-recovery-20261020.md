---
status: production-operator-custody-accepted-real-removal-held
owner: project
updated: 2026-10-22
tags: [whatsapp, privacy, recovery, verification]
---

# WhatsApp personal-field removal and recovery implementation

The code and migration 0005 are deployed on 22 October. The owner subsequently
approves production operator installation and the attended pilot procedure. The
separate restricted maintenance role, root-only accepted key/bucket configuration,
actual lineage journal sequence 1 and independently downloaded/authenticated
owner-only Drive latest receipt are installed and verified. No real removal case,
automatic publication schedule or public deletion promise is activated. The one
outgoing setup pilot is accepted by Meta's API but fails delivery with 131042;
general sending remains off. See the [actual pilot/custody record](whatsapp-jcl-live-pilot-20261022.md)
and [code release](whatsapp-receive-only-release-20261022.md). Earlier held statements
below are the dated preparation history, not current absence of operator custody.

The owner originally authorised local implementation and an isolated restore
rehearsal after the [design](../plans/platform-whatsapp-privacy-recovery-20261020.md).
The original verification below uses fictional fixtures, not real customer/owner
data; later storage and release checkpoints have their own explicit scopes.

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

## Independent storage continuation, 22 October

Local checkout is now checkpoint `2676f2afeda960e469e94ec6895d103611478693`
(`chore: checkpoint WhatsApp privacy and recovery work`). All 2,012 packaged
application source hashes still match the staged image manifest; no source/image
rebuild is required merely for this local checkpoint. This readback does not
establish push/CI, production-baseline compatibility or deployment approval.

The owner authorizes continuing independent storage setup and encrypted recovery
verification. Deployment, production journal initialization and outbound activation
remain separate from this storage work. Browser control cannot start: both the
browser-control entry point and installed computer-use runtime return
`failed to start Node runtime: The system cannot find the path specified. (os error 3)`.
Resetting the JavaScript session and retrying produces the same error. No Cloudflare
page is inspected and no bucket, token or uploaded artifact is created in this
continuation. The storage design above remains proposed, not provisioned.

The next attended storage procedure is ready for review:

1. Re-establish browser control and verify the intended Cloudflare account. Inspect
   whether the dedicated bucket already exists before creating anything. Keep
   public URLs/custom domains disabled and verify the actual privacy/access settings.
2. Prepare a credential restricted to `rokkad-whatsapp-privacy`, separately from
   database-backup credentials. Review the provider's exact permissions, expiry
   and any bundled deletion authority before the final credential-creation action.
   Do not claim that the publisher's lack of delete calls removes a token's wider
   provider-granted rights. Keep credentials in protected operator storage, never
   chat, documentation, screenshots, command arguments or the application image.
3. Exercise real conditional creation/readback and recovery with fictional minimal
   decisions, a disposable test key and a distinctly identified test lineage.
   Preserve immutable test evidence; no bucket cleanup/deletion is implied.
   A test lineage must never initialize or impersonate the production database.
4. Verify missing/corrupted artifacts fail and an existing recovery target is
   refused. Recover against the separately held exact receipt. Record aggregate
   results without displaying credential/key values or decision payloads.
5. Establish the independent latest-receipt custody procedure before accepting
   production journal use. A local receipt beside the test files, or a successful
   same-machine download, does not establish latest-custody or independent-host
   acceptance. Keep production lineage/key installation, maintenance authority,
   migrations and release approval pending under the existing deployment hold.

Nonsecret continuation evidence is retained under
`.tmp/whatsapp-storage-20261022`. Restoring the application/browser automation
connection is required before the account's actual forms and settings can be
reviewed. No remote configuration is inferred from local source tests.

### Owner-created bucket and credential handover

The owner subsequently reports `bucket ready` after the manual instructions for
`rokkad-whatsapp-privacy`. This is owner-reported creation, not independent
verification of the account, actual name, location, public-access settings or
permissions. Another browser-control attempt still returns runtime error 3.
No credential has yet been read, generated, installed or used by the agent.

The owner-run `Save R2 credentials.cmd` and `save_r2_credentials.ps1` are prepared
under `.tmp/whatsapp-storage-20261022`. Their console-only hidden inputs accept the
default-jurisdiction S3 endpoint, Access Key ID and Secret Access Key. The API token
value is not requested. The config is Windows DPAPI CurrentUser-encrypted with a
purpose-specific entropy label and stored outside OneDrive/repository at
`C:\Users\rajes\AppData\Local\Rokkad\whatsapp-storage\r2-config-20261022.dpapi`.
Its directory/file ACLs permit only the existing owner and SYSTEM. Existing output
is refused; the helper never opens the real privacy-journal key. Secret values
are neither printed nor written in plaintext, and it performs no network request.
The nonsecret `credentials-saved.json` receipt is created only after encrypted
disk readback and private ACL verification. A DPAPI copy is bound to the Windows
user/machine; it is not a portable credential backup or production custody acceptance.

Fictional checks pass for DPAPI roundtrip, wrong-purpose rejection, four invalid
fields, private directory/file ACLs, actual encrypted disk readback and refusal
to replace an existing file. An initial test correctly refused a OneDrive reparse
ancestor; the disk fixture was moved to the local temporary directory to exercise
the intended non-OneDrive layout. No real credential is used by these checks.

The next manual provider form should select a named token with Object Read & Write
and only `rokkad-whatsapp-privacy`, with a short expiry (30 days proposed for setup).
Use an account token where available, otherwise record the user-token dependency.
No Admin or all-buckets permission is requested. The helper validates credential
shape/encryption, not the live token's bucket scope, expiry, broader object rights,
bucket privacy or provider acceptance. Verify those separately before live use.
The publisher's conditional writes do not revoke any provider-granted overwrite
or deletion authority. Cloudflare's
[authentication guide](https://developers.cloudflare.com/r2/api/tokens/) is checked
on 22 October; the secret is shown only once, so keep the results page open until
the owner-run helper reports Saved. Never send the results page or values to chat.

Independent remote recovery verification, latest-receipt custody and production
setup remain pending. These helpers do not alter the staged image or lift the
deployment/outbound hold.

### Browser takeover and prepared token, 22 October

Browser control is restored in the owner's existing Chrome session. Read-only
Cloudflare inspection verifies `rokkad-whatsapp-privacy` in the intended account,
created 22 October in Asia-Pacific (APAC), with Standard storage and an empty
Objects view. Public access is disabled: no custom domain is assigned and the
public development URL is disabled. There is no CORS policy, object-expiry rule
or bucket lock. The sole lifecycle rule aborts incomplete multipart uploads after
seven days; it does not expire completed journal objects. Data access logging is
disabled. No bucket setting is changed by this inspection.

The token list contains no dedicated WhatsApp privacy token. The account-token
form is prepared, without submission, as `rokkad-whatsapp-privacy-setup-20261022`:
Object Read & Write, only `rokkad-whatsapp-privacy`, TTL 30 days, no IP filter.
Admin and all-buckets permissions are unselected. This is broader than create-only
authority; neither conditional publisher writes nor the absent bucket lock enforce
an independent no-overwrite/no-delete policy. The provider form/documentation
describe read/write/list but do not separately enumerate deletion authority.
Do not describe this token as deletion-restricted.

The live form is retained for action-time confirmation, required by the browser
control policy because token creation grants persistent security-sensitive access.
No token or secret has been created, read or installed at this checkpoint. The
nonsecret form screenshot is `.tmp/whatsapp-storage-20261022/token-review.png`.
After approval, avoid capturing or emitting the one-time secret results; the owner
must transfer the endpoint, Access Key ID and Secret Access Key directly into the
existing hidden-input helper. Verify its receipt before using the encrypted config.
Fictional remote publication/recovery, independent latest-receipt custody and
production provisioning remain pending. Deployment and sending remain on hold.

### Approved token created, 22 October

The owner explicitly approves token creation in response to the prepared form.
The agent rechecks the bucket, Object Read & Write scope, empty IP filters and
30-day TTL, then submits once. A bounded, value-free page check confirms the
success message, expected token name, credential-field labels and Finish button.
The one-time credentials page is kept open for the owner's protected helper;
credential values are not read, captured, copied into chat or installed by the
agent.

A separate read-only token-list tab verifies
`rokkad-whatsapp-privacy-setup-20261022`, applied only to
`rokkad-whatsapp-privacy`, Object Read & Write, issued 22 October, with status
**Active until Nov 21, 2026**. Nonsecret evidence is
`.tmp/whatsapp-storage-20261022/token-created.png` and
`token-creation-verified.json`. The earlier unsubmitted-form checkpoint is now
superseded for token creation only. Existing backup/runtime tokens are unchanged.

The owner is instructed to transfer the S3 endpoint, Access Key ID and Secret
Access Key directly into `Save R2 credentials.cmd`, retaining the one-time page
until Saved appears. At this checkpoint the helper's `credentials-saved.json`
receipt is absent; encrypted local custody and actual S3 acceptance therefore
remain unverified. No remote journal objects, production lineage/key/maintenance
authority, migration, deployment, schedule or sending is activated. Continue with
receipt/ACL verification and the fictional remote recovery procedure only after
the owner saves the credentials.

### Saved credentials and real-cloud fictional recovery, 22 October

The owner reports Credentials saved. The helper receipt records successful
encrypted disk readback at 05:55:24 UTC (11:25 IST). Independent inspection under
the verified Windows owner confirms protected directory/file ACLs with exactly
owner and SYSTEM FullControl. The sandbox identity correctly cannot access these
files. The attended check revalidates those ACLs, rejects reparse ancestors and
decrypts the dedicated DPAPI config only in owner-process memory. Credentials pass
to the Python rehearsal through redirected stdin, never arguments, environment,
plaintext files, screenshots or tool output. Destination validation requires the
verified account endpoint and `rokkad-whatsapp-privacy`. Actual S3 acceptance is
verified; no request probes another bucket or changes token permissions.

At 11:27 IST the real R2 rehearsal passes using a new disposable 32-byte test key
and two explicitly fictional UUID lineages, with no Django setup, database access
or production journal/key use. It exercises the existing publisher functions:

- Conditional create, exact-byte/hash readback and authenticated journal recovery.
- Repeated publication without new PUTs, and an explicit existing-object PUT with
  `If-None-Match: *` rejected by R2 with PreconditionFailed. The offered bytes are
  identical, so even incompatible conditional handling would not corrupt the pair.
- Fresh-target restore and refusal to replace existing recovery files.
- A genuinely absent R2 snapshot and a separately uploaded corrupted fixture both
  fail recovery without creating partial target files.
- Wrong key/lineage fail before remote IO; the original good remote pair still
  authenticates after the negative checks.

The rehearsal permits only GET and conditional PUT inside its two UUID prefixes.
It performs 16 GET requests and five PUT attempts (one rejected), retaining four
objects: the good journal/checkpoint pair and a distinct deliberately corrupted
negative-fixture pair. No deletion, unconditional write, expiry rule or cleanup is
performed. Keep the negative fixture identified as test evidence; it is not a
production recovery source. The disposable test key is retained only as Windows
CurrentUser DPAPI ciphertext, separate from the accepted production recovery key.

The Google Drive skill verifies the existing Rokkad Recovery folder is still
unshared with only the intended owner's permission. A clearly named fictional
receipt is uploaded there, with exact parent and sole-owner permission readback.
Its downloaded 728 bytes match SHA-256
`1c684f60e1595f476a71259f23fb0b223b6676fac2c7d7e85bb7a4d6079a9cf0`.
At 11:29 IST a fresh process reads that downloaded receipt and the protected
disposable key, retrieves only the two good R2 objects and restores/authenticates
the fictional decision into fresh files. It does not read the source journal or
original local receipt. The Drive copy contains neither storage credentials nor
any key or customer payload. The existing encrypted production key copy is
untouched. [Fictional receipt](https://drive.google.com/file/d/1wO8YNyMKo64AYVi0y_Q35rDfWYtsOYUx/view).

Evidence and the attended rehearsal helpers are retained under
`.tmp/whatsapp-storage-20261022`; the exact fixture directory is
`remote-71210c053731446da98565d29f867af0`, containing `summary.json`,
`drive-recovery-summary.json`, separate receipts and encrypted artifacts. Python
compilation and PowerShell syntax checks pass. No application source/image change
or database test rerun is implied by these operational checks.

This accepts the real-cloud **fictional storage rehearsal**, including the separate
Drive receipt round trip. It is a fresh-process recovery on the same workstation,
not an independent-host test. Local DPAPI custody is not a portable credential/test-
key backup. The account-token readback retains its 21 November 2026 expiry; no
renewal or scheduler is installed.

### Latest-receipt procedure prepared; production gates still held

For a separately authorised production setup, use R2 only for the encrypted
journal and authenticated checkpoint. After each publication, place the exact
new authenticated receipt in the verified owner-only Rokkad Recovery folder under
a distinct lineage/sequence/hash name; retain its returned Drive file ID, download
it and require byte-for-byte/hash plus remote journal verification. Preserve prior
verified receipts rather than replacing them. Never store a plaintext key,
passphrase or storage secret beside a receipt.

Before applying a prepared removal, and again before completing its case, the
operator must acknowledge the latest receipt and record lineage, sequence, receipt
SHA-256, file ID, time and case outcome in an independently retained case register
or physical witness. A Drive file beside an old receipt cannot itself establish
which receipt is latest. On recovery, reconcile that witness/case register before
accepting the supplied receipt; ambiguity keeps sending and the affected case on
hold. No synthetic receipt may stand in for this production witness.

No production lineage or latest receipt exists from this setup, so production
latest-receipt custody/owner acknowledgement and independent-host recovery remain
pending. Production key installation, restricted maintenance authority, migration
0005, publication monitoring, policy adoption and release/rollback acceptance also
remain separate. Deployment and sending stay on hold. The attended checks create
no background schedule and do not apply any real removal/withdrawal decision.

### Separate-host drill prepared; destination pending, 22 October

The owner approves proceeding with the recommended separate-host fictional drill.
Existing SSH references identify the live production server, not a known
non-production replacement. There is no configured SSH alias for another host;
the available Docker contexts are local named pipes only. Automatic approval
review rejects the proposed root SSH capacity/container-state inventory of
`172.235.9.64`: the separate-host instruction did not clearly authorise privileged
production-host access. No SSH command executes. Do not retry through another
transport or treat the local Docker fallback as remote acceptance. The owner is
asked either for a non-production SSH destination or explicit approval for the
narrow, isolated fictional drill on the existing server.

Unaffected preparation is complete under `.tmp/whatsapp-storage-20261022`:
`host_preflight.py`, `host_drill.py`, `drill_controller.py`, `container_drill.py`
and `run_host_drill.ps1`. The preflight reads only capacity, a hashed host identity
and selected container ID/image/running/start/restart fields, never production
environment or database contents. The actual remote procedure requires an
explicit destination, strict existing SSH host-key verification and an existing
immutable image; it neither pulls images nor changes image tags.

The proposed remote packet contains minimal hash-checked operator source, the
previously downloaded independent fictional receipt, its disposable test key and
five-minute GET-only signed URLs for exactly the two good fictional R2 objects.
Broad S3 credentials stay in Windows memory. No production key, application
environment or database credential is transferred. The destination would download
the encrypted pair directly, then authenticate/restore in an offline container
without host/production mounts. All packet/key/source data stays in process memory
or container tmpfs; only aggregate results are retained. Selected production-reader
state comparisons surround the drill if that host is explicitly authorised.

Local validation passes with the existing frozen image. Its completed container
`rokkad-whatsapp-fictional-97641224edd5` restores the fictional decision, requires
0600 outputs and rejects corruption, missing artifacts and existing targets.
Independent Docker inspection verifies network `none`, read-only root filesystem,
zero host/volume mounts, dropped capabilities, no-new-privileges, 128 MiB memory,
0.25 CPU and 32 PIDs. Data uses tmpfs only and the container is stopped. An earlier
local attempt correctly fails because the image defaults to the unprivileged app
user; the operator-only test then selects isolated container root explicitly.
Neither attempt runs on another physical host. Python compilation/PowerShell
syntax checks pass; evidence is `separate-host-local-*.json` and
`local-container-isolation.json`. Stopped test containers are retained.

The remote host wrapper itself remains unexecuted. The proposed drill transfers
the disposable key from the workstation and uses the previously retrieved Drive
receipt; even after a successful remote run, it will not prove that the production
paper/Drive key can be recovered when this workstation is unavailable, or establish
a production latest-decision witness. Those custody checks remain explicit later
gates. No production provisioning, migration, deployment or sending occurs.

### Owner-approved separate-host fictional drill passed, 22 October

The owner explicitly authorises root SSH preflight and the isolated fictional
drill on the existing server, resolving the earlier access-review rejection.
Strict existing SSH host-key verification succeeds. Preflight finds sufficient
spare capacity, and the test uses the already cached immutable image
`sha256:10c3f0ce56595a4d7ae598258ce3214bc5d34d409f901fcb248497bf62fb0433`.
No image is pulled, built, retagged or deployed.

At 06:13:51 UTC (11:43 IST), the Linux server downloads exactly the two good
fictional R2 artifacts through five-minute GET-only signed URLs. It receives the
disposable test key and the previously downloaded independent Drive receipt over
SSH stdin. Broad S3 credentials stay on the workstation; the production recovery
key is not read or transferred. The remote host verifies the receipt and artifact
hashes, then the isolated offline container restores and authenticates the
fictional journal, requires 0600 output modes and rejects existing targets,
corruption and missing artifacts. Minimal operator sources are hash-checked; no
Django setup, database access or messaging-provider request occurs.

Effective Docker settings are verified after completion: network `none`, read-only
root filesystem, root only inside the isolated container, zero host/volume mounts,
all capabilities dropped, no-new-privileges, 128 MiB memory, 0.25 CPU and 32 PIDs.
Secret packet/source/artifact handling uses memory and container tmpfs only. The
test container `rokkad-whatsapp-fictional-1efeafcdeacd` exits successfully and is
retained stopped with aggregate logs; no host task directory, secret config or
production volume is created. No remote journal objects are written or deleted.

The wrapper's before/after checks and an independent final SSH readback verify all
three production web/report/monitoring containers retain the same container IDs,
images, running states, start times and restart counts. Capacity/readback evidence
is `approved-host-preflight.json` and `approved-host-postflight.json`; aggregate
acceptance is `separate-host-remote-60f5e9956513418181f1c8bc1287b734.json`, all under
`.tmp/whatsapp-storage-20261022`. No production configuration, migration, service,
application reader or financial record is changed by the drill.

This completes the authorised **separate-host fictional storage/recovery drill**.
It demonstrates Windows-to-Linux recovery on a different physical host using the
existing server's cached runtime. It does not bootstrap a fresh replacement server
or recover the actual production key from paper/Drive with the workstation
unavailable. Production lineage/latest-receipt witness, actual key/maintenance
provisioning, monitoring and release acceptance retain their separate gates.
Deployment and sending remain on hold.

## Earlier source integration checkpoint: 22 October

The original remaining source is preserved at `2676f2af`, then reconciled with
current main in feature checkpoint `62fe8d24`. The review fixes cancellation/apply
ordering, verifies the complete 220-case WhatsApp suite and a fresh fictional
restore, and preserves earlier source/QA artifacts. See the
[review and acceptance record](whatsapp-privacy-review-20261022.md). GitHub
publication awaits explicit approval; migration 0005 and production/sending holds
remain. The 21 October frozen image above is historical, not this integration
candidate or production compatibility acceptance.
