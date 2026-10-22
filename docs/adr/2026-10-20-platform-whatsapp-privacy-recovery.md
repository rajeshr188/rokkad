---
status: accepted-for-local-implementation
owner: project
updated: 2026-10-21
tags: [whatsapp, privacy, retention, recovery]
related:
  - 2026-10-14-platform-whatsapp-delivery-boundary.md
  - ../plans/platform-whatsapp-privacy-recovery-20261020.md
  - ../plans/platform-whatsapp-jcl-pilot-controls-20261020.md
---

# Platform WhatsApp personal-data minimisation and recovery

## Context

The owner approved JCL pilot planning limits and agreed with a draft retention
direction on 20 October. Policy adoption, deletion promises, deployment and sending
remain pending. The next instruction authorises designing an erasure/recovery
process, then explicitly authorised local implementation and an isolated restore
rehearsal. This accepts the architecture for that local work; public-policy adoption,
production custody and release remain separate. The
[implementation record](../implementation/platform-whatsapp-privacy-recovery-20261020.md)
tracks verification and operational gaps.

Contact disconnect removes the current phone, while immutable Delivery retains a
recipient snapshot. Other records protect consent, original-source uniqueness,
provider correlation and count/spend reservations. Deleting that graph can permit
source replay or destroy evidence without erasing external or backup copies.
Restoring only a pre-withdrawal database can also restore an old pairing/consent.

## Decision

Use supported opt-out/disconnect immediately where requested, followed by reviewed
removal of eligible identifying fields. Preserve the smallest justified source,
consent, attempt and capacity records. Describe the result as partial removal
with retained evidence, never anonymous data or complete account deletion.

Implement the eventual operator workflow as an ordinary Django service and command
with a default read-only manifest. Apply must bind the reviewed case, exact
Workspace/subject scope, row revisions and manifest digest; stale scope fails.
No generic purge engine, owner-facing erase button or automatic age-based deletion
of immutable evidence is proposed for this pilot.

Ordinary runtime updates/deletes must continue to fail. A future migration must
define an explicit, column-limited maintenance transition for approved redaction,
with separately held database authority, unchanged forced RLS, immutable action
evidence and tests. Do not disable triggers, use a runtime-settable bypass flag,
grant web/worker credentials that authority or change source/payment records.
Redaction must invalidate dispatch in Python and database attempt guards, including
after later re-enrollment. Original source uniqueness and consumed capacity remain.

Maintain a minimal encrypted privacy-decision journal independently of the database
snapshot being restored. It records ordered stop/removal decisions and minimal
matching data, not message content or old plaintext phones. A verified, independently
recoverable journal is required before reporting a removal case complete. An
unavailable or incomplete journal blocks messaging after recovery.

Recovery remains isolated with outbound credentials withheld. Replay decisions
idempotently before resuming callbacks or considering a new outbound activation.
Preserve explicit later decisions and require fresh pairing/category consent rather
than reviving historical permission. Recovery never grants permission to send.

## Consequences and acceptance

The 21 October local operator preparation uses immutable encrypted snapshots plus
an authenticated receipt binding lineage, sequence and exact remote artifacts.
The latest receipt must be acknowledged in independent custody; a remote latest
pointer is deliberately not treated as freshness authority. Publication and case
gates are attended, with no automatic remote-publication guarantee in database
apply. Provisioning, actual storage verification and monitoring remain pending;
see the [operator procedure](../implementation/platform-whatsapp-privacy-recovery-20261020.md#attended-off-server-publication-prepared-on-21-october).

No full deletion or anonymisation promise follows from this approach. Retained
user/source/provider identifiers and phone hashes remain protected, reviewable
data with documented reasons and next review dates. Backup copies and provider
copies require separate truthful handling. Retention targets stay review targets
until the relevant removal mechanism is implemented and rehearsed.

The [implementation and recovery plan](../plans/platform-whatsapp-privacy-recovery-20261020.md)
defines field handling, authority, ordering, race checks, verification and remaining
gates. Acceptance requires restricted-role database tests and an isolated restore
of a snapshot predating the decisions. No runtime code, schema, public policy,
production setting, backup artifact or administrator is changed by this ADR.
