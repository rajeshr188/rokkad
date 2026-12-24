---
status: active
owner: project
updated: 2026-12-24
tags: [flows, loans, documents, printing, onboarding, guide]
related: [loan-document-printing.md, loans-document-layout-operator-guide.md, ../implementation/document-printing-system-review-20261020.md]
---

# Document printing workflows: setup, customization and daily use

## Standard in practice

Open Documents & printing or Review pawn ticket and print a sample during
first-loan setup. Review the register, trading details and licence. Choose
the loaded paper, optional regional name and logo. Download the full sample.
Verify both copies at actual size before confirming. Returning from first-loan
setup preserves the wizard. Restore previous setup applies to the same
register and session while the saved settings still match.

For repeat printing use the saved loan. Print ticket and labels opens
separate jobs for different paper. If a PDF fails, retry from the same
loan without repeating origination or payout.
See [practice and release limits](../implementation/standard-ticket-integration.md).

## Check the current setup first

Changing a layout, paper or active revision checks the final combination
for affected defaults and registers before saving. If a change conflicts
with inherited settings, the previous assignments remain. Review design
and paper together, including any register overrides. Restoring a previous
setup follows the same checks. Reprint an issued ticket from its stored PDF.
The [Standard samples](../product-review/printing/standard/index.html)
are offline proofs only.

Owners and authorised setup administrators can change printing settings.
Counter staff use the existing loan document permissions. Setup is optional.

Open **Settings / Documents & printing**, select the register and choose **Show settings**.
Check the design, paper source, copies and background before opening **Preview
& print sample**. The workspace default can differ from individual registers.
Classic A4 uses its own paper. The built-in two-sheet A5 choice is a fallback
for configurable tickets.

Use **Edit a copy** to keep the selected paper and register while changing a
design. **Change paper or register** opens a separate selection step. Review
the affected registers, print a sample at 100% and activate explicitly.
Cancelling leaves the draft available and keeps the current setup. If another
owner changes the assignments, reload the review and check the scope again.

To restore a published pair, open its saved design, select **Use this template**,
choose the earlier paper and scope and repeat the test and activation. Explicitly
assigning a pair to a register creates an override. Review retirement impact
before removing existing assignments to return to inherited or built-in settings.

From a current loan use **Documents & history** to preview, open, download or
retrieve a previous issue. If printing fails, reopen the saved PDF or retry
from the loan. Never repeat the payout to obtain another print.

## Choose by what is already on the sheet

Open **Manage paper settings** and create a separate profile for a second
paper supply. Keep the existing profile available. Use **Change paper or
register** on the review page to select the profile and confirm the scope.
Previewing and saving a draft leave the active assignment alone.

| Paper loaded | Paper stock | Composition | Expected output |
| --- | --- | --- | --- |
| Blank A4 with digital fronts and backs | Plain | A4 landscape side-by-side (duplex) | One sheet. Original and Duplicate on page one, Terms and D3 on page two |
| A4 with only the reverse printed | Plain | A4 landscape side-by-side (simplex) | One front with the complete artwork. Check the feed direction |
| Two preprinted A5 fronts | Preprinted stationery | A5 Original + Duplicate (simplex) | Original then Duplicate on separate forms, with guide backgrounds suppressed |

**Plain** prints the designed front. Choose **Preprinted stationery** only
when the front artwork is already present. Check that the signature areas
and business name match the chosen stock. Duplex needs both logical backs.

Choose **Actual size** and print at 100%. For landscape duplex, start with
a marked test sheet and the long-edge setting. Driver behaviour varies.
The PDF keeps Terms on the left and D3 on the right. It cannot flip or
reorder the sheet for the printer. Turn and cut the test, confirm both
reverse pairings and orientation, check signature areas, margins and scan
the codes. Compare the wording to approved stationery. Activate only after
checking the register impact. A saved profile does not change the driver.

## Add an optional shop logo

On an editable precision ticket draft, open **Shop logo** in the paper
review. Classic A4 stays fixed. Choose the Business Profile image or a
ticket-only PNG or JPEG up to 5 MB. With no profile image, upload is
selected. Choose Original, Duplicate or both. Leave dimensions blank for
automatic placement or supply width and both offsets in millimetres.
The image keeps its proportions. Automatic placement checks frame space
but cannot read existing artwork, handwriting areas or printer margins.

