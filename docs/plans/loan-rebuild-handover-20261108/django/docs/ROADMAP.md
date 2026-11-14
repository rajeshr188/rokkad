# Ordered delivery roadmap

Status is tracked in STATUS; check a gate only with evidence. Local development
through P5 is requested. Each phase is a small runnable increment; keep WIP narrow.
No estimated dates until actual throughput is known.

| Phase | Deliverable | Exit gate |
|---|---|---|
| P0 | Fresh setup, Django shell, DB roles/RLS foundation, synthetic seed, exact pure calculator | SET-01/02, FIN-01; documented startup and tests work |
| P1 | Borrower, draft/review, atomic payout, ticket, full settlement, defer/complete return | DRA/ORI/CLO/PER/ISO IDs; real persisted end-to-end narrow demo |
| P2 | Partial collections, allocations, statement, eligible compensations, recovery/concurrency | PAY/COR/TXN/REC IDs; no source evidence edits or duplicate effects |
| P3 | Today/loans/borrowers, search/queues, basic staff grants, daily cash/export | OPS IDs; operator can explain book and actual day's movements |
| P4 | Appraisals, maturity exposure/DPD/LTV, invalidation, truthful totals, follow-up | RSK/WRK IDs; reasoned financial/evidence warnings |
| P5 | Responsive/accessibility review, recovery, docs, portable review build | BAK/UX/DOC/PKG IDs; fresh developer can run/review/resume |

## P0: minimum architecture that earns its place

Create settings (base/local/migration/test), business/identity/loans apps, clock,
exact calculator and fixtures test adapters. Set up owner/runtime roles and forced
RLS using migration/owner bootstrap, not web startup. Supply scripts/dev.py tasks,
requirements locks and initial navigation. Seed two synthetic businesses and users
for isolation tests. Do not build empty future modules, an API or elaborate admin.

## P1: finish one loan

Deliver in order: borrower search/add; editable draft/item capture; review; one
payout service with locked numbering/deduplication; loan detail/ticket; quote;
settlement-only; later return; combined settlement/return; persisted receipts.
Include failed/stale review and retry recovery paths now. P1 demonstration must
not require direct SQL or admin edits.

## P2: servicing completeness

Use one collection command with explicit allocations. Add statement and correction
review, dependency checks and evidence compensation. Exercise concurrent commands,
rollback injection and lost responses. Preserve continuous custody on payout
correction. Restrict unsupported dates/corrections visibly.

## P3: operations

Add role-granted actions (owner/operator/viewer), due/overdue/pending-return queues,
filters, borrower exposure and recorded daily cash register. No subscriptions or
role-management product expansion. Export a scoped CSV report with amount/date
meanings. Formula-like text cells must be safe in spreadsheet consumers.

## P4: risk

Manual versioned appraisals first. Implement exact exposure/DPD/valuation readers,
saved assessments with revision/date freshness and follow-up tasks. Web GET reads
never refresh/post. Add explicit Refresh and bounded management command for selected
businesses. Avoid Celery/Redis until a measured need. Explain unknown subsets.

## P5: demonstrable prototype

Complete synthetic demonstration and USER_GUIDE. Verify clean setup, migrations,
restricted role, visual flows, backup/restore to an empty isolated database/media
root and copied issued documents. Package source/recovery instructions, commit
identity and test evidence. Document all real-use gates. No public deployment.

At each phase reserve a small UI/docs completion pass before expanding scope.
P1 is a useful demo, not a claim that P2-P5 have been completed.
