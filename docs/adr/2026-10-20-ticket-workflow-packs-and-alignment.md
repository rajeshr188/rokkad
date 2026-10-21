---
status: accepted
owner: project
updated: 2026-10-21
tags: [adr, loans, documents, printing, portability]
related: [2026-10-20-ticket-setup-samples-and-paper-presets.md, ../implementation/loan-ticket-setup-20261020.md]
---

# Reusable ticket workflows and physical alignment aids

The owner authorizes the next improvements from the printing-system review.
Keep one renderer, existing layout/paper contracts and paired activation.

A complete workflow is a bounded, non-executable ZIP envelope, version 1, containing
exactly `manifest.json` and `layout.zip`. The latter is the unchanged version-1
layout-pack format. The manifest contains only `workflow_pack_version`,
`layout_sha256` (SHA-256 of the inner ZIP bytes), `profile` (canonical paper
definition) and `profile_sha256` (existing canonical profile hash). There are no
Workspace/series/assignment/issue IDs or customer-record rows. Static artwork,
labels and printer guidance are configuration and remain visible to the exporter;
they must be reviewed before reuse. Hashes establish integrity, not trust or
permission to use another business's branding.

Validate both bounded archive layers, declared assets, hashes, schema/type and
layout/paper compatibility before persistence. Require both ticket fronts. Import
under destination setup authority into destination-owned inactive layout/profile
drafts, using existing audited services in one database transaction. Repeated
imports intentionally create fresh drafts. Under the existing Workspace lock,
use distinct local layout/profile names where a name already exists; update the
imported profile definition/hash for its local name and preserve every existing
profile. The original layout-only wire format remains unchanged.
Review destination business wording, actual stationery and signing spaces before
explicit hash-checked paired activation. Stock declarations are design choices;
transferring them does not establish that the destination's physical paper matches.
Existing layout-only import/export remains separately available.

A setup-only alignment PDF uses the selected paper/copy/page sequence, with
physical 100 mm rulers, a 10 mm paper grid and front/back/feed labels. It contains
no loan details, creates no records and does not send printer jobs or save offsets.
The paper grid is a physical reference, not the layout's logical frame origin.
Operators measure both axes and test feed/flip behavior themselves. Optional
printer/stock notes reuse existing paper-profile guidance; no per-device model is
introduced. Physical acceptance remains separate from software checks.

Editor grid/nudges update ordinary geometry inputs; Save block remains the server
mutation boundary. Copy scope stays visible, coordinates are clamped to the page,
and authoritative layout validation is retained. More fictional cases exercise
content and regional fonts without acquiring real-source authority. The bounded
series impact preview reads configuration only; activation retains its complete
existing scope/compatibility recheck and exact saved reprints stay unchanged.

Database rollback cannot undo all binary-storage failures. Validate before writes
and create the profile before writing imported assets. Existing storage lifecycle
and recovery limitations remain documented; do not implement broad orphan sweeps
or delete historical artifacts as part of this change. No migration is required.

Paired activation, preset materialization and workflow name allocation serialize
on the Workspace with `FOR NO KEY UPDATE`. It still excludes another such writer,
while permitting the `KEY SHARE` check needed by audit/configuration foreign keys.
An ordinary `FOR UPDATE` Workspace lock can deadlock with a concurrent draft
operation holding its revision while committing an audit. Real two-connection
tests reproduce that failure and cover saved-pair/preset races with deletion,
plus distinct-name allocation for simultaneous starter copies. Revision, parent
and assignment locks and final state/hash rechecks remain unchanged.
