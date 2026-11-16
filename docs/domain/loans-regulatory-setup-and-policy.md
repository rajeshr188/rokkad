---
status: active
owner: loans
updated: 2026-11-16
tags: [loans, license, series, numbering, policy]
related:
  - ../adr/2026-08-09-girvi-capability-extraction-into-loans.md
  - ../adr/2026-08-09-loans-effective-dated-calculation-policy.md
  - ../implementation/pawn-loan-interest-calculation.md
  - ../implementation/loans-girvi-operator-parity-pilot.md
---

# Loans Regulatory Setup And Policy

## Business lending terms and entry preference

Setup has separate **Lending terms** and **Monitoring** sections. Each loads its
own forms and paginated history; all saved policy versions remain reachable.
Lending terms presents effective terms for a selected register
and date, with source-aware rates, calculation rules, fees, tenure and prospective
valuation. Narrow rate/tenure/upfront changes use the existing policy writers and
review. A narrower calculation policy remains a complete override, which the
operator must review; it does not acquire implicit per-field inheritance.

New loan selects a series and uses its explicit intent: new advances or existing
paper recording. Configure this once on the series; use the existing exact
series-scoped entry-preference row. An unset choice requires configuration, with
no Workspace/licence fallback. Focused forms share Record loan while retaining
current lending and original-fact validation, actual dates/numbers and known
history. Broader historical preference rows remain portability/history evidence.
Changing present series intent never reclassifies existing loans or their evidence.
Licence/register choices still resolve numbering and economic terms. These
presentation changes do not rewrite existing contracts or servicing rules.
See the [implementation and release boundary](../implementation/business-lending-terms-20261017.md).

An eligible unpaid retained approval can be refreshed to today's reviewed terms
as a numbered draft, then recorded through the ordinary Record loan review.
Preserve its saved LTV exception/reason and prior agreement/document evidence;
draft preparation creates neither a replacement agreement nor a payment. Current
policy/quote checks and independent edit, approval, recording and applicable LTV
grants remain enforced. Already-paid source facts keep their actual dates. See
the [bounded valuation decision](../adr/2026-11-16-unpaid-valuation-returns-to-recording.md)
and [Status](../STATUS.md) for publication and deployment acceptance.

## Current monitoring and retained entry references

Calculated monitoring LTV displays as a percentage to at most two decimal places;
configured six-place ratios retain up to four percentage places. Display rounding
does not change threshold comparisons, fingerprints or saved financial evidence.

The local [approval numbering implementation](../implementation/approval-numbering-20261017.md)
keeps new direct preparations unnumbered until agreement capture in Record loan.
Their existing ID supplies a draft reference; register/product can be corrected before issuance
after ordinary scope, product and economic validation. Issued numbers are never
recycled or moved, including after reopening. Existing numbered drafts and paper
original-number claims retain their identity. Number assignment order follows
first agreement capture, independently of loan dates. Routine recording captures
that agreement and payout atomically, without a persisted APPROVED stage.

Routine paper entry prefers a known setup reference applicable on the original
date, without requiring another economic policy today. A retained current-setup
fallback is explicitly labelled; neither proves original approval or appraisal.
Missing references remain explicit and are not filled from monitoring thresholds.

The prepared hardening release labels saved valuation/reference evidence separately
from the effective monitoring policy. Economic entry suggestions do not select
current monitoring or prove original approval. Frozen agreement/calculation inputs
continue to determine debt; current monitoring evaluates that debt and collateral
using its own effective policy. Unknown historical reference limits are not invented.

Monitoring amendments append immutable versions. Owners can explicitly replace a
future schedule, cancel it by retaining today's applicable settings, or retire a
licence override to follow the Workspace default. Ordinary backdating and unrelated
overlap remain prohibited. A retired override never resurrects an older override.
Preview shows changed settings, affected scopes and bounded collateral observations
under today's evidence. Confirmation requires acknowledgement and rejects changed
or expired source evidence. This is not a debt forecast or financial correction.
See the [lifecycle contract](../contracts/monitoring-policy-lifecycle-v1.md) and
[local acceptance/release record](../implementation/loans-architecture-hardening-20261016.md).

