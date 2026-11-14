# Future work — not part of P0-P5

Each selection needs a concrete need, dependencies, behavior/security impact,
acceptance examples and migration/recovery plan. Do not expand the prototype early.

| ID | Candidate | Selection prerequisite |
|---|---|---|
| FW-01 | Actual lending interest/compliance profile | Real terms and new versioned examples |
| FW-02 | Periodic interest/installments | Obligations/prepayment/delinquency rules |
| FW-03 | Mixed metal/rate valuation | Item-level economics and price evidence |
| FW-04 | Fees/advance/concessions | Principal/debt/net-cash distinction approved |
| FW-05 | Opening/history import | Reviewed cutover and source completeness |
| FW-06 | Renewal/top-up/partial return | Linked debt/cash/custody specification |
| FW-07 | Auction/complex closure correction | Notice/proceeds/reconciliation rules |
| FW-08 | Django/API integration | Owner explicitly changes independent-prototype decision |
| FW-09 | Multi-device/cloud sync | Authority, conflict/identity/replay and recovery design |
| FW-10 | Strong authentication/encrypted storage | Real-data threat model and key-recovery/privacy plan |
| FW-11 | Photos/camera/labels/printers | Specific workflow, scoped permissions, recovery tests |
| FW-12 | Messaging/identity/payment providers | Consent, credentials, durable intent, uncertain result handling |
| FW-13 | Background continuous monitoring | Actual timing need and Android execution-limit design |
| FW-14 | Modules/DI framework/performance work | Measured complexity or bottleneck |

Before real data: separately accept actual contracts/disclosures/licensing,
authentication/access, device security/encryption/key recovery, backup/retention/
erasure, support and custody procedures. A local operator label and passing demo
are insufficient. These gates do not block the requested synthetic prototype.
