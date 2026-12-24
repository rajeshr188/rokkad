# Tamil Nadu pawn MVP statutory traceability

27 November 2026. This working register ties statutory research to
[workflow acceptance](pawn-mvp-workflows.md). Source inspection, a fictional
record and a generated PDF provide different evidence from actual signing,
service, physical print or authority acceptance.

Sources: [India Code Act scan and appended amendments](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf),
[Tamil Nadu CRA Rules publication](https://www.cra.tn.gov.in/tnscs/Files/act/003b_Tamil%20Nadu%20Pawnbrokers%20Rules%201943.pdf),
[Rules reference copy](https://indiankanoon.org/doc/77133003/),
[Tamil Nadu Gazette index](https://stationeryprinting.tn.gov.in/gazette.php),
and the [official e-Sevai service list](https://www.tnesevai.tn.gov.in/citizen/ServiceList.html).
The CRA PDF was accessible on 24 December 2026. Confirm later amendments
and notifications before approving production forms or timelines. Read the Act scan's
amendments with the earlier printed sections rather than relying on its table
of contents or older section text alone.

## Owner review · 24 December 2026

Reviewed application source at `d28a8cad` against the Act scan and CRA
Rules. This is a product gap assessment. It does not certify the legal
sufficiency of electronic-only records, rates, filings or existing paper.
Keep existing operating records until the authority confirms the replacement.

### Implemented scope following review

Only Form E and a completed-sales review for Form G are listed under
statutory reports. Form M and cash reconciliation are deferred. Existing
book links continue to resolve outside this menu. The [staff guide](../flows/form-e-pledge-book.md)
describes current navigation, evidence capture and remaining gaps. The
following findings describe the pre-change revision.

### Pledge book decision

Use one **Pledge book (Form E)** entry from Dashboard, Loans and Reports.
Section 10(1)(a) requires a regularly maintained account for each pawner.
Rule 7 and [Form E, pp. 21–22](https://www.cra.tn.gov.in/tnscs/Files/act/003b_Tamil%20Nadu%20Pawnbrokers%20Rules%201943.pdf#page=21)
require same-day particulars except items 5, 9 and 11. Those items concern
payments, redemption or auction and the recipient. Record each event when
it occurs. A later export cannot demonstrate timely capture by itself.
The reviewed provisions do not specify software page allocation, print
batches or handwritten roll-forward. Verify the accepted inspection medium,
binding and retention arrangement locally before discontinuing paper.

| Current route | Finding | Recommended treatment |
| --- | --- | --- |
| Dashboard print action and statutory guide | Open the physical book or prioritise it | Point to the register. Keep previous books, annotations and exact reprints accessible as historical records. |
| Default pledge-book page | The primary PDF is an active/closed loan summary. Excel uses Form E data. | Move the PDF to ordinary loan reports and label it Loan summary. Preserve old download URLs. |
| Filtered Form E | Already supports licence, series, date range, cutoff, compact PDF and review Excel. Screen stops at 100. | Make this the landing page. Default to the only licence when possible and all its series. Paginate all rows. Keep dates and layout optional. |

Show pledge number, date, pawner, principal and latest activity in the list.
Expand a row to inspect full pawner address, agreed rate and unit, article
descriptions and jewellery weights, values, term, any distinct owner's
name and address, dated payments, redemption/sale date and actual redeemer
or buyer particulars. Keep party and pledge references distinct across
series. The licence-wide export must include every series regardless of
which one was last viewed. Allow a narrower series export with its scope
clearly marked. Export permissions remain separate from viewing.

**P0 evidence gap.** In `selectors/pledge_book.py`, a native entry can
lack original pawner details if the ticket has not been issued. Other-owner
particulars default to unknown. Recipient addresses can require source review.
`services/pledge_book.py` applies matching reviewed supplements to pending
physical entries. The ordinary report paths do not apply that review step.
Before retiring the paper workflow, preserve source review independent of
book creation. Reuse verified, matching evidence in screen, PDF and Excel.
Keep superseded evidence available. Do not silently substitute a later
profile, infer ownership or backdate corrections. Check whether existing
origination evidence suffices before proposing any schema change.

**Acceptance cases.** Issue an unprinted loan, change the borrower address
and verify the original particulars. Exercise a third-party owner, multiple
articles, partial payment and void, full settlement before physical return,
renewal, auction buyer and legacy missing data. Verify a fresh supplement
appears in each output and a stale one is flagged. Compare row counts and
amounts over 100 entries and across two series with similar numbering.
Reject mismatched licences and cross-workspace identifiers. Check export
denial, large-report recovery and byte-identical historical batch retrieval.
Viewing and exporting must never allocate physical pages or post cash.

### Priorities beyond Form E

1. **Verify ticket and payout before release.** CRA Form F includes licence
   date as well as number. Standard currently prints the number and loan
   date. Review bilingual coverage of actual entries, signatures and reverse
   text. Form F prints 12% simple while the supplied practice reverse retains
   24%. Neither establishes the current notified ceiling. Resolve §6 rate and
   charge instruments and §7(2) commencement before approving deductions,
   including at renewal. Keep the Standard production restriction.
2. **Reconcile actual cash and returns.** Exercise counted cash, non-loan
   movements and bank/UPI separately. Prepare a licence-wise Form M draft
   from advances, principal recovered and interest recovered. Reconcile it
   before signature. Resolve the Rule 4B versus Revenue Manual deadline
   discrepancy below before scheduling reminders.
3. **Complete service evidence.** Keep receipts for each payment separate
   from Form H on redemption. Test statements on written request and signed
   delivery evidence, I/J certification where required and optional K.
   Review lost-ticket declarations, representative authority and release holds.
4. **Auction and inspection.** Compare actual service and publication
   evidence against Rule 12. Provide Form G from completed sales, including
   buyer address and auctioneer sign-off. Keep the auctioneer's Form L and
   proposed handover lists distinct. Rehearse surplus notice, disbursement,
   inspection and historical record retrieval. Confirm retention triggers
   before any deletion policy.

### Pilot operating evidence

- Compare the current ticket and Form H printout with applicable Form F and H
  requirements. Confirm the actual English/Tamil ticket, routing for signing
  and delivery, and a physical sample. Review whether the native ticket's
  borrower address, licensed premises and item particulars need supplementation
  for the chosen method. Earlier original particulars need source evidence.
- Reconcile one operating day from the opening and counted closing cash,
  payouts, receipts and non-loan cash movements. Reconcile the applicable
  return to the accepted register and confirm inspection and retention.
- Capture the responsible operator, procedure and evidence for every applicable
  obligation. An accepted external process can cover the pilot where permitted.
  Defer in-app automation wherever that verified process covers the obligation.

| Provision and trigger | Required facts and responsible actor | Output, service and retention | Repository evidence, gap and acceptance |
| --- | --- | --- | --- |
| §§3–5, 10-A; Rules 2–4 and Form B · open or renew premises | Owner confirms licence, premises, dates, responsible licensee and actual authority decision. | Form A supporting application, authority-issued B, required shop displays and premises handling. Retain actual originals/revisions. | Licence record/evidence exists. Prove setup, renewal and expiry scenarios. Confirm current fees, validity, signage, premises exceptions and local authority process. |
| §§6, 7(2), Rule 5 · quote and pay out | Authorized issuer confirms agreed principal, actual cash paid, interest basis and each charge. | Ticket and cash entry reconcile to payout. | Retain the existing payout setup for the release. The source and notification questions are documented under [fee and rate review](#phase-2-fee-and-rate-review). |
| §§7, 10; Rules 7–8 · issue and maintain pledge | Issuer records pawner and applicable owner identity, original date, detailed articles, principal, rate, redemption term and payments. | Form F delivered to pawner and Form E kept inspectable. Check English/local language and signature/particulars against the operative text. | Form E includes native current-state pledges and dated payments, redemptions and sales. Missing original particulars remain visible for source review. Current-state tickets retain the borrower particulars printed at issue. Verify official Form F fields, Tamil wording, physical printing and source supplements before the pilot. |
| §10(1)(c) · each payment | Counter records actual payer, amount, date and allocations; pawnbroker or agent signs. | Customer receipt at payment, stamped where required. Keep copies/reprint history appropriate to the record. | Current-state Payments issues a fixed-format PDF with actual recorded amounts and signature spaces. A void is marked on a distinct PDF and the original remains retained. Physical signing, applicable stamp treatment and delivery need review. |
| §8, Rule 6 · exceptional claimant or authority restriction | Owner verifies actual claimant, authorship, entitlement, declarations, evidence, relevant authority and dates. | Map Forms C/D/D-1–D-8 to the precise trigger, signer, recipient, service and hold. Preserve signed originals and proof. | Owner-recorded cases include §8(1) release holds, §8(3) agents, §8(4) legal representatives, §8(5) assignees, §8(6) lost tickets and §8(7) claims to the whole pledge. The ownership release records the declaration plus evidence of registered post to the borrower and every known competing claimant. Each two-week window must fully elapse and the owner confirms there was no written objection. Prescribed form generation, postal service tracking and partial ownership claims remain open. |
| §§8, 11; Rule 8 · redeem | Verify claimant, actual settlement and handover. The right to redeem continues until lawful disposal under §11(2). | Form H redemption receipt and pledge/custody updates. Signing and delivery remain actual acts. | Individual current-state release during an open auction requires the owner's recorded confirmation that the pledge is unsold and removed from sale. Settlement and internal auction cancellation commit together. Statutory notices and postal records remain available. Form H prints for a completed full redemption. Physical signing and partial ownership claims remain separate. |
| §12, Rule 12 · sell and account for surplus | Owner/auctioneer capture eligibility, permit, publication, actual service/referral, sale, proceeds, allowed costs, bidder and surplus. | Applicable notice/catalogue, sale book G, auctioneer L and surplus intimation/evidence. Preserve service, sale and surplus records for inspection. | Current-state sale retains disposal, proceeds, actual remittance and the recorded shortfall. Borrower payments can settle that remainder. Section 176 of the Indian Contract Act addresses the balance remaining after sale. Amended §12(4) follow-up records payment or unclaimed deposit and intimation. Prior-deficit offsets, prescribed notice generation and the multi-pledge catalogue remain open. |
| §10(1)(d), Rules 9–11 · written request or passbook | Authorized operator identifies requester and relevant account/date, actual charges, recipient and outstanding position. | Requested statement, certification or passbook; map I/J/K, applicable signing and acknowledgement/postal evidence. | Statements and reports provide source facts. Prove the actual requested-account workflow, prescribed output and acknowledgement rather than assuming a report is sufficient. |
| §§10, 10-B; Rule 4B/Form M · daily cash, return and inspection | Owner maintains actual cash and reconciles loans, non-loan cash, counted closing and advances. Authorized inspector access follows verified scope. | Prescribed cashbook and reconciled return. Act 1 of 1994 adds actual cash balance, reconciliation and retention language. Confirm current retention, form, submission period and any additional obligations. | The loan cash daybook and monthly cash section cover lifecycle records, confirmed current-state payouts, ordinary receipts, reconciled releases, net renewal cash, auction remittances, claim payments and unclaimed surplus deposits. Reconcile voids, unresolved records and money order funding and refunds. Use the procedure below for the pilot rehearsal and confirm the prescribed procedure before live use. |

### Redemption receipt evidence

Section 10(1)(b)(v) identifies the prescribed redemption receipt. Section
10(1)(c) separately addresses a signed receipt for sums paid. Rule 8 names
Form H. The available Rules copy lists the date, person paying, loan
amount, pledge number, interest, total and pawnbroker or agent signature.
Confirm how the operative form treats earlier principal payments, fees
and a zero-cash handover. Verify wording, language, signatures and any
applicable stamping with the qualified reviewer.
[India Code Act, section 10](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf)
[Working Rules copy, Rule 8 and Form H](https://indiankanoon.org/doc/140630045/)

| Particular | Evidence and fallback |
| --- | --- |
| Date | Use the linked payment's business date for cash received and the release's recorded effective date for handover. Confirm the date called for on the operative receipt. |
| Person paying | Use the saved payer on a matching payment. If the payer is unrecorded, verify the identity from the original payment evidence before completing the blank field. The borrower and collector identify separate roles. |
| Pledge identity | Use the printed loan number from the original ticket and its licence and register context. Use the release number to find the supporting handover. |
| Principal, interest and total | Use confirmed payment allocations and check other receipts for the same pledge. Settlement figures alone are insufficient for an unconfirmed paper collection, void or corrected mistaken closure. |
| Signature, stamping and delivery | Obtain the actual signature and follow the applicable branch procedure. A printable copy or saved release record supplies evidence for review. |

On a completed full redemption, **Print Form H** opens the same printout from
**Release detail** and the loan's **Documents & history** release records. The
counter layout uses the loan's licence identity, the release number and the
original pledge number and date. Matching settlement evidence supplies the
confirmed amounts. Unavailable particulars are left for staff to complete
from supporting receipts. Both signature spaces are left for signing on paper.
Eligible rows on a bulk release batch also have a **Print Form H** action.

From **Releases → Release detail**, the records section links directly to the
existing payment receipt when the saved reference, Workspace, loan,
business date and amounts match a recorded payment. A zero-settlement
current-state release directs staff to earlier receipts. Paper and corrected
releases direct staff to the original evidence. Existing issued memo files
remain retrievable through their saved links. The current release reports
offer **Print Form H** on eligible rows. The prescribed receipt and physical
operating steps still need review.

### Cashbook and return rehearsal

In the Workspace, open **Reports → Statutory forms and notices → Cash
reconciliation and returns**. Follow the links to the loan cash daybook
and monthly business statement. Use the underlying pledge and receipt
records when the reports mark totals unavailable. The prescribed cashbook,
non-loan movements, counted closing cash and filing remain part of the
branch's operating procedure.

For a period reconciliation, select the licence and both business dates
in the daybook. The summary and export separate principal backed by
confirmed new-loan payouts, principal and interest received, and cash
paid or received at renewal. The figures are known subtotals. Check
unavailable source amounts, imported gaps, refunds, and the external
cashbook before using them for a return.

The Form E source notes show confirmed net payout and each upfront deduction
separately from original principal. Earlier entries without confirmed cash
show that gap. For a retained-pledge renewal, the notes distinguish carried
principal from the net top-up. Use the original source documents to resolve
unavailable amounts before preparing a return.

Use the prescribed cashbook confirmed for the licence. At opening, carry
forward the previous counted cash. Record each business date, amount,
direction, payment method and source reference. Use the confirmed payout, paid
receipt or bank evidence. Include non-loan till movements. Count the till at
close and retain the count, calculated closing and any investigated difference
with the operator's sign-off. Record bank or UPI movements separately from
physical cash. Review late entries against their actual business date. Confirm
any physical refund independently of a void. Use actual renewal cash and
auction remittance dates, with disposal dates and netting retained separately.

| Fictional daily reconciliation | Physical cash in | Physical cash out | Bank / UPI | Source |
| --- | ---: | ---: | ---: | --- |
| Opening cash | 1,000 | | | Prior close count |
| New pledge principal paid in full | | 500 | | Ticket and payout confirmation |
| Part-payment, principal | | | 100 in | Payment receipt and bank credit |
| Redemption, principal | 400 | | | Settlement receipt and release record |
| Non-loan expense | | 20 | | Expense voucher |
| Expected closing cash | **880** | | | 1,000 + 400 − 500 − 20 |
| Counted closing cash | **880** | | | Fictional count, difference zero |

Roll up a return by licence and period using the pledge register and matched
receipts. The fictional example contributes 500 advanced, 500 realised as
principal, and zero realised as interest. Its 100 UPI credit belongs in the
principal recovery total. The non-loan expense belongs only in the cashbook.
Resolve unmatched entries, renewals, reversals and auction allocations before
sign-off. Retain the supporting register, counts, receipts and filing evidence.

The rule copy lists advances and separate principal and interest recoveries
in Form M. It cites September or April for the due date, while the published
Revenue Manual cites October or April. Confirm the operative period, deadline,
cashbook layout and filing/inspection method with the Tahsildar. The fictional
reconciliation is ready for review. Owner confirmation with an actual pilot
day, supporting records, and an accepted filing method remains open.
[Cashbook amendment](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf)
[Rule 4B and Form M](https://indiankanoon.org/doc/140630045/)
[Revenue Manual](https://cmdachennai.gov.in/pdfs/UsefulInformation-Planners-Engineers/RevenueManual.pdf)

### First simplification review

The Tamil Nadu e-Sevai service list provides the pawnbroker licence
application entry and lists Form A among the required documents. Rokkad
records the actual licence, premises and dates for lending operations.
Staff apply for or renew the official licence outside Rokkad and retain
the authority-issued document. The application service listing does not
resolve allowable loan charges or filing dates.
[Tamil Nadu e-Sevai service list](https://www.tnesevai.tn.gov.in/Pages/ServiceList.aspx)

The original G.O. Ms. No. 427 rate order, later rate or charge instruments
and the commencement instrument for the 1994 payout provision were not
verified in the 29 November search. Obtain the original documents and
their applicable dates for qualified review. The prescribed cashbook,
Form M period and deadline, formal notice wording, and signing and
retention procedures remain review items.

## Phase 2 fee and rate review

The commencement notification, G.O. Ms. No. 580, Home (Police-XIII),
appoints 19 November 2025 for the 2025 Money Lending Entities Act. The
Rules were published the same day. Section 3(h), Explanation (i)
excludes business regulated under the 1943 Pawnbrokers Act from the
definition of money lending activity. Apply this distinction to the activity
conducted under the pawn licence and confirm coverage separately for a mixed
business. The household-loan security thresholds in the 2025 Rules therefore
do not supply pawn-product limits for the excluded activity.
[Act 40 of 2025](https://www.tnmoneylending.tn.gov.in/sites/default/files/2026-03/Money-Lending-Act-265_Ex_IV_2_2025.pdf),
[Commencement notification](https://stationeryprinting.tn.gov.in/extraordinary/2025/760_Ex_II_2_2025.pdf),
[2025 Rules](https://www.stationeryprinting.tn.gov.in/extraordinary/2025/761_Ex_III_1a_2025.pdf),
[4 August 2026 Gazette order](https://www.stationeryprinting.tn.gov.in/extraordinary/2026/339_Ex_II_2_2026.pdf).

For review of mixed businesses, the Gazette index identifies G.O. Ms. No.
103, Home (Police-XIII), dated 27 February 2026, as the portal notification
under the 2025 Act. The August order changes the period in the proviso to
§5(1) for entities already functioning at commencement. Keep that portal
and registration evidence under the 2025 Act when reviewing the pawnbroker's
separate licence, cashbook and return procedure.
[February Gazette index](https://www.stationeryprinting.tn.gov.in/extra_ordinary_lists.php?id=MjAyNg%3D%3D),
[August order](https://www.stationeryprinting.tn.gov.in/extraordinary/2026/339_Ex_II_2_2026.pdf).

The 1979 amendment makes the notified State rate the limit under §6(1).
The 1992 amendment changes the constraint on how the State fixes that rate.
The Revenue Manual points to G.O. Ms. No. 427 of 15 September 1992. Obtain
that order and check for later notifications before approving the operative
rate and measurement basis. The settings validation of 0–100 percent is an
input range. [Revenue Manual](https://cmdachennai.gov.in/pdfs/UsefulInformation-Planners-Engineers/RevenueManual.pdf)
The rate acceptance example must compare the notified rate and its period
and basis to the item's actual agreed rate, including where an override or
mixed-metal weighted display is present.
[India Code scan, Act 34 of 1979 and Act 51 of 1992](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf).

Section 6(2) ties charges to prescribed cases. Section 15 addresses
discrepancies between advances or charges and the ticket or books. Act 1 of
1994 adds full-principal payout and prohibits deductions in §7(2), with a
separate commencement notification required by §1(2). The applicable
commencement instrument and current official Rule 5 amounts and conditions
have yet to be verified.
[India Code scan, §§6 and 15 and Act 1 of 1994](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf).

For the Gazette search, use both the short title, *Tamil Nadu Pawnbrokers
(Amendment) Act, 1993*, and the enactment number, Tamil Nadu Act 1 of 1994.
The published Act is in Extraordinary Gazette No. 17, Part IV, Section 2,
dated 10 January 1994. Its §1(2) calls for a separate appointment of the
commencement date. The review needs the notification number, appointed
date, and the provisions it covers.
[Gazette text appended to the India Code scan](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf).

Current New Loan can show a net payout after deductions and saves those
deductions. Current renewal also calculates settlement net of the
successor's deductions. Renewal adds configured non-deducted charges to
the successor's opening fees. Ordinary current-state New Loan does not
create an opening fee from the same non-deducted line. Review one named
charge through both paths before accepting fee setup. For each permitted
charge, specify its amount or rate, collection point and receipt, and prove
that the ticket, amount paid, outstanding fees and cashbook reconcile.
For renewal, review the old-loan settlement separately from the new
principal and any charge on the new loan. Keep earlier-loan records and
their documented deductions intact during prospective changes.

The read-only 27 November inventory of the retained 24 November backup clone
found eight active registers under valid licences across the three legacy
Workspaces. All eight effective setups configure advance interest and a
positive deducted fee. No register has a positive non-deducted fee configured.
This establishes that payout deductions affect the ordinary deployment review.
Test non-deducted fees with fictional setup while their collection is reviewed.

The 28 November read-only production check confirmed the same effective
configuration in all eight active registers with dated licences (JCL four,
JSK two, Lakshmi two). Each has advance interest and a positive fee configured
for deduction at disbursal. None has a positive fee configured for separate
collection. These are saved rules. Actual amounts paid need the branch's
cash or bank evidence.

The published Revenue Manual's pawn-broker chapter, page 85, directs full
payout without deductions and attributes the interest rate to G.O. Ms. No.
427 of 15 September 1992. The original rate order, later changes and the
commencement instrument for Act 1 of 1994 remain to be verified. On
November 28 the owner confirmed the existing advance interest and fee
deductions are part of current operations and the outstanding research
does not hold the release. Reconcile a new pledge and a retained-pledge
renewal against actual cash, the ticket and the register using the
existing setup. Apply any future approved setup change prospectively.
[Revenue Manual](https://cmdachennai.gov.in/pdfs/UsefulInformation-Planners-Engineers/RevenueManual.pdf)

**Review items.** Obtain the current Gazette rate and charge instruments,
commencement/applicability of relevant amendments, current rules and local
directions. Prioritize full-principal payout, renewal deductions, claimant
authority, auction service and sale/surplus controls. Verify form wording,
language, stamping, service and retention with a qualified reviewer and branch
operator. Counter numbers, LTV operating limits and monitoring alerts are business
configuration. Reminders and app previews are conveniences. None supply legal
authority or prove that a physical or external action happened.