**Save logo to draft** copies the image into the revision. Changing Business
Profile later does not update the ticket. Select the profile source again
to refresh it. Removing a logo removes its frame and leaves the stored
image available in the design assets. Check those assets before sharing
a design. On preprinted forms a logo still prints, so check for duplicate
branding and confirm the fit before activation.

In the editor, focus a frame and use arrows to move it. Shift with an arrow
uses the finest step. Escape on the frame restores its saved position.
Enter opens the numeric fields. Save each block before switching copies.
Check any overlap warning and both print previews, including the Tamil
sample. The preview can identify the copy and frame for fitting errors.

## 1. Choose the workflow that matches your paper

| Choice | Paper loaded into printer | What Rokkad prints | Starting point |
| --- | --- | --- | --- |
| Use a ready-made ticket | Blank A4 or A5 | A complete ready-made ticket with actual agreement details | No artwork upload; optional visual customization |
| Print my own form on blank paper | Blank paper | Your form artwork and the agreement values together | Your blank form PDF/image; align fields over it |
| Fill my preprinted stationery | Stationery already containing the form | Values only, positioned in existing spaces | Optional blank stationery scan as an alignment guide |

Paper size alone does not choose a workflow: an A5 data-only PDF is different
from a complete A5 form. A4 landscape can already contain two logical tickets;
do not ask the printer driver to put two PDF pages onto it again.

**Layout** means content, positions, fonts, backgrounds and copy-specific fields.
**Paper settings/print profile** means paper size, copies, page order, one-/two-
sided packaging, stock and scaling. Setup activates the compatible pair together.
Compact/custom guided copies use a logical A5 page (148 × 210 mm); two copies fit side by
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

The ready-made screen preserves two different designs:

| Design | Preview/output | How to start |
| --- | --- | --- |
| Classic A4 — original built-in ticket | The production fixed renderer: detailed identity/source rows, collateral, verification and signature spaces; A4 portrait, Original then Duplicate, with extra pages when content needs them | Preview the fictional sample, select Classic A4 and choose **Keep Classic A4 built-in ticket**. An unconfigured Workspace already uses this design; no draft/profile is created. Existing custom assignments are not replaced. |
| Compact A5 — editable ticket | The original local compact design; A4 landscape with both copies or two A5 portrait sheets | Name the draft, choose paper, preview, customize if needed and explicitly activate the compatible pair. |

Both samples are available before the first loan. Classic preserves its original
renderer and fonts; the compact design supports the existing regional-font sample
coverage. Classic is a built-in workflow rather than an editable/exportable layout
revision. For configurable fields/positions, start Compact or a custom layout.
Review the current effective settings before changing an existing Workspace.

For **Compact A5**:

1. Choose **Use a ready-made ticket**, give it a recognizable name and select
   A4 landscape (one sheet, Original left and Duplicate right) or A5 portrait
   (two sheets, Original first and Duplicate second). Both defaults are one-sided.
2. After changing paper, **Open fictional sample PDF**
   shows the selected composition without creating a Party, loan or official issue.
3. Continue to save an editable draft and open the activation review. No paper
   profile needs to be created manually. Use the visual editor if you want to
   customize content; save edits before reopening the preview.
4. Test the PDF on the intended printer. Review scope and choose **Use this template**.
   This publishes and assigns the layout and paper together. Saving a draft alone
   does not change counter printing.

The standard preset can proportionally fit a logical page. Custom stationery
uses the stricter actual-size choices described below.

## Start from a complete printing example

Open **Documents & printing → Browse printing examples**. Both custom-workflow
setup pages also link to the matching example. Ready-made Classic A4 and Compact
A5 remain separate, preserved starting choices.

| Example | Included design | Matching paper |
| --- | --- | --- |
| Blank-paper form - JCL-style, version 1 | Neutral Original/Duplicate artwork, business/licence and customer fields, principal/words/tenure, collateral, photos, loan-number QR and editable signing spaces | Plain A4 landscape, both A5 fronts side by side, simplex, ACTUAL_SIZE |
| Preprinted stationery - JSK-style, version 1 | Neutral per-copy stationery guides and positioned values; Duplicate uses the registered loan summary field; signing spaces remain editable | Preprinted A5 portrait, Original then Duplicate, simplex, ACTUAL_SIZE |

