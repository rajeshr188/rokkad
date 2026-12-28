---
status: active
owner: loans
updated: 2026-12-25
tags: [loans, evidence, reconciliation]
---

# Loan identity audit

Use the restricted runtime role against a current schema, preferably an
isolated recent restore. Run separately for each authorized Workspace.

```sh
python manage.py check_loan_release_inventory --workspace-id <id> --identities-only
```

The command runs in a PostgreSQL read-only repeatable-read transaction.
It scans closed positions in batches and reads the latest unadmitted claims.
It returns aggregate counts without borrower details. Budget for a full
scan before running against large books.

- Count ordinary loans once. Imported closed positions are a subset.
- Group snapshots by Workspace, source namespace, system and source ID.
  Version count is independent of loan count. Origin matches use the same
  scoped rules as the directory. A match alone cannot certify the evidence.
- Check repeated numbers within a series against the original register.
  Distinct source keys may still describe one loan. Never merge on name,
  amount or ticket number alone.
- Review missing entry principal after accepted corrections, unavailable
  pledge summaries and invalid closed positions independently. Counts
  can overlap. Invalid positions are excluded from the missing-field counts.
- Needs review lists unknown principal and unresolved sources. Verify dates,
  borrower mapping, register, prior admission, balances, custody and receipts
  before using existing admission workflows. No count establishes eligibility.

Default directory and Excel results contain only ordinary loans. Select
Loans and retained source records for explicit reconciliation. The source
documents panel uses an existing admission link and shows its exact versions.
It gives no servicing rights. Borrower history uses the existing Party ID.

Before any data change, rehearse against a recoverable checkpoint. Compare
counts, borrower history, outstanding principal, events, Form E and source
hashes before and after. Stop on unexplained differences. Keep ambiguous
claims separate and preserve immutable originals.
