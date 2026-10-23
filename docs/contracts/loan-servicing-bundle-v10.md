---
status: active
owner: loans
updated: 2026-10-23
tags: [loans, portability, corrections, custody]
related: [loan-servicing-bundle-v9.md, ../adr/2026-10-23-mistaken-whole-closure-correction.md]
---

# Loan servicing bundle version 10

`loan-servicing-bundle/10` retains the version-9 identity/agreement envelope,
row fields, `financial_profile` and Party mappings. It admits the explicit
`mistaken-closure-correction/1` graph on an ordinary release REVERSAL and its
REVERSAL_RECORDED audit. No new origin or interest calculation is introduced.

The evidence identifies `source_event_id`, `release_id`, corrected
`custody_event_ids`, identified `items[].collateral_item_id`, explicit false
`cash_received`, true `collateral_never_left`, reason, reference and request key.
Its opaque `source` retains the original normalized checked facts and SHA-256.
Those original source-local facts remain exact during remapping; graph identities
outside `source` map to their destination records. Source assertions never confer
destination actor authority. The same evidence must occur in the matching audit,
which also identifies `reversal_event_id`.

Validation binds the reversed full receipt, same effective date and exact monetary
values, release reversal document, original custody chain and one IN_VAULT
compensation per item. The original assertions remain immutable, while current
dated custody excludes their explicitly corrected rows. An actual return movement
or inferred storage location is not created. Source facts, graph topology and
current financial/custody position must reconcile before destination acceptance.

Export selects version 10 whenever the connected graph includes this correction;
other exports keep their previous profiles. Earlier versions explicitly reject
whole-closure evidence, including attempts to strip version-10 header fields.
All original issued files and source documents retain their exact bytes.

Loans 0101 and data_portability 0034 form the new correction/restore boundary.
Runtime retains restricted credentials and forced RLS. Downgrade refuses retained
correction graphs or version-10 restore batches; exact Workspace recovery still
requires its separate matching-schema contract.
