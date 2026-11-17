---
status: active
owner: project
updated: 2026-10-20
tags: [flows, loans, documents, printing]
related: [../STATUS.md]
---

# Custom loan documents: operator entry point

For a new Workspace, open **Settings → Documents & printing → Set up loan-ticket
printing**. Choose ready-made, your own form on blank paper (JCL-style), or values
on preprinted stationery (JSK-style). Follow the
[detailed workflow guide](document-printing-workflows.md), select A4/A5 paper/copies,
then continue to customization or the test-print/activation review. Fictional
samples work before any customer or loan exists and create no official issue.
Continue saves a layout draft; only **Use this template** publishes and assigns
the reviewed template/paper pair. Printer choice, matching paper, 100% scale and
duplex settings remain in the PDF viewer/driver. Check physical output there.

The landing page also shows current effective template/paper settings for a
selected series. Existing licence/series overrides remain in effect. The built-in
ticket remains available without custom setup. Real draft loans cannot print
tickets or draft-loan previews; fictional setup samples are separate.

Existing templates can use standard paper presets directly from **Use this
template**, without creating a named profile first. Custom starter creation opens
the visual editor; advanced JSON, assets, profiles and layout packs remain available.

After approval, use the **Print loan ticket** icon to the right of the loan
number or the labeled item in the loan row's **Actions** menu. It is available
for active loans with approval evidence,
including loans approved and disbursed together. Drafts and imported loans without
approval evidence do not show it. The **Loan documents** card retains ticket
access for other eligible states and reprints. Key facts and repayment
schedule appear when a saved schedule exists, including supported imported loans.
Each PDF opens in a new tab; check customer/loan identity, then download or print
from the PDF viewer. A loan ticket describes approved terms, not proof of disbursal.

The loan's collateral, valuation and history sections are expandable; the Loan
documents card and prominent ticket action remain visible. Release-document
section links open the containing history section automatically.
Printing does not record payment or change the loan's financial state. Existing
document issuance/reprint evidence remains authoritative. Physical printer settings
and paper alignment still need operator acceptance.

Open the Workspace's Settings, Documents & printing, then the Starter guide
on Document layouts. The same guide is linked from layout creation, Assets,
the overlay editor, and print-profile creation/detail screens.

The maintained beginner tutorial is rendered from
`templates/loans/setup/documents/_beginner_guide.html`; advanced reference and
recovery live in `templates/loans/setup/documents/guide.html`. Keep instructions
in sync with the detailed workflow guide and current supported contracts.

The tutorial follows this journey:

1. Choose one of the three supported workflows and create a neutral draft.
2. Use ready-made content or upload/select your own per-copy form/guide.
3. Edit registered fields and copy positions in the existing visual editor.
4. Review business/signature declarations and optional reverse content.
5. Preview fictional standard/long content with the chosen paper; test physically.
6. Activate the compatible pair together at the intended scope, then use ordinary
   document actions. Advanced Flow/overlay creation remains available separately.

Maintenance checks: generic advanced starters may use A4, while the three guided
ticket paths use logical A5. Page-size changes do not rescale overlay blocks;
dragging requires Save block. Review Original/Duplicate scope separately;
multi-page uploads do not auto-map copies. The older standalone profile-preview
path needs a published layout and approved source; guided paired review supports
fictional samples. Paper assignment supports Workspace/Series while layout
assignment also supports Licence. Printer guidance does not control the driver.
Physical acceptance remains separate from software validation.
