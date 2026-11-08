---
status: implemented-local
owner: project
updated: 2026-10-23
tags: [loans, lifecycle, corrections, custody, ux, preview]
related: [../implementation/loan-lifecycle-consistency-review-20261023.md, ../flows/correct-a-disbursed-loan.md]
---

# Consolidation scope and before/after review

## Current agreement and review boundary

The owner authorizes implementation after the seven-finding lifecycle review and
the before/after presentation review. This plan retains the reviewed scope and
prototype evidence. The [implementation record](../implementation/loan-lifecycle-recovery-20261023.md)
tracks delivered code, checks and remaining release limits. Production deployment
and customer corrections remain separate. The bounded financial/custody extension
is recorded in its [accepted decision](../adr/2026-10-23-mistaken-whole-closure-correction.md).

The [lifecycle review](../implementation/loan-lifecycle-consistency-review-20261023.md)
remains the evidence record. Its 49-test result is separate from the presentation
checks for these examples. RA00692 is resolved; its source is not changed again.

## Proposed delivery scope

| Work | Findings | Smallest coherent result |
| --- | --- | --- |
| Factual action readiness | LCR-01 | Reversal review names document, lifecycle and custody dependencies that the locked writer also checks; no optimistic safe-target message after shallow event ordering |
| Resume existing payout correction | LCR-04 | A single appropriate next action derived from the same saved evidence as the available recovery route; no new loan state or payout inference |
| Current release evidence | LCR-05 | Original unknown handover and later confirmation shown separately, with current recorded custody and original document access |
| Mistaken whole closure and false handover | LCR-02/03 | One bounded financial/custody correction for confirmed non-receipt and collateral that never left; source-specific recognition retained |
| Batch meaning | LCR-06 | Independent settlements preserve unrelated members; genuinely combined cash remains reconciled together; ambiguous retained purpose stays held |
| Quiet routine presentation and truthful guidance | LCR-07 and repetitive entry text | Same editor/review actions and checks, fewer repeated explanations, current guide/image aligned with actual numbering, photo and price policy |

The owner's subsequent feedback requests both explanatory and compact entry.
Add one presentation-only Guided / Compact preference, as specified below; no
new loan type, financial workflow mode, lifecycle stage, staff permission or
generic workflow framework is proposed. Existing Correct loan actions remain
the entry point. Normal owner origination stays New loan -> Review -> Confirm
payout; configured separate approval/payout remains separate.

## Before/after examples

The conversation preview has Current and Proposed variants, plus a screen
selector. Current is an approximate reconstruction from reviewed templates/live
observations, not a fresh production screenshot. Actions are local simulations;
sample values are not signed service calculations or a deployable application.

| Example | Current problem demonstrated | Proposed experience |
| --- | --- | --- |
| New loan | Repeated instructions, a second principal summary, persistent policy explanations and a single-option product picker | One customer/loan group, one collateral group and one amount breakdown. Selected product/tenure appear compactly; terms remain reviewable |
| Original amount correction | Existing typed correction is available, alongside technical event actions; the operator must know which action fits | Existing agreement-correction review foregrounds original recorded versus correct terms, actual proceeds already paid and any real cash implications |
| Unfinished payout correction | An earlier dated draft receives unpaid-draft advice even with reversed payout evidence | Correction unfinished is a derived display label. Ask whether the corrected payout actually happened; preserve its actual date when already paid; review today's intended date when unpaid |
| Mistaken closure / later handover | A green safe-target preflight is followed by custody refusal | Review closure and false handover together, after actual cash, identified item and custody facts are confirmed; show money, debt, schedule and custody impact before confirmation |
| Release evidence | Original handover unknown appears next to current With Customer | A dated original record, a separate later confirmation and explicitly labelled current recorded custody; original copies retained |

The original-amount example is fictional: recorded principal INR 20,000 and
proceeds INR 19,590; corrected original principal INR 21,000 and source-confirmed
proceeds INR 20,570, with 2% one-month upfront interest and INR 10 fee. It describes
an original recording mistake with no further payout, not a later top-up. Other
actual cash facts must select their own business action; do not generalize this
example's zero new cash to every amount correction.

The unfinished example uses EX00172, not RA00692. Showing the resolved actual
loan as still in draft would be misleading. Already-paid review reuses the
eligible retained-native or recorded route; those provenance differences are not
silently relabelled away.

The D00062 example retains the known principal/closure evidence but deliberately
does not invent its corrected current interest/total. Its Confirm correction
control stays unavailable until an authoritative dated calculation is reviewed.
No inferred handover date is derived from the 21 October recording timestamp.

## Mistaken-closure business contract to review

### Initial case

The proposed operation corrects a false whole financial closure, optionally with
a directly associated false handover confirmation. The operator confirms:

- No settlement money was received. There is no refund, newly received receipt
  or new payout to create from this correction.
- The identified collateral never left the business's custody. This is a false
  record, not an actual return followed by repledging or recovery.
