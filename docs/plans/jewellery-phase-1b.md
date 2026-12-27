---
status: active
owner: project
updated: 2026-12-27
tags: [jewellery, acceptance, recovery]
---

# Jewellery Phase 1B owner review

**Local preview. Final acceptance and merge approval remain open.** The
[tracker](jewellery.csv) retains all 173 handover requirements, dependencies
and source locations. Its 92 business rules currently have 77 local passes
and 15 partial results. A pass refers to the cited local case only. Partial
rows name outstanding coverage or product limits. Read the
[architecture and isolation review](../adr/2026-12-27-jewellery.md) before
considering changes to the pilot gate.

## Baseline and scope

B0 started in an isolated worktree on verified origin/main
`6e7c4f7c439d96191edfa5790cb453c93b7c84dc`. Repeated fetches found no
later main change to integrate. The existing production evidence in
[Status](../STATUS.md) predates the base. No live access, deployment,
production setting change or new hosting commitment was needed.

The B1–B2 services and B3–B5 counter flows are available on
`work/jewellery-phase-1b`. B6 verification is partial. The tested code is
`a34bda7ec2a411f28a175cfd55770f228c3aa691`. Documentation updates follow
the code commit. The built local Docker image ID is
`sha256:ccec54f346ac4390eb950258c5a2ddb6f764912fa87276303333e083ec52b1ed`.
The worktree, local test databases, private media and Chromium fixtures
are isolated from other development. Keep passwords and captures untracked.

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

## Local evidence

The commands below require isolated PostgreSQL databases and local-only
settings. Use distinct test database names for overlapping runs. Apply the
migration settings only to the isolated owner database. The web preview uses a
restricted login. The starting schema was migrated before the two Jewellery
migrations. Registry and isolation tests use real PostgreSQL.

```powershell
python manage.py migrate --settings django_project.settings.migration
python manage.py makemigrations --check --dry-run --settings django_project.settings.migration
python manage.py test apps.tenant_apps.jewellery.tests apps.tenancy.test_registry apps.tenant_apps.data_portability.tests.test_owner_copy.OwnerCopyTests.test_combined_jewellery_and_pawn_copy --settings django_project.settings.test
python manage.py test scripts.check_jewellery_exceptions --settings django_project.settings.test
python manage.py test scripts.check_jewellery_browser --settings django_project.settings.test
python manage.py test scripts.check_jewellery_volume --settings django_project.settings.test
```

- The 28 focused checks passed, including restricted-role foreign keys,
  duplicate submissions, rollback after a balance write, post-save retry,
  stale previews, concurrent sale, fixing and physical settlement, aged dues,
  historical trade status, all 17 register pages and Excel responses.
- The Chromium test passed on desktop and mobile widths, including a purchase,
  sale, slip, partial fixing, payment, approval and count. Separate local login
  and label rendering succeeded. Captures are in the ignored outputs folder.
- An earlier 218-test development run passed for Jewellery, registry,
  owner copies, loan origination, payment, numbering and contract gates.
  An initial contaminated run against a shared test database was discarded.
  Image `dcfe8f8f` passed 158 targeted tests including release and origination.
  These earlier results do not certify the current tree.
- The revised application image passed 71 targeted tests covering Jewellery,
  registry, mixed owner copy, loan release batches, payments, delayed
  numbering and numbering concurrency with read-only test support mounts.
  The separate 12-case acceptance script passed against the same code,
  covering delayed ownership, missing evidence, protected cross-workspace
  requests, concurrent partial issues, refunds, exchange and conversions.
  Test groups overlap and should not be added together.

### Read workload

The synthetic fixture uses pooled stock, allocations and 100 or 1,000 parties.
Each route had a cold request and 20 authenticated warm requests. Times in ms
use nearest-rank p95. No request errors occurred. Measurements were local and
other isolated test activity was running.

| Stock / lines | Route | Queries | Cold | Median | p95 | Max |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1,000 / 5,000 | Overview | 52 | 297 | 144 | 203 | 216 |
| 1,000 / 5,000 | Stock | 49 | 140 | 156 | 188 | 191 |
| 1,000 / 5,000 | Dues | 51 | 205 | 216 | 268 | 284 |
| 10,000 / 30,000 | Overview | 52 | 209 | 187 | 214 | 237 |
| 10,000 / 30,000 | Stock | 49 | 170 | 171 | 255 | 299 |
| 10,000 / 30,000 | Dues | 51 | 276 | 343 | 516 | 538 |

### Recovery

The mixed encrypted owner copy restored a shared Party, pawn loan terms,
private file bytes, immutable issued copy, stock origin, trade touch, approval
custody, unapplied advance, 7.3 fine g remaining and ₹15,000 converted.
An independent PostgreSQL 16 custom-format dump of this small combined
fixture took 0.95 s and occupied 2,234,496 bytes. Two fresh template0
restores with separately copied local media took 16.17 and 32.52 s.
Both matched all 1,946 rows in 247 public tables by ordered JSONB value
and four files by relative path and SHA-256. This verifies small synthetic
recovery only. For a future rollback, disable new entry, retain admitted
records and media, restore to an isolated destination and reconcile before
any cutover. Avoid reversing schema over admitted facts.

## Outstanding before approval

- Close the partial rules in the register. Check every register and dashboard
  drill-down against the worked cases. In particular review return-period
  totals, approval history, old-gold excess credits and full as-of history.
  Indicative market valuation and optional touch defaults are absent.
- Opening admission supports one reviewed workbook of at most 500 rows.
  Human-readable register downloads require filtering to 2,000 rows.
  General later trade-file reimport is unavailable. Corrections are limited to
  safe unused facts. Issued or dependent facts have explicit safeguards.
- Complete adversarial request, role, file and interrupted restore coverage,
  and broad pawn-only and mixed integration. Concurrent partial lots and
  loose metal pools passed locally.
- Measure representative combined pawn history, private media, counter writes,
  printing, exports, jobs and backup on the isolated whole-server profile.
  Record resource peaks, lock waits, disk headroom and recovery under load.
  AT09 is open. Retain existing capacity.
- Obtain hardware and counter acceptance. Refresh main, integrate relevant
  merged work on the Jewellery branch, review the exact proposed tree and run
  full local and hosted checks before asking for final merge approval.
  No intermediate merges. Deployment and workspace enablement are separate.
