---
status: active
owner: project
updated: 2026-12-23
tags: [loans, phase-1a]
---

# Integration and release gates

> Earlier candidate evidence. For the current interest decision, measurements and release conditions see [final acceptance v2](11-final-acceptance.md).

**Local review only.** The integration branch is `work/phase-1a-product-refinement`. The handover README records the exact packaged commit. The audit branch `docs/phase-1a-owner-audit` points to f59275b4657dbb32123955ef8d3bd7b9be6d5197. It documents df62c73f01df96301a33744e7c096da2d2a30b70. At kickoff, main and the remote main matched 9edc7273. This comparison is historical. Verify current refs before integration.

## Run locally

1. Check out the packaged revision in the development repository. The review ZIP intentionally contains no application. Use the repository README host setup, Python 3.14, pinned tools and a fresh isolated local PostgreSQL database. Configure a migration owner and a separate restricted runtime. Do not point either at a real shop.
2. From the project root with the local environment activated, run the following commands. Use the owner only for migration. Web and worker settings must use the restricted role.

```powershell
python manage.py migrate --settings django_project.settings.migration
python manage.py check --settings django_project.settings.dev
python manage.py runserver 127.0.0.1:8000 --settings django_project.settings.dev
```

3. Open [local Rokkad](http://127.0.0.1:8000/). This is a start address, not a hosted demo. The temporary browser servers use random ports and stop after testing. Sign in with a local training owner and open a fictional workspace. Use local current-state lending and Business Data feature settings. Run the local copy worker for queued jobs. Do not send real notifications.
4. Use the [acceptance checklist](08-owner-acceptance-checklist.md). For automated checks use Django test settings with isolated databases. No test credentials ship in this archive.

## Review sequence

- Compare main, both shared-vault commits e693eb2d and df62c73f, then the changes after f59275b4. Review as a dependency chain. Omitting shared-vault identity or signatures invalidates the recovery assumptions. Review migrations 0141 and 0142, runtime grants, forced isolation and count triggers together. The refinement adds no migration.
- Require exact-revision project checks on a proposed PR to main. Repeat migrations on a fresh database and a restored staging clone. Include restricted-role reads and writes, workspace boundaries, duplicate and late requests, signed reports, owner copy and browser acceptance. Keep local evidence separate from remote CI.
- Refresh derived monitoring assessments for the new V14 signature before trusting coverage. Inspect active, excluded, paid and unassessed totals. Reconcile to the same date, licence and series.
- Treat an unavailable original key, unsigned historical completion or unfinished shared count as a recovery blocker. Preserve originals and key history. Rehearse restoration of earlier copies before relying on portability. Never fabricate a signature to bypass a guard.
- Rehearse target-size staging under the intended PostgreSQL and single-worker configuration. Include a large export overlapping a lookup. Record peak process and database memory, queue delay, timeouts and restart recovery. Reject deployment on memory pressure, unreconciled records or an unavailable return workflow.
- Obtain separate owner decisions for contractual conventions, shop acceptance and production release. No merge or deployment is implied.

## Rollback and compatibility

Preserve a tested database and private-media recovery point plus the previous image and configuration. Before writes, revert to a compatible image only after verifying schema, evidence and worker compatibility. After writes, suspend affected operations and reconcile new receipts, numbers, releases, verification events and queued work. Prefer a forward repair. Never roll back the database over later customer transactions. Restore to an isolated target first and compare source evidence. Do not downgrade count migrations or delete signed history as routine rollback.

Keep Phase 1B jewellery changes on their own branch. Compare migration heads, collateral custody states, numbering, permissions, import and valuation consumers before combining. Keep pawn custody, loan debt and jewellery stock distinct. Retest shared navigation, reports and workspace ownership after integration. No jewellery schema, posting engine or new accounting policy was introduced.
