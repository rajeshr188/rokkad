---
status: in-progress
owner: loans
updated: 2026-10-21
tags: [loans, closing, custody, production]
---

# Closing picker, completed-entry defaults and historical handover

The owner requests saved loan amounts in the active-loan closing picker,
loan-number-only search, confirmed collection/return as the initial completed
settlement choice, and production correction of earlier releases that represented
actual collateral handover. Work is isolated on
`work/closing-handover-20261021` from maintained main `5b9d5ac6`. The separate
unreleased performance commit, printing PR and dirty root privacy work are retained.

## Application changes

The existing authorized/RLS-scoped picker still selects only ACTIVE loans with
outstanding collateral, retains pagination and selection caps, and matches only
the loan number. Borrower, saved agreement principal and licence/series context
are display information. Amount is labelled Loan amount, not settlement due;
missing original principal is explicitly unrecorded. Selected options retain the
amount after review/errors. The ordinary presentation formatter supplies Indian
digit grouping; no balance or settlement calculation is added to search.

New completed-settlement row reviews and the compatible individual form default
to RETURNED. Existing supplied PAPER_SETTLEMENT input is preserved. Suggested
payer/recipient names and initial choices still require source checking and the
existing explicit final confirmation. Permissions, dates, signed quotes, historical
contract calculation, concessions, retries and cash/custody writers are unchanged.

## Production inventory and scoped proposal

A separate exact-deployed-image process uses the restricted runtime role and a
repeatable-read READ ONLY transaction. It returns only aggregate counts/status
flags. Its cutoff is **2026-10-21 14:20:46.231749 UTC**. The app image is the existing
`c1ae606e` release, unchanged by this diagnostic.

| Workspace | Unconfirmed releases | Collateral items |
| --- | --- | --- |
| JCL | 167 | 169 |
| JSK | 59 | 59 |
| Lakshmi | 439 | 439 |
| Total | 665 | 667 |

All target items remain PAPER_CLOSED, with no storage location and no existing
handover confirmation. Imported closed positions already assert
RETURNED_TO_BORROWER and require no change. Ordinary already-returned releases
are excluded. The read-only proposal applies existing review/chronology/permission
checks to all 665 targets, with no blocked rows.

The private server-only plan binds exact IDs, source fingerprints, custody review,
actual/current corrected release date and deterministic retry keys. No borrower
or contact data or individual amounts are downloaded. Its SHA-256 is
`c621917e6c3b8b37a6243db01fd7bd3bcfaf950391f8ac24ac4909c03fa5a56b`.

The owner confirmed using each release's current recorded settlement day as its
handover day, with a missing recipient kept explicitly unknown:
`Not recorded (owner confirms handover)`, with the owner's instruction retained
as the supporting reference. No borrower name is invented as historical recipient.

Use the existing `preview_paper_handover` / `confirm_paper_handover` service under
the existing authorized platform operator. Append custody events and confirmation
logs; do not update original release documents, return timestamps, batch lines or
financial events, and do not manufacture a receipt or change cash evidence basis.
Recheck signed source facts and immutable financial hashes under locks, verify
idempotency, and keep existing encrypted pre/post backup policy. Conflicting
custody, reversed/multiple releases or changed source facts must stop the scoped
operation rather than bypass guards.

No permanent repair framework, financial model, table or migration is added for
this one-time correction. Private operator scripts/evidence stay under ignored
`.tmp/closing-handover-20261021` and the matching private server directory.

## Verification

All 106 closing, current/bulk release, paper-settlement, unknown-recipient handover,
recorded-fact and recovery regressions passed. The handover test verifies that
explicit missing recipient text does not assert cash, rewrite financial evidence
or invent a return time. Changed-file Black, maintained-source Ruff, both changed
JavaScript syntax checks and current documentation links passed. Authenticated
fictional desktop/mobile browser checks verified searching, displayed/retained
principal and the RETURNED default without confirming any settlement.

The pre-correction encrypted backup initially stopped at its existing 5 GiB
free-space guard (approximately 110 MiB short), before correction writes. With
explicit owner approval, 15 individually checked unused September rehearsal /
25 September candidate Docker images were removed. All container references and
current configuration references were excluded; current and rollback images,
encrypted recovery archives, files, databases and backups were preserved. Free
space increased from 5,257,535,488 to 10,049,171,456 bytes. The existing encrypted
backup then passed remote-download/recovery and retention checks. Its snapshot
SHA-256 is `a410440de1570f389dedb5dee452f2cad05556f555b5bbb8aba3b9238c070676`.

The exact scoped correction committed in one outer transaction across sequential
explicit Workspace/RLS contexts. Existing preview services locked and rechecked
every loan before any write. Source fingerprints, collateral descriptions and
original custody/storage/change-log rows were checked after each confirmation;
only custody state/updated timestamp, 667 appended custody events and 665 appended
confirmation logs changed. All 665 same-request retries returned the original
confirmation without another event. A separate restricted READ ONLY runtime
verified all dates, explicitly unknown recipients, returned custody, original
financial hashes and unchanged original PAPER_SETTLEMENT cash basis.

Server-private `applied-summary.json`, `verified-summary.json`, `cleanup-summary.json`
and backup proofs retain aggregate evidence beside the private ID/hash plan.
The post-correction encrypted backup passed remote recovery and retention checks;
its snapshot SHA-256 is
`ed1787f0f52af9e62db2075b99fd4b88d1933ad7c56cb4438a5c68696f9bb68e`.
A final all-workspace read-only check covered all 833 original unreversed closed
releases (JCL 231, JSK 163, Lakshmi 439), with zero collateral items still held
against those releases. The application image remains `c1ae606e`; the form changes
are committed locally on `work/closing-handover-20261021`, pending deployment.
