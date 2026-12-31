---
status: accepted
owner: loans
updated: 2026-12-31
tags: [loans, risk, valuation]
---

# Calculate loan health on demand

The owner no longer needs proactive detection. This decision supersedes
the scheduled assessment, refresh, alert and retry contracts for the
current candidate. A shop sees changes when a user requests a fresh read.
There is no midnight sweep or automatic alert delivery.

## Data and access

Use the active Workspace and its existing permissions. The directory,
dashboard and reports share the batch metal calculation. Historical and
appraisal-dependent loans use the individual position, collateral and
risk readers. A value excluded for missing evidence stays unknown.
Keep accepted debt, economic exposure and eligible collateral separate.
Trial prices never change saved rates, balances or custody.

Keep the effective valuation method, freshness limits and classification
thresholds. These are inputs to live calculations. Do not drop agreement,
approval, disbursal, physical verification or communication evidence.
Old risk tables remain under their existing RLS and recovery contracts.
There is no data migration or deletion. Test fixtures may create legacy
rows to verify that a saved result cannot influence current amounts.

Remove automatic invalidation, worker and refresh commands, queue and
alert actions. Previously queued risk notices and their retries must fail
closed even when a delivery job was already created. A reviewed paper
reminder that required the retired alert workflow cannot use ordinary
delivery. Other authorized notice workflows keep their existing checks.

## Release and rollback

1. Verify the exact revision on an isolated restored shop. Cover accepted
   balances, a payment, a missing price, disputed interest, custody holds,
   appraisal, historical schedules, reports and cross-Workspace access.
   Measure dashboard and export latency with the actual mix of loans.
   Individual historical reads may require several queries per loan.
2. Back up the database. Pause delivery during cutover. With the previous
   Compose definition stop and remove only the monitoring service. Remove
   any external reassessment schedule and monitoring health probe.
   Update the host health collector with the web console. Report queue
   receipts no longer enumerate workspaces with active pawn loans.
   Updating Compose alone does not stop an existing container.
3. Deploy the web, report and delivery processes together. Confirm no old
   worker or alert dispatch process remains. Review pending risk jobs,
   verify a fresh read and an ordinary notice, then resume delivery.
4. For rollback keep delivery paused while returning to the previous
   application configuration. Treat every old assessment as stale because
   intervening changes did not invalidate it. Rebuild from current evidence
   and review queued messages before enabling any old alert actions.
