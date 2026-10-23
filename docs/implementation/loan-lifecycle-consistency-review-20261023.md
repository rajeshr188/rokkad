---
status: review
owner: project
updated: 2026-10-23
tags: [loans, lifecycle, corrections, custody, review]
related: [../flows/loan-journey.md, ../flows/correct-a-disbursed-loan.md, ../domain/pawn-loan-financial-read-models.md]
---

# Loan lifecycle consistency review before consolidation

## Decision being prepared

The owner approved this order on 23 October: lifecycle review, agree findings and
scope, review before/after examples, then implementation. This document completes
the analysis stage; its recommendations are not an accepted implementation design.
No application behavior, migration, production loan or default is changed by this
review. Presentation cleanup also waits for the requested before/after review.

The existing PawnLoan lifecycle and source-specific financial services should be
retained. The strongest demonstrated issues concern recovery eligibility,
mistaken closure/handover correction and conflicting explanations. A replacement
workflow engine or a general-purpose undo facility is not justified.

## Evidence and limits

- Maintained checkout inspected at `2676f2af`, with pre-existing unrelated dirty
  documentation retained. Source, URLs, templates, selectors, service guards,
  model/domain vocabulary, migrations and relevant tests were inspected.
- The 22 October read-only browser observations of JCL RA00692 and Lakshmi D00062
  supply incident context. These are dated observations, not a fresh 23 October
  production audit. No broad customer-data scan or production mutation is part
  of this review.
- The owner subsequently reports RA00692 active after correction. It is resolved;
  the review does not prescribe another change to it or infer which writer was
  ultimately used from its resulting status alone.
- For D00062 the owner confirms no settlement money was received and the L Ring
  never left the vault. The owner attributes the 21 October handover entry to an
  adjustment following the release/close collateral-handling default change.
  The audit label is not independent proof of an actual handover. This review
  does not establish that a default change automatically modified historical rows
  or that other loans were affected.
- Four fictional diagnostics and selected existing lifecycle tests run only on
  an explicitly named disposable local test database, using test settings.
  Results are recorded in the verification section. They establish bounded
  behavior, not universal correctness of every product or historical graph.
- Ordinary PawnLoan is in scope. Funding is inspected as a dependency; its full
  lender lifecycle is not audited. Khata remains a separate agreement with
  intentionally different settlement/custody rules. This is not a legal,
  regulatory, penetration, load or exhaustive database-guard audit.

## Lifecycle matrix

"Supported" below always means the saved contract, dates, permissions, Workspace,
evidence and dependency checks pass. A source label is not authority to act.

