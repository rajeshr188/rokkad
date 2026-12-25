# Pawn MVP workflow and coverage baseline

27 November 2026. Target contract and first acceptance examples for the
[unified roadmap](../rokkad-mvp-unified-goal.md). Source baseline `706fdca8`;
rollout depends on the global setting and the Workspace allowlist. The local
setting default is off and source inspection does not verify the production
deployment. “Partial” means a working component exists but the target path
or its acceptance is incomplete.

## Counter and owner workflow map

| Workflow and actor | Facts, rule and result | Current coverage and acceptance example |
| --- | --- | --- |
| Licence, expiry and series · owner | Capture actual licence, premises, effective and expiry dates. Register belongs to that licence. A locked register accepts no new loan; existing servicing continues with its own authority. Preserve evidence and issued identities. | **Partial.** Setup exposes licence evidence and effective rules. `assert_series_can_issue` checks licence/series availability. Stored sequence governs numbering today. Rehearse first issue, expiry, lock, existing payment and release from a stopped register. |
| Borrower and article owner · counter staff | Find or create the Party and confirm identity. Capture article particulars, actual owner and claimant facts when relevant. Stop ordinary handover on unresolved claims or restrictions. | **Partial.** Party is the borrower identity. Prove non-borrower ownership per article flows through proper intake and prescribed records. Try a two-item loan where one item belongs to another party. |
| New and historical loan · counter staff | Select licence/register and actual number/date. Capture issuer, borrower, item allocations and terms, actual payout and held collateral. Save atomically; print the applicable ticket. Historical entry uses actual terms and cash on its business date. | **Partial.** On a chronological register, enter the earlier ticket and issue date in New Loan. Record original terms and the dated balance for servicing. Enter actual cash paid and both deductions when the original record confirms those amounts. The cash daybook uses the issue date. Blank cash stays unconfirmed. Older numbering paths still use their cutoff rules and workbook evidence. Test concurrent issue, retry and partial migration. |
| Settings and calculations · owner plus counter staff | Settings suggest rates, tenure and valuation. Agreed item allocations and terms govern calculations. Appraisal-only needs no buying price. Store exceptions and keep monitoring settings separate. | **Partial.** Defaults inherit field by field. New Loan and renewal save the agreed calculation rules and item rates. Phase 3 requires payoff calculation from those facts and the accepted position. |
| Collateral custody · authorized staff | Record actual location and custody changes; identify who handled what and when. Keep physical custody distinct from balance. | **Partial.** Current-state closure and renewal update custody. Verify paid but held, item list and weight parity, subsequent release and restricted access. |
| Payment and correction · counter staff / authorized owner | Record actual payer, date and allocation once. Payment reduces accepted balance and needs a customer receipt. Routine edits save once with an optional note. Capture actor, time and before/after values automatically. Preserve issued evidence and actual payments. A void, disputed handover or loss still requires its own verified facts. | **Partial.** Payments includes retained per-payment receipts and visibly voided copies. Payoff estimates use known opening facts and confirmed item balances. Verify physical signing and delivery, remaining historical cases and older-receipt corrections. |
| Release · authorized staff | Confirm claimant, settlement, receipt and actual custody handover. Retain original ticket number. Separate actual business date from data-entry time. | **Partial.** Single release and dated bulk review share the current-state readiness checks. Staff can confirm payment and handover for all selected loans together. A shared payer name or payment reference is optional for multiple loans. The saved batch links to each release memo and each matched current-state payment receipt. Bulk review links to interest confirmation for the selected date. Unresolved physical verification and later custody changes prevent release. Recipient exceptions and the prescribed redemption receipt remain review items. |
| Renewal/top-up · authorized staff | Review old debt, successor terms and actual cash. Link both tickets and transfer retained collateral with its location. | **Partial.** Retained-pledge top-up is implemented with retry tests. Review renewal cash and advance deductions against the verified payout requirements. Test conflicting balance/custody and successor issuance at a full series. |
| Overdue and reminders · counter staff / owner | Work Loan Health for maturity, valuation and follow-up. An ordinary print reminder never approves a sale or proves formal service. | **Partial.** Current risk and print flows exist. Rehearse changed rates, a paid account after selection, and the handoff to statutory operations. |
| Exceptional redemption · owner / authorized staff | Capture lost ticket, agent, death, transfer, other owner claim or authority hold using verified declarations and external evidence. Confirm entitlement before custody change. | **Partial.** Owners can record release holds and handover after ticket loss or to an agent, legal representative, assignee or whole-pledge ownership claimant. Prescribed forms and notices and partial ownership claims remain open. |
| Auction and surplus · owner and authorized auctioneer | Confirm eligibility and continuing redemption rights, actual notice and service, permits, catalogue, sale proceeds, allowed costs and surplus obligations. Keep custody and sale dates explicit. | **Partial.** Current-state sale retains disposal, the amount applied to debt and any shortfall or surplus. Borrower payments reduce the shortfall and full remittance records the cash date separately. Surplus follow-up records actual payment or unclaimed deposit. Partial remittance, deficit offset, sale correction and a multi-pledge catalogue remain open. |
| Daily cash, returns and inspection · owner | Reconcile actual cash movements to loans and receipts with opening, counted closing and explained differences. Preserve records, requested account copies and required periodic outputs. | **Partial / missing.** Activity reports, Form E paths and workbook exist. The operational cashbook and reconciled Form M are not established by those features. Verify cash vs non-cash, late entry, non-loan movement, print and inspection access. |
| Exchange, backup and restore · owner/operator | Validate a whole workbook into an empty prepared Workspace. Preserve identifiers/terms and report unknowns. Separately restore attachments and issued documents. | **Partial.** Five-sheet exchange, historical and mapped restore routes exist. Enabled chronological registers validate batch chronology. The `loan_id` column links the Loans, Collateral and Payments sheets. The `loan_number` column preserves the printed ticket. Existing workbooks can supply any unique loan key and use it consistently across those sheets. Verify complete recovery with separate files and settings. |

