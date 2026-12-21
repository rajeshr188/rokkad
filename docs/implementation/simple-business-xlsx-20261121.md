---
status: implemented
owner: project
updated: 2026-12-21
tags: [data-portability, xlsx, current-state]
related: [../adr/2026-11-21-current-state-lending-architecture.md, ../plans/current-state-lending-transition-20261121.md]
---

# Simple business XLSX contract

Use [Business Data](../adr/2026-12-21-business-data-ownership.md) for an
encrypted owner copy or a full restore. This workbook is the readable
subset and the entry format for earlier records.

The Loans column `current_pawn_terms` identifies an agreement without
a catalogue mapping. Identify the licence and series together on the row
or select the destination on the form. Leave product code and version blank. Supply the complete calculation rules unless the earlier
agreement was admitted with the rules unavailable. In that case preserve
`unknown_rules_recorded_on` and leave every calculation field empty.
This is the date the absence was recorded, after the original issue date
and no later than today. It is independent of the current balance date.
Never fill it from the export date. It cannot be combined with a product,
a retained closed position or even a partial calculation rule set.
Do not remove the marker or substitute a default product. Older headers
retain their previous mapping rules, including separate closed positions.
The old event-based servicing bundle cannot encode this new cohort. Use
Business Data for exchange and paired database/media backup for recovery.

Business Data exports five ordinary worksheets. `Customers`, `Loans`,
`Collateral`, `Payments` and `Rates` each have a header row and plain
typed values. The Loans sheet uses a workbook key to link collateral and
payments. The printed ticket number is a separate field.

| Sheet | Keys and values |
| --- | --- |
| Customers | `customer_id` links to Loans. Customer code, identity, contacts and address are text. Preserve leading zeroes in identifiers. |
| Loans | `loan_id` is unique in the workbook. `loan_number` preserves the printed ticket within its register. Dates, INR amounts, monthly interest percent, tenure in months and accepted balances describe the loan and its position. |
| Collateral | `collateral_id` identifies the item. `loan_id` must match Loans. Use quantity, grams, purity percent, INR appraisal and the saved custody state. |
| Payments | `payment_id` identifies the receipt record. `loan_id` must match Loans. The business date, INR allocations and saved status distinguish recorded and voided payments. |
| Rates | `rate_id` identifies the row. Buying and selling are per gram in the specified currency. Metal, purity and effective time determine the scope. |

Use the header rows from a current export. The versioned column sets and
recognized older layouts are defined by the [workbook exporter](../../apps/tenant_apps/data_portability/simple_business_data.py)
and [import validator](../../apps/tenant_apps/data_portability/simple_business_import.py).

The export is Workspace-scoped. Customer and loan relationships use visible
business identifiers; collateral and payment rows use their public UUIDs. A
current-state balance wins when it exists. The recorded-position reader
supplies legacy active balances, including when the loan has a legacy shadow
row. Draft, approved and cancelled loans export zero debt because they are not
disbursed obligations.

The Loans and Collateral sheets use the most recent unreversed release.
For the Loans sheet, one lookup supplies the release number, date, cash
amounts and handover evidence together. The database passes amounts as
decimal text so the exporter can write them as Excel amounts.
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

Use recognized named columns in any order. Omit unused sheets and optional
columns. Column names can use spaces for underscores and mixed case.
Short local keys are accepted for items and payments. Omit unreferenced item,
payment or rate ID columns to use row keys. Preserve loan and customer keys.
Auction evidence sheets travel together. Unknown columns and sheets, hidden
sheets, formulas, duplicate IDs, dangling references, oversized packages and
embedded content are rejected. The preview runs the full atomic import then
rolls it back. Confirmation uses the retained upload and checks it again.

**Excel import** applies the workbook in one transaction to a prepared Workspace
with no customers, loans or rates. It maps loans to compatible existing
licences, series and any required historical product mappings, advances supported document sequences and
creates the accepted operational rows. Invalid rows roll back the import
and sequence changes. Export carries each rate's terminal current row.

**Historical import** adds earlier records to one selected register. Its
preview and apply check numbering, chronology, existing customer matches and
record validity. Historical import does not overwrite existing loans.
The complete recovery procedure covers the database and private media.
[Release and recovery](../flows/development-to-production.md)

