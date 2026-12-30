---
status: active
owner: project
updated: 2026-12-30
tags: [jewellery, acceptance, recovery]
---

# Jewellery Phase 1B owner review

**Integrated on main in PRs 98 and 99. Owner workflow
acceptance remains open.** The [tracker](jewellery.csv) retains all 173 source items. All 92
business rules have a local case. A pass means the cited exercise succeeded
under the stated assumptions. Owner workflow rows remain open for review.
Local performance budgets cannot establish whole-machine readiness. See
the [architecture decision](../adr/2026-12-27-jewellery.md) and
[combined measurements](../implementation/jewellery-combined-workload.md).

## Chromium counter review

The [audit and backlog](../product-review/phase-1b/README.md) and
[owner walkthrough](../product-review/phase-1b/journeys.md) cover the
application at `a706fb49e10bf12eb1b6af297c782004f92dadb1`. The [phone sale repeats](../product-review/phase-1b/retail-repeats.csv)
cover the follow-up focus fix at `e54491ee`, which passed the focused browser
regression again. Start with the populated Surat trial or inspect the captured empty start. All 16 workflow
rows remain for the owner. The 17 report rows cite the new browser sweep
and the existing reconciliation cases. Their verified revision identifies
the latest scoped exercise. The original hardware, load and integration
limits still apply. The earlier image checks below do not certify this UI.

## Baseline and scope

The original base was the PR 88 release. The [development review](milestone-0-consolidation.md)
combines Jewellery through 934726b2 with monitoring. See [Status](../STATUS.md)
for the last verified deployment. The history rewrite did not deploy code.

The earlier container verification used `c7bcb696d22c0eb7955349436a577db175fe033f`.
The local image ID is
`sha256:1b29c57962197067aaf6971f44cc321db17c367b305141069f92f964135e6cea`.
Acceptance documentation follows separately. Private media, sign-in
details, raw logs and unreviewed captures stay outside Git. The audit
includes selected synthetic screenshots only.

Use named Party records, ordinary trade and settlement slips and six decimal
places for entered weights. Use exact 916 and 999 per mille conversion,
half-up to paise and the last allocation for the rounding remainder.
Quantities derived from touch may retain extra digits. Default to oldest
eligible document first. Explicit targets and splits override that order.
No accounting, cashbook, new catalogue or pawn setup is required. A workspace
needs the explicit Jewellery entitlement and the relevant data permissions.
Only synthetic workspaces received this entitlement here.

## Owner walkthrough

Use a disposable workspace. Review before confirming each action. The browser
fixture starts fresh, so the running preview may have additional examples.

1. **B1** Open Jewellery, then Purchase. Select a supplier and enter a gold
   coin with net 8 g and fineness 916. Use unfixed touch 93. Check 7.328 g
   physical fine and 7.44 g payable. Sell that coin to a named customer at
   the 916 grade rate of ₹6,500 per gram, VA 10% and ₹50 hallmark. Expect
   ₹57,250 receivable and exactly 8 g issued. Issue and reprint the slip.
2. **B2** Fix 2 g of the supplier balance at ₹7,500 per fine gram. Pay
   ₹5,000. Expect 5.44 g and ₹10,000 still payable. Inspect both allocations
   on the Party statement. Also review the mixed example in JA12. Reconcile
   the 40 g physical issue, 39.8 fine g accepted, 20 g fixed and ₹102,000
   paid to the final 40.2 g and ₹50,000 payable.
3. **B3** Receive ten bangles on approval. Accept six for ₹6,000. Four
   remain supplier-owned at the shop and total INR payable becomes
   ₹16,000. Return three unaccepted pieces. Check one pending and unchanged
   consideration. Verify a count, move a counted item and try resolving it
   from the old observation. Inspect the changed-stock warning. Review
   a paid return and an exchange separately with JA17 and JA18.
4. **B4** Start a separate empty Jewellery workspace for opening. Download
   the Opening template. Use the actual Party code and unique source per row.
   Try ₹200,000 detailed plus ₹100,000 residual with a ₹300,000 confirmed
   total. Enter 150 and 50 fine g gold separately with 200 confirmed.
   Review before admission, then try a duplicate. Compare the saved workbook,
   opening register and outstanding. Review the encrypted copy in Business Data.
5. **B5** Try the stock label from the stock register. Scan the QR into
   stock search or type the 12-character short code. Check labels and issued
   slips on the actual printer and verify the retail and wholesale journeys on
   counter hardware. Record any missing fields before accepting document layouts.

