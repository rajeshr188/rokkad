---
status: operator-custody-accepted-real-removal-held
owner: project
updated: 2026-10-22
tags: [whatsapp, privacy, erasure, backups, pilot]
related:
  - platform-whatsapp-jcl-pilot-controls-20261020.md
  - ../adr/2026-10-20-platform-whatsapp-privacy-recovery.md
  - ../flows/off-server-database-recovery.md
---

# Platform WhatsApp removal requests and backup recovery

The code and migration 0005 are deployed on 22 October. Under subsequent explicit
approval, the restricted operator role, accepted key/bucket configuration and real
production journal/latest-receipt custody are installed and verified. The attended
pilot support/retention procedure is adopted. Real removal cases, automatic
publication and public fixed-deletion promises remain outside this installation.
The one outgoing setup attempt fails at Meta's billing/eligibility check; general
sending stays off. See the [current pilot/operator record](../implementation/whatsapp-jcl-live-pilot-20261022.md)
and [code release](../implementation/whatsapp-receive-only-release-20261022.md).
The original design/local-authorization statements below are historical checkpoints.

The owner subsequently authorised local implementation and an isolated restore
rehearsal. See the [implementation record](../implementation/platform-whatsapp-privacy-recovery-20261020.md)
for delivered code, passing tests and isolated restore acceptance. The following is the original design;
its future-tense capability statements describe that design checkpoint, not a claim
that every operational gate has since been accepted. The ADR is accepted for the
authorised local implementation; actual privacy operations remain on hold.

At the original design checkpoint, this described the next PW-05 retention step. The owner agreed
with the [retention direction and pilot planning limits](platform-whatsapp-jcl-pilot-controls-20261020.md)
and requested continuation. This document prepares a reviewable process; the
mechanism below is not implemented, verified or deployed. No real case is opened,
no record is removed and no policy is adopted by writing it. Deployment/sending
remain on hold. The [ADR](../adr/2026-10-20-platform-whatsapp-privacy-recovery.md)
records the architecture choice, subsequently accepted for local implementation.

## Scope and current evidence

Only platform-to-owner WhatsApp is covered. Workspace customer messaging, account
deletion, Party/Loans data, invoice/payment truth and mailbox/provider retention
are separate workflows. Rajesh Rathod monitors support@rokkad.com.

This design is based on local source inspected on 20 October:

| Source | What the current code establishes |
| --- | --- |
| [Models](../../apps/platform_whatsapp/models.py) | Global account Contact; scoped Preference/ConsentEvent and message graph; global minimal inbound/provider evidence and daily aggregates. Several identifiers remain personal or linkable even without a plaintext phone. |
| [Enrollment services](../../apps/platform_whatsapp/services.py) | Disconnect clears Contact.phone, pairing hash and verified state and increments its revision. STOP stores a phone hash and pauses the contact. Fresh pairing removes that suppression marker but requires fresh category choices. |
| [Intent service](../../apps/platform_whatsapp/intents.py) | Delivery snapshots recipient_phone/workspace_name and binds a unique original source and consent. Capture history cannot become live. |
| [Dispatch](../../apps/platform_whatsapp/dispatch.py) and [controls](../../apps/platform_whatsapp/controls.py) | Durable claims precede external IO; current-owner/contact checks and immutable count/spend reservations protect sending. A request may already be in flight when withdrawal arrives. |
| [Migrations](../../apps/platform_whatsapp/migrations/) | 0001-0004 protect event/source/receipt identity, completion and capacity. Existing update/delete guards do not provide a personal-data redaction exception. |
| [Backup acceptance](../implementation/encrypted-backup-recovery-20261010.md) | Encrypted full snapshots and protected release/rehearsal artifacts exist. Ordinary expiry does not bound all retained copies to 30 days. |
| [Local public notice](../../templates/pages/privacy_policy.html) | Support-assisted requests and explained exceptions; no automatic purge/fixed deletion deadline. This design does not reverify or edit the live notice. |

## Smallest useful removal contract

Separate three outcomes: stopping future messages, removing eligible personal
fields from the current database, and eventual expiry of retained recovery copies.
Report each separately. Prefer field minimisation to deleting the connected
message graph: source uniqueness, consent version/revision, real outcomes and
consumed capacity must survive. Retained identifiers are pseudonymous/linkable,
not anonymous. A request for broader deletion must receive a separate assessment.