The Business Data page requires the exchange and current-state lending
settings. Authorized requests queue workbook jobs. The worker checks access
again before processing. Job status and downloads are scoped to the requesting
operator and Workspace while the job is available. [Status](../STATUS.md)
records the last verified production settings and recovery evidence.

When Business Data and current-state lending both apply, older import entry
URLs send staff to Business Data. Saved reviews still show source facts,
saved reconciliation and links to imported records. Retained source
documents, attachments and authorized exports are available through their
existing routes. Older Workspaces with either setting off can still use
their existing import workflow.

## Excel export benchmark

The restricted PostgreSQL 16 worker ran on Windows with Python 3.14 and
openpyxl 3.1.5. The synthetic workspace matched the earlier [size
reference](../rokkad-mvp-unified-goal.md) with 5,919 customers, 29,953 loans
(27,512 imported closed positions and 2,441 active), 3,331 items and a single
licence and register. All balances were accepted current rows. Payments and
rates were empty. This tests a large sparse workbook. More transaction or
document evidence, longer addresses and different scripts can change the
result materially.

Compare the PR head before optimization (`ee2dd644`) with the revised
exporter on the same records. Each run used a fresh process and a separate
workspace import was running on the same local cluster. A job queued just
after an empty worker pass waited for the configured five-second poll.
These are single observations, including instrumentation. They do not
predict production latency or a whole-server memory budget.

| Measurement | Ordinary before | Ordinary after | Combined before | Combined after |
| --- | ---: | ---: | ---: | ---: |
| Queue to execution (s) | 5.10 | 5.09 | 5.08 | 5.09 |
| Worker execution (s) | 39.04 | 19.92 | 68.54 | 54.97 |
| SQL execute + fetch (s) | 1.59 | 1.48 | 8.59 | 9.62 |
| SQL statements | 41 | 41 | 3,928 | 3,929 |
| Saved balance read (s) | 0.64 | 0.65 | 0.61 | 0.60 |
| Balance recalculations | 0 | 0 | 0 | 0 |
| Business sheet row writes (s) | 27.44 | 14.07 | 25.81 | 14.47 |
| Form E including reads and writes (s) | n/a | n/a | 27.68 | 34.34 |
| Workbook save (s) | 5.65 | 0.32 | 9.59 | 0.69 |
| Peak worker working set (MiB) | 583 | 197 | 984 | 237 |
| XLSX bytes | 2,567,261 | 2,092,413 | 4,620,622 | 3,864,752 |
| Expanded bytes | 30,465,477 | 24,203,618 | 69,715,735 | 60,913,882 |
| Authenticated download (s) | 0.266 | 0.195 | refused | 0.337 |

Timers overlap. SQL includes Django cursor execution and fetch calls inside
the worker, including those used to load balances and Form E. The queue
and download are separate. The download used a real loopback HTTP GET
through Django with an owner session and compared every byte to the job.
The old combined file failed preflight, so it has no download duration.

The old XML writer retained the worksheet tree until save. The updated
`et-xmlfile` dependency streams it. Blank cells keep their column offsets
without allocating styled text cells. Text stays literal, including ticket
identifiers and formula-like names. The existing worker still stores the
bounded compressed workbook. The export rejects over 100,000 data rows per
business sheet, 16 MiB compressed or 64 MiB expanded. Form E retains the
50,000-entry limit per licence. If the combined workbook exceeds the byte
limits, export the reports separately. Never truncate a business row.

A separate active legacy loan with a frozen policy needed 47 statements
for the old direct export, 36 inside the full servicing position. The revised
export used 13 statements total. It batches events and collateral for up to
100 active legacy loans, checks the servicing contract and uses the same
recorded balance calculation without projecting future charges. The
[regression tests](../../apps/tenant_apps/data_portability/tests/test_simple_business_data.py)
compare all three recorded amounts even when projected interest is positive.

The optional report remains the largest cost. Its 300 bounded evidence
batches took 18.70 s before and 20.25 s after, included in the Form E
times. The improvement came from writing the business sheets and saving
the workbook. Keep the 100-loan evidence bound for dense histories.
All five business sheets matched cell for cell across the three downloads
after padding trailing blanks. All 29,953 expected ticket references
appeared once in Form E. Each download passed the Excel reader. Repeated
runs produced identical worksheet XML within each variant.
