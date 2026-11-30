---
status: archived
owner: loans
updated: 2026-11-26
related: [../plans/pawn-product-simplification.md]
---

# Pawn workflow gap review

Source baseline: `706fdca8`, commercial-readiness branch. This is a source and
statutory research review. The browser connector was unavailable, so authenticated
screen behavior, accessibility, physical print and live production were not verified.

Keep one counter journey: Customer → New Loan → Loan Detail → Payments or Close /
Release. Loan Health queues work; it does not approve a sale. Keep owner setup,
historical import and specialist statutory operations accessible in their own places.

| Journey | Existing capability and friction | Next acceptance or change |
| --- | --- | --- |
| 1. Licence, register and cutover | Loan Setup shows effective rules and number preview. A preview does not prove the imported register is complete. | Walk an owner through licence and premises evidence, add a register, import an incomplete book, reconcile the last paper ticket, then verify the live next number. Check Act §§3–5 and 10-A and the Form B conditions. |
| 2. Borrower and pledge intake | Customer and collateral records are separate. The ordinary path needs a clear way to stop when title or claimant authority is disputed. | Test returning-borrower search, new borrower, duplicate matches and a wrong borrower. Map ownership, lost ticket, agent and other claimant cases to §8 and Rule 6 Forms C/D/D-1–D-8 before implementing declarations or notices. |
| 3. Terms, valuation and payout | Flexible repayment is automatic. Customer interest and metal buying price serve different purposes. Effective dates affect the inputs. | Verify same-day and late entry, appraisal-only, stale buying price, fees and LTV. Obtain a current §6/Rule 5 review of permitted interest, charges and rounding before enforcing a ceiling. Do not treat an LTV limit as a legal interest limit. |
| 4. Number and pawn ticket | Saving issues the next available ticket number; Business Data preserves original numbers. A printable template does not establish delivery to the pawner. | Rehearse concurrent issue, retry, exhaustion and first print/reprint. Check the actual ticket against §§7 and 10 and Rule 8 Form F, including language, signature, handover, and the effect of custom print layouts. |
| 5. Payments and corrections | Current-state detail lists payment entries and authorized voids. Its payment success path shows a confirmation but does not expose a receipt action in that list. | Prioritize receipt issuance after partial and full payment, access to copies, actual payer/date, and handling of voided payments. Check §10(1)(c). Keep receipt signing and delivery as operator actions; generation alone does not prove either. |
| 6. Settlement and custody | Current-state close/release guards the balance date and checks custody. Bulk release and the release memo exist. | Test paid and held, pay-and-return now, earlier release, recipient exception and stale bulk review. Verify which paid-and-held cases the ordinary path can represent. Check §§8 and 11 and Form H for redemption; distinguish the financial receipt from the handover record. |
| 7. Renewal | Top-up creates a successor and transfers retained collateral. Principal carried forward can be mistaken for new cash. | Compare both tickets, cash, paid charges, collateral and the pledge-book entries. Verify the applicable ticket and register treatment; avoid expanding beyond supported retained-collateral renewal. |
| 8. Loan Health and reminders | Risk flags and printable reminders are available. A reminder is easy to confuse with formal auction service. | Reminder screen now directs formal notices to the auction workflow. Check keyboard, mobile, stale valuation and a loan paid after selection. Separate maturity, overdue, statutory eligibility and actual proof of service. |
| 9. Auction and surplus | Handover, postal service/referral and readiness controls exist. The statutory plan records catalogue and surplus gaps. | Rehearse notice sent/returned, officer service, payment before sale, permitted public auction, sale book, costs, surplus notice/disbursement and reconciliation. Review §12, Rule 12 and Forms G/L. Keep exceptional settlements behind their existing safeguards. |
| 10. Books, requested accounts and returns | Form E evidence and workbook exchange exist for different purposes. The statutory plan lists outstanding account/return scenarios. | Compare current and imported loans with Form E, payment/closure entries and historical coverage. Map requested account copy, acknowledgement and certification to §10, Rules 9–11 and Forms I/J/K as applicable. Review Rule 4B/Form M, inspection and retention with the responsible owner. |

## Authorities and open decisions

- [Tamil Nadu Pawn Brokers Act, 1943, India Code scan](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf).
- [Tamil Nadu Pawnbrokers Rules, 1943, CRA publication](https://www.cra.tn.gov.in/tnscs/Files/act/003b_Tamil%20Nadu%20Pawnbrokers%20Rules%201943.pdf).
- [Tamil Nadu Money Lending Entities Act, 2025, official Gazette](https://www.tnmoneylending.tn.gov.in/sites/default/files/2026-03/Money-Lending-Act-265_Ex_IV_2_2025.pdf).
  Its definition of money lending activity excludes pawn business regulated under
  the 1943 Act. Confirm scope separately for mixed businesses or other products.
- The table is a traceability map. Obtain the operative consolidation, applicable
  amendments, rate or charge orders and local authority directions before changing
  calculations, prescribed outputs, notice deadlines or retention.

First implementation slice after the wording change: prove an ordinary partial
payment through customer receipt, reprint and void behavior on a fictional loan.
Capture the same loan through ticket, settlement and register. Use desktop and
mobile, keyboard navigation, visible validation and actual printer output for
document acceptance. Keep compliance findings separate from screen findings.

See [statutory forms and notices](../plans/statutory-forms-and-notices.md) and
[commercial readiness](../plans/commercial-readiness.md) for retained implementation evidence.
