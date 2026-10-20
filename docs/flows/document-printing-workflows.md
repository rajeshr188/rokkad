---
status: active
owner: project
updated: 2026-10-21
tags: [flows, loans, documents, printing, onboarding, guide]
related: [loan-document-printing.md, loans-document-layout-operator-guide.md, ../implementation/document-printing-system-review-20261020.md]
---

# Document printing workflows: setup, customization and daily use

This guide describes supported printing capabilities and the three guided ticket
paths implemented in the local ticket-setup checkout. That checkout is not yet
integrated or deployed; an older installation may expose the same designers and
paper settings without the three-choice entry page. JCL/JSK descriptions refer to
their retained accepted configurations, not a new inspection of live assignments.

Open **Settings → Documents & printing** in the intended Workspace. An Owner or
authorized setup administrator configures templates; ordinary staff use document
actions under their existing permissions. Custom ticket setup is optional. A
built-in ticket remains available for an eligible approved loan.

## 1. Choose the workflow that matches your paper

| Choice | Paper loaded into printer | What Rokkad prints | Starting point |
| --- | --- | --- | --- |
| Use Rokkad's ready-made ticket | Blank A4 or A5 | A complete ready-made ticket with actual agreement details | No artwork upload; optional visual customization |
| Print my own form on blank paper — like JCL | Blank paper | Your form artwork and the agreement values together | Your blank form PDF/image; align fields over it |
| Fill my preprinted stationery — like JSK | Stationery already containing the form | Values only, positioned in existing spaces | Optional blank stationery scan as an alignment guide |

Paper size alone does not choose a workflow: an A5 data-only PDF is different
from a complete A5 form. A4 landscape can already contain two logical tickets;
do not ask the printer driver to put two PDF pages onto it again.

**Layout** means content, positions, fonts, backgrounds and copy-specific fields.
**Paper settings/print profile** means paper size, copies, page order, one-/two-
sided packaging, stock and scaling. Setup activates the compatible pair together.
Each guided copy uses a logical A5 page (148 × 210 mm); two copies fit side by
side on A4 landscape (297 × 210 mm).

### Check printer scale and feed before alignment

Open **Printer alignment ruler and grid** from setup, customization or paired
review. Review/customization links use selected paper, including copy order and
duplex backs; the initial setup link uses its A4/A5 paper choice.

1. Use blank test paper matching the PDF size; print at Actual size / 100%, one PDF
   page per sheet. Disable Fit, booklet and extra pages-per-sheet.
2. Measure the horizontal and vertical 100 mm rulers. Grid spacing is 10 mm on the
   physical paper. If dimensions differ, correct viewer/driver scale first.
3. Mark the feed edge. For duplex, hold front/back to the light, check page labels
   and test long-/short-edge feeding. PDF labels cannot detect feeding behavior.
4. Compare a fictional ticket with the form. The paper grid is a physical
   reference; the editor grid uses logical ticket coordinates. Do not copy an
   unmeasured paper offset blindly into every frame.
5. Record printer, tray, stock, feed and flip notes in the saved paper profile's
   **Printer guidance**. Clone a published profile before editing it. Guidance
   does not configure a workstation or certify a test print.

## 2. Ready-made ticket: quickest first print

1. Choose **Use Rokkad's ready-made ticket**, give it a recognizable name and select
   A4 landscape (one sheet, Original left and Duplicate right) or A5 portrait
   (two sheets, Original first and Duplicate second). Both defaults are one-sided.
2. **Update sample selection** after changing paper. **Open fictional sample PDF**
   shows the selected composition without creating a Party, loan or official issue.
3. Continue to save an editable draft and open the activation review. No paper
   profile needs to be created manually. Use the visual editor if you want to
   customize content; save edits before reopening the preview.
4. Test the PDF on the intended printer. Review scope and choose **Use this template**.
   This publishes and assigns the layout and paper together. Saving a draft alone
   does not change counter printing.

The standard preset can proportionally fit a logical page. Custom stationery
uses the stricter actual-size choices described below.

## 3. Your form on blank paper: JCL-style

### Prepare artwork

Use your own blank form, with correct business/licence wording. Supply Original
and Duplicate artwork separately, or reuse one file for both if identical. For
the guided presets, prepare one A5 page per copy at its intended physical size.
An existing combined A4 image must be split into its two copy-sized forms first;
uploading a multipage PDF does not map its pages to different copies automatically.
The current background renderer uses the first page of each selected PDF asset.