## Local verification

Use isolated synthetic PostgreSQL 16 databases, test settings and separate test
names for concurrent runs. Only the migration process uses owner credentials.
The local web application uses the restricted login. The two Jewellery
migrations were applied after the base schema. The follow-up changes require
no new schema.

```powershell
python manage.py migrate --settings django_project.settings.migration
python manage.py makemigrations --check --dry-run --settings django_project.settings.migration
python manage.py test apps.tenant_apps.jewellery.tests scripts.check_jewellery_exceptions apps.tenancy.test_registry apps.tenant_apps.data_portability.tests.test_owner_copy --settings django_project.settings.test
python manage.py test django_project.test_phase9_app_conformance_gate django_project.test_control_plane_contract_gate --settings django_project.settings.test
python manage.py test scripts.check_jewellery_browser --settings django_project.settings.test
python manage.py test scripts.check_jewellery_volume --settings django_project.settings.test
```

The 57 focused checks passed. The strengthened mixed recovery case also
passed separately. The 64 conformance and control-plane checks passed again on
c7bcb696. A separate 21-case access policy, Rates access and isolation run
passed. Check groups overlap. Never add their counts to estimate coverage.

### Linux integration evidence

Both images were built from git archives with their exact revision argument.
The ephemeral test runner mounted test support and documentation read-only,
with an empty writable media volume for synthetic loan photos. The first
attempt without writable media failed and was discarded.

| Application | Targeted tests | Result |
| --- | ---: | --- |
| bd2fc65c | 323 | Passed, including populated historical numbering and saved-terms migration rehearsals |
| c7bcb696 | 309 | Passed with the revised slips and interrupted mixed-restore checks |

