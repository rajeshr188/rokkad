---
status: active
owner: project
updated: 2026-12-29
tags: [jewellery, phase-1b, product-review]
---

# Jewellery counter review · 27 December 2026

**Ready for owner review.** The main obstacle was finding the right action against the right bill or stock row. The same counter handles a retail coin sale, an unfixed wholesale lot and exchange without a catalogue. On a phone every tested register fits across the screen. Owners still have a long vertical list to scan.

[Walk the business](journeys.md) · [37 journey measurements](measurements.csv) · [17 register measurements](registers.csv) · [Acceptance tracker](../../plans/jewellery.csv) · [Architecture](../../adr/2026-12-27-jewellery.md)

## Trading refinements

Review the following in a synthetic workspace. Physical printing, scanning
and final acceptance remain with the owner.

1. **P1 · correcting a settlement (J64).** Previously the settlement link
   changed only the method or reference. Open an unissued payment or receipt,
   select **Correct settlement**, enter the actual positive amount and reason,
   then **Review**. The [preview](evidence/navigation/15-payment-review.png)
   shows ₹5,000 reduced to ₹4,500 and the bill reopening from ₹10,000 to
   ₹10,500. Confirm once and check the Party statement. A repeat submission
   cannot apply it twice. A stale preview requires another review.
   For ₹30,000 + ₹18,000 + ₹2,000 allocated in that order, correcting
   ₹50,000 to ₹45,000 reopens ₹2,000 on the last bill and ₹3,000 on the
   preceding one. The first stays closed. Increases are capped at the open
   amount of the last remaining allocation. Issued slips, advances, returns,
   credits and physical metal require separate review. The original date
   carries the corrected payment in historical totals. The dated correction
   retains the earlier amount and affected allocations.
2. **P2 · collection and payment decisions (JR03).** Open a Party statement.
   Check overdue amounts, next due dates and the number of undated items
   by unit and direction. Follow **View bills and due dates** in one click
   to the same Party and cut-off. Open the bill to settle or fix. Check the
   same summary in Excel. A missing date never implies overdue.
3. **P1 · distinguishing stock from obligations (JR10).** Open
   [Metal exposure on a phone](evidence/navigation/16-metal-position.png).
   Previously only unfixed trade was shown. Trace the separate fine-gram
   position to owned stock here and away, trade receivable less payable
   and the net of metal advances and credits. Check the discrepancy link.
   Supplier stock and pledges are excluded. Missing owned measurements or
   uncertain ownership suppress the combined figure for that metal. A Party
   or text search shows only matching trade obligations. A reference price
   applies only to unfixed trade. Recheck a past day and download Excel.

### Independent trading example

The local replay used opening Excel rows for 100 g fine gold, 1,000 g fine
silver, ₹400,000 payable and ₹500,000 receivable. It used the available
J01–08 and J13–18 examples. For the missing silver detail we assumed a
500 g fine purchase at ₹55,000 and a 200 g sale at ₹22,500.

| Checkpoint | Expected and observed |
| --- | --- |
| Buy 100 g for ₹900,000 and sell for ₹904,500 on credit | 100 g remains and no payment occurs |
| Buy 50 g at 100 touch and sell at 100.5 touch | Pay 50 g and receive 50.25 g |
| Fix 30 g at ₹9,200 and 20 g at ₹9,300 respectively | Pay 20 g and receive 30.25 g, still 100 g on hand |
| Deliver and receive 20 g each | 100 g owned plus 10.25 g receivable gives 110.25 g |
| Pay ₹400,000, ₹500,000 and ₹276,000 and collect ₹500,000, ₹400,000 and ₹186,000 | ₹400,000 payable and ₹504,500 receivable |
| Include the synthetic silver trades | 1,300 g silver, ₹455,000 payable and ₹527,000 receivable |

These figures do not certify the original workbook's 21 checks. Replay
those separately when the source file is available.

### Payment evidence

