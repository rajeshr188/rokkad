---
status: implemented-local
owner: project
updated: 2026-11-15
tags: [loans, pawn, architecture, simplification, audit, batching]
related: [project-simplification-assessment-20261113.md, ../domain/pawn-loan-financial-read-models.md, ../plans/active.md]
---

# Pawn-lending simplification audit and verified local batch

## Decision and current state

Bundle the remaining proven PawnLoan simplifications as small local commits on
one branch, with a final local acceptance run and owner review before publication.
Do not open a PR or start hosted CI for this audit or intermediate implementation.
The initial audit at `6bf6f692` was documentation-only. The five owner-approved
cuts, preceding LTV save fix and display audit are now implemented and locally
verified below. Existing financial rules and
supported capabilities are not declared unnecessary by their size or age.

Baseline is main `5d88750b186888b0d1dc40394ccf4e43462f3b31`, matched against
GitHub at the 14 November audit checkpoint; remote information is now cached.
[PR #46](https://github.com/rajeshr188/rokkad/pull/46) already integrates compact
collateral corrections and generic Data tools retirement. Its final
[PR run](https://github.com/rajeshr188/rokkad/actions/runs/43589672710) and
[main run](https://github.com/rajeshr188/rokkad/actions/runs/43591552296) each pass
5,137 Django cases without skips. These are baseline results, not new audit tests.
Original UI history, recovery `7f0721aa`, historical refs and three stashes remain.
The current local branch is `work/pawn-simplification-batch-20261114` in the existing
checkout; there is no additional worktree. Production is not changed.

## Initial source-audit method and limits

- Parse every maintained Loans runtime Python module and inventory its templates,
  large files, exact function-body duplicates, forwarding functions and lexical
  references. Include migration references when investigating apparent dead code.
- Manually trace New loan, draft editing, completed-payout preparation, approval/
  payout, repayment, single/batch closing, collateral corrections, financial reads,
  lending/monitoring setup, signals and recovery boundaries. Review adjacent JS,
  templates, existing tests and accepted ADRs against the actual current code.
- Isolate existing presentation/conversion functions for database-free examples;
  do not run financial writers, migrate a business database or exercise providers.
- Check earlier plans against delivered code. LS-01 through LS-06 and the November
  origination consolidation are delivered foundations, not remaining tasks.

At the audit baseline the Loans package has **446 runtime Python files / 97,796 lines**, including
173 service, 92 web, 68 selector, 28 model and 19 domain files. It also has 208
templates, 249 test files and 105 migration-package files. Initializers and helper
files are counted; Khata, Funding, documents and management commands are included.
These are scope measurements, not a count of unnecessary PawnLoan code.

The initial source/contract audit with focused characterization is not an exhaustive
manual reading of all 97,796 lines, a production usage audit, a security certification
or a fresh performance benchmark. No server RSS/disk/invoice saving is established.
Runtime data retention, capability retirement and financial changes need their own
evidence and decisions. Do not use the candidate scans as an automatic deletion list.

## Confirmed findings and recommended implementation

### Approved execution checkpoint

The owner approves PS-01 through PS-05 in order, preceded by the production LTV
save correction and a display-precision audit. The verified save correction is
local commit `56cb723f`, included with the audit by local merge `2731ab23`.
No hosted CI or publication is selected for these intermediate checkpoints.

The display audit inspects 285 numeric template expressions (100 initially raw
candidates, including inputs, textual identifiers and already formatted values).
Current monitoring LTV now displays percentages to at most two decimal places;
configured ratios retain four percentage places, preserving their six-place
stored ratios. Risk explanation text uses the same percentage units. Unknown
LTV remains unknown and zero remains known zero. Money uses the existing paise/
Indian-grouping formatter; remaining visible saved weight, purity and interest
rates trim padding without discarding meaningful source precision. Editable
values and immutable evidence are not rounded or rewritten. Historical retained
explanation text is not backfilled.

Local acceptance: 19 display/monitoring/portfolio cases and seven additional risk/
live-HTML checks pass. All Loans/Party/Rates templates compile. Six synthetic
before/after risk cases preserve exact flags, severity, action and fingerprints;
only explanatory text differs. Source-only receipts stay ignored under `.tmp`.
The temporary local batch database was loopback-only, 1 GiB memory limited and
tmpfs-backed with no persistent volume, and was reused between local checkpoints
to avoid repeated migration setup. Its credentials stayed in local Temp outside
OneDrive; the verified task container and credentials are removed after acceptance.

PS-01 is implemented locally: remove opposite-mode JSON/cache parsing, redundant
translation/item copying, two hidden cache payloads, obsolete JS selection/reset
handling and an unused register-selection query. Keep bound values, file inputs,
Workspace route selection and archive/old-series escapes. Legacy `entry_change`
and `layout_change` remain presentation-only and clear stale confirmation tokens.
The existing form-management bounds and legacy constant response metadata remain.
All 114 selected entry/direct-layout/multi-item/paper/routine/preparation/display
cases pass, alongside JS syntax and four source-characterization entry scenarios.
The new database-forbidden unit case proves the unused register read is gone.

PS-02 is implemented locally: retire `monthly_collection_balance`,
`_capitalized_boundaries` and `preview_numbers` after scanning 1,587 maintained
Python files (including migrations), their AST names/imports/attributes/string
references and UI sources. There are no maintained callers or registered
decorators. All remaining AST nodes in both modules are exact after removing
only these definitions. The historical split note is annotated, not rewritten.
All 92 selected monthly/servicing/numbering cases pass, including concurrent batch
split retry, approval allocation and populated numbering-migration checks. The
receipt is `ps02-final-caller-audit.json`; no alternate collection reader is added.

PS-03 is implemented locally: one `collateral_draft_inputs` conversion beside the
existing collateral formsets replaces the two adapter implementations. Its
service dataclass import is local to avoid startup cycles. Structural proof keeps
every other form AST node exact; adapters change only imports/calls and remove
their duplicated helpers. Six representative corpora match both former versions,
including empty/deleted rows, optional appraisal, quantity, identity and rate/
reason. All 32 selected draft, immediate LTV, split rollback/retry and native/paper
renewal HTTP cases pass. Receipts: `ps03-structural-proof.json`, `ps03-corpus.json`.

PS-04 is implemented locally: ordinary payment entry keeps the choice and amount
up front; earlier-receipt fields and the existing optional item split are grouped
in a native details disclosure. PAPER selection and validation errors open it;
keyboard/no-JS users can open it directly. Fields remain enabled and bound, and
the shared error-summary behavior can reveal/focus them. Two read-only form
properties and a small page-scoped script handle presentation only; all form
validation and financial writers remain exact. All 33 selected receipt/allocation/
schedule/display cases pass. HTTP checks cover default collapse, error disclosure,
no premature event, unknown fee component and explicit known zero retained through
review/confirmation. Receipt: `ps04-boundary-proof.json`.

PS-05 is implemented locally: Lending terms and Monitoring use separate template
sections at the same protected endpoint. Only the selected forms and histories
are built. Existing monitoring POST actions and amendment/cancellation links select
their section automatically; successful normal monitoring edits return there.
Existing onboarding return behavior and form prefixes remain supported. Each of
the four histories uses ordinary Django pagination with 20 rows, stable dated/PK
ordering and independent query parameters; all pages remain reachable and retain
scope/other-page parameters. Necessary relation loading is retained on each slice.

All 58 selected setup/lending/monitoring/default/display cases pass. Four new
presentation cases prove opposite forms are not constructed, all 25 fixture rows
are reachable in each history, pages are independent/bounded and malformed page
values use standard fallbacks. Legacy monitoring amendment and cancellation paths
are covered. Another 28 onboarding/access cases pass after canonical role fixtures
are restored in the reused disposable database; their first isolated attempt
lacked those fixtures. Structural checks preserve setup-access decorators, lending
command/review branches, monitoring initialization/binding and the monitoring
review handler apart from its section return URL. The existing browser fixture
now enters Monitoring explicitly; its assertions are otherwise exact. Receipt:
`ps05-boundary-proof.json`.

All five selected cuts are locally verified. Final local checks below also accept
the small wheel-layer companion; publication remains held.
Keep one active batch branch and one working checkout; retain the
recovery checkout and unique historical/checkpoint refs. No runtime-memory or
production-server saving is inferred from deleted code or local test counts.

### Final local acceptance (15 November)

Two private HTTP checks reproduce the original failure on production source and
complete both retained economic cases after the fix. Fixtures now also preserve
the two distinct register/licence mappings, validity dates and allocated loan
references. Complete frozen economic payloads match after identifier remapping;
identities/media remain synthetic. The failed original HTTP body was not retained.

Another 47 display/origination/LTV/review cases pass after removing padded percent
text from the agreement presentation. Saved source strings, signed summaries,
policy comparison and calculations remain unchanged; trimming occurs in rendering.
One additional restricted-role browser case passes at 1440px and 390px, plus a
390px no-JS context: setup sections, posted New loan values and selected photo
survive refresh, and earlier-receipt values/errors/known zero remain accessible.
There are no JS errors, horizontal overflows or extra financial rows from these
presentation actions. Screenshots and receipts remain private in local Temp.

The wheel-layer comparison installs through a temporary read-only BuildKit mount
instead of retaining the copied wheel archive. Same pinned base and all 64
installed package versions, identical 83-file static digest, UID 10001, restricted
runtime role, guarded Gunicorn startup, HTTP/static checks and nine actual document
tests per image pass. Runtime startup initially correctly rejected a task test
database without standard runtime grants; owner-only provisioning on that verified
disposable database corrected the fixture. No production grant or startup guard
changed. Image size falls from 505,546,222 to 423,467,822 bytes: **82,078,400 bytes
(78.3 MiB, 16.2%)**, with nine layers becoming eight. These are Docker image sizes,
not guaranteed unique host-disk, download or RSS savings. Comparison tags were
built from the `55cc9580` core snapshot before final display polish; they are local
comparison artifacts, never release candidates. Rebuild the committed final
revision before eventual release. Evidence stays in the task's local Temp folder.

Final local quality passes Ruff, Black on 18 changed Python files, JS syntax,
36 CI-selector/result/shard/boundary unit guards, dependency-lock consistency,
archive preservation, repository hygiene and current documentation links. The
CI examples printed by those unit tests do not start hosted jobs. Database-free
discovery finds all **3,218 Loans cases / 373 classes**, with complete three-shard
coverage; this is discovery verification, not execution of that whole suite.
Targeted test groups above overlap and are not summed into a full-suite claim.
No business database, provider or production writer was exercised by local tests.

Do not exclude test/fixture packages from the runtime copy in this batch:
`django_project.browser_acceptance` still imports maintained journey fixtures.
Dev-only debug-toolbar separation also remains a separate dependency decision.
Next Git action is a fresh fetch and complete batch review when publication is
selected, followed by one PR with required checks on its exact final revision.
No push, PR, hosted CI, main merge or deployment occurs in this local batch.

Task cleanup verifies removal of the disposable tmpfs database/container and both
comparison image tags. Expired task database credentials are removed; private
economic evidence and test receipts remain outside OneDrive. No global Docker
prune, volume deletion, historical image deletion or business database migration
is performed. The fully merged temporary fix branch is retired; its commit
`56cb723f` remains in batch history. Recovery `7f0721aa`, historical refs and all
three pre-existing stashes remain. The then-unrelated Lakshmi Status note was
excluded at this checkpoint; the owner's later instruction includes it through
scoped documentation commit `a699dcef` without repeating the production operation.

Preparatory quality checkpoint: the existing Black gate on changed Python files
requires formatting `pawn_interest.py` and `pawn_renewal_actions.py` before their
selected cuts. This is kept separate from functional changes. AST comparison of
all seven inspected upcoming source files is identical before/after formatting;
Ruff and whitespace checks pass. The receipt is `preparatory-format.json` under
the ignored audit directory. No additional financial test is claimed for this
format-only step.

| ID | Evidence and remaining burden | Smallest coherent cut | Acceptance that must remain |
| --- | --- | --- | --- |
| PS-01 | [entry_presentation.py](../../apps/tenant_apps/loans/web/entry_presentation.py) unconditionally sets `source = purpose` after resolving the Workspace path, yet retains opposite-mode JSON state, field translation and a `purpose != source` branch. [loan-entry.js](../../static/js/loan-entry.js) still handles the removed `entry_selection` control; two templates carry `entry_values`. | Remove obsolete cross-mode state/translation for routine New loan. Keep the shared bound-field vocabulary and normal form data. Preserve current presentation-refresh behavior and old `entry_change`/`layout_change` submissions as nonfinancial requests. | Workspace path wins over stale query/form choices; register refresh retains fields, manual paper numbers, item rows and selected files. No number, draft, approval or payout from a presentation refresh. Archive/old-series and saved-preparation paths remain supported. |
| PS-02 | [pawn_interest.py](../../apps/tenant_apps/loans/services/pawn_interest.py) defines `monthly_collection_balance` and `_capitalized_boundaries` without any maintained code/template/script/migration caller. [number_allocation.py](../../apps/tenant_apps/loans/services/number_allocation.py) has the same situation for `preview_numbers`; only a dated split implementation note refers to it. Current split previews say `Assigned at approval`. | Retire these unused internal entry points after the final dynamic/caller check. In particular, keep the supported [get_servicing_position](../../apps/tenant_apps/loans/selectors/servicing_contract.py) reader as the collection path, rather than leaving an alternate helper for future callers. | No changes to the active interest calculator, capitalization boundaries, recognition, numbering allocator or posting services. Preserve current collection, split/approval numbering, rollback/retry and old-contract results. Historical notes retain their original provenance. |
| PS-03 | `_collateral_inputs` in [draft actions](../../apps/tenant_apps/loans/web/pawn_draft_actions.py) and [renewal actions](../../apps/tenant_apps/loans/web/pawn_renewal_actions.py) has an identical AST body and constructs the same `CollateralDraftInput`. | Keep one ordinary conversion at the existing collateral form boundary, used by both adapters. Do not add a generic mapper, registry or configurable form framework. | Quantity/defaults, item identity, optional values, rate/reason, appraisal and principal are identical; empty/deleted rows stay omitted. Draft and renewal services retain different eligibility/financial rules and photo handling. |
| PS-04 | [PawnRepaymentForm](../../apps/tenant_apps/loans/forms.py) defaults to CURRENT. When paper recording is eligible, it retains paper date/reference/fees/time/confirmation fields, and [action_form.html](../../templates/loans/pawn/action_form.html) renders all visible fields without a mode-specific group. Only the per-item split is already disclosed separately. | Present current payment first; group earlier-receipt facts under the existing PAPER choice and preserve them on redisplay. Use clear mode-specific labels with ordinary server rendering and minimal existing JS. | Current payment still uses today's authorized repayment command; paper recording retains actual dates, fee components including known zero, checkpoint times, actor-bound review, confirmation and exact retry. Hidden presentation must not disable/lose values or turn unknown amounts into zero. |
| PS-05 | [economic_setup.py](../../apps/tenant_apps/loans/web/economic_setup.py) constructs economic, rate, fee, entry and monitoring form/context state in one endpoint. Four history querysets have no pagination/slice, and [economics.html](../../templates/loans/setup/economics.html) iterates all of them. | Separate lending defaults, saved agreement explanation and monitoring presentation using existing writers. Load/render only the selected setup section; use ordinary Django pagination for its history. Keep old POST actions, prefixes and amendment links compatible. | Effective register/date resolution, existing saved agreements, full override meaning, signed reviews, cancellation/amendment, actor authority, RLS and source rechecks are unchanged. All history remains reachable; necessary relation prefetching stays. |
| PS-06 | Active [workflow guidance](../flows/loan-workflow-choice.md) and [loan journey](../flows/loan-journey.md) still describe a routine per-loan payout/path override. Current `LoanEntryPreferenceForm` exposes one Workspace New loan entry path; current tests reject stale per-loan overrides. | Correct those current paragraphs and decision table now. Preserve dated ADR/implementation history rather than rewriting past acceptance. | Guidance agrees with the released Workspace path, distinct genuine payout facts and existing saved-draft/earlier-payout/import handoffs. No product behavior changes. |

PS-01, PS-02, PS-03 and PS-05 remove implementation burden. PS-04/PS-06 simplify
operation and explanation. They share a common direction but are separately
reviewable commits, not one inseparable rewrite.

### Evidence already obtained locally

The AST scan finds six exact-body duplicate groups, not six automatic removals.
The collateral mapper pair agrees on six corpora: empty forms, blank rows,
deleted rows, required facts, optional/zero/identity values and mixed row lists.
The actual existing presentation function is exercised for DIRECT, PAPER,
archive and old-series cases with two different cache envelopes each. In these
representative cases the supplied old caches do not change retained posted facts.
The first comparison included the deliberately different raw transport cache
itself; the corrected comparison excludes only that envelope. This is not a
complete lifecycle or browser acceptance run.

Source receipts are ignored under `.tmp/pawn-simplification-audit-20261114/`:
`inventory.json`, `flow-trace.json`, `helper-reference-audit.json`,
`runtime-dependencies.json` and `characterization.json`. They contain source
analysis/synthetic facts, not production rows or credentials.

## Layers that must stay; misleading deletion candidates

- **One PawnLoan, distinct evidence paths.** Prospective approval/payout, an
  already-completed payout, an opening checkpoint and complete-history admission
  have different factual and authorization requirements. Keep their commands and
  frozen contracts. A shared screen does not make the business actions equivalent.
- **Recorded balance, collection amount, exposure and current risk differ.**
  [pawn_reads.py](../../apps/tenant_apps/loans/web/pawn_reads.py) already prepares
  financial inputs once and passes them to exposure, collection, DPD and risk.
  Preserve narrower supported-read fallbacks, unknown history and per-reader
  failures. Do not replace these with another unified balance table or calculator.
- **Authorization at different trust boundaries is purposeful.** HTTP grants,
  service checks, locked source revalidation, subscription/lifecycle rules and
  forced RLS protect different entry channels. Removing apparently repeated checks
  is not a safe optimization.
- **Closing dispatch is already shared.** `web/closing.py` selects current/paper
  and single/batch handlers. Preserve the single-loan concession/retry contract,
  actual paper receipt/custody facts and distinctions between independent and
  combined settlements. Do not build another workflow engine over that dispatcher.
- **Django hooks can have one lexical occurrence.** `_mark_policy_scope` is a
  registered receiver loaded through `LoansConfig.ready`; `clean_*`, table
  `render_*` methods, template tags and migration guard callbacks are discovered
  dynamically. They are not dead code because a plain search finds no direct call.
- **Recovery bodies can look identical but call different globals.** Pawn and
  Khata recovery commands import different archive services. Keep their separate
  supported contracts; introducing a generic recovery framework for this small
  duplication is not selected.
- **Thin facades and route adapters are not duplicate business implementations.**
  The ordinary URL file defines 230 routes across all Loans capabilities; Workspace
  routes reuse those same patterns through `workspace_view`. Imported view/service
  aliases add no extra financial command call. File merging or global renaming
  alone would not establish reduced runtime work.
- **Supported scope is not disposable.** Keep published transfer/recovery profiles,
  original documents, immutable events, migrations, model/registry ownership and
  current number anchors. Khata, Funding, auctions and older financial profiles
  require usage/compatibility decisions before any retirement. Tabs and Classic
  detail arrangements remain an explicit owner-selected single-record UI contract.

## Runtime-image companions and separate operational work

The same final publication may include the previously proposed image cleanup,
provided it is independently verified locally and does not delay the core batch:

1. Replace the final-image wheel COPY/delete sequence in [Dockerfile](../../Dockerfile)
   with temporary installation access to the builder wheels. Compare installed
   package parity, image layers/bytes, non-root startup, static assets and PDF output.
2. Tighten [.dockerignore](../../.dockerignore) for confirmed runtime-unused test
   source. Static production/app import inspection finds no direct Loans-test import
   in ordinary app code; `django_project/browser_acceptance.py` imports a test and
   maintained local browser/benchmark scripts use test fixtures. Account for those
   developer/rehearsal entry points. Do not broadly delete all fixtures, migrations,
   contracts, fonts or starter assets by filename.

Moving debug-toolbar from base/runtime to development is a further candidate,
not assumed necessary to finish this batch. It needs all settings/URL profiles
tested with and without the package and a deliberate lockfile change. Do not
upgrade unrelated packages while doing it. No memory reduction is claimed here.

Storage-inventory retention, production artifact expiry, backup transport, worker
pool/index/cache changes and financial-policy extensions remain separate work.
They require current measurements, protected-reference checks or business decisions;
neither this audit nor the old assessment authorizes data deletion, production
changes, server downsizing or the paused large-load programme.

## Initial proposed delivery order and gates

1. **Freeze boundaries and characterize.** Use this branch. Preserve source/date/
   amount/custody expectations for native, recorded and opening loans; record the
   current UI/read behavior before each edit. No schema or wire-format change.
2. **Remove leftover entry machinery and unused helpers** (PS-01/02), then share
   the proven collateral conversion (PS-03). Keep each change as a scoped commit.
3. **Simplify payment presentation** (PS-04); then **separate setup presentation
   and bound its histories** (PS-05). Existing financial writers remain untouched.
4. **Add eligible image companions** only after separate clean-image acceptance.
   A risky/unverified companion stays queued rather than broadening a ready batch.
5. **Review the full local batch.** Run affected Django tests on one disposable
   PostgreSQL cluster through test settings; adversarial DML uses restricted roles.
   Cover stale/forged/foreign requests, original dated facts, exact retries, failed
   writes/rollback, numbering, photos, correction/recovery and effective policies.
   Use existing native/imported desktop/mobile/browser checks, plus current/paper
   repayment and setup/history/no-JS tests. Check Python/JS, imports, docs, archives,
   hygiene and complete Loans discovery; measure bounded query results/image size
   where a resource benefit is claimed.
6. **Publish once, after owner review.** One final push/PR when selected. The
   current workflow then runs its final PR gate and automatic main validation on
   merge. A draft PR also triggers checks. No interim PRs, manual dispatches,
   caption-only pushes, CI redesign or result-only documentation PR is needed.
7. **Finish Git housekeeping.** Normal merge and fast-forward, then guarded task
   ref retirement after final validation. Retain recovery, historical refs and
   stashes. Deployment remains a separate selected operation.

The initial audit-only checkpoint preceded implementation. Current delivery is
the verified local batch recorded above, including the independent image cut.
No push, hosted CI, main integration or deployment is selected. The subsequent
[origination lifecycle review](loan-origination-lifecycle-review-20261115.md)
was initially recommendation-only. The owner then authorizes the
[single Record loan increment](single-record-loan-action-20261115.md), with its
own acceptance. Full storage-state retirement is not claimed by either cut.

## Final review and publication selection (15 November)

The owner accepts the distinction between operator simplification and retained
internal approval/payout evidence, then selects stabilization and bundled
publication. Ordinary entry has one Record loan action. Closing already has a
shared origin-independent entry; its current-versus-completed choice describes
the settlement and handover facts, not whether the original payout was entered
here or imported. Do not add another closing engine or make an original payout
event compulsory for a supported opening-position loan.

The final comparison against freshly fetched main `5d88750b` retains the existing
financial writers, frozen agreements, source-specific admission, retry/number
locks, grants, forced RLS, custody and correction/recovery boundaries. APPROVED,
approval-linked snapshots, old source formats and specialist recovery remain
intentional compatibility. Deleting those contracts needs a separate dependency
review and parity proof. No schema or dependency change is selected here.

Final local checks find an obsolete JavaScript fixture still simulating the
retired mode selector. Update that fixture to exercise optional Original loan
details and photo/field retention, including no refresh for a blank number.
Also cover Record loan action/identity/photo preservation, duplicate-submit
prevention and Back/keyboard resubmission. All 73 foundation JavaScript tests
then pass. The 39 CI/result/shard/hygiene/boundary tests, 42-file Ruff/Black check,
installed dependency pins, current documentation links, preserved originals and
supported-app import boundaries also pass. These complement the recorded scoped
Django and styled browser checks; full hosted acceptance is still pending at
this source checkpoint.

Commit the scoped final changes, push the existing branch to the private
`rajeshr188/rokkad` repository and open one PR against main. The current selector
requires all eight database jobs plus browser acceptance. Use that required run;
do not dispatch another manual run or push a result-only documentation follow-up.
The normal main-push run remains applicable after any later selected merge.
No merge, production rollout, customer-data rewrite or recovery retirement is
authorized by this publication checkpoint.

## PR #47 acceptance correction (15 November)

Initial full hosted run `43693029040` at `d09316d2` fails 17 cases across
foundation, boundary and the three Loans shards. Earlier scoped acceptance missed
some old operator/layout/setup helpers. Do not weaken the database number-stage
constraint or reinstate separate ordinary approval to satisfy those helpers.
Use Record loan in the first-loan HTTP journey, retain its exact-retry and
repayment/release/reprint assertions, and explicitly build old APPROVED fixtures
through the existing authorized service for compatibility layout coverage.
Update monitoring assertions to the monitoring section and original-entry tests
to select original details. Trimmed weight display must still preserve its source
value; one assertion now checks both the visible 8.5 and retained source 8.50.

The history tests also expose a real regression: defaulting every original-record
POST to the routine editor can replace explicit historical terms with standing
suggestions. Translate/default only the native editor's fields during expansion;
already-issued original forms retain their own shape and guarded admission.
Preview/confirmation regression coverage and the existing exact history, renewal
and proceeds cases verify this boundary. The dashboard draft queue now uses the
existing display reference instead of showing a missing official number as None.
No financial writer, permission, schema or recovery contract is changed.

All original 17 failing/erroring cases are matched to passing local cases. A
broader 716-case foundation/boundary/affected-Loans execution has no assertion
failure but encounters 15 missing-role fixture errors after reuse of the task
database. The standard fixture command is applied only to that isolated DB; all
18 onboarding cases then pass, including each affected identity. This reconciles
the local result and does not claim a clean full-suite run. Native/imported/staff
browser checks, 50-file Ruff/Black, import boundaries and hygiene pass. Collection
alone verifies all 3,247 Loans cases / 375 classes and three-shard membership.
Required Black formatting of legacy test modules preserves every unrelated
function/migration AST. Private before/after logs and reconciliation remain in
Temp; task database/credentials are removed and owner review data are preserved.

Publish one correction revision to the same PR, then require the configured full
checks on that revision. Do not manually rerun the unchanged failed revision or
make another result-only source push. No merge, preview rebuild or production
operation is selected by this CI correction.
