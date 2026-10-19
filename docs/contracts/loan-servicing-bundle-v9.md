---
status: active
owner: loans
updated: 2026-10-19
tags: [loans, portability, ltv]
related: [loan-servicing-bundle-v8.md]
---

# Loan servicing bundle version 9

`loan-servicing-bundle/9` extends the version-8 identity/agreement envelope with
one-loan lending exception support. The underlying `financial_profile` still
selects the existing financial/custody graph, and `agreement_parties` retains
source-local Party mappings. It adds no loan origin or interest calculation rule.

The fixed row inventory and existing row fields are unchanged except:

| Row | Additional field | Wire value |
| --- | --- | --- |
| PawnLoan | ltv_override_ratio | Finite decimal string or null |
| PawnLoan | ltv_override_reason | String, up to 500 characters |

Ratio/reason must form a valid pair. No exception is represented by null/empty.
Approval `collateral_economics.ltv_exception` has exactly `profile` (the constant
`loan-ltv-exception/1`), `normal_ltv_ratio`, `approved_ltv_ratio` and `reason`.
The approved ratio must exceed the positive normal ratio and be at most one.
It equals `collateral_economics.maximum_ltv_ratio` and the corresponding saved
disbursal-policy limit. The approval root also carries
`ltv_exception_authorization`: profile `loan-ltv-exception/1`, positive source-local
`actor_id`, captured `actor_label` and ISO `authorized_at`. This is frozen outside
the deterministic calculation contract; the actual approval actor must hold both
grants. Source claims remain opaque during remapping, alongside the existing
historical-approval claim and immutable original source archive. They survive
later actor removal and are not relabelled as a local lending decision. No source actor becomes a local authorizer grant.

Export selects version 9 when any connected loan/retained approval carries an
exception. Versions 1–8 retain their original shapes and reject new exception
evidence in current readers; stripping new row fields cannot downgrade the claim.
Ordinary non-exception bundles continue selecting their existing profiles.

Loans 0095 (plus expand-compatibility default 0096), orgs 0011 and data_portability 0033 form the new write/restore boundary.
No trigger disabling or runtime owner credentials are introduced. Exact recovery
retains its separate matching-schema contract. Downgrade refuses retained
exception loans/approvals or version-9 restore batches.
