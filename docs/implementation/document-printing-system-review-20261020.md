---
status: active
owner: project
updated: 2026-10-21
tags: [implementation, review, loans, documents, printing, onboarding]
related: [loan-ticket-setup-20261020.md, ../flows/document-printing-workflows.md, ../adr/2026-10-20-ticket-setup-samples-and-paper-presets.md]
---

# Document printing system and workflow review

## Outcome and scope

The printing engine already supports the three requested workflows. The main
onboarding problem was asking a new operator to discover low-level layout,
asset, profile and assignment tools before understanding which workflow matched
their paper. This local change gives each workflow an entry, a neutral starting
layout, matching paper defaults, previews and a shared reviewed activation path.
The [operator guide](../flows/document-printing-workflows.md) explains the full
journey and the other supported document actions.

This review uses repository services, contracts and tests, plus the retained
accepted JCL/JSK transfer packs. It does not certify their current live assignments,
physical printers or legal wording. There is no production access/change, new
table, migration, printer agent, replacement renderer or lending-readiness gate.

## What the system supports

| Area | Current capability and boundary |
| --- | --- |
| Ticket design | Built-in documents, flexible flow layouts and precision overlays; v4 copy-specific fields, backgrounds, photographs, QR and signature-source declarations |
| Stock | PLAIN prints selected artwork and values; PREPRINTED omits guide backgrounds from Print output, with guides visible in Design preview |
| Paper | A5 sequential or A4 side-by-side Original/Duplicate pairs; simplex or explicit Terms/D3 backs for duplex; actual-size versus proportional-fit contracts |
| Selection | Layout precedence Series → Licence → Workspace; paper precedence Series → Workspace → built-in; these are different resolution rules |
| Reuse | Draft creation, published-revision cloning, sanitized layout/asset packs; destination review and paper selection remain necessary |
| Official output | Eligible source/evidence preparation, compatible published assignments, captured source/layout/profile identity, saved PDF artifact and integrity checks |
| Reprints | Existing official artifact returned as saved bytes; new settings do not rewrite historical PDFs |
| Preview | Ticket-only fictional samples, separate authorized real-source previews, design/print modes; previews do not create official issues |
| Other documents | Receipt, release, renewal and auction layout workflows; separate KFS/schedule, labels, Party Khata and statutory-report readers |
| Imported sources | Explicit reconstructed preview/imported-copy actions and labels; never a fabricated original native issue |
| Recovery | Evidence/history, diagnostics and explicit audited fixed/legacy recovery paths; no silent fallback on failed integrity |

The ordinary data path remains:

```mermaid
flowchart LR
    A[Authorized eligible source] --> B[Projection and selected evidence]
    B --> C[Resolved layout and paper settings]
    C --> D[Compatibility and rendering]
    D --> E[Saved official issue and PDF]
    E --> F[Exact artifact reprint]
    S[Fictional setup payload] --> P[Preview renderer]
    C --> P
    P --> U[Unofficial sample PDF]
```

Implementation remains in ordinary Django views/forms and existing services:
`web/ticket_setup.py`, `services/ticket_setup.py`,
`documents/ticket_setup.py`, `web/document_layout_setup.py`,
`services/ticket_template_activation.py`, `services/ticket_documents.py`, and
the established layout/profile/rendering/issuance modules. Setup authorization
does not imply permission to read customer records. Workspace scoping, immutable
artifacts, source checks and current runtime RLS contracts remain in force.

## Confirmed gaps repaired in this checkout

1. **Unclear first choice.** Documents & printing and ticket setup now show the
   requested ready-made / own blank-paper form / preprinted stationery choices.
   JCL/JSK names explain patterns; their private branding is not copied.
2. **Custom workflow required manual wiring.** A small draft-only service validates,
   stores and selects an upload for Original, Duplicate or both. The guide links
   to the established per-copy visual editor. Preprinted defaults to sequential
   A5; own-form defaults to side-by-side A4; both use actual-size presets.
3. **No useful empty-Workspace preview.** Fixed fictional scalar values and
   explicitly fictional photo media now work with photo-bearing v4 layouts.
   Sample media has no authorized image evidence and fails official rendering.
   Standard and long-text cases exercise different content without business rows.
4. **Selected paper could disagree with preview.** Schema-3 and v4 preview paths
   honor the same selected same-Workspace profile/preset used in review.
   Conflicting selectors fail; normal real-source resolution retains series scope.
5. **No paper profiles in a new Workspace.** Reviewed presets are available without
   a separate profile-creation detour. Explicit activation materializes/reuses a
   matching profile under the existing lock and atomic publish/assign service.
6. **Real versus fictional source was unclear.** Paired review has a separate
   deliberate approved-loan selector. It is hidden and unqueried without data-view
   authority; real preview requires that authority before projecting a source.
   Existing detail/editor sample-source selectors receive the same restriction.
7. **The explanation was fragmented.** The in-app guide and repository flow now
   cover artwork preparation, copy scope, signature/business declarations, stock,
   duplex, activation precedence, packs, imported output, reprints and recovery.

