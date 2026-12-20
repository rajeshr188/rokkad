---
status: active
owner: project
updated: 2026-12-21
tags: [plans, loans, verification]
---

# Consolidation integration assessment

Compare 9e4bcb1b to e82bb0f8 on work/pawn-product-independence. This is
the engineering gate for [the roadmap](pawn-product-simplification.md).
The [assessment](cloud-scope-assessment-20261221.md) retains the original
BR, P, W, R and acceptance map. This update supersedes its Git sequence.
The owner approved licence-wide canonical printed identity, with chronology
per series and preservation of every authentic historical identity.

## What changed

| Area | Baseline | Candidate | Evidence and limits |
|---|---|---|---|
| Product dependency | One version required on ordinary issue and renewal | Zero required. Saved principal, rate, tenure, rules, deductions and item allocations govern new agreements | [Builder](../../apps/tenant_apps/loans/services/pawn_drafts.py), [renewal](../../apps/tenant_apps/loans/services/current_state_renewal.py), [0135](../../apps/tenant_apps/loans/migrations/0135_current_pawn_saved_terms.py). Explicit legacy IDs still validated |
| Setup | Seed catalogue and activate or select a version | Zero product writes for new current workspaces, no selection or chooser | [Creation](../../apps/orgs/services/control_plane.py), [setup](../../apps/tenant_apps/loans/selectors/setup.py). Legacy setup retained |
| Defaults | Separate effective and parent resolution, repeated guidance | Parent values from one scope traversal. One successful guidance lookup per unchanged form scope and day | [Settings](../../apps/tenant_apps/loans/services/current_lending_settings.py), [form](../../apps/tenant_apps/loans/forms.py). Independent issue validation, uncovered scopes, fees and earlier dates retained |
| Workflows | One current issue writer and one current servicing family beside historical lifecycle | Same counts, no replacement workflow. Legacy draft and approval remain separate | [Issue](../../apps/tenant_apps/loans/services/current_state_origination.py), [payments](../../apps/tenant_apps/loans/services/current_state_payments.py). Review, renewal and batch entry are callers, not new authorities |
| Financial authority | Accepted row and saved projection coexist with legacy event and schedule reads | Same authorities. Standalone exposure, delinquency and native archive reconciliation now prefer accepted rows | [Position](../../apps/tenant_apps/loans/selectors/current_position.py), [recovery](../../apps/tenant_apps/loans/services/pawn_recovery.py). No change to interest, rounding, principal application or recognition |
| Numbering | Per-series chronological checks permitted sibling collisions | Preview and issue check licence-wide claims. Writer locks the licence. Conversion rejects conflicting printed identities | [Writer](../../apps/tenant_apps/loans/services/chronological_issuance.py), [inventory](../../apps/tenant_apps/loans/selectors/series_chronology.py). Count affected loans, not groups. Historical restore, counters and physical rollout remain distinct |
| Risk | Product grouping and band movement priority | Group by register, rank eligible LTV before paging, weight by comparable balance and collateral value, separate unknown and settled | [Comparison](../../apps/tenant_apps/loans/selectors/rate_impact.py). Balance includes recorded interest and fees. No new financial ledger |

## Footprint

Count tracked Python and HTML under apps, templates and django_project,
excluding migrations, tests directories and basenames beginning test or
browser_acceptance. Count split lines, including formatting and comments.
Text matches include compatibility references and are not call counts.

| Measure | Baseline | Candidate |
|---|---:|---:|
| Runtime files | 1,362 | 1,362 |
| Runtime lines | 187,832 | 188,121 |
| Loans Python and HTML files | 722 | 722 |
| Loans lines | 126,844 | 127,093 |
| Python LoanProduct substring occurrences | 120 | 117 |
| Python product_version occurrences | 361 | 346 |
| Files containing product_version | 83 | 81 |
| HTML files | 471 | 471 |
| urls.py files | 22 | 22 |

No model, service module, URL or template retired. The automatic product
chooser, current catalogue writes, mandatory version lookup, redundant
guidance reads and unused portfolio product filter were removed. The
dashboard substitution and setup copy are UI changes. The workbook adds
one marker and reader branches. No replacement product layer. Runtime
size grew by 289 lines including formatting, review and recovery checks.

## Acceptance ledger

