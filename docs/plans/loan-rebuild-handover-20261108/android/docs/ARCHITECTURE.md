# Standalone Android architecture

Independent local application. Room owns the durable book; there is no Django/API,
Firebase, WebView, Retrofit, cloud login, remote sync or network fallback.

## Structure

~~~text
app/src/main/java/com/rokkad/prototype/loans/
  app/                  # activity, navigation, AppContainer, injected clock
  domain/
    model/              # exact money/rate/date/result types
    calculation/        # pure Kotlin rules and input/output
    command/            # payout, collection, return, correction orchestration
  data/local/           # Room database, entities, DAOs, migrations
  data/repository/      # scoped reads + transactional command persistence
  feature/{today,borrowers,loans,servicing,risk,settings}/
                        # screens, ViewModels, UiState
  ui/theme/             # Material tokens and a few reusable components
app/src/test/           # pure Kotlin/fixture checks
app/src/androidTest/    # Room, migration, transaction and Compose/device tests
app/schemas/
fixtures/
docs/
~~~

One Gradle module initially. Package boundaries are sufficient. Add a separate
domain module only if an actual platform-free test/build need justifies it. No
generic BaseRepository/BaseUseCase hierarchy or dependency injection framework
required; constructor injection and one small AppContainer are adequate.

Compose -> ViewModel action/state -> command/repository -> Room transaction.
Room Flow -> repository -> StateFlow UiState -> lifecycle-aware Compose collection.
No DAO/database calls or financial arithmetic in composables. ViewModel formats
state/orchestrates interaction, not financial truth. Pure calculation code must
not import Android, Compose, Room or a system clock.

The [official architecture recommendations](https://developer.android.com/topic/architecture/recommendations)
support UI/data separation, repositories and unidirectional state. A domain package
here exists because reusable financial rules have concrete complexity.

## Exact persistence and transaction rules

Persist amounts as integer paise in Long with enforced safe bounds; calculations
use BigDecimal or exact integer/rational operations, never Double. Decimal rate
strings/scaled integers preserve up to 8 decimal places. Dates are ISO LocalDate,
recording timestamps UTC instants. Weight/purity representation is exact and
validated. Currency conversion/localized display cannot affect persisted values.

Room entities correspond to business, local operator, borrower, loan, item,
contract snapshot, command outcome, event, daily charge, allocation, custody and
issued copy; add appraisal/risk/task entities in P4. Explicit FKs and business ID
protect relations. Separate persistence entities from immutable calculation inputs.

A database transaction owns command validation, charge finalization, receipt,
allocation, custody/revision changes and result. Use unique command IDs/fingerprints,
official number constraints, explicit expected-revision compare/update and
consistent ordering. SQLite write serialization plus constraints/revision checks
provides the persistent guarantee; an in-memory Mutex alone cannot survive death.

Completed evidence DAOs expose insert/read only; use SQLite triggers where feasible
to reject UPDATE/DELETE of immutable tables. Explicit compensation inserts remain
allowed. Test rollback with real Room DB. Preserve originals/links and avoid cascade
delete of loan evidence. No destructive migrations; export schemas and test upgrade.

## Lifecycle and command recovery

Persist draft edits. SavedStateHandle can retain screen references/input recovery,
but it is not the financial book. Save the command UUID before dispatch in durable
pending-command state; include it and its canonical facts in the command/outcome
transaction. After process death, reconcile that same command: completed -> show
receipt; still pending -> safely execute/recover with the same identity. Never
silently create another collection UUID after ambiguous success.

State changes/review revisions survive rotation and navigation. An active command
does not depend on a composable being visible. Do not show success before commit.
Duplicate actions, delayed callbacks and two coroutine submissions require tests.

## Ownership and trust

One local business/operator suffices for ordinary UI; all records/queries/commands
carry explicit business ID. Test a second scope, foreign child references and wrong/
missing context. Room foreign keys alone do not check matching business ownership;
use explicit validation and suitable composite constraints/triggers.

No remote user authentication exists. A local operator label, device lock or optional
PIN is not server-enforced membership/permission. Do not display fake secure team
roles. App-private storage protects against ordinary other-app access, not rooted
device/backup tampering. No SQLite RLS equivalent is claimed. Real-data encryption,
key recovery, authentication/audit and retention are separately selected future work.

Keep Android manifest permissions minimal; no Internet permission is needed.
Exclude automatic cloud backup/data extraction. Do not request contacts/storage/
camera permissions for deferred features. Future camera uses platform picker/
scoped capture; do not add it preemptively.

## Documents, risk and recovery

P1 saves frozen ticket/receipt payload and stable printable/shareable copy/hash
(e.g. PDF using platform APIs). Reprints/share use issued bytes via scoped
FileProvider grants, never today's mutable data or file:// URLs. A generation
failure retries document issue, not the already completed collection. No printer
compatibility or signature capture is asserted.

P4 refresh reads canonical facts, writes only projections, records revision/date/
evidence and rejects changed inputs. Foreground/date change invalidates old
assessments. App sleep/clock changes prevent guaranteed continuous monitoring.
No background scheduler or WorkManager unless a needed task is selected.

P5 export uses Storage Access Framework to an explicit user-selected destination.
Prefer a documented versioned logical bundle over copying a live SQLite file and
losing WAL data. Include all canonical identities, command outcomes, issued files
and checksums. Validate into a separate temporary DB/files directory, verify full
integrity then admit into an empty book atomically. Never merge or silently replace
an existing book. Restore corruption must leave the original intact. Cloud sync
and safe multi-device concurrent operation are out of scope.