- The specific settlement and associated handover assertion were mistaken,
  with a supporting reference and reason. A default change alone is not evidence.
- The source agreement, remaining debt, valid receipts and chronology can be
  established from the retained supported records.

No preselected affirmative answers should attest to these facts in the real
form. The sample review requires explicit selections, reason and item check.
Unknown custody, actual money received, actual handover or a later linked renewal
requires its supported connected reconciliation, not this narrowly defined action.

### Origin coverage

Design one business review while retaining concrete financial recognition:

| Origin | Proposed target | Required release gate |
| --- | --- | --- |
| Native monthly policy 2 | Reuse saved agreement and valid receipt history | Exact release/catch-up compensation and unchanged approval provenance; no replacement approval or use of today's policy |
| Supported migration opening | Include the retained profile needed by the demonstrated D00062 case | Read-only verification confirms opening-review/2 and its aggregate inclusive rule; continue from the accepted cutover position, preserving original versus remaining principal and missing earlier history |
| Recorded anniversary agreement | Provide the same business operation through its supported cumulative recognition contract | Specify and test each admitted profile; restore position without double interest and without using generic native posting as a fallback |

The implementation uses the existing source-specific calculations; the
implementation record identifies the tested profiles and bounds. Earlier/native
legacy, unsupported recorded profiles or mixed correction graphs stay explicitly
held until their own complete evidence/calculation/recovery acceptance is met.
The shared button cannot grant a financial capability the saved profile lacks.
No source conversion is permitted merely to enable a correction.

### Dates, debt and schedule

Record the correction's actual actor and recording time today. Separately retain
the erroneous settlement's effective date and the handover assertion's own
effective/recorded evidence. A statement that no handover occurred must not be
represented as a new physical return movement on an invented date.

The erroneous settlement must cease reducing debt from its incorrect effective
date, while the original entry remains addressable as corrected evidence. The
implementation design must identify the exact dated compensation and readers
before coding; a current-day status flip/offset alone does not satisfy this.

Restore the saved financial position immediately before the false closure and
continue the original agreement through the review date. Preserve valid earlier
receipts, item principal allocations, advance-interest coverage, existing period
recognition and original checkpoint meaning. Compensate the exact closure-linked
recognition where required, then recognize only the legitimate remaining amount.
Do not charge a period twice or charge from original principal when a valid
earlier receipt reduced it. Reinstated obligations must agree with the retained
remaining schedule; no fresh tenure, interest policy or anniversary is inferred.

The review shows principal, interest and fees separately, the current total,
their dates and the absence of actual new cash. Exact amounts must come from the
same authoritative calculation used at confirmation. Unknown interest cannot be
shown as zero, copied from the incorrect closure or treated as a reviewed total.

### Custody, storage, batches and retained records

Compensate the mistaken closure and associated false handover as one atomic
aggregate change. Restore actual custody of the same identified items. A prior
storage reference is not automatic proof of their current box/slot; retain or
record location only under the existing verified storage rules. Missing checked
location should be explicit, without making a fictional physical transfer.

Use trusted retained batch purpose/evidence to distinguish independent completed
settlements from combined collection. A display label alone must not establish
that distinction where the retained source is ambiguous. For an independent
group, retain the original header/lines and mark the affected release corrected;
other members and their money/custody stay unchanged. Do not reinterpret its
original aggregate as proven physical cash. A genuine shared receipt requires
complete shared reconciliation and conservation of the actual cash amount.

Retain original approval, opening, release, confirmation, events, item identity,
photos, documents and audit links. New correction evidence identifies the exact
sources, operator facts, reason, dated financial effect and simulated/confirmed
outcome. Existing source/guard meanings are not bypassed. Decide whether an
additive schema/evidence profile is required after mapping that graph, then record
the accepted design in an ADR before implementation if materially new.

### Consistency and failure behavior

The review and command share factual eligibility; confirmation rechecks existing
Workspace/activity/action authority and locks the affected graph. Changed cash,
custody, chronology, contract, batch or permission facts invalidate the review.
An authorized identical retry returns the same correction outcome; a changed
submission cannot reuse it. Any failure leaves debt, schedule, lifecycle and
custody unchanged. No notification sends as a side effect of this design review.

Current loan, release, directory/export, Party balances and monitoring must read
the same corrected position. Original issued bytes stay exact; newly generated
copies disclose the correction. Exact recovery and supported servicing exports
must retain the full graph, dates and provenance. Published older wire profiles
retain their meaning; new graph support requires an explicit version when needed.

## Presentation rules

