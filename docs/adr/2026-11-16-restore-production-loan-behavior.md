---
status: accepted-local
owner: loans
updated: 2026-11-16
tags: [loans, restoration, lifecycle, release-hold]
related: [2026-11-15-single-record-loan-action.md, 2026-11-15-unified-new-loan-original-details.md, 2026-11-16-direct-loan-recording-and-reversal.md, 2026-11-16-series-intent-focused-loan-entry.md, 2026-11-16-unpaid-valuation-returns-to-recording.md]
---

# Restore production loan origination and lifecycle before further simplification

The owner rejects the accumulated origination redesign and selects a safe return
to the behavior last verified in production at `22bf77a2`. Hold the pending
`d1349fc8` application artifact and its earlier 22:00 IST deployment approval.
Do not treat integration or past acceptance as authority to deploy rejected work.
No whole-system rewrite, production rollback or financial-data restoration is
authorized by this decision.

Restore the production entry preference, forms and workflow settings, supported
SIMPLE/EXTENDED behavior, approval/disbursal commands, internal agreement capture,
renewal, reversal-to-APPROVED, document eligibility and unpaid valuation refresh.
Remove the added per-series entry dispatcher, intent setter/UI and abandoned
universal-form/checkbox behavior. Restore request and retry contracts together,
not only their labels. Production source remains the baseline; its cached-form
machinery is restored too, rather than silently mixing the rejected experiment
into an apparently familiar screen. A later removal needs its own demonstrated
benefit and owner acceptance.

Preserve independent bug fixes and separately accepted work: persisted-decimal
LTV review, numeric formatting, ticket autofit, shared collateral conversion,
repayment-balance attention, earlier-receipt disclosure, separated/paginated
lending and monitoring setup, collateral correction UI, retired generic Data
tools, CI selection and deployment/backup/receipt tooling. Setup must again expose
production entry/workflow configuration even within the retained setup layout.
Do not reset the repository, reverse whole unrelated merge commits, change schema,
rewrite old migrations, restore a business database or discard historical work.

Use the same branch and checkout, retaining rejected checkpoint `8a53e4a6` as
ancestry, the separate ticket fix/release refs, stashes and recovery checkout.
Make one additive scoped restoration commit after local acceptance. The preview
uses synthetic data only; preserve its existing loans/media and identify any
retained records that arose during the rejected experiment. No new runtime
image, push, PR, hosted CI, merge or production change is selected here.

Verify production parity for restored financial writers and contracts, then test
SIMPLE/EXTENDED entry, paper entry/preparations, approval, disbursal, reversal,
renewal, permissions/RLS, retry/rollback, documents and exact recovery. Exercise
retained LTV/formatting/printing and setup/payment fixes. These local checks do not
replace final-revision release checks after a later publication is selected.

Discuss architectural complexity only after restoring a trustworthy baseline.
Separate necessary financial/historical evidence from duplicated orchestration
and optional presentation. A fresh implementation would still need imports,
corrections, permissions and historical readers; do not create a second lending
engine under the banner of simplification. Future batches must name a concrete
operator problem or redundant responsibility and remove the replaced path.