Count each actual INR tender once against its Workspace and source document.
Preserve its day, direction, Party, amount and recorded method or reference.
Leave an unknown method blank. Splits across bills, rate fixing, applying
an earlier advance, correcting the same tender and the INR equivalent of
metal create no additional money movement. A later integration must account
for identifier remapping on restore. No payment feed, cashbook or karigar
workflow was added.

## Combined navigation · 29 December

These Chromium checks use the restricted local Meera workspace with simplified lending turned on. Earlier screenshots used the extended lending menu. The first pass used PR 88 with sample trades and no pawn loans. The integrated demo below adds a synthetic Surat licence and gold and silver pledges. This review did not use a live production account.

1. **P1 · switching counters.** On a phone, the [old Sale menu](evidence/navigation/01-sale-before.png) required a detour through [Workspace home](evidence/navigation/02-home-before.png). Opening the menu twice and choosing two destinations took four taps. Now open the [Sale menu](evidence/navigation/03-sale.png) and choose Loans. The [Loans menu](evidence/navigation/04-loans.png) has the same first four destinations in the same order. Escape returns focus to the opener. Checked 390 and 320 px.
2. **P2 · location and shortcuts.** On desktop, [Stock](evidence/navigation/05-stock.png) to [Loans](evidence/navigation/06-loans-desktop.png) takes one click instead of two. The active Jewellery register is underlined. Pending work, Outstanding and Verification stay in Jewellery. The Loans screen retains Releases and Collateral. We also checked Home, Reference rates, loan setup and the return path to Jewellery.
3. **P1 · shared identities.** The [old directory](evidence/navigation/07-directory-before.png) described suppliers as borrowers. [Parties](evidence/navigation/08-directory.png) now covers borrowers, buyers and suppliers for users with Jewellery access. Search for Aurora and open its [profile](evidence/navigation/09-profile.png). The Party statement action goes directly to the [filtered statement](evidence/navigation/10-statement.png). The name and code stay visible above the balances and in Chromium print media. Selecting the name returns to the same profile. No new Party type or data conversion is involved.

## Integrated counter · 29 December