Local runs overlap and must not be summed. All data was synthetic on a
disposable PostgreSQL 16 database. Tests named below are in the
[loan suites](../../apps/tenant_apps/loans/tests/) or
[Business Data suite](../../apps/tenant_apps/data_portability/tests/test_simple_business_data.py).
Earlier checkpoint results are retained in the roadmap.

| Checkpoint | Local result | Remaining gate |
|---|---|---|
| M1A and M1C, W01/W03, A01/02/25 | 27 setup, catalogue, role isolation and desktop/mobile checks passed. Zero current seeding | Historical availability and rollout inventory. Hosted M1A failed |
| M1B, W03-W07/W10, A06-14/16/22-25 | F02 saved terms, current payments and mixed recovery passed. Populated 0134 to 0135 rehearsal compared loan, collateral, version and sequence rows exactly | Representative lock duration and complete cohort reconciliation |
| M2, W01/W03, A07/25 | 62 entry, guidance and browser checks passed. Dated and current guidance selected once per form | Confirm each uncovered policy scope before removing fallback |
| M3, W01/W03/W07, A01/04-06/23/25 | F01 bounds, sibling race, cross-licence issue and renewal, retained duplicate diagnostics, synthetic cutoff and reversal protection | Paper reconciliation, aliases, unknown evidence and individual scope activation |
| M4, W04-W07, R01-R04/R06, A08-13/22-24/27-31 | 69 position, monitoring, payments, interest and report checks passed. Additional F03/F04 and F12 variant below | Historical restatement, device printing and signed contractual examples |
| M5, W06/W08-W10, R03-R06, A14/16-19/32-38 | 73 workbook, media, verification and chronology checks. 12 native recovery and scale checks. Four local paired recovery verifier tests | Full database and media restore, physical and notice review, extended metrics |