These are onboarding/preview/configuration changes. They do not relax real-draft
print prohibition, approved evidence, required photos, signature confirmation,
content overflow or historical artifact integrity.

## Improvements to do next, in order

The six follow-up improvements below are now implemented locally. Remaining
rows describe future work and acceptance criteria, not delivered features.

| Priority | Improvement | Why and acceptance criterion |
| --- | --- | --- |
| Implemented locally | Complete neutral starter library | JCL-style plain A4 and JSK-style preprinted A5 examples include generic artwork, positioned fields and matching paper. Preview without source records; copy through the existing workflow importer into two inactive drafts, then customize and review activation. Classic/Compact remain preserved separately. |
| Implemented locally | Printer alignment aid | Selected-paper/copy/duplex PDF, horizontal/vertical 100 mm scales and 10 mm paper grid; feed/flip guidance and existing profile notes. Physical printer acceptance remains open. |
| Implemented locally | Complete workflow packs | Versioned bounded envelope around the unchanged layout pack plus canonical paper definition; validate before writes, import two inactive destination-owned drafts, resolve local name collisions, then explicitly review/activate. Layout-only packs remain supported separately. |
| Implemented locally | Better field-editing assistance | Optional logical grid, 0.1/0.5/1/5 mm nudges and arrow keys, visible copy badges, page-edge clamping and unsaved-change guidance. Existing Save block and server validation remain authoritative. |
| Implemented locally | More useful sample cases | Seven fictional cases cover standard/long, address/contact, large amount/words, Tamil, absent-photo placeholders and dense collateral. Complete content and deliberate overflow rejection are tested. Arbitrary content/font acceptance remains separate. |
| Implemented locally | More explicit effective scope | Configuration-only series impact preview shows retained overrides and proposed settings, bounded to 100 rows with totals. Activation still rechecks all series and exact saved reprints remain historical. |
| Implemented locally | Draft cleanup and revision usage | Review/delete never-published unreferenced layout/paper drafts, retain audit and clean only their own unshared artwork after commit. Assignment scopes distinguish publication from current selection; retirement reviews and rechecks affected assignments. All 242 focused printing cases pass. |
| Later | Broader real-source preview usability | Improve searchable source selection beyond the latest 20 approved loans and make address/photo choice states clearer. Reuse authorized selectors and existing address evidence; keep actual data an explicit separate choice. |
| Later | Consistent non-ticket onboarding | Add genuinely fictional payloads for receipt/release/renewal/auction previews with document-specific rules. Current non-ticket previews require eligible real events. Avoid creating financial events merely to demonstrate printing. |
| Later | Clearer issue versus reprint history | Surface saved issue identity, source date, layout/profile revision and integrity state in one operator explanation. Keep exact reprint separate from a newly justified issue or imported reconstruction. Test changed source and unavailable storage. |
| Later | Storage failure recovery | Audit binary writes that outlive rolled-back database transactions; stage/clean only proven orphaned task assets or use existing storage lifecycle patterns. Database atomicity is not atomicity of object storage. Never sweep historical files based only on a missing current assignment. |
| Measure first | Rendering performance | Measure preview latency, asset reads, font work and large table behavior with representative inputs before adding caches/queues. Keep source/profile/media hashes and authorization in any future reuse key. Large statutory reports already have a separate background architecture. |
| Later | Translation and accessibility acceptance | Translate new copy through the existing catalogs and validate keyboard use, mobile setup, screen-reader labels and Hindi/Tamil PDF shaping using real target fonts. Translation tags alone do not establish translated or correctly shaped output. |

Keep device calibration separate from document content. A simple offset adjustment
can be useful only if it has explicit scope, units, preview behavior and an audit
story; do not silently mutate a historical profile or globally shift every user.
Direct print agents, printer discovery and per-device persistence should follow
demonstrated operator need, not be prerequisites for the three supported paths.

## Acceptance and remaining limits

| Workflow/boundary | Software acceptance |
| --- | --- |
| Ready-made | No-source sample; one A4 or two A5 pages; explicit paired activation; exact saved-artifact regression |
| Own form | Validated per-copy upload, invalid-upload rejection, selected plain actual-size profile, background present on both copies |
| Preprinted | Selected actual-size A5 profile, guide shown only in Design, guide absent from Print, reviewed activation |
| Photo layouts | Fictional placeholders in preview; fictional media cannot satisfy official output; ordinary required/optional evidence checks retained |
| Authorization | Setup/CSRF, restricted source access, same-Workspace lookups, real drafts denied, immutable published revisions |
| Configuration | Stale hashes and incompatibility rejected; failed preset activation rolls back; retry does not duplicate profiles |

The [delivery record](loan-ticket-setup-20261020.md) records final test counts and
local browser/PDF evidence. Software preview success cannot establish physical
alignment, duplex feed behavior, QR scanning on paper or acceptance of business
wording. Those remain explicit operator checks on the intended printer and stock.
