---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# Browser verification and visual evidence

> Earlier candidate evidence. For the current interest decision, measurements and release conditions see [final acceptance v2](11-final-acceptance.md).

Chromium 151 via Playwright on a local Django live server, restricted requests and disposable PostgreSQL databases. Names, phones, account identifiers, rates, balances and media were invented. No real messaging provider or shop was involved. Pinned Bootstrap and Hyperscript were served locally for the counter probes. External traffic was blocked. The full automation harness is development material and is excluded from the handover.

## Compare the same work

|Question|Before|After|
|---|---|---|
|Can I see the balance without a second search?|[Desktop](../../product-review/phase-1a/evidence/scale-loans1920.png) and [phone](../../product-review/phase-1a/evidence/scale-loans390.png)|[Compact register](evidence/register-desktop.png) and [narrow view](evidence/register-mobile.png)|
|Is the missing packet safe to hand over?|[Late warning](../../product-review/phase-1a/evidence/perf-hold.png)|[Hold before confirmation](evidence/held-pickup.png)|
|Will a completed count survive restore?|[Previous session](../../product-review/phase-1a/evidence/restore-oldsession.png)|[Recovered report link and outstanding blocker](evidence/oldsession.png)|
|What is still eligible after a stop?|[Batch](../../product-review/phase-1a/evidence/second-batch200.png)|[Reload after a lost result](evidence/retry.png)|
|Which customers need review?|[Previous queue](../../product-review/phase-1a/evidence/second-overdue_payments.png)|[Age and principal](evidence/monitor.png)|
|What if both prices fall by a quarter?|[Audit case](../../product-review/phase-1a/evidence/second-shock25.png)|[Base and trial](evidence/comparison.png)|
|What will print?|[Original reports](../../product-review/phase-1a/04-browser-usability-audit.md)|[Scope](evidence/scope.png) and [second page](evidence/pledge-page-2.png)|

## Results and limits

- Scale fixture comprised 3002 active and 500 closed tickets, two licences, 850 generated borrower identities plus the service customer, gold and silver, 4202 articles and both disputed and paid custody. Separate smaller fixtures exercised the actual issue, correction, release, renewal and copy commands. Bulk-inserted scale rows lack parts of a full agreement history. They are useful for counts and rendering, not proof of historical contract terms.
- Register layouts at 1920 x 1080, 1366 x 768, 768 x 1024 and 390 x 844, plus 683 x 384 reduced CSS space. Keyboard exercises included Enter search, interest field navigation and scanner entry. Mouse and checkbox paths included setup, transfer and correction. See [measurements](04-workflow-benchmarks.md). This sample is not an accessibility certification.
- Two separate logged-in contexts submitted the same packet. One received [duplicate feedback](evidence/duplicate.png), then reopened and [finished the remaining packet](evidence/resumed.png). Owner progress showed both usernames, one article each. The count was not double credited. The service-level race uses separate database connections, a barrier and a multi-article packet.
- Repeated lending switched between similar names. Only the first borrower showed a disputed ticket. Browser loan paths included excess payment rejection, corrected allocation, receipt void, replacement, actual return, historical entry, later pickup, duplicate submissions and reprint. No change to saved interest agreements.
- The original signed report failed after recovery with HTTP 409. A new encrypted copy was checked and restored into a second empty fictional workspace. Opening its printable count returned 200. The unresolved observation still appeared. An incompatible older copy needs separate handling.
- The 18-case browser pass initially had three exceptions. A cancelled draft estimate during lending passed on retry. The page-selection timing failure passed independently and controls now wait for JavaScript. The mobile test was looking for a form label on a language dropdown. It now checks the visible button's accessible name. Both updated cases passed together. These are reruns, not a single clean full run.
- Local responses under load and the browser test harness differ from shop conditions. Screenshots represent specific checkpoints. The owner should repeat with actual devices, language, long names and printed forms. No real two-person or printer rehearsal is claimed.

## Ticket, renewal and filtered workbook

The [rendered ticket](evidence/ticket.png) shows 1000 INR principal, 2% monthly and two 9 g articles. The [combined label](evidence/label.png) shows 18 g and two entries. Inspected both rendered pages with PyMuPDF. This current-record ticket is not proof that a statutory layout is appropriate for any particular shop. The label QR targets an ephemeral local test address. Use a freshly printed label for the physical scan.

Chromium showed the whole-ticket warning for two items. A single-series, single-day Form E Excel request returned exactly PL-A-00001 and PL-A-00002 totalling 2000 INR. On the first, the renewal preview showed a 100 top-up less 20 old interest and 22 advance interest giving 58 payout. Confirmation opened PL-A-00003 with 1100 principal, both articles retained and an original-ticket link. No partial article return was performed.

## Integration checks

Application revision 32e1240a21273aad33d104d83ba23e3088bca7e9 includes permission correction 4f51e67a and browser updates 91498bae. The expanded run passed 20 of 21 cases including batch, team count and restore. Overlapping price preflight cancelled an initial extended draft estimate. Preview now waits for the latest price check. Both calculated states must appear before saving and failed requests remain checked. All seven affected cases passed on rerun covering extended and current phone and desktop, draft validation, setup and first ticket, historical and selected release, and appraisal. Permission controls were checked by accessible name. All 70 Node checks passed including delayed preflight.

The first Loans invocation omitted the top-level directory and produced 116 module errors and five further import or setup errors. An incomplete due-date fixture and two missing versus unassigned subtest failures were investigated. The corrected fixture exercises overdue, custody and identity. Non-owners no longer learn whether an inaccessible record exists.

Using apps.tenant_apps.loans.tests with --top-level-directory . and CI discovery, reconciled successful IDs matched all 3,242 unique cases. Supplemental runs passed 752 and 936 cases and affected modules passed 95 and three on recheck. Runs overlap. Require one clean CI run at the exact proposed revision. Another 97 checks covered owner copy, workbook, pledge book, dashboard and browser export.

Local isolated test databases included vault migrations 0141 and 0142. Migration dry run found no changes. Ruff and Black passed for 33 files with a workspace Black cache. Dependency pins, repository hygiene, archive and application boundaries passed. Physical shop and staging checks remain open.
