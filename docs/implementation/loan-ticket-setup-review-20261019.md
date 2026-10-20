---
status: review
owner: project
updated: 2026-10-19
tags: [loans, documents, printing, onboarding, review]
related: [../STATUS.md, ../flows/loan-document-printing.md, ../flows/first-loan-setup.md]
---

# New Workspace loan-ticket printing review

Retained during the 20 October local reconciliation as a dated review against
the explicit source/release below. Current origination/closing releases and CI
changes remain intact. This document does not claim those later changes repair
the printing findings or establish current production/physical acceptance.

## Assessment and scope

Loan-ticket printing is available without creating a custom layout. Custom setup
is discoverable, but the first-use experience requires too much understanding of
revisions, logical layouts, physical profiles and publication. A new business
cannot preview its proposed ticket before it has an eligible approved loan.
The standard starter also has a confirmed preview/profile mismatch.

Reviewed on 19 October using source at `ed585f33` and the fictional local
`local-origination-review` Workspace on port 8128. The relevant preview,
activation, starter and document-list/detail files have no diff against the
production release recorded in STATUS, `b0d572940dd2ed3f33f8e860d6a1a3ba6202e1b2`.
This is a local UI/source review, not a live production printing acceptance.

Only two synthetic configuration drafts were created: layout revision 5,
**Ticket setup review 19 Oct - starter**, and print-profile revision 5,
**Ticket review - A4 plain paper**. Neither was published or assigned. No loan,
approval, disbursal, official document issue, production setting or physical
printer job was created by this review.

## Observed journey

| Stage | Current experience | Effect on a new user |
| --- | --- | --- |
| Discover | Settings exposes **Documents & printing**; the setup checklist puts document review under optional finishing touches. | Reasonable location, but neither entry establishes that a built-in ticket is already available. |
| Enter | **Loan document layouts** offers issued documents, profiles, guides, diagnostics, starter creation and ZIP import. Its explanation leads with immutable published revisions and recovery PDFs. | The user reaches a configuration console before a first-print explanation or visible ticket sample. |
| Create | Starter creation asks for document type, Flow versus Exact PDF overlay, and an optional precision-overlay mode. | These are implementation choices without a visual example of the result. |
| Edit | Creating the default Flow starter redirects to a revision page whose main edit form is JSON. **Visual Flow editor** is a separate link. | The default path appears to require coding, despite an existing visual editor. |
| Choose paper | **Use this template** requires a saved paper profile. With no profiles, its selector contains only the empty option. | The built-in print profile cannot satisfy this selector; the user must leave and create a custom profile. |
| Create paper profile | A separate form offers A5/A4 compositions, paper stock, scaling, flip-edge guidance and an operator note. | Useful controls, but there is no contextual return to the originating layout. |
| Preview | Layout preview needs an eligible source loan. The profile detail preview needs both an approved sample loan and a published logical layout. | A brand-new Workspace cannot rehearse printing before its first agreement. Draft-pair preview exists through activation, but is harder to discover. |
| Review activation | A single review page describes paper, orientation, copies, stock, scaling and assignment scope; it can publish and assign both drafts together. | This is a good existing foundation, but the standard Flow preview does not honor the selected profile. |
| Print | After approval, **Print loan ticket** opens a PDF. Printer selection, paper, scale and duplex settings are handled by the PDF viewer/driver. | Saving a profile does not install, select or configure a physical printer. This boundary needs a short practical test-print guide. |

Setup requires the existing Workspace administration permission. Daily printing
and reprinting should continue through the existing loan document access rules;
the first-use improvement should not grant setup privileges to ordinary staff.

## Confirmed functional defect: standard preview ignores selected paper

Priority: **P1**, because the output offered for checking alignment can differ
from the profile the operator is about to activate.

Reproduction:

1. Create the default **Loan ticket / Flow document** starter, which uses schema 3.
2. Create a plain-paper **A4 landscape side-by-side (simplex)** profile with FIT scaling.
3. Open **Use this template**, select that profile and review the selection.
4. The review correctly describes A4 landscape and Original + Duplicate.
5. Its **Print preview** link passes `profile=<revision>&mode=print` to the
   layout preview endpoint, but that endpoint uses the built-in A5 profile.

The offline probe invokes the actual undecorated preview view with a synthetic
payload and mocked source/asset lookup, then uses the actual renderer. It finds:

| Output | Pages | Dimensions per page |
| --- | --- | --- |
| Current schema-3 preview, explicit A4 profile parameter | 2 | 148 × 210 mm (A5 portrait) |
| Same payload/layout rendered with the selected profile | 1 | 297 × 210 mm (A4 landscape) |