| Stage | Direct/native agreement | Recorded agreement / accepted complete history | Imported opening / closed position | Recovery and consistency conclusion |
| --- | --- | --- | --- | --- |
| Preparation and identity | New draft is unnumbered; register/product editable before issue; original items/photos retained on ordinary edit | Actual date/number/source reviewed; original-number claims differ from prospective allocation | Reviewed source mapping and cutover/terminal evidence; no fabricated draft/payout | Keep the distinct evidence contracts; correct stale early-numbering documentation (LCR-07) |
| Approval | First approval issues the permanent number and freezes economics, valuation and evidence; owner SIMPLE combines approval/payout | Recording completed business does not manufacture prior digital approval; genuine approvals remain provenance | Opening/terminal admission does not create historical approval | SIMPLE/EXTENDED responsibility remains; staff-role expansion is deferred separately |
| Payout / activation | APPROVED to ACTIVE; frozen approval, deductions, disbursal snapshot and obligations; authorized retries reuse outcome | Completed payout creates the supported recorded origin against actual facts, possibly reusing an unpaid draft identity | ACTIVE opening starts at a reconciled cutover; a terminal/closed position supplies no invented payout history | Existing retained-native earlier-payout recovery already exists; improve its discovery before adding mechanisms (LCR-04) |
| Unfinished origination correction | Reversal can return ACTIVE to APPROVED; reopening returns to DRAFT and retains issued number | Generic draft admission rejects posted history; actual-paper correction of fully reversed native attempts has its own bounded contract | Opening is not an ordinary reversible payout | Older-date draft guidance ignores available correction context (LCR-04); historical cash must not be inferred from state |
| Collection / principal reduction | Current canonical balance/allocation; fees, interest and principal stay distinct; actual principal drives item balances | Current or dated completed collection uses retained anniversary terms; explicit fee/item evidence where required | Supported continuation starts at cutover; earlier missing transactions remain unavailable | No new balance framework needed. Current collection total differs legitimately from the posted-event fold |
| Interest / capitalization | Saved rule governs recognition; capitalization only under supported compound policy | Cumulative anniversary recognition has its own retained evidence | Aggregate/checkpoint rules and coverage retain their published meaning | Different recognition adapters are necessary; standalone ordinary accrual is not a universal opening/recorded action |
| Partial collateral return | Public partial-release service deliberately refuses; use full release or release-and-renew | Same business restriction, independent of entry origin | Same restriction where ordinary servicing is supported | Intentional accepted domain rule, not a gap to implement in consolidation |
| Full settlement and release | Exact saved-contract settlement; catch-up, concession if authorized, obligations and custody recorded together | Current full release or dated completed settlement; unknown handover remains explicit | Supported active opening uses its continuation; terminal position cannot invent a release event | Shared full-release calculation is already in place; completed release must not inherit unrelated monthly-only receipt gates |
| Customer handover | Ordinary current full release records return; recording a payment alone does not establish custody | Financial closure may leave PAPER_CLOSED; later confirmed handover appends custody without another receipt | Opening loans closed by a completed settlement can use the same later-handover contract | Later false handover lacks a supported compensating route; current release detail can contradict later evidence (LCR-02, LCR-05) |
| Mistaken release / closure | Eligible ordinary latest release can reverse with paired catch-up and schedule restoration | Generic reversal refuses recorded-origin history; receipt/closing-fact correction generally retains the terminal closure | Eligible opening release reverses through its dedicated writer; an opening/terminal checkpoint itself is not a voidable payout | Preflight omits final custody checks (LCR-01). Whole-closure cancellation differs from receipt/date correction (LCR-02, LCR-03) |
| Grouped release | Current batch can represent one combined collection | Completed batch can represent independent settlements | Completed batch can also include supported opening loans | Terminal correction treats all batch membership as a shared receipt; the fallback batch profile cannot handle all these shapes (LCR-06) |
| Renewal | Source closes; successor starts with its own number/approval; coupled reversal validates both loans and custody | Current renewal can create a native successor; completed renewal retains actual dated agreement/cash evidence | Supported opening can renew using the same reviewed source position | Keep paired reversal and descendant checks. Admitted completed renewal is not eligible for a bare current-renewal reversal |
| Auction | Initiation, notice/service evidence, scheduled start, exact supported recovery and disposal have separate gates | Current supported auction recognizes agreed debt and has coupled reversal; historical sale is not inferred | Supported opening recovery uses its own prerequisites; a closed-position claim is not a sale | Shortfall/surplus and arbitrary historic-auction reconstruction are separate product capabilities, not presentation fixes |
| Borrower / collateral / agreement correction | Existing typed reviews preserve original approval, real receipts and immutable rows | Supported recorded replay preserves actual money/dates and supported terminal dependencies | Checkpoint correction is bounded; serviced/settled openings need connected reconciliation | Prefer these existing actions over blanket reverse/reopen advice; do not remove necessary connected-history holds |
| Documents, balances and monitoring after correction | Original issued bytes remain; current copies/projections use supported revisions | Original source and correction provenance stay visible | Original principal and cutover/terminal amounts remain distinct | Current detail must separate original evidence from later confirmation; export/restore must retain any new compensation graph |

Source references: [draft/lifecycle services](../../apps/tenant_apps/loans/services/pawn_lifecycle.py),
[completed payout routing](../../apps/tenant_apps/loans/web/workflow.py),
[servicing eligibility](../../apps/tenant_apps/loans/services/servicing_eligibility.py),
[servicing contract](../../apps/tenant_apps/loans/selectors/servicing_contract.py),
[repayment](../../apps/tenant_apps/loans/services/pawn_repayment.py),
[full release](../../apps/tenant_apps/loans/services/pawn_release.py),
[renewal](../../apps/tenant_apps/loans/services/pawn_renewals.py),
[auction](../../apps/tenant_apps/loans/services/pawn_auctions.py),
[agreement correction](../../apps/tenant_apps/loans/services/agreement_corrections.py),
[opening correction](../../apps/tenant_apps/loans/services/opening_corrections.py).

## Prioritized findings

Priority H means misleading or missing recovery with financial/custody consequences.
Priority M means incorrect routing, capability explanation or current evidence
presentation. Priority L means reference/presentation cleanup. These are review
priorities, not claims of data corruption or security exposure.

### LCR-01 — H — Reversal preflight can incorrectly declare a target safe

**Classification: reproduced defect.**

`assess_pawn_loan_event_reversal` checks event kind, origin/profile restrictions,
reversal status and latest financial-event order. It does not perform the
custody/document/lifecycle validation done by `_validate_release_reversal` in the
locked writer. The action page calls the former and declares the target safe.