Supported uploads are PDF backgrounds up to 10 MB and PNG/JPEG up to 5 MB
(images also have a 20-megapixel limit). PDF assets accept up to four pages, but
that validation limit is not automatic copy/page mapping. Do not upload completed
customer tickets, borrower photographs or another Workspace's branding as artwork.

### Build and align

1. Choose **Print my own form on blank paper**, name it, choose paper, and continue.
   This creates a neutral precision-layout draft; it does not clone JCL's private
   artwork, licence details or settings.
2. In the guided customization page, choose Original, Duplicate or Both copies,
   then **Upload and select artwork**. The asset key is handled automatically.
   The page confirms which copies have artwork attached.
3. Keep that guide open and open the visual editor in its separate tab. Use
   Original/Duplicate tabs. Position and size fields in millimetres; a frame set
   to Both moves on both copies. Save each frame/settings change.
   Enable the optional **10 mm alignment grid**. Focus a frame and use arrow keys,
   or its move buttons, with the chosen 0.1/0.5/1/5 mm increment. Movement stays
   within the page and updates inputs; **Save block** is still required. Copy
   badges show whether the change applies to Original, Duplicate or Both.
4. Select the needed customer/relationship/address/contact block, loan number/date,
   principal, amount in words, tenure, collateral descriptions/weights/appraisal,
   customer/collateral photos and loan-number QR. Use registered fields rather
   than typing sample financial values as permanent text. Hide redundant labels
   when the form already supplies them. Remove unneeded frames.
5. Review business information and signature areas. If artwork already includes
   both signing areas, choose that source for each copy and explicitly confirm it.
   Background changes require renewed confirmation where its evidence changes.
   Keep editable frames where the artwork does not provide signing space.
6. Return to the guide for fictional Print preview and long-text tests. Choose
   **Continue to paper and activation review**. Plain actual-size A4 defaults
   produce Original left/Duplicate right; plain actual-size A5 defaults produce
   Original then Duplicate on separate sheets.
7. Check physical output at 100%, then activate at the intended scope.

The accepted JCL example uses A5 logical copies, A4 landscape plain paper,
one-sided, ACTUAL_SIZE. Four artwork assets are retained (Original, Duplicate,
Terms and D3); its front-only profile prints neither back. Saved assets alone
never enable reverse printing.

## 4. Preprinted stationery: JSK-style

1. Choose **Fill my preprinted stationery**. Select the actual sheet size; the
   entry link defaults to two A5 portrait sheets, matching the JSK example.
2. Continue to a neutral precision-layout draft. Optionally upload a blank scan
   or PDF of each copy as a guide. Keep scan dimensions/perspective faithful to
   the paper; the application cannot detect or correct a skewed photograph.
3. Open the visual editor and position Original and Duplicate independently.
   Confirm frame copy scope before moving it. A JSK-style Duplicate summary uses
   the registered **Loan summary label** field with Duplicate-only scope.
4. If business headings already exist on both physical copies, review the
   **Business name already on preprinted paper** confirmation and remove duplicate
   printed name/address/contact frames as appropriate. It does not waive other
   required agreement information. Review signature areas separately for each
   copy; confirm preprinted signing spaces only when actually present.
5. **Design preview with guides** shows the stationery behind fictional values for
   alignment. **Print preview** and the final print PDF suppress guide backgrounds.
   A data-only PDF can look sparse on a blank screen; that is expected.
6. Use the preprinted ACTUAL_SIZE profile, not a plain-paper profile. Load the
   stationery and print one PDF page per physical sheet at 100%. For the JSK-style
   A5 setting, Original is page 1 and Duplicate page 2; print one-sided.
7. Check text/photos/QR, feed direction, alignment and signature clearance on both
   copies, adjust and retest, then activate the reviewed pair.

No guide is required to produce data-only output. A physical stationery change
requires another operator review even if the digital guide has not changed.
Rokkad cannot detect which stock is actually loaded in the printer.

Both accepted JCL/JSK layouts explicitly omit the dynamic printed interest-rate
frame. The editor supports that deliberate choice without changing the approved
rate retained internally. Another business should review its own wording; do not
inherit a hard-coded rate from sample artwork or assume the choice certifies legal
requirements. Tenure, applicable required business fields and internal evidence
remain governed by the validated layout/loan contracts.

## 5. Preview choices, photographs and difficult content