Operational loan pages and the new-loan/list series pickers display the pawn-number
prefix, or "No prefix" for an unprefixed register. Internal migration series codes
remain stable identifiers; presentation does not rename registers or reset counters.
The loan directory's borrower picker includes inactive customers with existing loans,
whereas new-loan borrower selection continues to require an active Party.

## Prospective buying-quote age

Workspace owners configure the latest-applicable quote maximum under **Loans
setup > Loan entry**. The default is seven inclusive local calendar days; zero
requires same-day evidence. This affects new metal-dependent lending decisions
and item LTV hints, independently of economic interest terms and current
monitoring freshness. Pending reviews bind the applied limit; changed limits or
quote identities require review again. Existing same-day v1 approvals retain their
contract. Completed-paper recording and imports preserve original facts and do
not acquire a current quote prerequisite. See [the decision](../adr/2026-10-06-configurable-prospective-quote-age.md).

## Extracted Business Rules

LC-04 lets new completed-paper entry explicitly map an existing source licence
revision, without making it compulsory for recording supported facts. The command
checks Workspace/series ownership and original-date coverage; an inactive legacy
reference retains unknown validity. The reviewed mapping is frozen with the
origination terms. A saved draft cannot replace its original mapping, and prior
loans are not backfilled. Missing mapping still prevents bounded history/4 export;
mapping alone does not establish complete books or authorize new lending. See
[LC-04](../implementation/completed-payout-presentation-lc04.md).

LD-03 distinguishes license authority for lending now from a retained reference
for recording a supported completed payout. A legacy reference stays inactive
with unknown validity. Recorded admission can retain that original grouping when
owned policy and actual-date/source evidence reconcile with a validated RECORDED
snapshot at commit; it supplies no retrospective prospective approval. New lending
continues to require a verified eligible license. See
[migration 0058 and the admission boundary](../implementation/completed-payout-admission-ld03.md).

P1 classifies the mature Girvi outcomes as follows:

| Rule or outcome | Decision | Loans expression |
| --- | --- | --- |
| One regulatory license owns one or more series | PORT | Workspace-owned `LoanLicense` with protected `LoanSeries` rows. |
| Several licenses may be active in one workspace | PORT | License numbers are workspace-unique; each license has independent series. |
| Loan and release numbers advance independently | PORT | One locked `LoanNumberSequence` per series and document kind. |
| Preview must not consume a number | PORT | Read-only preview; allocation occurs atomically during document creation. |
| A committed number is never recycled | PORT | Locked counter advances once; cancellation or abandoned work does not rewind it. |
| A preset sequence threshold requires a new series | REPLACE | Bounded `maximum_number`; exhaustion fails closed with instructions to select or create a series. |
| Girvi loan-count and loan-amount auto-deactivation thresholds | RETIRE for MVP | They duplicate the accepted bounded-number rule and can unexpectedly stop a register for an unrelated monetary total. Reconsider only from regulatory/operator evidence. |
| License expiry blocks new origination but not servicing | PORT | Issuance checks active status and expiry; existing loans retain the original license revision. |
| License issue, amendment, renewal, and evidence remain explainable | REPLACE | Immutable versioned revisions and hashed supporting documents instead of mutable status/notes history. |
| Business calculation choices vary by workspace or license | REPLACE | Effective-dated workspace policy plus optional license-specific policy. |

## Required Setup Order

New customer Workspaces arrive with four standard loan-product drafts. In Loan
setup > Loan products, review their repayment rules, term bounds, operational grace
and availability, then enable only the products the business offers. Drafts cannot
be selected for new loans. This product choice does not configure or approve the
licence, series or interest policies below. Existing/import-created Workspaces can
receive missing drafts through the explicit operator command; existing terms and
statuses are preserved. See the [preparation decision](../adr/2026-09-24-automatic-draft-loan-products.md).

