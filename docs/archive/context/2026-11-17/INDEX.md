---
status: archived
owner: project
updated: 2026-11-17
tags: [archive, context, preservation]
---

# Context before the 17 November housekeeping

The [manifest](snapshot-manifest.json) preserves four exact originals and their
rebased reading copies from source `8e5baa6b`. Historical approvals and proposed
steps do not authorize new work. Use [current Status](../../../STATUS.md) and the
[active plan](../../../plans/active.md).

| Document | Reading copy | Exact original |
| --- | --- | --- |
| Memory | [Memory](AGENT_MEMORY.md) | [Original](AGENT_MEMORY.md.source.txt) |
| Status | [Status](STATUS.md) | [Original](STATUS.md.source.txt) |
| Active work | [Plan](plans/active.md) | [Original](plans/active.md.source.txt) |
| Roadmap | [Roadmap](ROADMAP.md) | [Original](ROADMAP.md.source.txt) |

The [Git ref inventory](git-refs.json) records all pre-housekeeping ref identities,
both checkouts and three stashes. Remote information is explicitly cached. A ref
retirement must retain its full history elsewhere; this inventory is not a Git
object backup. The existing verified worktree recovery packet remains protected.

The [local retirement receipt](local-branch-retirement.json) records seven
completed local branch names retired after full ancestry checks. Every tip stays
reachable from main; all other refs, both checkouts and three stashes remain.
The manifest binds both Git evidence files. Restore a retired name with the exact
`git branch <name> <sha>` arguments recorded in the receipt; no history was pruned.