## 29 November follow-on baseline

The initial findings above describe the pre-MVP implementation. The
[accepted MVP evidence](../rokkad-mvp-unified-goal.md#production-and-owner-review-on-28-november)
and [active simplification roadmap](../plans/pawn-product-simplification.md)
record current work. New Loan supports earlier-loan entry and editable
number/date suggestions in enabled chronological registers. Existing live
registers retain legacy numbering. To correct a current-state payment,
review its effect on the balance, confirm the void with a reason, then
record the actual receipt if it exists. The voided receipt and change
history stay accessible. Some older payments require interest review
before a replacement, release or renewal. Release and renewal have
dedicated current-state writers. The current-state loan editor records
corrections, validates dates against the saved activity and keeps earlier
ticket copies available in Documents & history. Printing after a change
to ticket facts produces a corrected copy. For a current-state release recorded by
mistake, an owner can restore the loan when no settlement was received and
the items stayed in custody. Earlier genuine receipts are retained.
For a mistaken issuance, the operator can confirm that no payout or
pledge acceptance took place. The system cancels the loan, clears the
accepted balance and keeps its reserved number, entered terms and any
already issued ticket. Earlier reports and saved prints remain retained.
When an article was present at issue but omitted from an active ticket,
an operator with edit and disbursement permission can add it with a reason
while the articles are in the vault and custody is undisputed. Keep the
borrower and issue date unchanged. Enter the original allocations and rates.
Split the allocation if the principal stays the same, or correct the original
total if it was understated. The correction preserves receipts and records
no new cash. Reallocating after payment may require manual interest review.
Check the new packet location in Vault and reprint the corrected ticket and
label. For a later pledge use New loan for the same borrower.

An older paper batch correction applies only where the original receipt
evidence is supported.

The owner report suite separates date-specific loan cash movements from
balances and withheld deductions. The daybook cannot establish counted
cash or movements outside pawn lending. Form E has both direct preview
and saved physical print batches. An administrator can record posted
auction notices and actual surplus settlement steps. Branch procedures
for signatures, external forms, filing and legal review are tracked in
[statutory traceability](pawn-mvp-statutory-traceability.md).

The current business workbook carries related records beyond the initial
five sheets. Follow the [workbook and restore evidence](../rokkad-mvp-unified-goal.md)
for supported records, original identifiers and separate private-media
recovery. Existing import and recovery paths still require a caller and
data-dependency review before retirement.

Retain Workspace roles, action-specific checks and forced RLS. Keep historical
readers, Khata, Funding, provider behavior and unrelated capabilities within
their existing boundaries. Their retirement is not part of this baseline.

## Verified baseline evidence

On 27 November, 24 targeted tests passed against the isolated PostgreSQL 16
fixture using test settings. The three authenticated Django request journeys
covered New Loan → issued ticket → part-payment → release memo and report,
earlier dated bulk settlement with date-only handover, and retained-pledge
renewal with actual cash reconciliation and a retry. The full
`test_simple_business_data` module exercised the owner route, round trip,
historical cutoff, reference preservation and invalid batch rollback. This is
request/response and database evidence; visual browser and paper testing
remain separate. The run did not probe production.

## Navigation and journey sketch

- **Home** offers Record loan, Receive payment, Release pledge, Find borrower
  and Print. Each leads to a real action or loan search.
- **Loans → Loan detail** shows the ticket, borrower, accepted balance, pledge
  and custody first. Ordinary actions stay visible; renewal, correction,
  reprint and exceptional actions are contextual. Completion shows the next
  useful action and links to its output.
- **Borrowers** supports returning-customer search and preselected New Loan.
  **Monitoring** gives issue-specific worklists linked back to the same loan.
- **Cashbook** owns daily movement and counting. **Reports** separates business
  summaries from statutory books and returns. **Settings** owns licence/series,
  applicable lending settings, documents and Business Data.
- New Loan lets staff select register, then start from number or issuance date.
  Show the resulting neighbour bounds or suggestion beside the fields. Preserve
  deliberate entries on recalculation. Browser acceptance covers keyboard order,
  error focus, narrow screen, stale save, empty state, and readable print.

## First numbering migration boundary

See the [series chronology decision](../adr/2026-11-27-pawn-series-chronology.md)
for the compatibility sequence and writer boundaries.

Before the transition, `PawnLoan.loan_number` held a Workspace-unique printed
string. The loan-ticket sequence stores prefix, minimum padding,
counter, cutoff and skipped values. Current-state origination allocates or
preserves a paper number; current-state correction can change the string;
renewal uses the origination path, and workbook preview/apply have their own
sequence checks. These are separate write surfaces to reconcile before
activating the replacement.

Start with **read-only** `check_pawn_series_chronology --workspace-id <id>`
on a verified isolated copy. Use `--summary-only` for counts without record
identifiers. It compares stored numbers with current formatting, reports
unknown formats, missing configuration, out-of-range numbers, missing or future
issue dates and adjacent date inversions. Same-day numbering is valid. A parseable
number is a migration candidate, never proof of its original configuration.
Use the issue report to reconcile with the original register. Never remap,
renumber, change dates or infer absent paper records from gaps.

Migration `0114` adds nullable numeric identity alongside the printable reference
and enforces uniqueness within a series. It does not auto-populate the field.
For a reconciled register, add `--series-id <id>` to the preflight to show
capacity, gaps and the next sequential number. Add `--number <integer>` for
inclusive issue-date bounds, `--issue-date YYYY-MM-DD` for the lowest compatible
unused number, or both to check a deliberate choice. Run against fictional or
review-approved records. These previews cannot reserve a ticket.

Current-state corrections retain an assigned numeric ticket's printed number.
Issue-date changes validate the reconciled neighbours under a series lock.
An unreconciled register reports the problem instead of supplying a date bound.
An enabled chronological register uses the configured minimum and maximum.
New Loan prefills one editable ticket number. It suggests the next sequential
ticket for today or the lowest compatible unused ticket for an earlier date.
Checking a manually entered number shows its date bounds and a suggested
date. The entered date remains in the form. Renewal
issues its successor through the same rule. The legacy counter remains stored
for compatibility but does not move on these writes.

At chronological destinations, restore and historical import preserve the printed
reference, derive the numeric identity using the destination format, and require
the original issue date. The entire batch is checked against saved tickets
without advancing the old counter. Historical preview applies the same check
read-only. The five-sheet workbook format is unchanged. Restore requires matching
destination setup. Legacy destinations keep their existing exchange behavior.

Register review, single historical admission and batch admission share the
same retained import alias reader. A mapped source reference stays reserved
even when the destination uses a different printed ticket. Register review
scopes mapped aliases to their register, and legacy admission checks the
Workspace for duplicates. Batch admission also checks the saved position alias.

### Reviewed conversion of an existing register

On a verified isolated copy, run
`reconcile_pawn_ticket_register --workspace-id <id> --series-id <id> --minimum <number>`.
The preview is read-only. Compare its candidate mappings, original issue
dates, legacy reservations and next suggestion against the actual register.
The output includes private ticket references and belongs with the operator's
review evidence. Ambiguous formats, missing dates, conflicting assigned
identities and inverted dates block conversion. If the old counter includes
paper tickets missing from Rokkad, reconcile them or explicitly establish the
next actual ticket with an entered number at first issue.

After approving the specific review, use the same arguments with
`--apply --expected-digest <review-digest> --actor-id <id>`. The actor needs
setup and business-write authority. Apply recomputes the digest under locks,
fails if the register changed or a ticket is busy, and fills only missing
numeric identities before enabling the new writer. The audit records the
digest and mapped count. The original references, dates, balances, release
numbering and counter are preserved. Accepted closed positions can receive the
numeric identity derived from their original printed ticket. The original
issue date must be known and the rest of the row remains immutable.
A live switch also requires separate release acceptance.

Existing registers remain on their previous path until reconciliation and
rollout. Chronological registers can issue the same printed number in different
series. Identify the loan by its licence and register when searching for a
printed ticket. Existing unassigned archive evidence requires reconciliation
before a matching number can be issued. Business workbook relationships use
the row key, so repeated printed ticket numbers preserve the right links.

Loan Setup creates new chronological registers in current-state Workspaces
without a paper cutoff. Edit shows used capacity, gaps and the next sequential
ticket. After first issue, the prefix and padding stay fixed and the range
must still contain every used number. The release range and formatting are
edited independently of loan tickets.

### Enter an earlier agreement through New Loan

For an earlier-dated flexible loan in a chronological register, select the
actual loan date and ticket. New Loan lets the operator enter the original
tenure and each item's agreed principal and monthly interest rate. The loan
principal is the sum of the allocations. The displayed loan rate is weighted
by those allocations. Enter zero where the agreement specified a zero rate.
Today's valuation and interest suggestions are for new lending. Recording the
earlier agreement requires a register eligible for its date. Current-state
entry stores its own agreement evidence without a product mapping.

Enter the accepted principal, interest and fees outstanding at the stated
balance date and confirm the original payout. Servicing starts from that
balance. Previous payments remain absent unless they were actually recorded.
Open Original interest calculation rules to enter a supported set of rules
from the agreement. Leave the disclosure blank when the rules are unavailable.
When all rules are unavailable, record the date of admission separately
and leave the rules unknown. Never substitute today's defaults. Partial
rule sets still require correction. The accepted balance can be serviced
without inventing a calculation or prior receipts.
Loan agreement displays the saved rules. A Business Data workbook preserves
the same rules as named columns on the Loans sheet.
Enter any known original payout deductions in the same disclosure and use
zero only when the payout record confirms no deduction. Outstanding interest
and fees belong in Accepted balance.

### Estimate interest after a part-payment

Phase 1A update, 23 December 2026. Check the saved simple agreement first.
The example below uses outstanding principal, including the convention for
known older simple terms without a basis. For original principal, each item
keeps its original interest base until all principal is repaid. In the example
below the next full month would still cost 14 rupees. The actual principal
balance falls immediately under both methods. Changing the workspace default
only affects new agreements. Never infer unknown historical rules from it.
See the [comparison and limitations](../product-refinement/phase-1a/11-final-acceptance.md).

Use the original loan date to anchor the monthly periods. The issue date
through the first anniversary is the first period, inclusive. A payment
reduces principal immediately and changes the interest basis from the next
period. Within the open period, use its starting item principal and add the
difference between the rounded charges at the two calculation dates.

The ordinary digital principal allocation applies cash to the highest-rate
item first. Equal rates follow stable item order. An advance is used against
the item it prepaid. The calculation retains a sub-paise rounding remainder
while the accepted balance stays in paise. For example, two items with
principal of ₹300 at 2% and ₹200 at 4% have ₹14 of full-month interest. A
₹100 principal payment in that month goes to the 4% item. The month's full
charge remains ₹14 and the next month's full charge is ₹10.

For loans with known opening facts, recording a payment calculates additional
interest through the payment date before applying the actual cash amounts.
The accepted balance keeps the recognition date, open-period item bases,
remaining principal and advance per item. The Payments tab can estimate
payoff from that position. When a tracked balance has additional interest
through the release or renewal date, confirm that interest before settling.
Confirmation updates the balance without recording a payment. Voiding a
tracked principal receipt restores its exact item amounts when it matches
the latest balance or is still in the recognized interest month and follows
the last manual confirmation. Interest already recognized stays due and
the voided cash is restored to the accepted debt. When a later interest month
has already been recognized or the receipt has no saved allocation, voiding
requires the owner to confirm interest again before the next payment, release,
or renewal. Business Data carries the pending review through restore.
Earlier loans need confirmed opening facts where existing records cannot
establish them.

For an earlier simple-interest loan with known original item allocations,
rates and advance, open **Check payoff** in Payments. Under **Confirm
interest**, open **Use the accepted balance for future payoff estimates**.
Enter each item's remaining principal, its principal at the start of the
current interest month, and its unused advance when the loan had a deduction.
Confirm the outstanding interest through the chosen date. The item principal
must reconcile to the accepted total. The new calculation starts from these
accepted facts, with a zero rounding carry at the confirmed paise balance.
Leave item fields blank when facts are unknown and confirm only the known
interest. No past payments are created by either confirmation.

Business Data preserves the recognition date and rounding carry on the
Loans sheet. The Collateral sheet carries each item's principal allocation
order, remaining principal, open-period starting principal and unused
advance. Restore checks the item totals against the accepted loan balance,
keeps the allocation order even when worksheet rows are moved, and uses the
restored values for subsequent payoff estimates. Blank columns on earlier
workbooks leave the calculation inputs unknown.

### Record an authority restriction on release

In the loan's Payments tab, open **Record an authority restriction**. An
authorized owner enters the reference to the actual order and a reason.
The loan displays the hold across its tabs. Individual and bulk release
and renewal stay unavailable while the hold is active. The owner uses
**Lift release hold** to record the reference and reason supporting the
decision to lift it. Both actions record the actor and time in loan history.
Keep the source order and lifting evidence with the business records.
Business Data carries the active reference and reason to a restored Workspace.

### Record an ordinary borrower handover

In **Collect and release**, check the borrower and the pawn ticket. Confirm
the displayed settlement and actual return of all collateral. The release
stores the borrower's name and customer code as confirmed at handover.
The fixed release memo carries the recorded collector, and Business Data
preserves the same facts after restore. A missing ticket, another collector
or a disputed claim goes to the owner for review before handover.

For an agent who presents the pawn ticket and a signed declaration, the
owner opens **Release to an agent with a signed declaration** in the same
release screen. Verify identity and authority, record the agent's name and
the declaration reference, and confirm settlement and actual handover. Keep
the signed original with the business records. The memo and workbook retain
the agent's name and declaration reference. Bulk release links to the
individual release for agent collection.

For a borrower whose ticket was lost or destroyed, the owner opens **Release
to the borrower after a lost or destroyed ticket**. Verify the borrower and
their signed declaration, check for another person holding the ticket and
claiming the right to redeem, and record the declaration reference and any
security taken. Record a release hold if a competing claim has been received.
Confirm settlement and handover only after the claim or restriction is resolved.
Keep the signed original with the business records. The memo and workbook
retain the declaration and security references.

After the borrower's death, the owner opens **Release to a legal
representative after the borrower’s death**. Check the pawn ticket and
representative's identity. Record either the competent civil court order
authorizing redemption or the declaration made before a magistrate or judge
and the executed indemnity bond with one or more accepted sureties. Keep the
external evidence with the business records. Confirm actual settlement and
handover. The release memo and workbook preserve the name and references.

For an assignment, the owner opens **Release to an assignee** and records
the assignee’s name and their prescribed notice of assignment. Verify the
pawn ticket and the assignee’s identity. Record the borrower’s confirmation
or the prescribed notice sent by registered post to the borrower’s recorded
address. For post, record the dispatch and ordinary expected delivery dates
and confirm there was no objection. Release is available after the two weeks
following expected delivery have fully elapsed. Record a release hold when
the borrower objects. Keep the notices and supporting records externally.
The release memo and workbook preserve the evidence references and dates.

For an ownership claim alleging that the pledge was pawned without the
claimant’s knowledge or permission, record a release hold while notices or
written objections are outstanding. Send the prescribed notice by registered
post to the borrower at their recorded address and to every other person who
has claimed the right to redeem. Keep the signed declaration and postal proof.
When the full two weeks after ordinary expected delivery have elapsed for
every recipient and there is no written objection, an owner can record actual
settlement and whole-pledge handover. The release memo summarizes the evidence.
Business Data preserves the declaration and all individual notice references
and dates. A claim to only part of the pledge needs a separate resolution.

### Edit current lending defaults

In Lending rules, choose Current defaults and the scope to edit. The screen
shows the effective value and source for each field. A blank licence or register
field follows its broader default. Zero and No are explicit values. The first
save at a scope uses the entered values and clears any previous local overrides
you leave blank. New Loan and renewal use the current defaults for prospective
calculations. Dated rules and fees remain available from their separate tab.
The dated setup checklist and entry readiness use the same policy and rate
resolution for the selected licence, register and date.
See the [current lending defaults decision](../adr/2026-11-27-current-pawn-lending-defaults.md).

On the earlier two-path New Loan screen, the saved Workspace entry preference
sets the starting route for all registers. Without an explicit Workspace
choice, the route follows the retained preferences and dated rules only if
the available registers agree. An owner can resolve disagreement from
Lending rules while still reviewing rates and terms for the selected date.
The current-state New Loan screen starts with ordinary issuance and has a
separate path for an earlier agreement.

## Phase 1 counter acceptance

Reconcile physical items against expected custody. Include paid pledges
until actual handover. Identify items without a location separately.
A count cannot create a release, payment or assumption about missing facts.
Review unexpected, misplaced or missing items individually and keep
unresolved custody conflicts visible and blocking. Keep the original count
snapshot when custody changes. Flag the movement and require an explicit
location for a found item in that case.

Support the 1 GB, one CPU, 25 GB pilot host with bounded lists, local
database access and verified backup and recovery. Keep operational
evidence private. Preserve distinct security, custody, historical and
financial tests when consolidating repeated setup or execution.