The ticket-template feature adds optional printed business name/address fields
to each licence, separate from its internal staff-facing name. Licence creation
and amendments record these in immutable revisions; renewal retains them.
Existing records and historical revisions receive empty values, never inferred
identity/address data. Precision ticket layouts can bind these display fields;
when selected, missing values block a new issue and are labelled in previews.
The first issue captures the current licence display values; existing loan terms
and linked regulatory revisions are unaffected, and saved PDFs reprint unchanged.

For historical imports, the setup operator can reserve a reviewed numeric range
through `reserve_sequence_through`. It requires setup authorization and a bounded
evidence reference, locks the existing sequence, and advances only beyond the
reviewed last used number. Lower/repeated requests never rewind later allocations.
The maximum itself can be reserved, leaving the exhausted marker; values above
the configured maximum fail. Reservations are audited and do not issue documents
or alter the independent release counter. Include released and excluded source
numbers when deriving a range. This does not certify source completeness or grant
new lending authority to an inactive/legacy-reference licence. See the
[legacy import plan](../plans/first-legacy-import.md).

Number prefixes may be empty for numeric-only registers. Keep the configured
digit width and reserve the complete source range, including closed/excluded
numbers; an unnamed legacy series must never receive an invented prefix.
The Linode packager scans all matching identifiers in the source Workspace to
avoid reusing a historical number even if its original series association differs.

1. Create a regulatory license with supporting evidence.
2. Create a series and configure independent PawnLoan and release sequences.
3. Add an effective workspace calculation policy, or a license override.
4. Add monthly rate policies for the metals offered: gold, silver, or both.
   Business setup can be ready for one metal; rate and valuation readiness must
   agree on that metal in the same usable series.
   A series can have its own effective-dated gold/silver override under
   Calculation, fees and monitoring > Series-specific monthly interest. Resolution
   uses series, then licence, then Workspace rates. Calculation policies also support series > licence > Workspace precedence;
   approved loans remain frozen.
5. Add any fee policy deducted or collected by the business.
6. Confirm the license detail shows non-consuming next numbers and readiness.

The calculation policy includes simple/compound interest, full-month/slab/started-week/actual-day
part-month treatment and a minimum full first month for new revisions, slab cutoff and lower fraction, capitalization interval,
cash/accrual recognition, valuation method, maximum LTV, advance-interest
periods, per-period currency rounding, and currency quantum.

See [PawnLoan Interest Calculation Internals](../implementation/pawn-loan-interest-calculation.md)
for the implemented period, tranche, advance-interest, finalization,
capitalization, repayment, balance, and overdue rules.

## Freeze Boundary

Calculation and metal-rate policies support same-day numbered revisions.
Scope precedence is unchanged; within a scope the latest applicable effective
date and then highest revision wins. Saving appends evidence and atomically
retains the calculation policy with the selected gold and/or silver rate revisions.
Unselected metals keep their earlier rates; selecting one metal is not a metal
restriction or a change to frozen loans. A save must include at least one rate. See the
[decision](../adr/2026-09-25-same-day-economic-policy-revisions.md) and
[operator guide](../flows/changing-loan-calculation-settings.md).

Draft and approval resolve the effective policy for the loan and collateral.
Approval stores the complete calculation and collateral economics. Disbursal
copies that frozen evidence into the one-to-one `LoanPolicySnapshot`. A later
workspace or license configuration applies only to later approvals; it cannot
change the meaning of an existing loan.

## P1 Evidence

- Django system check passes.
- Loans migration drift is clean.
- Migration `loans.0034` passes fresh tenant replay.
- 12 license/series and economic-policy tests pass.
- 5 numbering tests pass, including separate sequences, exhaustion, no reuse,
  non-consuming preview, and concurrent allocation.
- 3 focused setup/disbursal tests pass, proving the Owner UI stores the full
  policy and disbursal uses the policy frozen at approval.
- 16 adjacent approval-lifecycle and core-model tests pass.
- Tenant rollout through `migrate_schemas --tenant` succeeds locally.
- The workspace Owner accepted P1 on 2026-08-09. P2 mixed-metal origination and
  disbursal is the next capability gate.

See the [series and part-month decision](../adr/2026-09-30-series-partial-month-interest.md)
for effective dates, preservation of existing loans and daily/weekly boundaries.
