# Ordered delivery roadmap

Work through P5, with one bounded vertical slice active at a time. STATUS records
real progress; do not pre-check planned gates or promise dates before measurement.

| Phase | Deliverable | Exit gate |
|---|---|---|
| P0 | Stable pinned toolchain, native shell, Room persistence, exact pure calculator | SET-01/02, FIN-01; build/test/start documented |
| P1 | Borrower, draft/review, payout, ticket, full settlement, deferred/combined return | DRA/ORI/CLO/PER/ISO; complete persisted offline demo |
| P2 | Partial servicing, statement, eligible correction, retry/process/concurrency recovery | PAY/COR/TXN/REC; no duplicate financial/custody effects |
| P3 | Today, filters/queues, borrower history, local operator attribution and cash/export | OPS; practical offline operation |
| P4 | Dated appraisals, exposure/DPD/LTV, freshness/totals, follow-up | RSK/WRK; explainable offline monitoring |
| P5 | Accessibility/device review, backup/restore, user/dev docs and review build | BAK/UX/DOC/PKG; reproducible APK and handover |

## P0

Create one app module, Material theme/navigation, manual app container, pure Kotlin
domain/calculation package, Room/DAO/repository foundation, injected Clock and JSON
fixture adapters. Seed a labelled synthetic business/operator on explicit request.
Test separate business ownership. Persist a small shell record across app restart.
Do not begin networking, synchronization, multiple Gradle modules or provider setup.

## P1

Borrower search/add -> draft/item entry -> review -> transactional payout and
numbering -> detail/ticket -> quote -> settlement-only -> later return -> combined
settlement/return. Persist exact command UUID/input/outcome and review revision.
Add validation/stale/recovery states alongside happy paths. Verify airplane mode,
recreation and persisted receipts before claiming the demo works.

## P2

Partial receipts and oldest-interest/principal allocation, statement, supported
mistaken-record compensation and dependency checks. Inject transaction failure.
Test double taps, same command after process recreation and two competing commands.
An in-memory mutex or disabled button cannot provide the entire guarantee.

## P3

Today/Loans/Borrowers search, due/overdue/pending-return queues, known borrower
exposure and daily actual cash export. Keep local operator labels visible and
honest; do not add fake server permissions. Explicit business ID remains checked.
Use Storage Access Framework for user-selected scoped exports.

## P4

Versioned manual appraisals, exact exposure/DPD/LTV and missing-evidence reasons.
Observe relevant Room inputs and date changes; mark stale immediately when needed.
Add explicit Refresh. On app foreground/business-date change re-evaluate freshness.
No WorkManager is needed unless a selected real background task requires it.
Device sleep/clock means no guaranteed continuous monitoring; disclose this.

## P5

Complete synthetic device demo, USER_GUIDE and screenshots; validate large text,
rotation/back/process death, error/empty/risk states, airplane mode and restart.
Rehearse versioned backup and restore into an empty separate test installation/
isolated database. Build debug APK, checksum and source/test report. Update fresh
developer setup. No Play release, real-data acceptance or cross-device syncing.