With a financial PAPER_SETTLEMENT closure followed by a handover confirmation,
the release has both IN_VAULT to PAPER_CLOSED and PAPER_CLOSED to WITH_CUSTOMER
custody rows. The validator compares current custody with each row's destination;
the first comparison fails. The rejected writer rolls back, but the positive
preflight is misleading. This mechanism matches the dated D00062 observations.

Smallest proposed change: reuse equivalent factual release-dependency checks in
the read-only assessment and locked confirmation. Explain the later handover
before offering confirmation. Locks and revalidation remain mandatory; a preview
must never become permission or a promise that concurrent facts cannot change.

Evidence: [reversal assessment/writer](../../apps/tenant_apps/loans/services/pawn_reversal.py),
[action view](../../apps/tenant_apps/loans/web/pawn_financial_actions.py),
[preflight wording](../../templates/loans/pawn/action_form.html).

### LCR-02 — H — Mistaken closure plus false later handover has no complete recovery

**Classification: demonstrated missing capability.**

`paper_handover` adds immutable custody and audit evidence, without changing the
financial event count. It supports preview, confirmation and retries, but no
compensating withdrawal of a false confirmation. Ordinary release reversal cannot
unwind the two-step custody graph. Receipt/closing-fact corrections do not cancel
the whole closure and associated false handover.

The required D00062 case is specifically: no settlement was received, the same
item stayed in the vault, closure and later handover assertions are mistaken,
and unrelated independent batch members must be retained. This does not authorize
generic reversal after a genuine physical handover or refund of actual money.

Proposed bounded capability: one reviewed correction that compensates the mistaken
closure and associated false handover, restores the correct schedule/debt and
custody together, preserves source records, and records the reason/actor. Review
must establish whether money/physical movement actually happened and reject
unsupported later dependencies. Restoring IN_VAULT must not invent a storage slot
that has not been checked.

The design must specify dated financial treatment: recording a correction today
is distinct from the dates of the erroneous entries. Verify balances and interest
through the intervening period against the saved agreement. Flipping CLOSED to
ACTIVE or appending an unexplained present-day offset is insufficient.

Any new evidence graph needs document, monitoring, exact recovery and supported
servicing-export/restore behavior before release. Version published contracts when
their meaning/accepted graph changes. No default change is evidence of a return.

Evidence: [handover writer](../../apps/tenant_apps/loans/services/paper_handover.py),
[release reversal](../../apps/tenant_apps/loans/services/pawn_reversal.py),
[closing-fact correction](../../apps/tenant_apps/loans/services/recorded_settlement_facts.py).

### LCR-03 — H — Recorded whole-closure cancellation differs from receipt correction

**Classification: confirmed capability boundary; extension needs scope agreement.**

Standalone reversal deliberately refuses recorded-origin financial history.
`recorded_corrections` offers ADD/REPLACE/VOID of REPAYMENT receipts; its VOID option
does not void a RELEASE_RECEIPT. `terminal_for`, settlement replay and closing-fact
correction retain an actual supported closure/renewal and its custody basis.
Consequently, even a recorded-origin false whole closure without a later handover
does not gain a general cancellation route from those existing options.

The restriction prevents partial replay of cumulative interest and connected
history. Keep it until a concrete whole-closure compensation is designed. When
agreeing LCR-02 scope, decide whether its first supported profiles cover only the
demonstrated opening-loan graph or also the recorded-anniversary equivalent.
Do not promise every origin is supported because the button is shared.

Evidence: [recorded receipt correction](../../apps/tenant_apps/loans/services/recorded_corrections.py),
[terminal correction](../../apps/tenant_apps/loans/services/recorded_settlement_corrections.py),
[recorded settlement decision](../adr/2026-10-02-recorded-settlement-corrections.md).

### LCR-04 — M — Unfinished payout correction is presented as an ordinary old draft

**Classification: reproduced guidance defect plus existing capability to reuse.**

The detail view can successfully expose `can_correct_origination`, then suppress
the general completed-payout action. `_primary_action` independently sees an
earlier draft date and recommends editing the date or using Record completed
payout. It does not consult the discovered correction context. A draft with known
reversed payout evidence therefore receives generic unpaid-draft guidance.

An important correction to the earlier discussion: `completed_payout_adapter`
already routes eligible retained-native history to `_retained_payout_review`;
`historical_origination` reuses eligible retained approval or cutoff-bounded
evidence. The existing presentation tests cover native reversed-payout recovery.
The separate actual-paper correction profile also intentionally exists. Their
eligibility and meaning must be explained; missing native recovery has not been
demonstrated merely because the paper correction was more prominent.

