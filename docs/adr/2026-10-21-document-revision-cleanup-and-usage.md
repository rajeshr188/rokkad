---
status: accepted
owner: project
updated: 2026-10-21
tags: [adr, loans, documents, lifecycle, audit]
related: [2026-10-20-ticket-workflow-packs-and-alignment.md, ../flows/document-printing-workflows.md]
---

# Reviewed draft deletion, assignment visibility and retirement

The owner authorizes removing unused document drafts and making the currently
assigned revisions and retirement impact clear. Apply the same interaction to
layout revisions and ticket paper-profile revisions; complete workflow import
creates one of each. No schema or published pack contract changes are needed.

Delete only a never-published DRAFT with no assignment history (including inactive
assignments) and no issued-document reference. Require existing Workspace setup
authority, matching active context, CSRF-protected explicit confirmation and a
signed, actor/Workspace/model/action-bound review valid for fifteen minutes.
Recheck the revision, assets and assignment state under parent/revision locks;
reject stale reviews. The parent lock also serializes cloning and removal of the
last revision. Retain a deletion audit with the old parent/revision IDs, version,
definition hash and asset hashes. Delete an empty parent only after its final
unused draft is removed. Published/retired revisions and issued evidence remain.

Remove only the deleted draft's asset rows. After database commit, remove exact
unshared storage names inside that draft's own upload namespace; do not sweep
directories or touch cloned/published assets. A storage failure is logged for
operator recovery and does not turn the committed deletion into a failed request.
Database rollback retains its files and removes the scheduled cleanup callback.

Before collecting asset-row deletions, clear their file names inside the same
transaction. Otherwise global `django-cleanup` post-delete handlers bypass the
exact-name/shared-reference checks and can unlink published artwork referenced
by a legacy/recovered draft. Only the service's vetted after-commit removals own
this action's storage cleanup. Rollback restores the original asset rows and
names; ordinary asset replacement behavior and global cleanup registration stay
unchanged. Regression tests execute real cleanup callbacks for shared published
artwork and unshared files outside the deleted revision's upload namespace.

Publication means available for assignment, not necessarily selected for a new
document. List/detail pages show active Workspace, licence and series assignment
scopes separately from Draft/Published/Retired state, using prefetched reads.
The effective-ticket reader remains authoritative for an individual series:
series override, licence override, Workspace default, then built-in ticket.
Paper profiles retain their existing series/Workspace/built-in precedence.

Retirement first shows the current active assignments and explicitly preserves
saved issued PDFs. Signed confirmation includes the reviewed assignment state;
the final operation locks/rechecks it and delegates to the existing audited
retirement service. More-specific overrides survive. Future resolution can use
the next available default/built-in output, and operators should review effective
settings afterward. Retiring a layout does not also retire its paper profile.
No source, loan, posting, role, billing or production changes are authorized by
these configuration actions.
