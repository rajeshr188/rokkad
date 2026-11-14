# Django architecture and boundaries

Selected direction: one Django deployment, PostgreSQL and server-rendered responsive
pages. A small progressive-enhancement layer is optional after plain forms work.
Django admin is an operator/developer aid, not the lending product UI. No API is
needed for independent Android.

## Suggested project layout

~~~text
config/settings/{base,local,migration,test}.py
apps/identity/       # Django user and authentication
apps/businesses/     # workspace, membership/grants, explicit context
apps/loans/
  models/           # split only when useful; normal Django persistence
  calculations/     # pure exact interest/allocations/exposure/risk inputs
  services/         # transactional business commands
  selectors/        # scoped financial and presentation reads
  forms.py, urls.py, views/
  tests/
templates/          # common shell and loan journeys
static/             # local CSS/JS
fixtures/           # normative synthetic examples
scripts/dev.py
docs/
~~~

Do not create a separate app for each model. Borrowers and manual appraisals may
remain within Loans until a real reuse boundary exists. Prefer concrete functions;
a repository abstraction around Django ORM is unnecessary.

## Domain data and command flow

Core persisted records: Business, Membership/action grants, Borrower, Loan,
CollateralItem, frozen ContractSnapshot, CommandResult, LoanEvent, DailyInterestCharge,
Receipt/Allocation, CustodyEvent, IssuedDocument. P4 adds AppraisalVersion,
RiskSnapshot and FollowUpTask. Stable identities/explicit FKs are primary; do not
hide all relationships in opaque JSON. Freeze calculation inputs as evidence
alongside normalized financial rows. Add tables when their milestone needs them.

Form/view -> authorized service -> transaction + scope + loan/sequence locks ->
validated writes -> immutable evidence/result -> redirect to committed detail.
Selectors/calculators never post. Templates format already-calculated values.
Reuse calculation/service paths for all UI/management entry points.

transaction.atomic and select_for_update protect command execution; database
uniqueness protects business number, command identity and effective charge/day.
Lock ordering must be consistent. Match input fingerprint before treating a retry
as success. Add revision checks for edits/reviews and restore original outcomes.
Financial evidence write guards should reject UPDATE/DELETE under runtime role,
with explicit insert-only compensation paths. Document guarded table coverage.

See Django's [transaction semantics](https://docs.djangoproject.com/en/5.2/topics/db/transactions/).
File storage is not part of the DB transaction: issue from committed immutable
source, record stable content hash, and use a recoverable pending/failed issue
state if generation fails. Never fail a completed receipt into another collection.

## Authorization and tenant isolation

Django session authentication and CSRF-protected POSTs. Use explicit /w/<slug>/
business routes. Validate membership/action grant, establish matching request and
transaction-local PostgreSQL workspace context, then execute scoped operations.
A preference/default business is navigation only. Login does not imply membership.

Use forced PostgreSQL RLS for every directly owned business table, including
commands/events/reports/documents; runtime role is neither table owner nor
BYPASSRLS. Include ownership registry and adversarial unset/foreign read/write
tests, foreign child references, scope reset and exception cleanup. Global identity
tables are separately classified. Keep owner migration and restricted runtime
credentials/settings separate. Bootstrap and restricted-role CI must both work.

Start with seeded owner/operator/viewer grants and action checks for view, draft,
payout, collection, return, correction, appraisal, follow-up and export. No direct
role-name checks inside templates or financial logic. Show current account/business.
No social login, invitations, billing, entitlements or platform console in MVP.

## Documents and data

Render a frozen ticket/receipt projection with stable identity/content hash. P1
may use a saved standalone HTML print copy; mark browser print as a copy and do
not claim printer/PDF acceptance. Later PDF is optional. Reprinting reads the
issued bytes, never today's borrower/terms. Protect downloads by scope/authority.

Photos are deferred. If added, use private storage and include them in recovery;
never a public static/media directory. Escape text, protect CSV spreadsheet users,
bound pagination and validated filters. No logs of credentials/customer dumps.

## Testing and operations

Pure Decimal/rational tests consume all examples. Service/database tests prove
allocations, immutable evidence, date boundaries, rollback, concurrency and RLS
under restricted credentials. Browser tests cover one complete loan, stale review,
double confirmation and pending return. Check selectors issue no writes.

P4 refresh command requires explicit business IDs, bounded batches and restricted
role. Recheck revision/date at persistence. GET does not launch refresh.
Do not introduce distributed scheduling until measured constraints demand it.

P5 backup includes database and private issued files, manifests/checksums and
version/toolchain. Restore to isolated empty local DB/storage; verify event identity,
totals, deduplication and document hashes before claiming recovery.