| Record or artifact | Proposed handling after verified authority and review |
| --- | --- |
| Contact | Account-wide disconnect only for an account-wide request; clear phone/challenge/verification using the existing service, then remove expired challenge metadata where eligible. Preserve contact identity/revision while referenced. Do not disconnect all Workspaces for a request limited to one Workspace. |
| Preference | For a current owner's single-Workspace withdrawal, save all choices false through the existing service. After ownership transfer, do not rewrite the successor's Preference or impersonate the former owner. Assess former-owner evidence separately. |
| ConsentEvent, ContactEvent, SetupRequest | Preserve minimal actor/contact/source IDs, scope, revision, choices and time where justified for consent/replay evidence. Explain this retained linkage, purpose, hold and next review date; do not label it erased. |
| Delivery | Add a future irreversible redaction marker/action reference. Clear recipient_phone and workspace_name only for the exact eligible rows. Preserve source keys, purpose, timestamps, capture_only and uniqueness. Require both application and database guards to reject every new attempt for redacted rows permanently. |
| Attempt, ReceiptLink, Reservation, CostEvidence | Retain original outcomes, provider/source correlation, reservations, tariff and cost facts while needed. Redaction cannot release a count slot, refund a reservation, manufacture a charge or resolve an unknown outcome. Review retained IDs separately. |
| ProviderReceipt, ContactDay, Reservation phone hashes | Inventory recipient_hash/phone_hash as protected linkable evidence. Retain only with an explicit replay, spend or unresolved-provider reason and next review. Removing them later needs a separate correlation/capacity migration; this first transition does not claim it. |
| Suppression | Preserve the minimal STOP marker while needed. Do not clear it as part of a removal request. Only a later explicit authenticated enrollment follows the existing re-pairing rules. A single-Workspace withdrawal must not manufacture a global STOP. |
| InboundReceipt | Retain minimal provider-message deduplication evidence while justified; raw incoming bodies are not stored by this flow. No arbitrary assignment of an unmatched global receipt to a Workspace/person. |
| Diagnostics, screenshots and support material | Inventory exact files/copies and case references. Review after 30 days from pilot closure/issue resolution; remove only eligible inventoried copies, recording exceptions and next review. Encrypted credentials, recovery artifacts and unrelated records are excluded from a diagnostic purge. |
| Provider copies and old backups | Explain that current-database minimisation does not remove these. Track known copies/holds and recovery restrictions; do not promise remote deletion or a universal 30-day purge. |

The 12-month messaging-evidence period remains a review/removal target. A hold
needs a concrete reason, responsible operator and dated review; do not invent a
blanket legal duty or convert an unresolved implementation gap into perpetual
retention. This first mechanism removes selected personal payload, not every
identifier. Before adoption, state which targets it can actually enforce.

## Support and operator procedure

1. Open a protected case through support. Verify the requester using existing
   account authority; do not accept an email address alone as proof. Record the
   subject account, requested scope, time and operator, without passwords, pairing
   codes, tokens or a duplicate plaintext phone. Distinguish current owner from
   former owner; being the new Workspace owner does not grant predecessor history.
2. Aim to acknowledge within three working days and respond within the existing
   notice's one-month period, explaining any shorter applicable requirement or
   unresolved limit. These are the draft support procedure, not a new published
   deletion deadline or a legal conclusion.
3. Where requested and authorised, stop the appropriate future communication
   using preferences/disconnect or authenticated STOP. Stop is urgent and need
   not wait for historical-evidence assessment. Record whether an HTTP request
   was already in flight: it cannot be recalled by a local transaction. Keep an
   unknown acceptance under investigation; do not retry it.
4. Produce a default read-only manifest for the exact subject and explicit
   Workspace IDs. Include eligible row IDs/revisions, retained rows/reasons,
   unmatched global evidence, in-flight/unknown attempts, diagnostic paths and
   backup exceptions. Use aggregate counts/masked outputs in routine reports.
   Discover former-owner rows through recorded identity, not current ownership
   alone. Enumerate all referenced Workspaces before any account-wide operation.
5. Review and bind the case, action scope, manifest digest, operator and expiry.
   Apply only after rechecking authority, current row revisions and dependencies.
   A new owner, new enrollment, new receipt or changed hold requires a new plan;
   do not silently widen scope. Multi-Workspace work is successive scoped units,
   with durable progress and no claim of all-or-nothing completion across them.
   Before any irreversible minimisation, publish and verify an independently
   recoverable prepared decision containing the exact approved scope. If that
   publication fails, do not start minimisation. A later stale-plan rejection must
   receive an ordered cancellation/replacement entry, not silently disappear.
