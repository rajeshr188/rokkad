---
status: superseded
owner: project
updated: 2026-11-21
tags: [loans, current-state, cutover, operations]
related: [../plans/current-state-lending-transition-20261121.md, ../STATUS.md]
---

# Current-state lending cutover

> Historical procedure for the original staged transition. On 28 November
> 2026 the verified production release was running current-state lending and
> Business Data with Loans migration `0131`. Use the
> [current release and recovery procedure](../flows/development-to-production.md)
> and [deployed MVP evidence](../rokkad-mvp-unified-goal.md#production-and-owner-review-on-28-november)
> for production work.

## Existing active loans

The original procedure reviewed one loan at a time. The first command
writes or refreshes a non-authoritative compatibility shadow and prints the
recorded and collection totals:

```text
python manage.py transition_current_state_loan --workspace-id W --actor-id A --loan-id L --as-of-date YYYY-MM-DD
```

The owner reviews the printed totals and warnings. If `complete` is false, or the
recorded and collection amounts need business clarification, hold that loan on its
legacy path. The later [workspace transition procedure](../plans/current-state-lending-transition-20261121.md#jcl-cutover-to-one-servicing-path)
documents the separate reviewed workspace command.

Activation is a separate explicit command using the exact revision and fingerprint
from that review. When projected interest is non-zero, `--accepted-interest` must
equal the printed `collection_interest_outstanding`:

```text
python manage.py transition_current_state_loan --workspace-id W --actor-id A --loan-id L --as-of-date YYYY-MM-DD --apply --expected-revision R --expected-fingerprint F --accepted-interest I
```

The command rechecks the legacy debt under locks. Any intervening change, stale
date, integrity warning, authorization failure or amount mismatch stops without
activating the loan. Successful activation creates the compact transition audit;
the accepted current row then becomes operational truth.

## Release order

1. Take and verify the normal production backup.
2. Deploy the reviewed revision with `CURRENT_STATE_LENDING_ENABLED=false` and
   `SIMPLE_BUSINESS_EXCHANGE_ENABLED=false`.
3. Run ordinary owner-only migrations and production health checks.
4. Rehearse export/import only in an empty fictional Workspace.
5. Review a small owner-selected loan cohort individually with the workflow off.
   Stop at non-authoritative shadows in production. Rehearse activation and
   compare dashboard, Party, borrower and monitoring totals on an isolated copy.
6. Before activating any production loan, verify that the intended pilot Workspace
   has access to current-state servicing. Both the deployment flag and an exact
   Workspace slug in the comma-separated CURRENT_STATE_LENDING_WORKSPACE_SLUGS
   setting are required. An empty list enables no Workspaces. Keep workbook
   exchange off until separately accepted. Import requires pilot servicing;
   read-only export does not.
7. Once pilot access is verified and explicitly approved, activate the approved
   cohort one loan at a time and compare the same totals. Hold discrepancies.
8. Observe errors, monitoring freshness, payment/closure behavior and backups
   through an agreed pilot window before expanding the cohort.

Do not remove old tables or historical reads during this release. Superseded
writers are retired only after the pilot reconciles and rollback has been proven.

Disabling the flag hides the new workflow but leaves accepted balances and
payments in place. It is not a rollback to legacy servicing. Before production
activation, rehearse recovery after a
committed activation and payment in a disposable environment. Verify that the
recovered loan still shows the payment and the same outstanding balance under
the restricted runtime role.