These examples reproduce the documented workflow and packaging patterns, not
the clients' private artwork or exact accepted field positions. They are authored
from neutral labels without reading either Workspace. Both omit the visible
interest-rate field; the approved loan rate remains in internal evidence. Review
your wording and add the registered field if needed by your own form.

1. Compare **See form with fictional values** with **See what Rokkad prints**.
   Try the long-text, address, amount, Tamil, absent-photo and dense-collateral
   cases. Previewing and downloading save no configuration or business records.
2. For a preprinted practice run, open the separate blank A5 Original and Duplicate
   artwork. Print the guides first, then print the values-only sample onto matching
   sheets at 100%. These guides are examples; existing stationery needs alignment
   to its actual artwork. Check viewer/driver scale and feed on real hardware.
3. Name your copy and choose **Make my editable copy**. The existing complete
   workflow importer creates two destination-owned inactive drafts, including both
   artwork files. Repeated copies get separate names and preserve current settings.
4. On the paired review, **Open visual editor** opens a separate tab. Review both
   copies, business fields, contact/address choice, photo needs, artwork and signing
   spaces. **Manage artwork and template** opens the existing asset controls.
   Replacing artwork requires realigning the values and checking required fields.
   No preprinted business-name or signature confirmation is supplied by an example.
5. Save edits, return to the review and reload it. Retain the matching saved paper
   draft, test the PDF on your printer, review scope, then **Use this template**.
   This uses the ordinary atomic publish/assign action. Merely copying an example
   does not change active assignments or historical issued PDFs.

**Download complete workflow ZIP** provides the same established format as normal
workflow export. It can be imported through **Reuse a complete printing workflow**;
no separate import system is required. Customized drafts can be exported through
their ordinary paired review. Static wording/artwork in user exports still needs
review; sanitized packs do not automatically anonymize uploaded branding.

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

Open **Loans → Pledge book** to download a current Workspace-wide PDF or Excel
workbook. Both formats list active and closed issued loans, grouped by licence
and register. Print the PDF from your PDF viewer. Use **Statutory Form E and
saved books** on the same page to review Form E particulars or access saved
physical-book batches.

| Document/workflow | Source/action | Custom ticket setup applies? |
| --- | --- | --- |
| Native loan ticket | Eligible approved agreement → Print loan ticket | Yes; first official issue retains its exact PDF |
| Imported loan preview / imported copy | Eligible frozen, reconciled opening evidence; separate labeled actions | Resolves ticket layout/paper; not a fabricated native approval or original issued PDF |
| Repayment receipt | Recorded current-state payment or eligible legacy repayment event | Current-state Payments uses a retained fixed-format PDF with payer, register, payment date, actual amounts and space for signatures. Legacy event receipts use the configurable document layout. |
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

To clean up a rehearsal or imported configuration you will not use, open its
layout revision or paper-settings revision and choose **Delete unused draft**.
The review shows the revision and artwork count. Confirm only after checking it:
the draft is permanently removed and a deletion audit remains. Only never-published
drafts with no assignment history or issued-document references qualify. Other
revisions, cloned artwork and active settings remain unchanged. Both halves of
an unused complete-workflow import can be removed through their own review pages.

**Published** means a revision is available, not necessarily in use. Saved-layout
and paper lists/details show **Workspace default**, **Licence … default** (layouts
only), **Series …** or **Published — unassigned**. A Workspace default may be
overridden for a particular series: use **New tickets for**, select that
series and choose **Show settings** to see its actual layout and paper.
An unassigned published revision may still be referenced by historical issues.

To stop using a published revision, choose **Review retirement**, inspect its
active assignments and confirm. Those assignments are disabled; narrower
overrides remain. Review affected series afterward because their future tickets
resolve the next available default or built-in output. Layout and paper retirement
are independent. A changed revision or assignment invalidates the review and must
be reviewed again. Retirement retains the revision, artwork and issued PDFs.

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