- The first reviewed increment limited Guided / Compact to New loan entry. After
  accepting its local implementation, the owner resumes
  [FW-031](future-work.md#fw-031-broader-guided--compact-experience-retired), extending it
  to final review, corrections, servicing, release and handover with an application
  preference. The [personal density decision](../adr/2026-10-23-personal-application-density.md)
  supersedes the earlier entry-only/browser-storage restriction.
- Offer Guided as the initial default and Compact as an explicit choice for any
  user. Remember the individual's selection and allow switching back at any
  time; do not infer experience from account age, loan count, role or tenure.
  This preference must not change another user's view or the Workspace's rules.
- Put the labelled Guided / Compact control beside the page heading, visible
  before the entry form. It changes presentation on the same form, preserving
  entered values, selected customer, photos, date and validation. The preference
  applies across the authenticated application, including final review, and is
  saved on the current user's account without changing financial facts.
- Guided retains useful explanations and expanded calculation help. Compact
  reduces routine copy and initially collapses calculation detail. Both show
  contractual terms, deductions, net cash, required fields and complete final
  review. They share server calculations, eligibility, permissions and commands.
- Guided is an updated explanatory version of the current experience; it must
  not retain stale instructions, optimistic reversal claims or correction gaps.
  Recovery guidance and prominent errors/holds are corrected for everyone.
- Remove duplicate explanations and principal summaries, not the full review of
  borrower, agreement, deductions and cash. Final contractual rules remain
  visible as appropriate; detailed provenance can be secondary.
- Hide a product picker only when there is exactly one valid selection. Keep
  selection available when alternatives exist. A tenure with no resolved default
  remains an explicit input requiring confirmation.
- Compact today's intended date without changing it automatically. Old-date
  unpaid drafts and actual earlier payouts keep different factual treatment.
- Valid price/valuation status can be quiet. Missing/stale quotes, failed limits,
  required appraisals, required photos, retained exceptions and errors remain
  prominent and open. Do not treat the preview's optional-photo example as a
  Workspace-wide rule.
- Existing server calculations, stale-response protection, signed review,
  CSRF/input validation, photo handling and submission identity remain.
- The connected-history example must show the actual blocker and a concrete
  linked-record review. It must not tell staff to erase genuine transactions
  simply to make a loan editable.

## Review and implementation acceptance

The five screens and bounded correction contract above were reviewed before
implementation. The host design controls can also show a missing-price error or
a later-renewal blocker. Feedback should identify the screen and Current or
Proposed variant so the changes can be traced to this scope.

The follow-up origination preview has a Guided / Compact switch at the top of
one shared New loan entry form, hidden on its unchanged final review. This
demonstrates the requested screen-specific user preference;
the earlier Current variant remains historical comparison evidence, not a
second implementation to preserve. The preview remembers only the presentation
choice through conversation state; real authenticated per-user persistence is
not implemented by the preview. Delivered browser-local entry preference and
release status are described in the implementation record; production is unchanged.

After that review, implement existing-behavior/readiness fixes first, then the
bounded correction and its versioned evidence/readers. Required financial tests
include date-boundary interest, original/remaining principal, advance coverage,
native/recorded/opening equivalents, prior valid receipts, unknown/refunded/real
cash refusals, actual-handover refusals, isolated versus shared batch treatment,
storage facts, stale/competing confirmation, retry, late-failure rollback,
unchanged issued bytes, exact recovery, supported export/restore, permissions and
restricted-role tenant isolation. Ordinary origination, renewal and auction
regressions remain necessary. No arbitrary history rewriter is part of this plan.

## Preview verification

The generated comparison is an ignored conversation artifact under
`outputs/loan-lifecycle-preview-20261023/`; the test harness is under
`.tmp/loan-lifecycle-preview-20261023/`. It is not a product page, deployment or
financial test fixture for the application. The final comparison passes **40
responsive view checks** (five screens, two variants, widths 1,024 / 736 / 390 /
320 pixels) and **nine interaction checks**, with no page errors. Checks cover
the actual variant controls, no horizontal overflow, new-loan review, simulated
confirmation, unresolved payout facts, already-paid recovery, closure facts/reason/
identified-item validation, disabled confirmation with unknown interest and the
original-amount review. Desktop and full mobile renders are visually inspected.
The standalone renderer's long iframe is captured with a sufficiently tall test
viewport so offscreen browser compositing is not mistaken for content clipping.
The examples fit their content and use no internal scrolling or fixed page height.

The final test is
`.venv314/Scripts/python.exe .tmp/loan-lifecycle-preview-20261023/check_preview.py`.
Its `checks.json` records the bounded results. The earlier 49-test lifecycle review
is not rerun or claimed as validation of this unimplemented financial capability.
Current documentation links and original-document preservation are checked
separately. No maintained application/test source is modified.

The follow-up Guided / Compact entry prototype passes **16 responsive/theme view
checks** (two presentations, four widths, light/dark) and **nine interaction
checks** with no page errors. Customer/item edits and the selected photo survive
switching; final review hides the preference control, remains complete and
retains the entry values on return. Preference restoration and invalid-state
handling are checked. Light desktop and phone renders are visually inspected.
These checks run in `.tmp/loan-lifecycle-preview-20261023/check_guidance.py` and
write `guidance-checks.json`; they validate only the conversation prototype.
