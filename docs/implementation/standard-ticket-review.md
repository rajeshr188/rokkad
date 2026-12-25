---
status: active
owner: project
updated: 2026-12-24
tags: [loans, printing, prototype, performance]
---

# Standard ticket and printing reliability review

This records the earlier offline checkpoint. For the current practice workflow,
see [integration and verification](standard-ticket-integration.md) and
[the proposed wording changes](standard-ticket-wording.md).

[Open the interactive proofs and print checklist](../product-review/printing/standard/index.html)
or [inspect the isolated generator](../../scripts/standard_ticket/__main__.py).
Run `python -m scripts.standard_ticket <empty-output-folder>` with the project
environment. No database, Word, customer records or external artwork required.
The photos are generated fictional fixtures. Only the owner's private local
comparison includes the original business stationery.

## Existing printing

Starting at ac282522, advanced assignment could save a preprinted design
against plain paper and the next preview returned HTTP 409. Reproduced before
the fix. afda8b05 serializes assignment and retirement per workspace before
revision locks. A combined change can pass through an intermediate mismatch
inside the transaction. The final effective designs and paper must validate
before commit. Exceptions roll back writes and their audit effects.

Resolution checks register, licence then workspace for design, and register
then workspace for paper, including built-in fallback. It checks relevant
defaults even with no registers and every affected register without the UI
limit. Fixed Classic owns its paper. Published hashes are checked. Imports
remain inactive until assignment. Paired activation, presets and restoration
reuse the guarded writes. Retirement checks newly exposed defaults. Existing
invalid records require deliberate repair, with no automatic substitutions.

The selected Django suite passed 273 tests in 115.915 seconds including
assignment failure, inherited combinations, register 101, retirement rollback,
repair, concurrency, setup, evidence and reprint paths. Two offline prototype
tests additionally check physical packaging, artwork, front consistency and
overflow. Run `python -m unittest scripts.standard_ticket.test_standard`.

Local compatibility replay used previously recorded settings, matching
local reference artwork and fictional content. Across 32 cases, all 12
supported previews matched and 20 incompatible combinations were rejected.
JCL's four artwork hashes, front alignment and both digital backs were
preserved. The front agreed across A4 single-sided and duplex profiles.
JSK preserved both A5 variable-only pages. Earlier JCL owner sign-off covers
the established design only. JSK hardware validation remains with the owner.
No production access, migration, automatic activation or change to issued
PDF retrieval in this checkpoint. New large image content can differ at the
pixel level. Reprints continue to retrieve the exact stored issue.

## Large photos

Two distinct synthetic 2000 × 1500 noise JPEGs (~1.63 MB each), precision
duplex with both photos repeated on both copies. Four consecutive render
requests per fresh Django process. Cold is the first render, warm is the
median of the next three. Times exclude server startup, HTTP and database
work. RSS and peak working set in MiB. Linux used the local release image
with checkout code and fonts, no network, read-only filesystem, 1 GiB
memory and no extra swap. Python 3.14.7, Django 6.1.2, Pillow 12.3.0,
ReportLab 4.2.2 and PyMuPDF 1.27.2.

| Run | Cold / warm ms | Idle | RSS after each request | Peak | PDF bytes |
| --- | ---: | ---: | --- | ---: | ---: |
| Windows before | 2610 / 2629 | 139 | 228, 313, 402, 491 | 523 | 4063268 |
| Windows 9b0505d3 | 324 / 335 | 139 | 140, 141, 144, 145 | 152 | 351066 |
| Linux before | 2570 / 2451 | 160 | 261, 294, 294, 358 | 358 | 4064029 |
| Linux 9b0505d3 | 565 / 479 | 160 | 161, 161, 161, 161 | 161 | 368864 |

Full source decoding across copies created large temporary buffers. Forced
collection returned Windows to 137 / 140 MiB respectively. Linux retained
its high working set. These observations alone do not establish a leak.
9b0505d3 makes an in-memory PNG once per bound precision photo and target
size per render. Pillow uses aspect-preserving Lanczos downsampling to 450
ppi. Small sources, unsupported modes and unbound artwork bypass this path.
Source bytes, evidence hashes and physical geometry are retained.

A 24 × 18 mm placement used ~425 × 319 pixels. At 300 dpi the outside of
the photo boxes (two pixel allowance) and the entire back were identical.
Both codes decoded before and after. On generated portrait and jewellery
crops the mean absolute channel differences were under 1.8 and 4.8 out of
255 respectively. Inspect the paired crops in the review. Confirm detail
on the intended printer before rollout.

Linux container peaks fell from 383 to 209 MiB. Two concurrent processes
rendering 20 jobs each reached 261 MiB combined, with warm medians 540 and
544 ms and no limit or OOM events. This leaves ~763 MiB under the isolated
1024 MiB limit. The OS, other services, real traffic, larger source limits
and unsupported modes need a separate allowance. Keep concurrency unchanged.
Before release test the largest accepted photos alongside representative
web, database and worker activity on a staging host of the same size.

