---
status: active
owner: project
updated: 2026-12-24
tags: [loans, printing, acceptance]
---

# Integrated Standard ticket acceptance

24 December 2026 · Branch `work/phase-1a-product-refinement` · Preserved checkpoint `7979606d`

**Recommend closing Phase 1A printing engineering for independent acceptance.** The owner accepted the earlier visual checklist and reusable stationery architecture. The integrated version is for practice. Wording and physical proofs remain open. No production activation, deployment, workspace migration, schema change or increase in workers.

## 01 · How the ticket works

The licence supplies trading name, address, proprietor and number. Business Profile supplies the fallback business name, phone and optional logo. Enter the optional regional name once when preparing stationery. No design upload is required. A missing address or licence number directs the owner to complete the record. Embedded stationery and issued PDFs are historical snapshots.

Standard is a fixed version of the existing precision layout. Four A5 backgrounds carry the business identity, wording, lines and signing spaces. The same evidence projection, paper profiles, compatibility checks, permissions, workspace storage and issue archive serve previews and printing. Shaped Noto Sans Tamil, amounts, photos and loan-number QR are overlaid at issue time. Custom artwork, preprinted alignment and legacy layouts remain available.

Opening a new preview prepares unsaved faces. Review saves a reusable workspace draft. A workspace lock serialises preparation. Identity covers the printed fields, regional name, branding choice and logo bytes, template edition, face generator, reverse texts and fonts. Text line endings are normalised for Windows and Linux. Bump the edition for other print-affecting changes. Reuse matching saved revisions, including on paper changes. A matching digest does not replace checking the stored face bytes. A saved ticket stays in effect until confirmation. Review again if the source, register or paper changed or the one-hour approval expired.

Artwork loading is shared between preview and issuance. The register summary reuses resolved settings. A local request probe went from 49 to 47 SQL statements and five to three assignment queries. No new designer or persistence model. Print ticket and labels opens a checklist. Open the loan PDF once and use the independent combined packet or individual labels on label stock. Opening the checklist does not issue anything.

## 02 · What changed for the owner

Previously owners needed to choose a design path and understand paper setup before seeing a populated ticket. Now choose the register, review its current settings, open Rokkad Standard, choose paper and optional branding, review and download the sample, then confirm for this register. Cancel leaves active printing alone. One-step restore uses the same user and session and requires the current state to match. After that, choose a saved design and compatible paper explicitly. Restore does not replace previously issued PDFs.

## 07 · If a ticket will not print

- If a business name overflows, check spelling and the optional regional name. Cancel or use a roomier custom design if the full name is required.
- A long borrower address, article list or amount in words can exceed fixed space. Check for input errors. Keep all required information. Use a suitable larger design for valid excess text. No silent clipping or automatic continuation.
- Missing optional photos leave space. An unavailable or changed saved image needs investigation. Preserve the originals. A generation conflict returns the owner to the existing loan. Correct the cause and retry the PDF. **Never create the loan or pay again.**
- For a printer jam or an unclear outcome, check the existing loan and saved issue before printing again. Use the archived copy. A successful download cannot establish what physically printed.

## 08 · Compatibility

| Configuration | Expected paper and content | Evidence |
|---|---|---|
| JCL-A | A4 landscape, one front with two copies on reverse-preprinted stock | Four artwork hashes and both loan-number positions preserved |
| JCL-B | A4 landscape, two pages on blank stock | Same front, matching Conditions and D3 backs after cutting |
| JSK-A | Two preprinted portrait A5 sheets | Separate Original and Duplicate variable fields, independent positioning |
| Standard | A4 fronts or duplex, A5 fronts or duplex | 1, 2, 2 and 4 pages respectively, 297 × 210 or 148 × 210 mm |

Local replay used previously recorded settings and private reference files with fictional loans. Of 32 combinations, 12 compatible previews matched print and 20 invalid cases were rejected. JCL number positions were x 290.2 and 711.1 pt at y 146.8 pt. No live configuration was queried for this run. Browser examples use neutral substitute registers B and C. They demonstrate switching and restoration without distributing private designs. The earlier JCL hardware result applies to its established setup. JSK physical alignment remains with the owner.

## 09 · History and recovery

A forced first render failure returned HTTP 409 with no issue. Retry created one issue and preserved the balance revision. Preview and issue matched in the compared front region above their different notices. Changing design and paper and disabling practice still returned the exact original PDF. Configuration pack import retained face bytes and stayed inactive. The business backup test exported, emptied the disposable workspace, rehearsed restore, committed restore and re-exported. Tables, reconciliation, files, all four faces and the retrieved PDF matched. Real exports may include business details and must be protected.

## 10 · Verification

The 353 selected regression checks passed. After the Tamil fixture was aligned with the sample bangles, the 25 focused Standard and setup checks, three browser tests, the two-viewport owner journey and the practice launcher smoke test passed. These sets overlap. No full deployment cycle was run.

