---
status: accepted
owner: project
updated: 2026-12-22
tags: [loans, custody, verification]
---

# Shared vault counts

Extend the [physical verification decision](2026-08-09-loans-physical-verification-evidence.md).
One frozen scope and one evidence ledger serve the team. Independent counts
could double-count packets and leave conflicting blockers.

1. The owner optionally selects active workspace editors at start. Freeze
   membership IDs with the session. Existing counts stay private. Recheck
   current membership and view/edit rights on every read and write.
2. Give counters a direct link to the open session. Limit their searches and
   evidence to expected articles. Escalate unexpected stock to the owner.
   The owner can freeze non-overlapping location subtrees per membership.
   Constrain expected rows, searches, contributions, packet summaries and
   writes to those IDs. Shared scope remains the default. The owner retains
   the full scope and covers unassigned stock.
3. Serialize saves and completion on the session row. First valid evidence
   wins. Keep packet writes atomic and retain the actor and time per article.
4. Show shared progress without refreshing an unfinished form. Keep completion,
   notices and discrepancy resolution with the owner. Close staff access on completion.

Verify with independent database connections, forged requests, revoked rights,
duplicate scans, scope checks and owner-only completion. Apply the schema migration
before serving the new code. No changes to posted amounts or custody movements.

## Review controls

A blind first pass is optional for teams. Counters submit physical packet
and location evidence through a separate screen. The server derives found
or misplaced. The owner supervises and reveals the lists once. This limits
the audit UI and progress responses without changing other loan permissions.

The existing session row holds frozen policy, append-only review events and
the final signed snapshot. PostgreSQL rejects historical event edits and
changes to the frozen policy. A session lock serializes each transition.
A recount grants one task to a different team member, including across areas.
Only that person may append the second finding. The owner may reassign it.
Completion waits for outstanding recounts. If a reviewer loses access and
no independent replacement remains, an owner can append a reasoned exception.
Neither a recount nor an exception resolves the original discrepancy.

Approval signs a compressed snapshot with Django signing under a dedicated
salt. Validate the signature, workspace and session before displaying or
exporting. Preserve key fallbacks during key rotation for historical reports.
The record is authenticated by the application. It is readable by anyone
holding a copy, so protect exports. Print and PDF copies are unsigned.
Later resolutions remain separate. Migration 0142 changes the completion
guard, so coordinate worker and web upgrades with the owner migration.
