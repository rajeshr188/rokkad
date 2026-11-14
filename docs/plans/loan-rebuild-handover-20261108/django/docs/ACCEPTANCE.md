# Acceptance scenarios

Turn these into meaningful automated checks and a short manual demonstration.
JSON examples are required but do not replace adversarial and persistence tests.

| ID | Gate | Required proof |
|---|---|---|
| SET-01 | P0 | Fresh setup reaches persistent shell using repository instructions |
| SET-02 | P0 | Pinned toolchain/dependencies; no real provider/customer data needed |
| FIN-01 | P0 | All calculation/DPD/risk vectors in fixtures/loan-examples.json pass exactly |
| DRA-01 | P1 | Incomplete draft reopens; edits invalidate previous review |
| ORI-01 | P1 | Payout freezes terms, creates one number/debt and held-item evidence |
| ORI-02 | P1 | Exact command retry returns original; changed payload conflicts |
| ORI-03 | P1 | Stale/foreign/incomplete confirmation writes no financial effect |
| CLO-01 | P1 | Full settlement recognizes required daily charges once and collects exact cash |
| CLO-02 | P1 | Settlement-only leaves held items; later return records no second collection |
| CLO-03 | P1 | Combined settlement/return produces distinct facts and CLOSED |
| PER-01 | P1 | Restart preserves events, receipts, drafts and deduplication outcomes |
| ISO-01 | P1 | Unset/foreign business context and foreign child ownership fail closed |
| PAY-01 | P2 | Partial/interest-only payments allocate and change later interest correctly |
| PAY-02 | P2 | Negative/zero/overpaid/future/unsupported earlier-date commands fail safely |
| COR-01 | P2 | Latest eligible mistaken receipt compensation preserves originals/restores position |
| COR-02 | P2 | Later dependency, actual money or actual return blocks unsupported reversal |
| TXN-01 | P2 | Failure between charges/payment/allocation/revision rolls everything back |
| TXN-02 | P2 | Concurrent/double commands cannot over-collect, duplicate payout/number/return |
| REC-01 | P2 | Unknown result recovers the persisted original command outcome |
| OPS-01 | P3 | Search/history/queues derive from actual persisted records |
| OPS-02 | P3 | Cash reports exclude forecasts, noncash charges and nonexistent-cash corrections |
| OPS-03 | P3 | Platform-specific authority/attribution is implemented honestly |
| RSK-01 | P4 | Exposure/LTV/headroom/shortfall and equality follow exact contract |
| RSK-02 | P4 | Stale/missing/future appraisal gives explicit incomplete/unknown coverage |
| RSK-03 | P4 | Changed source/date invalidates assessment; errors never cure known issues |
| RSK-04 | P4 | Bullet DPD follows maturity, never inferred monthly arrears |
| RSK-05 | P4 | Portfolio discloses subsets and sums per-loan shortfalls |
| WRK-01 | P4 | Follow-up owner/date/outcome persists without changing financial facts |
| BAK-01 | P5 | Isolated empty-target restore reconciles identity, money, events and attachments |
| BAK-02 | P5 | Corrupt/incomplete restore rejects atomically without damaging source/target |
| UX-01 | P5 | Narrow/wide/large-text, keyboard and error/empty/unknown journeys reviewed |
| DOC-01 | P5 | A new developer can setup/test/demo/resume using repository documents |
| PKG-01 | P5 | Review artifact, source identity, exact checks and limitations supplied |

## Five-minute demonstration

Use separately named synthetic scenarios and a controlled demo clock, not edited
completed history. Borrower Demo Borrower 01; two gold items; appraisal total
12,500 INR; principal 10,000; fictional annual fraction 0.365; disbursal 2026-11-01;
maturity 2026-12-01.

P1: save/reopen draft, confirm payout, repeat original submission, verify one number.
At maturity collect 10,300; defer return; restart; then return with zero extra cash.
P2 separate scenario: on 2026-11-11 collect 1,100 = 100 interest + 1,000 principal;
settle remaining 9,180 on maturity.
P4 before repayments: exposure 10,300, LTV 82.40% against 12,500; reference 80%;
headroom -300, shortfall 0. Then age appraisal past validity: unknown, not zero/safe.
Reappraise, refresh, assign follow-up and show source dates.

## Further boundaries

Same-day zero interest; leap day; indivisible daily rounding; zero rate; oldest
unpaid interest; exact maturity/next day; timezone rollover; changed defaults after
payout; stale review; latest correction/later dependency; foreign child references;
large supported amounts; long names; process failure and duplicate submission.

Test exact amounts, event counts and unchanged originals, not just response success.
Use real database rollback/isolation tests; UI mocks do not prove atomic persistence.
Platform-specific tests and trust limits are defined in ARCHITECTURE.