This second pass uses the Jewellery branch with main through `090edba1`.
[PR 90](https://github.com/rajeshr188/rokkad/pull/90) removed the catalogue.
The former setup address now returns 404. New loan selects the eligible
series without asking for a product. [PR 91](https://github.com/rajeshr188/rokkad/pull/91)
brings earlier closures into the same directory. The shared compact search
and filters still work. Chromium covered desktop and the 390 and 320 px
menus, with the retail sale completed at 390 px.

### Check the populated upgrade

Before the upgrade we stopped demo writers and restored the original local
PostgreSQL dump and matching media into a separate database and directory.
We used ordinary services to add one disbursed loan linked to a schedule
and four current loans, including a part payment and a completed release.
A second dump restored that populated state for comparison.

The first owner migration plan stopped at `tenancy.E011`. The registry
expected the new table on the old schema. Registering its name at 0144
allows the ordinary migration preflight and validates its policy after
the rename. The populated regression now calls the database check on both
sides of the migration. Keep the checks enabled.

The owner applied 0143 and 0144 on the working copy. The follow-up migration
check and model drift check passed. After translating the two catalogue
tables to one, all 2,911 protected rows across the local database and eight
media files matched the comparison restore. This includes all six repayment
inputs on Devika Shah’s original loan and absent terms on the four current
loans. The protected table count went from 178 to 177, including eight
Jewellery tables. Both old catalogue tables were absent. The restricted
runtime identity audit found five ordinary loans and no duplicate numbers
in the series before the historical return.

After the counter transactions, a fresh local dump and restore took
15.3 seconds. All 2,927 protected rows and eight media files matched.
Using the restricted application role on that independent restore, we
rechecked the principal, earlier closure, separate trade balances and
coin movements. On that recovery copy we also issued SG-00028 for
₹27,000 without a product, received ₹3,000 principal and collected the
remaining ₹24,540 including interest on release. The loan closed at zero.
All Jewellery documents, positions and stock rows were unchanged. That
extra exercise was rolled back. The timing above measures the small demo
on this machine only.

Keep the original database, media and compatible code together for a
pre-write rollback. After new entries, recover with the current schema
and matching media. Migration 0144 is forward only.

### Check the shared customer

Use the [owner walkthrough](journeys.md) in Meera Jewels Surat. The new
examples are already saved. Inspect them without re-entering the amounts.

- [Closed loans](evidence/navigation/11-closed.png) shows Nitin’s actual
  release and Isha’s earlier return. The earlier return preserved unknown
  original principal, created no payment or collateral and offered no new
  collection or release. The Active, Closed and All statuses workbooks
  contain four, two and six tickets respectively.
- [Isha’s loan history](evidence/navigation/12-history.png) shows one active
  ticket and one closed. A ₹2,500 instalment followed the earlier ₹5,000
  payment. The ₹45,000 principal fell to ₹37,500. Interest of ₹900 is
  separate. The loan workbook shows ₹38,400 total.
- [Mobile sale](evidence/navigation/14-sale.png) records the 8 g 916 coin,
  10% value addition at ₹7,500/g and ₹50 hallmarking. The ₹66,050 sale
  removed the coin from available stock. The purchase from Aurora Bullion
  at 93 touch still leaves 7.44 g payable. Isha’s pledged chain stays out
  of trading stock.
- [Isha’s Jewellery statement](evidence/navigation/13-statement.png) and
  its Excel download show ₹1,23,300 receivable and ₹53,437.50 payable.
  The ₹20,000 advance remains separate. Neither the pawn payment nor
  the earlier return changed these figures.

Owner review, physical devices, screen readers and hosted checks remain open.

## Follow-up · list controls and counter selection · 28 December

The original review below describes the 27 December build. This follow-up starts at `7cfc3d99` and uses the local synthetic Meera Jewels Surat workspace.

| Priority | Observed in Chromium | Change and replay |
| --- | --- | --- |
| P1 · settlement selection (J54, J62, JR12) | Entering ₹100 for Kaveri Gold and typing an unmatched specific bill could preview an allocation to K-08. The blank selection invoked oldest first. We stopped at preview. | [Unmatched text now blocks review](evidence/unmatched-bill.png). Selecting K-08 explicitly reached review. Changing the date rechecked eligibility. Clear the search to use oldest first, or enter explicit splits. |
| P1 · loan pagination | After Next at 1024 px, the focused count disappeared as the checkbox was pressed. The checkbox moved up 48 px before release, losing the click. | Keep the count accessible and indicate focus on the results toolbar without moving rows. [Selection regression](../../../scripts/check_directory_action_layouts.py) now passes across pages at 1365, 1024 and 390 px. |
| P2 · counter entry (JW03, JW14, J45) | [Sale before](evidence/sale-before.png) used separate search and selection fields for both Party and stock. | [Sale after](evidence/sale-after.png) has two visible inputs in place of four. After typing, tap the result once or use arrows and Enter. We selected Aurora, reviewed ANK-2 and added a distinct pendant line. We also followed Aurora's filtered gold dues into AU-41 rate fixing and checked that applying credit offered the opposite obligation. |
| P2 · register scanning (JW14, JR03) | Directory and register controls used different layouts, pushing records down on phones. | [Stock](evidence/stock-toolbar.png) and [Loans](evidence/loans-toolbar.png) use the same row, with sorting where supported. The 44 px bar fit 14 workspace lists and all 17 Jewellery registers at 1366, 390 and 320 px. Expanded filters also fit without horizontal overflow. |

The [counter regression](../../../scripts/check_jewellery_browser.py) exercises keyboard choice, immediate Enter after a tag, unmatched bill recovery and saved transactions. The extra review-workspace previews did not post entries. Touch was emulated. Physical scanning, printing and final owner usability remain open.

## 1. Baseline and method

Compared branch revision `465eaea8` with `a706fb49e10bf12eb1b6af297c782004f92dadb1` in Playwright Chromium. Each business began empty with an owner, a trial and Jewellery enabled by a local fixture. Actual Django web requests ran on loopback with a restricted role in a separate PostgreSQL database. Bootstrap assets were served locally and unrelated network requests were blocked. Automated sessions used Django login cookies. A separate Chromium login with the private review credentials reached the populated business. Signup and entitlement provisioning were outside this screen test.

The [walkthrough](journeys.md) follows the transactions in four roles. A migrating owner enters five named Parties and imports verified opening positions. A wholesaler buys, issues lots, fixes rates and settles. A retailer prices a coin and exchanges old gold. A mixed business manages approvals, corrections, counting and recovery. Reports were opened from the product navigation. The baseline and replay use different synthetic names and identifiers. Meera Jewels Replay and the interactive Meera Jewels Surat have the same commercial scenario. Screenshots below are actual browser captures. Operator addresses use the reserved example domain.

Desktop was 1366 × 900, phone 390 × 844 CSS pixels. The phone run included the retail sale, outward approval, partial bill and return, exchange, overview and registers. A supplemental sweep covered all 17 registers at both sizes, Party search and profile, filters, keyboard, tag lookup, stale targets, multi-line review and delayed dispatch. This is viewport emulation. Touch hardware, virtual keyboards, accessibility with a screen reader, physical output and real counter speed remain unverified.

## 2. Findings in priority order

P0 covers a demonstrated financial, custody, access or data-integrity error. None was reproduced in this sample. P1 covers ordinary work that is hard to complete safely. P2 covers avoidable effort or weak decision support. P3 covers optional polish. Linked JW, JR, JD, JA and AT identifiers resolve to the agreed extracts and rule mappings in the tracker.

| Priority and outcome | Observed task and impact | Change and verification | Scope |
|---|---|---|---|
| P1 · fixed | [Pending](evidence/before-44-pending.png) hid acceptance at x=1460 within 325 px. [Dues](evidence/before-43-dues.png) hid payment at x=859. A user could lose the row while scrolling sideways. | Label values under each source on phones, retain [Details](evidence/after-44-expanded.png), put [desktop actions](evidence/after-61-pending.png) beside the source. [Dues](evidence/after-43-dues.png) and Pending fit 333 px. Every tested action link fit its register frame. | J05–06, J16, J65–69 · JW05, JW14 · JR06–08, JR14 |
| P1 · fixed | A Kaveri money payment offered seven balances including three gold positions. Changing day or Party could leave a specific selection unavailable. Losing the override risks selecting the wrong bill on retry. No misposting was observed. | Narrow suggestions by unit, side, Party and date. Four money choices remain. An unavailable preselection [stops review](evidence/after-55-stale.png) instead of defaulting. Explicit targets, splits and oldest eligible first remain available. | J42–50, J53–64 · JW08–10 · JA10–14 |
| P1 · fixed | [Missing payment](evidence/before-47-error.png) gave generic instructions. On a fast review a late suggestion could clear the error. | [Identify the missing amount or metal](evidence/after-47-error.png), preserve input and focus the message. Re-entering ₹250 [reached review](evidence/after-47-recovery.png) without posting. Suggestions no longer clear review. | J10, J53–54, J62–64 · JW09 |
| P1 · fixed | [Paid return](evidence/before-28-return-review.png) presented raw record data and exponential zeroes. It was difficult to distinguish a refund from credit. [Correction](evidence/before-32-correct-review.png) repeated internal data. | [Show agreed value, reduction and credit](evidence/after-28-return-review.png). [Show the changed amount](evidence/after-32-correct-review.png). Unfixed-only lines no longer show a misleading zero rupee price. The saved receipt is preserved. | J30, J70–73, J91 · JW11, JW15 · JR16 |
| P2 · fixed | [Empty business](evidence/before-01-start.png) buried opening below the fold. [Opening review](evidence/before-05-opening-review.png) exposed internal totals. | [Show the two starting paths](evidence/after-01-start.png) and Party directory before any trade, then remove the invitation. [Review amounts by line](evidence/after-05-opening-review.png). No extra onboarding stage. | J01, J12, J79–90 · JW01, JW13 · JA21–23 |
| P2 · fixed | [Overview](evidence/before-42-mobile.png) required reconstructing scope in the report. A second filter could drop the original unit or queue. Fixing involved locating the bill again. | Select a [balance](evidence/after-42-mobile.png), then [Fix rate](evidence/after-54-direct.png) in two link activations. Filtering retained gold and trade scope for three Aurora bills. Historical balance rows omit current settlement actions. | J41–52, J62 · JD01–05 · JR03–06, JR10 |
| P2 · fixed | [Purchase](evidence/before-02-purchase.png) and [phone sale](evidence/before-11-retail-form.png) spread ordinary controls vertically. Eleven Tab advances separated Party search from stock search in Sale. | [Pair short fields](evidence/after-02-purchase.png), label searches, keep Review reachable and focus the preview before confirmation. From Party search, Tab twice, Enter on Skip to goods, then Tab reaches item search or description. [Retail entry](evidence/after-11-retail-form.png) fell from 2,667 to 2,051 px. | J01–03, J11–12, J31–38 · JW02–03 · JA07–08 |
| P2 · fixed | A4 output printed the synthetic operator email alongside the trade. | Omit internal attribution on paper. Both PDFs retained ₹57,250. Only the original PDF contained the email. [Print preview](evidence/after-11-print.png) uses emulated print styling. The page screenshot and PDF have different margins. | J30, J40 · AT05, AT11 |

### Phone approval before and after

| Original pending work | Same two approvals after the changes |
|---|---|
| ![A wide register with its actions out of view](evidence/before-44-pending.png) | ![Two pending records with actions in view](evidence/after-44-pending.png) |

## 3. Interaction cost and reconciliation

The [register sheet](registers.csv) records the original and repeated viewport widths. The last three paired registers were measured on desktop. The final six columns cover both sizes for all reports. An action edge of zero means the row had no action link.

The [journey sheet](measurements.csv) counts actions in both scripted passes from the stated starting screen. A typical three clicks means open entry, Review and Confirm. Review stays on the entry screen and creates no approval queue. Additional clicks cover disclosures, template download and intermediate actions. Pages count navigations after the starting screen, including the filtered stock result. Field counts include optional references, select choices, the file and stock search where used. They exclude keystrokes, default values, picker internals and offline Excel editing. Required inputs vary by transaction. These counts describe this operator’s entries. Opening was saved on the baseline but its response body became unavailable on navigation. Its baseline timing is blank. Its register and subsequent state were checked.

| Task | Actions in each pass | Fields set | Page height before → after |
|---|---:|---:|---:|
| Wholesale purchase AU-41 | 3 | 9 | 1,526 → 1,305 |
| Wholesale sale L-52 | 3 | 5 | 1,496 → 1,223 |
| Retail coin I-9 | 4 | 8 | 2,667 → 2,051 |
| Mixed settlement | 4 | 8 | 1,697 → 1,404 |
| Phone outward approval | 3 | 3 | 1,187 → 1,003 |
| Phone exchange I-10 | 5 | 11 | 2,646 → 1,996 |

Required business facts depend on the event. A simple direct purchase worked with Party, description and price plus a default date. Reference was optional. A direct sale needs Party, available stock and the agreement. A partial lot needs the actual portion. Payment needs a Party and real tender, a selected fix needs basis and rate. A stock discrepancy needs the decision and reason. No approval, customer KYC, mandatory tag, catalogue or opening balance was added to these paths. One shared Party save used only the display name. An extra directory visit remains necessary for a new Party.

The 36 paired saves had median filled-page height 1,199.5 → 1,058 px. Median click-to-review was 303 → 296.5 ms and confirm-to-document was 872.5 → 907.5 ms. The phone sale took 777 → 1,589 ms to confirm. These single mixed local runs overlapped other test activity. They do not establish a speed improvement or a hosted regression. The slow phone sale prompted the following isolated check.

### Confirm delay on the retail sale · P2 fixed

The [18-sale follow-up](retail-repeats.csv) repeated the same retail price inputs and stock issue on an isolated local fixture with one fresh coin per sale. In the first six, median confirm-to-detail time was 1,521 ms. The next six alternated normal and reduced motion. With normal motion Chromium took 905–938 ms to initiate the POST after automation requested a click. With reduced motion it took 26–51 ms. The test waits for a stable button. The moving page was delaying interaction before any server work.

Revision `e54491ee32e62b7b968dd978a98636e9dcdc6ad0` focuses the review or error without an automatic scroll and positions it once immediately. The last six normal-motion sales took 34–54 ms to initiate the POST and a median 530 ms to reach detail. All 18 saved ₹57,250 outstanding. The focused Chromium regression passed again at this revision. The broader 152-test run, paired measurements and screenshots remain attributed to a706fb49. This follow-up isolates interaction cost. It does not measure human reading time or production latency. JW03, JA08, AT11.

Compared every paired save under the workspace context. Checks covered stock description, pieces, net, title, custody, pending kind and place, positions by reference, Party, side, unit, original, remainder and nature, tender units, accepted values and methods, line descriptions, methods, rupees and unfixed grams, and record counts. No differences appeared. Expected amounts and the commercial arithmetic are in the [walkthrough](journeys.md). A separately confirmed restore matched the same projection. Counts include sold and split identities. This comparison excludes generated keys, timestamps, binary equality and a field-by-field audit of every archive member.

## 4. Remaining backlog and architectural review

1. **P2 · long lists.** [Dues](evidence/after-43-dues.png) grew from 2,926 to 6,814 px and the overview from 1,650 to 2,515 px on a phone. Filter first. Observe a full shift before moving further fields under Details. Keep amount, direction, due and source visible. Desktop [stock](evidence/after-61-stock.png) still spans 1,874 px in a 1,034 px frame. All actions now end within 294 px. Pinning them over the right edge risked hiding digits and was discarded. JR03–08, JD01–04.
2. **P2 · shared Party context.** The [search](evidence/after-64-party.png) located one supplier out of five. The [shared profile](evidence/after-64-card.png) in the trial offered a loan first. Use Party statement for commercial history. Observe whether owners lose their draft when returning from the directory. If confirmed, return the selected Party to the existing lookup. Preserve pawn permissions and avoid a second Party store. JW01–03, JW14.
3. **P2 · returning approvals.** Accept and bill is direct. Return approval takes an additional source visit. If common in the owner trial, expose the existing return action beside acceptance for eligible rows only. Retain the source and actual portion. J65–69, JW05.
4. **P3 · terminology.** The shared copy job mentions pawn records, even in this jewellery example. Some saved events use internal labels such as Send Back. Stock count previews can include long internal identifiers. Prefer the existing counter wording when polishing shared copy summaries and slips. JW05, JW16, AT11.

One entry and preview path, one Party directory, one register template and the existing copy worker remain. The view shares the list of actions requiring Party. Suggestion filtering and early feedback leave pricing, validation and allocations with the existing services. The register pairs cells with their existing headings. Mobile disclosure uses the same rows and print retains the data. Current holders use the already joined Party. The opening prompt uses an existence query. No model, migration, route, service, daemon, catalogue, cashbook or accounting change was required. No separate wholesale or retail engine was justified.

## 5. Verification boundary

The [Chromium regression](../../../scripts/check_jewellery_browser.py), [exceptions](../../../scripts/check_jewellery_exceptions.py) and [application tests](../../../apps/tenant_apps/jewellery/tests.py) ran in a 152-test local integration selection including owner copies, registry, control-plane access, Rates and pawn origination, payment and release coverage. All passed. Django checks, migration drift, import boundaries, lint and JavaScript syntax passed. The scenario walkthrough and measurements document the exploratory replay. The committed browser test is a smaller regression selection.

Owner counter checks, physical devices, hosted checks, release approval and deployment remain separate. The [combined resource assessment](../../implementation/jewellery-combined-workload.md) predates these UI changes. These browser timings cannot establish 1 GB capacity.
