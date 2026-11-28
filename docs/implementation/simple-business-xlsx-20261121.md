---
status: implemented
owner: project
updated: 2026-11-21
tags: [data-portability, xlsx, current-state]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Simple business XLSX contract

The transition branch now has an internal exporter and atomic importer for five ordinary
worksheets: `Customers`, `Loans`, `Collateral`, `Payments` and `Rates`. Each sheet
has one stable header row and plain typed values. The workbook has no manifest,
checksum, evidence category, admission profile, hidden review state or formula.

The export is Workspace-scoped. Customer and loan relationships use visible
business identifiers; collateral and payment rows use their public UUIDs. A
current-state balance wins when it exists. The recorded-position reader
supplies legacy active balances, including when the loan has a legacy shadow
row. Draft, approved and cancelled loans export zero debt because they are not
disbursed obligations.

The Loans and Collateral sheets use the most recent unreversed release.
When a mistaken release is undone and the pledge returns to active custody,
the workbook carries that custody and the accepted balance. Full database
and private media recovery preserves the reversed release, original memo and
complete release numbering history. Workbook import derives the release
sequence from references carried in the workbook.

The Loans sheet can carry a confirmed payout in five columns:
`confirmed_payout_date`, `confirmed_payout_principal`,
`confirmed_payout_advance_interest`, `confirmed_payout_deducted_fees`
and `confirmed_payout_net_cash`. They carry the original payout facts
even after a correction changes the accepted agreement. Leave all five
cells blank for an unknown payout. If any is present, supply the complete
set. Principal must equal cash plus both deductions. The payout date
must fall between the loan date and today. Older header layouts still
load. The importer saves the confirmed facts as protected origination
evidence with the importing operator and workbook source. The daybook
uses the original payout date.

An administrator's export appends three auction evidence sheets when the
Workspace has auctions. The worker and download recheck the administrative
permission for that workbook. Five-sheet workbooks remain supported.

| Worksheet | Keys and values |
| --- | --- |
| `Auctions` | Auction number identifies the attempt. `loan_id` matches Loans. Notice and scheduled dates are Excel dates. Current-state disposition and receipt dates are ISO dates. Amounts are numeric INR. Buyer and original references are text. `payment_id` matches the Payments UUID for the debt allocation. A legacy recovery event ID is a source reference. |
| `Auction items` | Auction number and collateral UUID identify the disposition. The sheet carries saved time, description, metal, weights in grams, purity in percent and appraisal in INR. A blank disposal time can accompany a known date on the auction. |
| `Auction surplus` | Auction number, loan ID and action identify the saved step. It keeps the ISO business date, any amount in INR, original reference, recipient and recorded no-demand confirmation. |

In an empty, prepared Workspace, an administrator can restore a completed
current-state sale with the exact loan and item relationships, receipt
allocation and recorded surplus actions. Remittance recorded with the
sale and remittance recorded later retain their respective timing.
A receipt in the first auction export format, which lacked
`remittance_recording`, restores as a separate remittance fact.
The importer rejects incomplete sheets, disposed collateral without
its auction item, and open, cancelled or legacy auction attempts. Issued
documents, notice handling and attachments require the matching database
and private media. Imported sale records identify the source backup
where the original memo can be recovered.

Owner-entered text is serialized as an explicit string cell, including when it
begins with a formula character. Dates and amounts remain typed values. Focused tests prove the exact
five-sheet contract, the absence of formulas, current-balance precedence without
mutation and formula-injection handling.

A strict read-only preview parser now accepts this exact contract. It rejects
unexpected or hidden sheets, changed headers, formulas, duplicate identifiers,
missing customer/loan references, oversize packages, macros, external links,
connections and embedded files. Export-to-preview round-trip and adverse workbook
tests pass. The preview returns plain rows and counts only.

The apply boundary is deliberately not a restore engine. It accepts only a
prepared Workspace with no customers, loans or rates, requires an existing
Workspace-owned licence, series and product, advances compatible loan/release
number sequences, and creates current customer, loan, balance, collateral,
payment, terminal rate and release rows in one transaction. It does not merge,
stage, replay events, reconstruct actors or create source identities. Any invalid
row rolls back all rows and sequence movement. Export includes only each rate's
terminal current row and includes release number/date for closed-loan round trips.

A small owner page now exposes export and atomic import only when
`SIMPLE_BUSINESS_EXCHANGE_ENABLED=true`. The deployment flag defaults off, so both
URLs return 404 in every unchanged environment. The page reuses Workspace export/
import authorization and business-write policy, accepts only active local setup,
and repeats the empty-Workspace/no-merge warning. Route tests prove default-off
invisibility plus an enabled fictional owner export/import. Production behavior
and data remain unchanged; explicit rehearsal and deployment approval are later gates.