- **Fictional sample:** no business records are needed or created. Photo frames
  display **Photo sample** placeholders, not real customer pictures. Placeholder
  media cannot satisfy official-print photo requirements.
- **Long-text sample:** exercises long names/contact blocks, multiple collateral
  descriptions and the Duplicate summary. Inspect the entire content on each copy.
  A successful example does not prove that an arbitrary number of items will fit.
- **Test representative content:** paired review/customization also offers long
  address/contact, large amount/words, Tamil text, absent-photo placeholders and
  five collateral items. Include the relevant fields to see address/contact or
  amount-in-words differences. Inspect regional text visually; a test case is not
  certification of every font/language combination. Dense content can expose an
  undersized frame; retain all facts and adjust the layout. Absent-photo sample
  media remains explicitly fictional, never authorized official image evidence.
- **Approved-loan preview:** deliberately choose an authorized approved source in
  the review's separate selector (latest 20), or use its loan/editor path. This
  reads actual details, can ask for an address, and does not create an issue.
- **Design versus Print:** guide-only assets appear in Design, while preprinted
  Print output omits them. Actual-size compatibility remains enforced.

Real draft loans cannot print tickets or draft-loan PDF previews. Fictional setup
samples do not bypass approval/numbering. Real photos use authorized source
evidence; a genuinely absent optional photo may be blank, but an unavailable,
corrupt or changed selected photo is not silently replaced. Do not upload a sample
photo into a Party or approval merely to test a layout.

Test long names, addresses, regional text, long collateral, amounts in words,
photo absence and QR scanning. Use wrapping/shrinking within readable limits or
increase/rearrange the available space. An overflow error is a reason to adjust
the layout, not to discard text. No automatic continuation-sheet guarantee is
provided for exact stationery. The canvas is an editing aid; inspect the PDF too.

## 6. Duplex, reverse pages and other paper combinations

The advanced **Manage paper settings** screen supports:

| Composition | PDF page order / arrangement |
| --- | --- |
| A5 Original + Duplicate, simplex | Original front; Duplicate front |
| A5 Original/Terms + Duplicate/D3, duplex | Original front; Original Terms back; Duplicate front; Duplicate D3 back |
| A4 landscape side-by-side, simplex | Original front left + Duplicate front right |
| A4 landscape side-by-side, duplex | Front pair; Original Terms left + Duplicate D3 right on reverse |

There are also retained single-copy/legacy packaging contracts used by supported
compatibility paths; the ordinary profile-creation form exposes the four pair
compositions above. Do not alter an old layout merely to replace its legacy mode.

Configure and review the actual reverse content first. Duplex needs explicit
long-/short-edge or verify-on-printer guidance. Test both sides; driver behavior
cannot be determined from the PDF. JCL's retained Conditions artwork includes
fixed rate wording and needs its own review before using backs. Uploading it or
choosing a different profile does not validate that wording.

ACTUAL_SIZE requires compatible logical/physical slot dimensions. FIT may resize
a design and is unsuitable as an unnoticed repair for preprinted alignment.
Profile instructions are operator guidance, not commands sent to a printer.

## 7. Activate, reuse and change safely

**Use this template → Review selection → Use this template** is the paired path.
Review paper, stock, copy order, scaling and Workspace/default or series scope.
The final POST rechecks authorization, hashes and compatibility; failed activation
rolls back database publication/assignment and a newly materialized preset.

Layout precedence is **Series → Licence → Workspace**. Paper-profile precedence
is **Series → Workspace → built-in**. A Workspace default does not overwrite
existing narrower overrides. The landing page's series selector shows effective
settings. Default paired activation supports Workspace/series; advanced layout
assignment retains licence scope. Inspect each affected series before assuming
one Workspace change covers it.

Expand **Which series will use these settings?** in paired review. Each row shows
the selected template/paper or an existing narrower override that will remain.
Compatibility problems are shown before activation. The configuration-only list
is bounded to 100 rows with a total; final activation still validates all series.

For another approved layout, clone its published revision, edit the draft and
activate a compatible pair. Export/import sanitized layout packs to reuse a
design: imports create drafts with destination-owned assets, not active settings.
A layout pack does not include a ready-assigned paper profile, customer data,
official issues or permission to copy another business's branding. Select/recreate
the matching paper settings and review business/static wording in the destination.