Chromium at 1280 and 390 px took 7.62 and 4.88 seconds respectively for Standard with the default paper and Business Profile logo, including capture and download. Four clicks and one optional regional-name entry from Documents & printing. Browser execution excludes human reading and physical printing. The first-time wizard was exercised separately at 1440 and 390 px. From the business-step capture to the first saved loan, screenshot timestamps span 25.5 and 26.0 seconds respectively. This longer test contains 28 explicit clicks, a checkbox and additional field entries, including deliberate lending-rule detours. Four clicks cover the populated ticket step including download. These counts include test-only steps.

Tests cover physical pairing, legacy starters, compatibility rollback, concurrent preparation and issuance, administrator permissions, workspace boundaries, stale approval, invalid uploads, branding, extreme text, missing photos, labels, issue recovery and portability. A dedicated Chromium pass exercised first business setup to the first practice ticket on desktop and mobile, plus legacy setup with and without scripting. The separate owner walkthrough covers register switches, paper and logo changes, cancellation, preprinted setup through the alignment step and a simulated failure followed by successful retrieval.

The integrated renderer passed a repeat HarfBuzz comparison for nine Tamil probes at each of two weights. Glyph IDs matched and horizontal positions agreed within 0.001 em. Extracted text may split or repeat. Verify printed glyphs with a native reader. Both loan-number codes decoded at 150 and 300 dpi in all six browser downloads and both large-photo proofs. Digital decoding does not certify paper scans.

## 11 · Capacity at one worker

Ten different synthetic loans per row, each with two file-backed photos and four placements. First PDF and exact reprint used the Django HTTP test client. Warm is the median of the next nine issues. Reprint is the median of ten. Times omit setup, origination, uploads, network and printing. Source hashes and exact reprint bytes were checked.

| Run | First ms | Warm ms | Reprint ms | Start → last / peak MiB |
|---|---:|---:|---:|---:|
| Linux release image, two 3 MP stress JPEGs | 1343 | 1410 | 30 | 216 → 232 / 232 |
| Windows, same stress inputs | 2191 | 1323 | 44 | 193 → 206 / 228 |
| Windows, generated portrait and bangles, 1254 px square, 680 KB and 1.28 MB | 1111 | 812 | 23 | 199 → 224 / 231 |

The isolated Linux run split 1 GiB into 768 MiB for the application and 256 MiB for PostgreSQL 17 with no additional swap. Database peak was 191 MiB including setup. No limit or out-of-memory events. The separate peaks total about 423 MiB. This excludes host overhead, other services and sustained concurrent traffic. Windows memory rose during the realistic run. Ten jobs cannot establish a long-term ceiling. Keep one worker. Check sustained load on a deployment-sized staging host before release.

## 12 · Physical acceptance

Record operator, date, printer, driver, tray, paper, scaling, duplex edge, revision and pass or failure for each case. Retain the marked proofs privately.

- Time an ordinary owner from Documents & printing with a completed licence to confirming a printed sample. Target under five minutes. Note any assistance and printer delays separately.
- Set actual size or 100%, one PDF page per sheet side. Disable fit, booklet and automatic multiple-page scaling. Mark the feed edge first.
- Print A4 fronts on matching preprinted backs. Then print blank A4 duplex. Cut down the centre. Verify upright Conditions behind Original and D3 behind Duplicate. If reversed, test the opposite driver flip setting on another blank sheet.
- Repeat for two separate portrait A5 fronts and for the four-page A5 duplex file on a capable printer. Check sheet order, feed and reverse alignment.
- Check both QR codes against the loan number, photos, Tamil combinations, complete names, values, rate, signing areas, writable lines and margins. Compare the three logo options.
- Print the ticket and packet labels as separate jobs. Check combined and individual item identity and scans. Reopen the same issue after changing paper and confirm it is unchanged.
- Recheck established JCL stock as appropriate. The owner tests JSK on its actual two A5 forms and records each offset separately.

## 13 · Local practice

Use the existing Windows checkout with its configured local PostgreSQL, Python environment and browser dependencies. From the repository root in PowerShell run

```powershell
.\scripts\standard_ticket\Start-Practice.ps1
```

Wait for the terminal to print a temporary email and password. Open [local sign-in](http://127.0.0.1:8786/accounts/login/) in a private browser window. Sign in and open [practice ticket setup](http://127.0.0.1:8786/w/browser-counter/loans/setup/documents/ticket/). Choose paper, optionally enter மலர் நிதி, review the sample and save for practice. Try changing paper and restoring the previous setup. Use fictional information only.

This starts a loopback-only disposable test fixture with a prefilled licence. It uses the dedicated local test database test_rokkad_standard_practice_check. Keep PowerShell open. Stop with Ctrl+C or wait two hours. Close the private window. The test database is reused and fixture records are disposable. Do not run other tests against that database at the same time. Use a fresh session for another rehearsal.

## 14 · Release gates

Owner acceptance covers the earlier prototype and architecture only. Integrated owner review, human timing, printer acceptance including JSK, independent English and Tamil wording review, production-sized host validation and a separately authorised release remain open. Standard activation and new issuance require an explicit practice setting, absent in production. Existing stored issues remain readable. Do not enable practice in production. A reviewed release must incorporate approved wording and output markings and pass exact-revision checks before rollout. Existing owners opt in individually. No broader printing work is recommended without an observed requirement.