The final overlapping 34-test batch and 216 restore, servicing, notice,
financial and monitoring regressions passed. The 194-test run passed 193
including the four Chromium and two operator journeys. Its one error was
an ImportError for assert_ticket_reference_available in a process started
before that helper was added. Fresh preflight and race runs passed. Owner
migration settings found no drift. The populated rehearsal used synthetic
versioned evidence. No production copy was used. The earlier
[hosted failure](https://github.com/rajeshr188/rokkad/actions/runs/50677059570)
on 2bb3d570 remains failed. Require new exact-head Actions and review.
Do not infer hosted acceptance from these local results.

## Integration run history

- The clean bd61ac22 rerun passed 203 local tests in 1,238 seconds,
  including PostgreSQL, migration, isolation, document and browser journeys.
  A separate synthetic pg_dump and pg_restore into an empty database
  matched all 109 Loans tables (34 rows, 21 nonempty) and one 12-byte
  mock collateral file against the restored hash. Both version-backed
  and product-free loans were present. The latter retained 400 principal.
  This checks mechanics only. Representative scale, private media and
  production configuration remain separate release gates.
- [First consolidated run](https://github.com/rajeshr188/rokkad/actions/runs/50682955290)
  at bd61ac22 failed in loan suites 2 and 3. Suite 2 caught corrupted
  punctuation and currency text in draft labels. The four affected lines
  were restored to their baseline characters. Suite 3 lacked the
  licence-wide claim check. The revised test asserts the requested claim,
  simulates a conflict and verifies no fallback to the older counter.
  All 16 focused checks passed locally including sibling concurrency,
  independent licences and the operator preview. No financial rules changed.
  The 105-test draft, entry and preview batch passed both fixes locally.
  Require a new green hosted result on the corrected commit.

## Fixture boundaries and residual product gaps

- F01 verified June date bounds and staged gap, independent licence reuse,
  conflicting sibling writers and no second loan on collision. Existing
  ticket evidence and claims survive cancellation. No production inventory.
- F02 saved 40,000 at 0.75 percent and 10,000 at one percent retained
  monthly amounts 300 and 100 after defaults changed.
- F03 Jan to Feb returned 500. The next two months returned 800 on 40,000.
  Proposed 1,000 remains disabled. No retrospective charge or new rule.
- F04 closed at 90,000 principal, 1,200 interest received and minus 8,800
  loan movement. Paid collateral remained held. No accounting inference.
- F05 and Phase 1 portion of F08 have correction, void, issued PDF and
  retry regressions. Full split correction, borrower merge rights and
  cancelled Android print evidence remain open. F07 and F09-F11 have no
  separate Phase 1 fixtures in the handover.
- F06 native restore originally reconciled zero after a 100 receipt on 500.
  Fixed and verified 400, exact tables, files and reconciliation after dry
  run and committed test restore. Workbook and native archive have
  different purposes. Neither replaces a paired disaster recovery rehearsal.
- F12 exact unknown net weight rejected atomically. Gross weight can be
  unknown. Net weight and purity remain required by the item schema and
  valuation readers. Never substitute zero or infer measurements. A separate
  measured variant verified 85,000 closing including 65,000 under L1, 50,000
  payouts, 5,000 principal and 500 interest received, four held including one
  paid and no Jan 12 payout. Jan 11 handover and Jan 13 restatement across
  all reports are unverified. Accepted rows cannot reconstruct prior periods.
- F13 zero top-up remains blocked after 1,000 interest on 40,000. No
  unverified offset. Supported top-ups and retries remain separate from
  full mixed-result resumable bulk release acceptance.
- F14 duplicate P1 rejected without an extra observation. Two found, one
  missing and one unexpected, custody unchanged. Separate physical label
  and scanner sign-off remains.
- F15 two known balances ranked 75 percent ahead of 66.67 percent.
  Weighted LTV 70 percent became 87.5 percent under a 20 percent price
  drop. Excluded principal 20,000 remained visible. Highest LTV inserted
  last ranked first across 5,000 in fewer than 25 queries. This is a
  synthetic selector check, not an end-to-end latency benchmark. Separate
  stale counts, above-cap filtering and extended concentration/yield
  evidence remain open.
- F16 retain sender, authorization, dispatch and lawful disposition
  safeguards. Synthetic tests cannot certify real delivery or legal
  suitability. W02 and R04 borrower history and W09 oversight retain
  the limitations in the original assessment.

## Retirement and release gates, in priority order

1. Keep workspace authorization, RLS, document history, custody, genuine
   receipts, recovery manifests and immutable evidence. Freeze the
   candidate and run one ready-PR synchronization for integration review.
   Require green exact-revision checks and review before merge.
2. On an authorized isolated baseline copy, disable outbound channels,
   preserve the matching application revision, database, media and
   configuration, verify hashes and count rows per workspace, licence,
   series and cohort. Restore older archives with their matching guard
   definitions before migrating. Rehearse 0135 using owner migration
   settings, measure locks and validate runtime-role denial. Compare
   agreed terms, balances, documents, payments, media, custody, sequence
   high water marks and unknowns. Fail on unexplained differences.
3. Run check_pawn_series_chronology with summary and by-series options
   on each restored workspace. Compare detailed conflicting loan IDs,
   paper aliases, reservations, cancellations and later transactions.
   Keep ambiguous books closed to new issue. Resolve through authentic
   evidence only. No renumbering or automatic exception. Preserve the
   ability to service existing loans. Test stale restore and intervening
   writes before reopening. After product-free writes use compatible
   forward recovery. Never reverse the constraint over those rows.
4. Hold unrepresentable evidence for reviewed admission. Resolve F12
   before accepting unknown net weights. Obtain physical, legal and
   calculation sign-off where applicable. No production cutover by merge.
5. Retain catalogue administration, templates and routes for legacy entry,
   versioned schedules, explicit mappings and reprints. Retain dated
   policies for older agreements and uncovered scopes. Retain the two
   numbering modes until every book is reconciled. Retire each only after
   its writer, recovery and historical readers have no remaining dependency.
   The production revision and principal-correction note remain a separate
   unverified operations task. No accounting or new approval stage.

## Test consolidation and verification cost

The [pre-change workflow](https://github.com/rajeshr188/rokkad/actions/runs/50686074198)
at f8ffeb28 passed. Its 5,402 Django executions took 24m22s wall time
including setup and separate workflow checks, with 106.50 summed runner
minutes. The three loan jobs spent 176.334, 131.890 and 154.657 seconds
in database setup. Provisioning plus schema checks took 138 s in foundation.
The subsequent foundation test step took 142 s for 9.964 s of cases.
The pinned dependency install and verification steps took 137 runner seconds
over eight jobs. Retain caching. Use the [revised weights](../../scripts/fixtures/loan_ci_timings.json)
from all 3,420 individual timings excluding removed cases for allocation.
The verified plan has 984, 1,116 and 1,120 tests across 382 classes.
Keep the earlier failed runs above.
Compare the same workspace workflow, matrix, Python and PostgreSQL versions
and browser selection. Use the first job start to last finish for elapsed
time and sum job durations for runner time. Neither measures billed cost.
Use the final Django summary per database job, separate from helper commands,
JavaScript tests, builds and checks. Compare the integrated gate as a whole.
Class timings are scheduling estimates, not release thresholds.

| Django executions | Before | Revised discovery |
|---|---:|---:|
| Foundation / boundary / billing / rates | 88 / 501 / 352 / 44 | 88 / 501 / 352 / 44 |
| Business Data | 997 | 886 |
| Loans | 3,420 | 3,220 |
| Total | 5,402 | 5,091 |
| SimpleTestCase / TestCase / transaction | 905 / 3,959 / 538 | 905 / 3,649 / 537 |
| Repeated IDs across jobs | 72 | 16 |

Reproduce with Django DiscoverRunner using the exact workflow labels and
top-level directories, counting case.id() and the defining function's module
and qualified name. Compare discovery to the complete loan package with
[the existing shard planner](../../scripts/ci_loan_tests.py) and --plan-only.
Its reload check still requires an exact multiset match. For module and
class profiles group the --durations=0 lines by dotted name. Use --timing
for setup and teardown separately. Older non-loan jobs lack that breakdown.
Never substitute test step minus case runtime for measured database setup.

- RETAIN the deterministic current_state_interest and series_chronology
  suites for F01 and saved calculation examples. Keep current_state_payments,
  release_batches, agreement_corrections, history_evidence_guards,
  numbering_concurrency, rls and access for posting, real handover,
  immutable evidence, races, stale confirmations and restricted roles.
  Keep the 16 boundary repeats for independent authorization, RLS and
  reassessment checks. Historical opening, auction, schedule, recovery
  and file compatibility still have supported readers.
- CONSOLIDATE 199 inherited loan runs. Restore, recorded and approved
  bundles and continuation account for 91, checkpoint auction and its
  bundle for 30, origination review for 42 and release batches for 36.
  Each parent still runs. Child cases inherit only necessary fixture setup.
- MIGRATE name reviews to the common portability fixture and file recovery
  to the opening fixture. This removes 31 and 24 inherited runs respectively.
  Extend the [discovery guard](../../apps/tenant_apps/data_portability/tests/test_fixture_discovery.py).
- RETIRE 56 repeated imported cases in the file suite. The canonical
  opening and servicing tests run in Loans. No historical assertion or
  supported workflow was retired.
- SIMPLIFY two populated number upgrades into one continuous 0093, 0094,
  0113, 0114 and 0117 rehearsal. Preserve the independent 0135 agreement
  rehearsal. The only distinct method removed carries its numeric identity
  assertions into the first. An AST comparison of test methods against
  f8ffeb28 found only this pair and the extended discovery guard changed.
  Black reformatted five previously unformatted files, increasing lines.
- DEFER physical devices and authorized representative data restores to
  release review. Keep all existing automated gate jobs. Remaining inherited
  methods include direct-entry settings variants. Method identity alone
  does not establish equivalent coverage.

[Workspace checks](../../.github/workflows/workspace-checks.yml) still
migrate an empty foundation database, validate drift and deny owner startup.
Clone that fresh schema inside the same isolated PostgreSQL service. Fail
if the target exists. Django checks migrations on the clone. Other jobs
continue independent fresh database creation. Retain pip caching, three
complete-class shards and the final required result. Use focused Django
labels locally with disposable --keepdb and reserve the complete matrix
for integration or cross-boundary changes. Do not share databases across
runners or cache a migrated schema between commits.

Local PostgreSQL 16 passed both number cases in 265.622 s and the combined
case in 195.490 s. The restore and name pair ran 130 cases in 497.974 s
then 19 in 30.142 s. These labels dropped repeated work executed elsewhere.
Background loads differed. Neither comparison estimates hosted savings.
The clone passed 88 tests with 1.886 s database setup. Checkpoint and
auction coverage plus discovery passed 36. Four local Chromium journeys
took 139.601 s. The hosted browser selector remains independent.