To transfer both together, select the intended pair in **Use this template**, then
expand **Reuse this design and paper in another Workspace** and choose **Export
complete workflow ZIP**. In the destination, choose **Reuse a complete printing
workflow** from Documents & printing. Import the ZIP (up to 20 MB), optionally
rename the local layout, and review the two inactive drafts. Existing assignments
do not change on import. Review/edit business wording, every copy, stock and
signature declarations; then preview, physically test and explicitly activate the
pair. Packs include uploaded artwork and printer guidance: share only material
you are authorized to reuse. Repeated imports create fresh drafts with distinct
local names when names already exist. Workflow ZIPs
use their dedicated importer; old layout-only ZIPs keep the advanced importer.

## 8. Daily documents and the wider printing system

| Document/workflow | Source/action | Custom ticket setup applies? |
| --- | --- | --- |
| Native loan ticket | Eligible approved agreement → Print loan ticket | Yes; first official issue retains its exact PDF |
| Imported loan preview / imported copy | Eligible frozen, reconciled opening evidence; separate labeled actions | Resolves ticket layout/paper; not a fabricated native approval or original issued PDF |
| Repayment receipt | Recorded eligible repayment event | Configurable document layout; not the ticket paper/copy profile |
| Release memo | Recorded release | Configurable document layout |
| Renewal agreement/memo | Recorded renewal | Configurable document layout |
| Auction notice / recovery memo | Eligible notice/auction/recovery source | Configurable document layout; separate statutory steps remain separate |
| Key facts, repayment schedules and recorded-position documents | Applicable saved agreement/schedule/recorded evidence | Their own supported readers; not every output uses the ticket designer |
| Collateral/storage labels, Party/Khata statements | Corresponding label or statement action | Separate layouts/actions; do not use ticket profiles to configure them |
| Statutory notices, Form E current reports and saved physical books | Their explicit statutory/report/book workflows | Separate; current report generation and saved print batches have different evidence meanings |

The generic layout creator supports ticket, receipt, release, renewal and auction
document types. Flow layouts suit flexible tables/content; precision ticket
overlays suit exact stationery. Non-ticket previews still require their eligible
source events; this implementation's fictional samples are loan-ticket samples.

Imported previews are marked reconstructed/unofficial. **Print imported loan copy**
uses the explicit **Reprinted from imported records** footer. Neither is an exact
reprint of a missing original or a new native issue/approval. Follow its source
eligibility and missing-evidence limits.

## 9. Reprint, recover and troubleshoot

Normal reprinting returns the saved official PDF bytes, with their historical
layout, paper and captured source evidence. Changing a customer, licence or current
template does not rewrite old issues. A changed agreement/source can have a
different issue identity; it is not permission to edit old artifacts.

| Symptom | Check / next step |
| --- | --- |
| Everything is shifted or scaled | Match paper size/orientation; use 100%; disable Fit/booklet/pages-per-sheet; verify stock feed and logical page dimensions |
| Form prints over preprinted text | Review PREPRINTED versus PLAIN stock and inspect Print preview; remove duplicate literal/header frames after proper confirmation |
| Missing form on blank paper | A preprinted/data-only profile omits guides; choose the intended plain-paper workflow |
| Only one copy moved | Review frame copy scope and the selected Original/Duplicate tab; save the change |
| Photo sample is shown | You are viewing a fictional preview; actual output needs its own authorized photo evidence |
| Real photo unavailable | Repair the actual authorized source/storage evidence; do not substitute unrelated photos or bypass required-photo rules |
| Empty paper choices | Standard presets are available in paired review; custom duplex/preprinted profiles remain in Manage paper settings |
| Layout/profile incompatible | Correct stock, signature declarations, page sizes and selected copy/back content; do not force an incompatible assignment |
| Artwork changed after signature confirmation | Review and reconfirm actual signing spaces for the changed artwork |
| Long text overflows or becomes too small | Enlarge/reposition frames or choose a suitable flexible layout; never trim agreement/collateral facts |
| New settings appear unused | Check series/licence overrides and whether this is an exact saved reprint rather than a new issue |
| Stored artifact unavailable or hash mismatch | Use Issued documents/Evidence and Integrity diagnostics; keep evidence, repair storage or use an explicitly authorized recovery path |

The existing Owner/Admin fixed-renderer and legacy-profile recovery paths are
explicit and audited; use the advanced guide for their limits. They are not silent
fallbacks and do not certify a new template or erase old issue evidence.

No setup action installs a driver, chooses a physical printer, sends a job directly,
calibrates margins automatically or certifies statutory compliance. Physical paper,
printer and business-wording acceptance remain operator responsibilities.