Proposed change: derive the recommendation from the same factual recovery result
used for available actions. Distinguish unpaid preparation, payment already made,
and fully reversed origination awaiting correction. An optional display label
such as Correction unfinished must be derived from evidence, not a sixth loan
state or an assertion that a real payout took place. Ask about real cash only
where it is unresolved. Keep native and actual-paper evidence truthful.

Evidence: [detail context/primary action](../../apps/tenant_apps/loans/web/pawn_reads.py),
[completed-payout adapter](../../apps/tenant_apps/loans/services/completed_payouts.py),
[native historical evidence](../../apps/tenant_apps/loans/services/historical_origination.py),
[routing](../../apps/tenant_apps/loans/web/workflow.py),
[actual-paper correction](../../apps/tenant_apps/loans/services/origination_corrections.py).

### LCR-05 — M — Current release detail omits later handover confirmation

**Classification: reproduced current-view inconsistency.**

`browse.release_detail` uses the restated financial release but does not supply
the later `paper_handover.confirmation_for` evidence. Its template prints Customer
handover unconfirmed whenever the original closure basis is PAPER_SETTLEMENT,
alongside the item's current With Customer custody. The memo projection already
knows how to disclose later handover confirmation while retaining original copies.

Proposed change: clearly distinguish the original closing record's unknown
handover from the later recorded confirmation. Reuse existing evidence readers;
do not rewrite original return timestamps or regenerate previously issued bytes
as if they were original. A confirmation must remain labelled as recorded evidence
when the operator is investigating whether it was itself mistaken.

Evidence: [release read view](../../apps/tenant_apps/loans/browse.py),
[release template](../../templates/loans/browse/release_detail.html),
[memo projection](../../apps/tenant_apps/loans/documents/payloads.py).

### LCR-06 — M — Correction eligibility conflates independent and combined batches

**Classification: reproduced capability/routing mismatch.**

Completed-paper batches can explicitly record Independent settlements. However,
`terminal_for` rejects any batch membership outside a batch correction context
with a message about a combined/shared receipt. The batch correction service
requires all members CLOSED, zero debt and WITH_CUSTOMER; changed members use
the recorded receipt-correction profile. It is not a whole-closure cancellation
and does not supply changed native/opening receipt replay. Unknown handover or an
opening source can therefore make the suggested reconciliation unavailable.

Grouping alone should not establish shared payment. Proposed change: recognize
the retained batch's actual meaning and explain its supported correction path.
LCR-02 should preserve independent neighbors. A genuine combined receipt must
still reconcile as a complete shared amount; do not drop the total-conservation
guard to make a single member editable. This is evidence interpretation work,
not merely changing the word combined in an error message.

Evidence: [completed batch writer](../../apps/tenant_apps/loans/services/paper_closures.py),
[terminal guard](../../apps/tenant_apps/loans/services/recorded_settlement_corrections.py),
[batch correction](../../apps/tenant_apps/loans/services/recorded_batch_corrections.py).

### LCR-07 — M — Active lifecycle guidance retains superseded rules

**Classification: source-confirmed documentation drift.**

The active loan journey and September lifecycle audit still describe direct loan
number allocation at draft creation; the journey also calls the combined review
draft numbered. The correction guide says register/product are fixed for an
existing direct draft without the unnumbered-preparation distinction. Current
approval numbering and tests establish otherwise. The older audit also says
opening repayments are denied; current opening continuation supports them.

The in-app journey template mixes the newer shared-review description with older
claims: splitting moves items into a new numbered draft, and new loans require
collateral photographs. New split preparations are unnumbered until approval;
photographs depend on the Workspace's entry policy. Its daily-price explanation
also needs checking against the configured quote-age policy rather than implying
every acceptable quote must have been recorded today. Current New loan already
discloses approval-time numbering and optional photos in the inspected JCL screen;
the inconsistency is between surfaces, not universal incorrect behavior.

Historical audits should retain their checkpoint facts with explicit supersession
links; current operator guidance should describe the released behavior. Include
the linked journey image/renderer in that review instead of fixing prose alone.

Evidence: [journey](../flows/loan-journey.md),
[older lifecycle map](../flows/loans-lifecycle-and-portability.md),
[correction guide](../flows/correct-a-disbursed-loan.md),
[numbering decision](../adr/2026-10-17-loan-number-at-approval.md),
[current in-app guide](../../templates/loans/journey.html).

## Restrictions to retain

- First approval issues the number once; reopen/reapproval/cancellation retain it.
  A numbered register/product mistake cannot silently move an issued identity.