Both include the focused set, Business Data workbook and roles tests, Rates
quote and RLS suites and the Loans modules for origination, payment, delayed
numbering, release batches, inventory release, Khata custody and settlement,
document issuance and servicing contracts. The later run scoped the 18
numbering concurrency cases to concurrent approvals, concurrent current-state
issues, issue retry and competing payments. The two database migration
rehearsals belong to the broader earlier run. Import boundaries, Django
system checks, migration drift, Ruff, repository hygiene, documentation
links and whitespace were checked locally. For later hosted checks see the
[combined main record](../STATUS.md#phase-1-integrated-on-main---30-december-2026).

### Fifteen previously partial business rules

The following named cases are in [the exception suite](../../scripts/check_jewellery_exceptions.py).
Each includes a combination of related actions so the checks can verify their
effect on the same stock and obligations.

| Rules | Case | Principle verified |
| --- | --- | --- |
| J12, J26, J30, J52 | test_J12_26_30_52_optional_fields | No category, tag or preset place. Fineness can suggest touch. Agreed override and original terms survive reference changes. |
| J18, J54, J62, J64 | test_J18_54_62_64_multi_tender | Dated sources, multiple tender components, suggested order and overrides. A method correction retains evidence without repeating stock movement. |
| J72, J75 | test_J72_75_return_and_exchange | Explicit consideration across fixed, unfixed and settled portions. Deduct non-metal once and apply the measured fineness. |
| J80, J89, J90, J91, J92 | test_J80_89_90_91_92_opening_roundtrip | Verified stock, reviewed totals, duplicate and overlap rejection, safe repeat submission, corrections and later dependent use. Also see the volume and owner copy tests. |

The mixed register case checks 17 nonempty reports, headings, row counts
and every exported cell against its register projection. These use shared
selectors, so equality alone cannot prove correctness. Independent controls
include expected balances in all three units, direction, separate credits,
age buckets, counts, custody and reconstruction from dated allocations on
three dates. Corrected opening stock stays at four pieces and 16 g after a
one-piece sale. Opening obligations retain the corrected 145 g against the
original 150 g opening. The originally submitted workbook stays available.

The browser test covers confirmed opening, sale and old gold (10 g less
0.5 g of non-metal, 750 ‰ at ₹7,500 for ₹53,437.50), purchase, safe
description correction, mobile grade sale, issue, fixing, payment, partial
approval acceptance and return, count observation and the two owner-copy
controls with lending off. The actual encrypted archive round trip runs
through the existing job tests. Physical printer and scanner trials remain
with the owner. Captures and credentials stay untracked.

### Architecture and counter review

- A single trade service handles direct price, touch and grade. A simple
  description and generated stock identity suffice. No cashbook, accounting,
  required catalogue or separate approval for ordinary sales and purchases.
  Approval custody is an explicit business action. Review and save belong to
  one operator.
- Retain the eight existing models. Document supplies identity, dates,
  idempotency and issued evidence. TradeLine fixes measured and commercial
  terms. Stock and StockChange keep current custody and its dated movements.
  Position, Tender and Allocation separate an obligation from what was
  received or paid and where each component went. Observation preserves an
  independent count before resolution. Combining these would lose distinct
  dates, partial allocations or count evidence.
- Keep the eight existing routes. Commands share one entry page and
  preview/save service. All registers and both export paths use the same
  filters and row projection. Physical totals and their table are shared.
  Reuse Business Data authorization, job status, worker and download checks.
  No Jewellery-specific worker, catalogue, new model or extra route was added
  during this review. Shared counter and race fixtures replace repeated setup.
- The overview exposes purchase, sale, receive, pay, fix rate and stock.
  Search retains manual settlement splits until Party changes. New slips
  show rate units, chargeable weight and named charges. Saved issued rows
  remain frozen. On narrow devices the physical table scrolls horizontally.
  Check column visibility on the actual counter.
- Correct straightforward unused facts, references, dates and payment
  descriptions from their source. Preserve before and after, actor and time.
  Dependent activity or issued evidence can prevent correction. Review the
  linked documents and use a return or actual settlement when applicable.
  There is no generic bypass or invented cancellation.

### Capacity, exchange and recovery

The two opt-in volume cases passed. Each route had a cold request and 20 warm
authenticated requests. Times in ms use nearest-rank p95. These separate
local runs measure query growth, with other development tests active.

| Stock / lines | Route | Queries | Cold | Median | p95 | Max |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1,000 / 5,000 | Overview | 52 | 351 | 125 | 165 | 175 |
| 1,000 / 5,000 | Stock | 50 | 239 | 153 | 182 | 198 |
| 1,000 / 5,000 | Dues | 52 | 205 | 168 | 186 | 186 |
| 10,000 / 30,000 | Overview | 52 | 194 | 188 | 246 | 298 |
| 10,000 / 30,000 | Stock | 50 | 180 | 159 | 183 | 220 |
| 10,000 / 30,000 | Dues | 52 | 296 | 293 | 330 | 419 |

One opening workbook admits up to 10,000 rows and 2,000,000 upload bytes,
subject to archive and expanded evidence limits. A 245,937-byte minimal
10,000-stock workbook took 8.02 s to review and 6.27 s to confirm locally.
Review left no stock behind. Detailed imports may take longer. The supported
input is the Opening sheet with optional Guide. Register spreadsheets are
readable extracts. General historical trade reimport is outside this format.
Filter to 2,000 rows for inline Excel or use Prepare Excel through the
existing worker for up to 50,000 rows.

The encrypted owner copy round trip checks a common Party, private media,
pawn terms, issued slip, original commercial touch, converted amounts,
remaining fine grams, advance, pending custody, parent and split codes,
correction source and frozen count. A simulated bad stock origin fails
preview. Interruption at the last receipt write rolls back both modules and
new files. A fresh preview and retry then succeeds. Separate tests check
password, unauthorized access, expiry and changed destination.

See [combined measurements and rollback](../implementation/jewellery-combined-workload.md)
for actual constrained app and PostgreSQL memory, storage, queue, counter and
backup timings, restore comparisons and environment limits. Retain 2 GB.

## Remaining gates

Under the [parallel milestones](milestone-0-consolidation.md#parallel-milestones),
0A covers development integration and 0B covers capacity, operator review
and release. Keep Jewellery disabled for rollout pending acceptance. The
[separate Loans restriction](future-work.md#milestone-0-deferrals) must
be implemented and verified before offering Jewellery-only access.

- **Owner** Review ordinary retail and wholesale work, corrections, opening,
  slips, labels, physical print and scanning on the actual equipment. Record
  acceptance against JW01–JW16 and AT11. No external compliance claim.
- **Capacity** JD06, JA30 and AT09 require an isolated whole-server trial on
  intended hardware. Retain the existing 2 GB allocation. A smaller service
  tier requires an independent decision.
- **Integration** [PR 99 and the combined main revision](../STATUS.md#phase-1-integrated-on-main---30-december-2026)
  passed the hosted matrix. This supersedes the pending suite notes in the
  earlier AT07 and AT12 tracker rows. Keep both partial until the mixed
  and pawn-only checks are tied to the exact approved release image and
  the release evidence is reviewed.
- **Release** The owner approved development integration. A separate decision
  is needed for deployment and another for enabling any live Workspace.