6. Apply only the named removal action. Pause the relevant source/dispatch paths
   and settle local in-flight work before minimising a Delivery needed by an
   outstanding request. Keep receiving authenticated STOP/status safely. If exact
   receipt reconciliation cannot survive a proposed field change, defer that
   field and record a hold rather than lose the evidence.
7. Verify removed fields, preserved invariants, disabled eligibility and exact
   unaffected-row fingerprints. Record per-scope outcomes and failures. Export
   the minimal recovery decision to independent custody and verify its readback
   before marking that scope complete. If export fails, leave the case pending;
   do not reinsert removed values or re-enable messages.
8. Tell the requester what was stopped/removed, what remains and why, the next
   review dates, backup/provider limitations and how to contact support. Preserve
   a minimal outcome record; close only when the verification evidence exists.

## Future code and database boundary

Use one ordinary Django planning/apply service plus a management command; planning
has no writes or network IO. No user-facing bulk-delete endpoint is needed for
the pilot. Reuse existing permission, locking and Workspace-context patterns.

The future migration must introduce a monotonic Delivery redaction marker and
minimal immutable action evidence with direct non-null Workspace ownership,
forced RLS and registry coverage. Global account-case metadata may contain only
the account/contact reference and case progress; it must not aggregate private
Workspace payload into an unscoped table. Keep the protected case/journal outside
Git and outside routine screenshots.

The runtime role must retain its existing inability to rewrite immutable evidence.
A separate maintenance credential, withheld from web/workers, may perform only
the approved columns' transition after checking the locked action/manifest.
No superuser/BYPASSRLS, broad UPDATE grant, trigger disabling or caller-controlled
session setting is an acceptable implementation. The migration's exact grants,
trigger exception and action authorisation must be reviewed/tested together;
this design does not supply an executable bypass.

Normal insert/update constraints must reject forged redaction, clearing the marker,
repopulating removed fields and attempts for redacted Delivery. Preserve original
source uniqueness so enrollment, source replay, retries, worker restart and later
configuration cannot regenerate the removed message. History must display an
honest removal label without rendering a broken phone or generating a setup URL.
Late authenticated receipts may append minimal facts against retained known IDs;
they must never restore removed personal payload or trigger sending.

Use existing Workspace/contact/delivery lock ordering and scope boundaries. The
exact race with durable claim/pre-request/completion must be covered by tests;
avoid inventing a second independent locking protocol. Do not touch Invoice,
SubscriptionEvent, source documents or Loans records to simplify the graph.

## Recovery journal and restore procedure

The journal is a small encrypted, versioned record of ordered stop/removal decisions,
stored independently of the database snapshot and available to the recovery
operator. The owner must confirm recoverable key/copy custody before adoption.
An encrypted file on the failed host, or only inside the backup being restored,
does not establish that independence. Its provisioning remains future work.

Each entry needs a case/action ID, sequence, database/environment lineage,
subject/contact and explicit Workspace references, decision/effective time,
contact revision, eligible row IDs/manifest digest, action kind and verified
completion/progress. Preserve only necessary matching hashes for STOP or old
recipient revisions; treat them as protected data. Do not copy plaintext phones,
message bodies, full diagnostics, secrets or the removed values into the journal.
Hashes/IDs remain linkable and have their own necessity review and access controls.

Journal append/readback must detect missing sequence ranges and altered entries;
a checksum by itself is not proof of a complete/latest journal. Record an
independently held latest-sequence checkpoint and verify the journal against it.
Keep case completion pending until that checkpoint is recoverable. A removal has
an independently acknowledged prepared entry before mutation and a completion
entry afterward. A crash between mutation and completion publication therefore
leaves a recoverable prepared decision for idempotent replay, never an unrecorded
completed removal. Do not treat an expired review token as cancellation of that
decision; validate the recorded scope during recovery. Loss of the checkpoint requires
operator reconciliation with independent case outcomes, with sending disabled.