- Paying debt does not prove jewellery handover. PAPER_CLOSED must not silently
  become WITH_CUSTOMER, or IN_VAULT as available lending security.
- Source admission, financial forecast and optional book verification remain
  different evidence. Missing source history cannot be supplied by today's setup.
- Monthly, legacy and checkpoint correction limits describe actual supported
  replay. Weekly/compound/serviced-opening or connected renewal/funding/auction
  extensions need a concrete need and their own review; remove no guard wholesale.
- Full release or release-and-renew is the accepted collateral-return model.
  Same-loan progressive partial release was intentionally retired by the
  [release-and-renew decision](../adr/2026-08-05-pawn-loan-release-and-renew-only.md).
- Renewal and auction reversals stay coupled to their money, obligations and
  custody. Auction shortfall/surplus is not silently treated as full recovery.
- Current Workspace/activity/action authorization, forced RLS, signed stale-review
  protection, exactly-once outcomes and immutable source evidence remain required.
- New preferences/defaults cannot restate saved agreements or prove historical
  receipt/handover. Deferred staff roles and combined staff approval stay deferred.

## Proposed scope for the next discussion

1. **Existing behavior and accurate guidance:** LCR-01, LCR-04, LCR-05 and the
   current-guidance part of LCR-07. Reuse services/readers; no new loan state.
2. **One bounded financial/custody extension:** design LCR-02 together with the
   relevant LCR-03 origin coverage and LCR-06 independent-batch treatment. Specify
   actual cash, physical custody, chronology, interest, storage, original documents
   and recovery/export results before implementation. Do not promise universal
   history rewriting.
3. **Before/after review:** an active loan with an original amount mistake; an
   interrupted reversed-payout correction across midnight; and a D00062-shaped
   mistaken closure/false handover. Include a refused connected-history example
   so the proposed guidance can be assessed when a correction remains unsupported.
4. **Presentation reduction:** compare the current routine entry/review with a
   quieter version, preserving important amounts, required facts and exceptions.
   Do not mix removal of repetitive text with changes to financial semantics.
5. Implement only after findings/scope and examples are reviewed, then verify and
   release separately. Correcting an actual production loan remains a distinct
   reviewed action; this analysis does not perform it.

There is no recommendation to rebuild origination, unify all calculation adapters,
add another mode selector, broaden staff authority, or implement arbitrary undo.

The owner subsequently says to proceed. The next-stage
[scope and before/after plan](../plans/loan-lifecycle-consolidation-20261023.md)
prepares inspectable examples and a bounded correction contract for review;
application implementation and real-loan correction have not started.

## Verification

Command: `.venv314/Scripts/python.exe .tmp/loan-lifecycle-review-20261023/run_review_checks.py`.
The runner requires `django_project.settings.test`, rejects non-loopback database
hosts, explicitly selects `test_rokkad_lifecycle_review_20261023`, runs serially,
and destroys that disposable database afterward. It does not use a normal
business database. Django is 6.1.2. All **49 tests pass** in **55.987 seconds** of
test execution, excluding initial schema setup.

Four diagnostic checks deliberately assert the current problematic behavior:

1. Preflight accepts a release whose writer refuses after a later handover;
   refusal leaves loan state, custody and financial event count unchanged.
2. The current release page shows Customer handover unconfirmed and With Customer
   together after a supported handover confirmation.
3. An explicitly independent completed batch is blocked as a shared receipt by
   the single-loan terminal-correction guard.
4. Older-draft primary guidance recommends Record completed payout even when
   correction context is available and that general action is suppressed.

Those four passing characterizations demonstrate defects/mismatches; they are
not assertions that the problematic behavior is acceptable or fixed.

The other 45 checks are existing tests from delayed numbering, approval lifecycle,
four-path settlement continuation, completed-payout presentation and two
independent-paper handover cases. They include rollback/retry, permission,
Workspace-boundary, numbering, retained-native payout, paired terminal recovery
and immutable handover behavior. Existing agreement/collateral/checkpoint
correction and receipt/settlement tests were also inspected as source; they were
not all rerun. No full Loans suite, new browser regression, all-profile financial
audit, fresh production test or dedicated adversarial RLS suite is claimed.

Diagnostic source/logs are ignored under `.tmp/loan-lifecycle-review-20261023/`;
they contain fictional cases, not copies of production customer records.
The maintained application and test sources are unchanged. Documentation validation
passes for **2,896 local links in 807 current documentation files**; all **22
preserved originals** and their associated reading copies pass checksum checks.
Changed documentation passes whitespace checks. A separate local database-catalog
read confirms the named disposable test database no longer exists.
