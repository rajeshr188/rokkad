---
status: audit
owner: project
updated: 2026-11-14
tags: [architecture, portability, maintenance, audit]
---

# Data portability redundancy audit

## Generic model pipeline retirement selected (14 November)

The owner reports no known generic Data tools use and selects the supported
workflows. The [retirement decision](../adr/2026-11-14-retire-generic-model-data-tools.md)
removes dynamic resources, model choices and direct import/export, covering old
aliases with explicit retirement responses. Party exports and reviewed transfers
remain. Read Status for local checks, exact PR acceptance and integration state;
the original findings below describe the pre-retirement source. Historical forms
links name its preserved committed revision.

## Subsequent test-maintenance checkpoint (14 November)

Fixture-only extraction for the four identified subclasses is implemented and
verified locally on `work/ci-fixture-deduplication-20261114`. All 77 repeated cases
map to retained parent scenarios; all nine child-specific cases remain. A new fast
discovery guard gives a net change from 747 to 671 portability cases. Loans retains
all 3,205 current identities and passes complete shard-assignment verification.
The [delivery checkpoint](../implementation/project-simplification-assessment-20261113.md#ci-fixture-extraction-checkpoint-14-november)
records the 104 after-change tests, measured local comparison and limitations; the
[identity map](../implementation/ci-fixture-scenario-map-20261114.json) preserves
case-level evidence. The other 78 inheritance candidates are untouched. Generic
Data tools/customer-surface simplification remains unimplemented. No runtime,
workflow, hosted CI or production change is part of this local delivery.

## Recommendation

Freeze discretionary portability expansion. First retire the generic model-data
surface from customer use and make existing reviewed workflows easy to find.
Then remove demonstrated repeated test execution through fixture extraction.
Do not rewrite the financial import engine, merge staging tables, remove old wire
formats or delete migration/recovery evidence.

The owner selects stopping expansion and simplifying presentation/maintenance on
7 November. This audit completes that investigation; the implementation slices
below are recommendations, not completed changes. Compatibility fixes required
to preserve existing financial evidence remain necessary under the scope freeze.

## Scope and evidence

Reviewed root main `f5c09a1b6a77ad0377e76040d0185ae03d9082b0`, its portability
application, adjacent generic import/export, routes/navigation/templates, relevant
Loans export/restore/setup/recovery services, storage consumers, tests and current
delivery records. Existing unrelated local documentation edits are preserved.
The [current status](../STATUS.md) owns production release identity.

The portability app alone contains 56 non-command/non-test/non-migration Python
files (8,701 lines), 13 management-package files (741 lines), 35 migration-package
files (2,080 lines), 47 test-package files (10,087 lines), and 20 templates. Counts
include package initializers; there are 34 numbered migrations. Adjacent Loans,
Party, generic tools and contract files are additional. Size establishes
maintenance scope, not how much is unnecessary.

Static parsing found 536 defined `test_` methods, no exact duplicate top-level
application function bodies of at least eight lines, and no exact duplicate
test-method bodies in the portability test package. These deliberately narrow
checks do not rule out similar logic, inherited tests or semantic duplication.

Correct package discovery with explicit repository top level finds **747 unique
test cases**, without import failures. Database connections and socket connections
were blocked during discovery. No tests, test setup, migrations, application writes,
provider calls or production operations were executed. These are discovery/static
findings, not passing regression-suite or performance evidence.

Local source-only receipts are under ignored `.tmp/portability-audit-20261107/`:
`inventory.json`, `test-body-clones.json`, `discovery.json`, and `discover.py`.
An initial discovery without explicit top level failed relative imports; only the
corrected explicit-top-level result is evidence of complete discovery.

## Findings in priority order

### 1. Generic model tools compete with reviewed exchange — high priority

Settings links **Data tools** to the generic importer. It lists Party, Rates and
Notify v2 models and immediately calls a ModelResource import inside a transaction.
Loans imports are explicitly rejected, including forged selections; that existing
boundary must be retained. The import checks action grants, explicit Workspace
context and ACTIVE lifecycle. Generic export separately checks legacy role names
and dynamically falls back to a resource containing model fields.

This is a second customer-facing import/export mechanism with different contracts
and permission behavior, rather than another adapter to reviewed portability.
The export inventory includes Notify v2's integration model, which declares
credential ciphertext fields, and that app has no dedicated export resource.
The fallback therefore has no deliberate field allowlist for those columns.
This is a source-level export-boundary concern; no real export, plaintext-secret
disclosure or cross-Workspace exploit was attempted or demonstrated.

Evidence: [settings navigation](../../templates/components/navigation/workspace_settings_sidebar.html),
[generic forms](https://github.com/rajeshr188/rokkad/blob/46b184c5aa6fb856243da5dd50fc9237181e67bb/apps/tenant_apps/utils/importing/forms.py),
[generic views](../../apps/tenant_apps/utils/importing/views.py),
[slug adapters](../../apps/orgs/web/slug_routes.py),
[generic URL aliases](../../apps/tenant_apps/utils/importing/urls.py),
[current boundary tests](../../apps/tenant_apps/utils/importing/tests.py), and
[Notify model definitions](../../apps/tenant_apps/notify_v2/models.py).

Recommendation: replace the generic customer entry with a small task chooser for
existing reviewed workflows. Retire generic model writes and arbitrary model
downloads at every slug/domain/direct alias, not merely hide the menu. Old GET
bookmarks should explain or lead to the supported route; old POSTs must reject
before parsing and must never be automatically replayed elsewhere. Before retiring
an operation, check for an actual operator dependency; any retained need requires
a specific reviewed allowlist, not another generic framework. Historical permission
to leave the tools in place does not prove they are a good long-term surface.

Keep ordinary Party list/report exports. `PartyResource` is also used by
[Party views](../../apps/tenant_apps/party/views.py); retiring generic tools does
not justify deleting that resource, django-import-export or tablib.

### 2. Published guidance has drifted — high priority, low implementation risk

| Surface | Current source finding | Required simplification |
| --- | --- | --- |
| [Capability catalog](../../apps/tenant_apps/data_portability/capabilities.py) | Says servicing bundles 1–5 and business packages 1–3; code supports 1–10 and 1–5 | Correct supported ranges; distinguish import acceptance from the profile selected for an export |
| [Setup checklist](../../templates/company/workspace_setup.html) | Describes only unchanged-principal bullet loans | Describe the existing active-checkpoint and closed-register options; do not broaden their calculation contracts |
| [Register upload](../../templates/data_portability/guided_upload.html) | Calls the unified Rokkad file uploader “Complete-history imports” | Use “Restore Rokkad loan records” consistently |
| [History review](../../templates/data_portability/loan_history_review.html) | Labels `export_loan_data` “Export canonical JSONL” | Use “Export loan records”; actual evidence may select ZIP |
| [Loan upload guidance](../../templates/data_portability/loan_history_upload.html) | Says a complete Workspace package is unavailable while listing the supported operator package | Explain that bounded operator-assisted business restoration exists and universal self-service Workspace cloning is unfinished |

The executable authorities are [servicing profiles](../../apps/tenant_apps/loans/services/servicing_bundle_contract.py),
[business profiles](../../apps/tenant_apps/data_portability/business_package.py),
and [export selection](../../apps/tenant_apps/loans/services/opening_export.py).
Retain one small presentation catalog; do not build a configurable profile registry.
A focused catalog consistency check can catch range drift without treating all
profile coverage as interchangeable.

Keep one current overview in [the existing portability architecture page](data-portability.md),
with links to operator procedures and immutable published contracts. Dated audits
and release notes remain evidence; add current pointers instead of rewriting their
historical conclusions or adding another competing operator guide.

### 3. Party bundle upload takes an unnecessary intermediate step — medium priority

[Upload](../../apps/tenant_apps/data_portability/views.py) already creates a saved
`ImportBundle`, but redirects to the upload screen with a signed receipt query.
The user then clicks through to the saved review. That saved review already checks
current access, regenerates its receipt and supports combined atomic confirmation.

Recommendation: new uploads should go directly to the existing saved review URL.
Keep the older receipt route usable for existing links and tests. Offer combined
review as the default and individual profile review as an explicit advanced option;
do not remove the individual import services used by other callers.

Evidence: [bundle history](../../apps/tenant_apps/data_portability/bundle_history.py),
[upload template](../../templates/data_portability/upload.html), and
[saved-history tests](../../apps/tenant_apps/data_portability/tests/test_bundle_history.py).

### 4. Test inheritance causes measurable repeated discovery — medium priority

Four subclasses inherit all their parent's tests just to reuse fixtures/helpers.
They have no class decorators or non-test method overrides. Discovery verifies
that all 77 inherited cases have the same setup/teardown as their defining parent
and that each original parent test is already present separately in the suite.

| Subclass | Repeated inherited cases |
| --- | ---: |
| [DelegatedHistoryTests](../../apps/tenant_apps/data_portability/tests/test_delegated_loan_preparation.py) | 19 |
| DelegatedLegacyTests in the same module | 20 |
| [BusinessPackageCommandTests](../../apps/tenant_apps/data_portability/tests/test_business_package_command.py) | 19 |
| [ExchangeSnapshotTests](../../apps/tenant_apps/data_portability/tests/test_exchange_snapshot.py) | 19 |
| Total candidates | 77 |

Extract the existing reusable setup/helpers into fixture classes with no test
methods. Keep the original parent suites and every subclass-specific scenario.
Do not skip cases in CI, delete assertions, or label a smaller suite complete
without an explicit before/after identity-to-scenario map. Re-discover portability
and Loans because imported classes cross package boundaries, then execute the
affected suites under the required restricted-role test arrangement.

Another 78 inherited cases occur in name-review, position-register, v3-history and
file-restore classes. Those classes add helpers, settings or setup; review their
effective scenarios individually rather than assuming all inherited cases are
redundant. No runtime saving is measured by discovery alone.

### 5. Similar financial staging is not a safe table-merger opportunity — keep

History, prepared legacy openings, file restore, register imports and archive
retention repeat locks, signed approvals, expiry and replay checks. Their meaning
differs: exact borrower identity versus explicit mapping; one origin versus a
connected graph; JSON evidence versus private files; financial admission versus
retention of contradictory source claims. Party confirmation uses its own
revision/digest contract. Completed-replay and cancellation behavior also differ.

Evidence: [history](../../apps/tenant_apps/data_portability/loan_history.py),
[legacy opening](../../apps/tenant_apps/data_portability/legacy_opening.py),
[file restore](../../apps/tenant_apps/data_portability/loan_restore.py),
[register](../../apps/tenant_apps/data_portability/guided_openings.py),
[archive](../../apps/tenant_apps/data_portability/loan_archive.py), and
[models](../../apps/tenant_apps/data_portability/models.py).

There is no demonstrated benefit sufficient to justify merging their persisted
models or introducing a common state-machine/service superclass. A tiny private
approval helper could be considered only during a concrete bug fix, preserving
salts, payloads, expiry, actor/Workspace binding, failure types and replay order.
It is not a recommended standalone refactor now.

### 6. Operator, legacy, archive and versioned paths have different jobs — keep

- `linode_migration` translates a known old source; it is not current-to-current
  transfer. Its audit/repair callers and retained source identities still matter.
- `portability_exchange` uses consistent chunked snapshots and existing per-chunk
  staging. `business_package` composes that exchange with setup/media and an atomic
  fresh-destination restore. Their transaction/recovery promises differ.
- `restore_loan_opening` and `restore_loan_servicing` are thin adapters over the
  same domain services used by browser restore, not separate financial engines.
- [Native recovery](../../apps/tenant_apps/loans/services/pawn_recovery.py) keeps
  exact identities and uses offline owner authority. Ordinary customer import
  must never acquire that authority to save code.
- Retained archives are still linked by ordinary closed-loan media pages;
  `source_particulars` feeds pledge-book reading and `LegacyMediaReceipt` feeds
  storage retention. Removing these would affect current data access/protection.
- Old row/schema versions encode frozen evidence. Apparent repeated contract
  inventories are not permission to reinterpret existing exported files.

No whole production module, contract family, persisted model or migration has
been proven safe to delete by this audit. Code search alone cannot establish
whether an operator command or an externally held old file is unused.

## Recommended next delivery

1. **One bounded customer-surface PR.** Replace the generic model chooser with
   Customers, Existing loan register, and Restore Rokkad loan records. Keep
   contextual exports in Party/loan pages. Put retained evidence and operator
   procedures under secondary guidance. Retire generic mutation/download aliases
   deliberately, correct the catalog/copy, and route new Party bundles directly
   to saved review. No financial-service rewrite, new format, migration or new
   background process is expected. An access-boundary decision should be recorded
   with the implementation, including any specifically retained operator need.
2. **A separate test-maintenance PR.** Extract fixtures for the four demonstrated
   subclasses; preserve all distinct behavior/assertions and document discovery
   changes before claiming reduced test work. Do not combine this with financial
   changes or amend CI to omit tests.
3. **Stop there and reassess.** No general importer unification, old-version purge,
   package redesign, encryption/key-management project, capacity exercise or new
   source adapter is selected. Additional source/graph support requires a concrete
   customer need. Existing-evidence compatibility and defect fixes remain supported.

Acceptance for the first PR: existing supported upload/review/commit URLs still
work; generic aliases cannot parse/write or produce unrestricted downloads;
permission and lifecycle policy is explicit; archived/expired Party export recovery
still works; staff preparation cannot acquire owner financial approval; bundle
reopening/cancellation/atomic commit and private-file cleanup still work. Preserve
schema payloads, source hashes, financial/custody state, numbering and existing
domain-owned mutations.

Use the existing generic-boundary, Party/bundle/history, delegated-preparation,
browser restore, export-recovery and RLS tests, adding focused checks for retired
aliases and the new navigation/redirect behavior. Existing archive, opening and
servicing roundtrips remain required. No runtime behavior changed during this
audit, so no financial regression pass or production acceptance is claimed here.