Provider STOP must still take effect immediately even if independent publication
is unavailable. Its future integration needs a durable database outbox in the same
transaction, publication monitoring and a visible pending recovery checkpoint.
The database outbox alone cannot recover decisions newer than a restored snapshot.
Consequently no restored pairing/category state may be trusted as permission to
send: invalidate restored enrollment globally before admitting new callbacks and
require fresh pairing/choices, even when the recovered journal appears current.
This conservative rule protects a STOP lost in a publication/host-failure window;
it does not justify claiming the journal contains that event or that data was erased.

For an actual restore, extend the existing
[isolated recovery flow](../flows/off-server-database-recovery.md):

1. Keep the target isolated: outbound flags off, access token withheld, jobs stopped
   and webhook traffic routed away until replay is ready. Recover the compatible
   image/schema; do not start old code that ignores the redaction marker.
   Invalidate every restored enrollment through a reviewed recovery transition
   that increments revisions without fabricating owner consent. This transition
   is implemented and locally tested alongside replay; production acceptance is
   still required.
2. Validate the full independent journal and latest checkpoint. Establish source
   database lineage and snapshot cutoff; do not trust recycled numeric IDs or
   assume the restored backup contains post-snapshot removals.
3. Replay applicable decisions idempotently in order, including pending actions
   and STOP/withdrawal events newer than the snapshot. Never lower a contact
   revision to an old value. Missing expected rows or changed identity fail that
   scope closed; report them for reconciliation rather than assigning another row.
4. Handle post-snapshot re-enrollment conservatively. A journal entry is not proof
   of a current paired number or fresh category consent. Reapply removals to old
   revisions; require fresh authenticated pairing/choices before future sending.
   Never resurrect a historical delivery or clear STOP merely because an older
   snapshot contains consent. Leave new callbacks queued outside the target until
   replay is complete, then process through normal authenticated idempotent paths.
5. Verify current phones/choices, redacted delivery ineligibility, suppression,
   original-source deduplication, reservations and unchanged financial/source
   fingerprints under the restricted role. Record the applied journal sequence
   and complete a fresh protected backup/checkpoint before reopening inbound use.
6. Resume inbound only after that acceptance. Outbound remains disabled until its
   separate release/activation checks, fresh consent and explicit send approval.
   A recovery rehearsal never sends a real message or changes production.

Existing remote/local expiry rules and protected/uncovered recovery copies remain
unchanged. Inventory those exceptions by artifact ID, custodian and review date.
Restored-data minimisation does not retroactively erase ciphertext in those copies.

## Verification required before policy adoption

| Check | Required evidence |
| --- | --- |
| No hidden side effects | Planning and repeated status reads leave all rows unchanged and perform zero provider requests. Apply never calls dispatch. |
| Authority and RLS | Current owner, former owner and successor cases; deny staff/forged scope; restricted-role adversarial cross-Workspace reads/writes; maintenance cannot bypass RLS. |
| Exact transition | Only reviewed eligible fields change; immutable audit/action evidence; forged/stale plans, marker reset/repopulation and direct runtime SQL fail. |
| Races and replay | Enrollment/ownership changes, source replay, duplicate apply, claim/pre-request/completion and late receipts cannot send or restore removed fields; unknown acceptance stays unknown. |
| Preserved truth | Consent/source keys, capture mode, attempt outcomes, consumed counts/spend, invoice/subscription/loan/email fingerprints remain unchanged except explicit appended removal evidence. |
| Routine expiry | Expired challenge cleanup and exact inventoried diagnostic removal have dry-run/idempotency tests; protected or unrelated files remain intact. No broad recursive cleanup. |
| Journal failure | Failed publication, missing/tampered/truncated entries, missing checkpoint, lost key and wrong database lineage block completion or recovery messaging. |
| Real isolated recovery | Restore a disposable snapshot taken before synthetic withdrawal/removal, replay the independent journal twice, then run restricted-role assertions with provider IO blocked. Include multiple Workspaces, ownership transfer and later re-enrollment. |

Local implementation and isolated replay checks now pass, with an attended
encrypted snapshot publisher and frozen release candidate prepared on 21 October.
The [implementation record](../implementation/platform-whatsapp-privacy-recovery-20261020.md)
owns exact evidence and limits. On 22 October the dedicated private storage and
fictional real-cloud rehearsal pass, followed by an explicitly authorised isolated
separate-host Linux recovery drill on the existing server. Actual production
key/latest-receipt custody, monitoring and fresh replacement-host bootstrap remain
pending, followed by an honest policy review/adoption decision. Billing readiness,
deployment, activation and the one-message pilot remain separate gates.
