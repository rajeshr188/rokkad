---
status: active
owner: project
updated: 2026-09-30
tags: [loans, auctioneer, staff-guide, fw-013]
---

# Auctioneer handover and remaining-loan review

Workspace administrators use **Reports → Statutory forms & notices → Auctioneer
handover lists**. This is an administrative list for manual coordination, not an
auction permission, statutory notice or proof of service.

1. Review your overdue loans. Choose one licence, name the list and intended
   auctioneer, and paste full loan numbers (prefixes and leading zeroes included),
   one per line or comma-separated. Up to 100 loans can belong to a list; use
   another list for additional loans or licences.
2. Preview. Check the borrower, current default address/contact, recorded balances,
   articles, custody and any existing auction/readiness checks. On-hold rows cannot
   be included. You may withhold another remaining loan; explain why in the review
   note. Missing contact particulars remain explicit and must be checked before
   notices are prepared.
3. Confirm to save version 1. Print the landscape list (or save it as PDF through
   your browser) or download CSV and share manually with the intended auctioneer.
   Printing does not record sending or transfer of collateral. Downloads contain
   customer information; use the intended business recipient.
4. Continue the existing per-loan auction/statutory workflow. Attach the actual
   signed notice supplied by the auctioneer to its printing evidence, record postal
   handling, and review statutory readiness separately.
5. After collections, releases or follow-ups, reopen the same list. All original
   loans remain visible. Changed balances, loan/custody states, contact particulars,
   financial activity and readiness are highlighted against the previous version.
   Closed/settled/held loans drop out of the selectable remaining list. Previously
   manually withheld loans remain unticked until explicitly reselected.
6. Review, add a note and save an updated version. Share the newest version; the
   printout identifies removed/withheld references as well as remaining loans. An
   empty remaining list is valid after all loans have been resolved. Refresh and
   reconcile again after any later activity and before sale.

If a loan changes while you are reviewing, saving is rejected so you can review
fresh facts. Identical repeated submissions return the same version. A review
expires after one hour. Every saved version records its reviewer/time and preserves
its own data; it is not silently refreshed when downloaded later. Print appearance
can change with browser settings; these are not preserved Form E PDF artifacts.

Amounts are canonical **recorded** principal, interest and fees as of the review
date. Check the payoff before collecting unposted interest. Partial returns or
unclear custody need separate review. When a current-state loan enters
individual release during an open auction, confirm with the auctioneer that the
pledge is unsold and has been removed from sale. Record the confirmation
reference. Redemption cancels the internal attempt and retains the statutory
notice, postal evidence and saved handover revisions. Share a reviewed revision
of the handover list manually. For legacy releases, follow the existing
separate cancellation workflow. Sale start and completion still check statutory
and financial readiness, including active current-state release holds.

For a current-state sale, prepare the auction after the redemption period and
grace days expire. Record the statutory notice and review, then start the
auction on the advertised date. After the sale, record the actual date, signed
auctioneer sale reference, buyer, gross proceeds and documented permitted costs.
The sale records the debt covered by the proceeds and the custody change on
the sale date. When net proceeds fall short, enter the parts applied to
principal, interest and fees. Any remainder stays payable on the loan.
Record an actual borrower payment through Payments. Rokkad closes the loan
when the remainder reaches zero. The sold pledge cannot be redeemed or
renewed, and the regular pawn-interest calculator stays inactive.
Any excess is retained as a separate surplus amount. If proceeds have already
arrived, enter the remitter, actual receipt date, net amount and evidence
reference. Otherwise, use **Record remittance** when the proceeds arrive.
Payment history shows the portion applied to debt on the actual receipt date.
Keep external originals. The sale memo preserves the facts known when the sale
was recorded. Later remittance evidence is shown separately.

For positive surplus, open **Review surplus** on the completed auction. Record
the external notice and the money order sent to the borrower. The page shows
the 30-day deadline and the six-month demand period. Record payment or the
returned money order from the actual postal evidence. For a returned order,
record a timely demand and subsequent full payment to the verified holder of
the pawn ticket. For an unpaid, unclaimed surplus, record the State Government
revenue deposit after six months and then record the licensing-authority
intimation separately. A timely demand or a money order with an unknown
outcome blocks deposit. Keep payment, postal and treasury originals.

Partial remittances, prior-deficit offsets and corrections after a recorded
sale need their own reviewed workflows.

See [statutory notices](statutory-auction-notices.md) and
[the architecture decision](../adr/2026-09-30-auctioneer-handover-reconciliation.md).
