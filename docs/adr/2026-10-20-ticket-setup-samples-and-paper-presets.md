---
status: accepted
owner: project
updated: 2026-10-21
tags: [adr, loans, documents, onboarding]
related: [2026-09-22-ticket-template-authoring-experiment.md, 2026-10-17-loan-number-at-approval.md, ../implementation/loan-ticket-setup-20261020.md]
---

# Fictional ticket setup samples and reviewed paper presets

The owner authorizes the improvements identified in the
[19 October review](../implementation/loan-ticket-setup-review-20261019.md).
An empty Workspace must be able to configure printing without inventing a real
customer, numbered loan, approval or official document issue.

Provide a setup-administration-only fictional sample through the existing
validated document renderer. Its loan/customer/licence values are fixed fictional
data; the current Workspace ID binds revision assets to their existing boundary.
Sample requests never call the real loan projection/preparation or issue services.
They retain preview watermarks, fictional headings, no-store responses and explicit
sample headers. A request cannot combine sample mode with a real loan ID.

This does not relax the approval-numbering contract. Real drafts still cannot
print tickets or draft-loan PDF previews. An approved source preview remains a
separate operation with its existing access, evidence and address-selection rules.

Reuse the v4 customer-facing layout contract for a ready-made plain-paper A5
logical ticket. Offer A4 side-by-side and A5 sequential simplex presets without
requiring manual profile creation. The first choice also offers custom forms on
blank paper and preprinted stationery. Both start neutral v4 drafts and guide
operators through their own per-copy artwork, the existing editor and actual-size
paper presets. Preprinted guides appear in Design preview, never Print output.
Duplex/reverse content remains an explicit advanced review.

Fictional samples include preview-only photo placeholders and a bounded long-text
case. They contain no authorized photograph evidence and cannot satisfy official
rendering. A separate approved-source choice requires data-view authority before
querying/projecting loan facts; setup-only actors retain fictional previews.
Draft artwork upload/select uses existing validation and draft services, with
same-Workspace scope and no automatic stock/signature confirmations. Reuse never
copies another business's branding without a destination operator review.

GET review/sample requests do not save configuration. Continuing setup explicitly
saves a layout draft. A paper preset is materialized only on explicit activation,
under the existing Workspace lock, then composed with the existing atomic paired
publish/assign service. Reviewed hashes, compatibility, permissions, scope
precedence, audit rollback and unchanged retries remain enforced. Reuse an
identical current profile revision on retry. A failed activation rolls back any
new preset profile too. No new persistence model or migration is needed.

All schema >= 3 ticket previews honor an explicitly selected same-Workspace
draft/published profile. Without an explicit choice, real previews resolve the
loan series; fictional revision previews resolve Workspace paper defaults.
Setup-sample presets remain explicit. Legacy layout packaging is retained.

Existing issued artifacts and official loan calculations are untouched. Renderer
and browser acceptance establish software behavior, not physical alignment,
printer-driver configuration or statutory acceptance. No print confirmation is
fabricated or imposed as a lending-readiness gate.

## Preserve both ready-made designs, 21 October

The owner confirms that the production design to retain is the fixed built-in
ticket used without a custom assignment. Offer two named samples: Classic A4
(the existing fixed renderer) and Compact A5 (the existing local editable starter).
Preserve the fixed renderer's source and compact definition unchanged. Classic
fictional previews use the native field order and renderer with an additional
sample-only footer on every page; no loan/source projection or official issue is
created. The original fonts remain; a Tamil-specific sample directs users to the
regional-font compact starter rather than silently replacing missing glyphs.

Classic remains the existing fallback, with A4 portrait Original/Duplicate output
and normal content-driven pagination. It does not acquire a fictional editable
revision or paper profile. A fresh Workspace can explicitly keep that built-in
workflow without saving configuration. If any active published custom ticket is
assigned at Workspace, licence or series scope, explain its presence and require
ordinary review/retirement instead of disabling it through the sample choice.
Compact retains its existing editable-draft and paired-activation path, including
A4 side-by-side and A5 sequential presets. Existing saved PDFs and assignments
remain unchanged. The distinction between a built-in design and editable starter
is explicit in the guide and setup UI.

## Reusable neutral workflow examples, 21 October

Offer versioned first-party examples of plain-form A4 side-by-side and preprinted
A5 sequential printing. Author their generic artwork and registered-field recipes
in source; do not inspect/export customer Workspaces to populate a public library.
They demonstrate the retained JCL/JSK workflow patterns without claiming exact
client-layout or physical acceptance. Preserve Classic and Compact independently.

Use the established v1 layout pack inside the established v1 workflow envelope.
The same complete-workflow importer creates two inactive Workspace-owned drafts;
existing scope, audit, asset validation and paired activation remain authoritative.
GET samples/downloads use fixed fictional payloads without projecting any real
loan. Blank per-copy artwork is available for stationery rehearsal. No sample
declares that business headings or signature spaces are already on physical stock.
Future design changes use a new recipe version rather than mutating a published
Workspace revision or its issued artifacts. No model/migration is introduced.