In [document_layout_setup.py](../../apps/tenant_apps/loans/web/document_layout_setup.py),
`document_layout_preview` initializes the built-in profile for schema >= 3, but
loads the requested/resolved profile only inside the schema >= 4 branch.
[use_template.html](../../templates/loans/setup/documents/use_template.html)
offers the selected-profile preview to all eligible schema >= 3 layouts.
[document_issuance.py](../../apps/tenant_apps/loans/services/document_issuance.py)
resolves the actual profile for official issues. This is a preview fidelity gap;
the renderer can already produce the requested composition.

Proposed repair: honor explicit profiles for every compatible schema >= 3 layout,
retain same-Workspace/state validation and clearly define how a preview without
an explicit profile resolves its effective series/Workspace/default paper.
Keep schema-4 preparation and design-preview behavior intact. Cover A4/A5,
simplex/duplex, draft selection, unauthorized profile IDs and unchanged official
reprints in focused regressions.

## Other improvements, in priority order

1. **Preview without business activity (P1).** Provide an unmistakably fictional,
   watermarked sample for setup, using the same validated layout/profile renderer.
   It must not require creating a Party, approving a loan or issuing an official
   document. The current no-source preview returns HTTP 409 with “Create an
   eligible source document before previewing this layout.” Explicitly label
   sample data versus a selected real approved loan.
2. **A usable default and one setup path (P2).** Start with a visible built-in
   ticket sample and plain-language A4/A5, copies and one-/two-sided presets.
   Allow the first-use path to choose supported defaults without manually
   inventing a named profile. Create any needed revision through existing services.
   Preserve template selection when paper settings need adjustment.
3. **Visual editing first (P2).** Open the existing visual editor after starter
   creation. Keep JSON, import/export, hashes and diagnostics in an advanced area.
   Explain plain paper versus preprinted paper with examples before exposing
   precision coordinates and assets.
4. **Show what is active (P2).** On the landing page, show the current effective
   template and paper/copies together, with a series selector when overrides exist.
   Show the actual result for each intended series; a Workspace default change
   does not replace existing licence/series overrides.
5. **A customer-facing starter (P2).** The standard schema-3 starter includes
   required internal source IDs and approval fingerprint fields. The production
   projection gives them readable labels, but their prominence is still unsuitable
   as the primary new-user example. Review an appropriate customer-facing preset
   using the existing schema-4 evidence rules; retain internal approval/source
   evidence rather than weakening required bindings in older schemas.
6. **Finish with physical verification (P2).** Present exact paper, copies, page
   count, 100% scale and applicable duplex guidance beside a test PDF. Explain
   that Rokkad creates the PDF while the viewer/driver controls the printer.
   An operator's test-print confirmation can record their review; it must not
   imply automatic hardware detection, statutory compliance or guaranteed alignment.

## Proposed first-use flow and acceptance

Use one short path: **Choose ticket → Paper and copies → Sample preview / test
print → Review and use**. Keep the existing advanced designers available.

- An empty Workspace can inspect and download a sample without any loan writes.
- The recommended built-in ticket is visible immediately; customization remains optional.
- Preview dimensions, page count and surfaces match the selected profile for all
  supported configurable ticket schemas. The PDF remains visibly unofficial.
- A user can finish the recommended path without JSON, manual asset keys or
  understanding revision hashes.
- Activation reuses the existing atomic publish/assign service, stale-hash checks,
  compatibility validation and tenant/access boundaries.
- The result shows its effective scope, existing overrides and an ordinary route
  to **Print loan ticket** after approval. Already-issued PDFs retain their exact bytes.
- Physical acceptance is checked on the intended printer and paper before claiming
  alignment; existing lending readiness does not gain a mandatory custom-print gate.

## Evidence and limitations

The offline probe is retained locally at
`.tmp/ticket-setup-review-20261019/check_preview.py`. Run with:

```powershell
.\.venv314\Scripts\python.exe .tmp/ticket-setup-review-20261019/check_preview.py
```

It uses `django_project.settings.test`, unreachable dummy database credentials,
mocked source lookup and fictional fixtures. No database connection is required.
It produces the dimension comparison and no-source 409 evidence, then runs 51
existing layout, print-profile contract and document-issuance tests: **all pass**.
These existing tests do not establish that the preview mismatch is fixed.
New regression coverage belongs with the repair.

Local artifacts are under `outputs/ticket-setup-review-20261019/`: `probe.json`,
`actual-flow-preview.pdf/png` and `expected-selected-profile.pdf/png`. These are
offline fixture outputs, not downloaded customer tickets or screenshots. Their
field labels come from the test fixture and are not an assessment of production
label wording.

The browser walkthrough verified draft creation and the paired activation review.
Direct PDF-viewer inspection was stopped by a browser-extension UI restriction;
page geometry was instead verified through the actual view/renderer probe.
No activation, official first issue/reprint, fresh-user permission matrix, mobile
walkthrough or physical printer acceptance was performed. Existing service/source
and focused tests support the described safeguards; broader delivery checks remain
necessary when the proposed improvements are implemented. No application code was
changed or deployed in this review.