## Reconstructing the standard ticket

The reference folder contained a landscape A4 master (16838 × 11906 twips),
four individual Word files and their PDF exports, plus a generic pack with
different fronts and matching backs. The A5 exports measured 419.52 ×
595.32 points. Word front margins were 10 mm, reverse top 15 mm and other
sides 10 mm. Border approximately 8.5 mm in. The new native A5 faces use
148 × 210 mm. Reference anchors in mm from top left include portrait
(12.1, 53, 25 square), QR (100, 65, 18 square) and gold (110, 104, 20 square).
Original includes the business footer, Duplicate includes redemption.
The back pair is Conditions and D3 respectively. Check after cutting.

The fronts mixed legacy Azhagi.Com-SaiIndira-PhoneticTr glyph encoding,
Latin fonts (Calibri and Lucida) and Unicode. Legacy characters depend on
the font mapping. Front Tamil was transcribed visually to Unicode. Reverse
paragraphs came from Unicode Condition1 and D31 Word files in reading order,
with whitespace, numbering and placement reconstructed. No finished reference
page is embedded. Native vector lines, labels, business identity and optional
logo form the stationery. Variable overlays add borrower and pledge details,
amounts, term, photos and QR. The script calls the existing internal physical
packaging helper only. It is disconnected from issuance.

**Wording review required.** The front uses fictional details, omits real
contact information and hand pointers, reflows labels and supplies example
term and interest values. Typography and spacing differ. The duplicate
retains “Principle”. Reverse examples retain the supplied 24% and 12%
figures and redemption language. Verify the Tamil transcription, all figures,
duration, signature text, form requirements and bilingual wording against an
independently approved source before use. These are sample documents only.
The prototype has fixed example fields and limited item space. Production
requires validated payloads, overflow handling and an agreed continuation
policy, including long addresses and multiple pledges.

### Tamil verification

[Enlarged type proof](../product-review/printing/standard/Tamil-type-proof.pdf)
shows the failure of simple TTFont registration in pinned ReportLab 4.2.2.
Pre-base vowels need reordering and combinations need shaping. A manual
HarfBuzz bridge would also need glyph embedding, offsets and extraction
mapping. Existing PyMuPDF HTML boxes shape whole Unicode strings using
bundled Noto Sans Tamil regular and bold without another runtime dependency.
Nine probes in each weight including க்ஷேத்திரம், business text and addresses
agreed with independent HarfBuzz glyph IDs and horizontal positions within
0.001 em after normalizing the origin. No missing glyphs observed. Despite
ActualText, long extracted Tamil can split or repeat in PyMuPDF. Verify
search, copy and assistive reading separately. Obtain native-reader sign-off.
Independent QR decoding at 150 and 300 dpi returned DEMO-00808 or DEMO-00421
on both copies of all five tickets. Physical scanning remains open.

## Integration decision and roadmap

1. **Owner checklist accepted on 2026-12-24.** The owner reviewed and
   accepted the Standard checklist for the samples at c96cb4c6 and the
   [integration architecture](../adr/2026-12-24-standard-ticket.md).
   No device-specific results were supplied. JSK remains a separate test.
2. **Next, stabilize content and output.** Resolve wording,
   accessibility, realistic field limits and physical issues. Add approved
   image comparisons, alignment and mixed-script regression cases. Recheck
   custom profiles and resource limits before releasing reliability changes.
3. **Reuse the four generated faces.** Full generation per issue is simpler
   to invalidate but repeats static shaping. On Windows the A4 duplex warm
   median over five runs was 810 ms full vs 327 ms reused. In separate fresh
   processes the second run measured 1290 vs 509 ms and 73.5 vs 70.9 MiB
   peak. Reuse saved time with little memory difference. Four static PDFs
   totalled 149951 bytes. Both pages rasterized identically at 2×.
   Keep one generator. On approval of a business, licence, logo, wording,
   template or font change, create a new immutable workspace-scoped revision
   with these inputs and face hashes. Reuse the existing asset and profile
   pipeline with a narrowly scoped shaped variable text overlay. Keep the
   same authorization, audit, issuance and exact PDF archive. Verify the
   full production path, including tenant boundaries, before enabling it.
   Rollback selects the prior approved pair for future issues only.
4. **Pilot with new businesses.** Propose three choices. Rokkad Standard
   defaults to Business Profile and licence details, with optional profile
   logo or ticket override. Ask only A4 together or A5 separate, then blank
   duplex or backs already printed. Show sample, test and confirm. Custom
   artwork retains advanced controls. Existing preprinted stationery prints
   only aligned variables on preprinted fronts. Preserve every current
   assignment. JSK can explicitly opt in after stock runs out and a fresh
   print passes. Keep automatic collateral labels separately printable from
   loan and item actions, independent of ticket choice. No label designer.
