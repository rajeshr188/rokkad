---
status: active
owner: project
updated: 2026-11-16
tags: [agents, context, architecture]
---

# Agent memory

Read [Status](STATUS.md) for current source and release identities. This document
holds durable rules; the full previous chronology is preserved in the
[31 October snapshot](archive/context/2026-10-31/INDEX.md). Dated authorizations
in that archive are historical, never permission to repeat an operation.
The earlier Workspace-routing baseline remains in the
[9 September memory](archive/context/2026-09-09/AGENT_MEMORY.md) and
[9 September Status](archive/context/2026-09-09/STATUS.md).

## Product and ownership

- The owner prioritizes lower recurring production cost. The 15 November
  same-instance cold resize moves G7 Dedicated/$43 to shared 4 GB/$24 base
  compute, preserving application/schema and disk capacity. Initial operational
  acceptance is distinct from representative daytime capacity. Do not claim
  state/code removal reduces RAM or proves Nanode readiness. Use the
  [capacity review](implementation/production-capacity-review-20261113.md#15-november-cost-priority)
  and fresh measurements; 13 November OOM/disk figures are historical evidence.
- The [15 November live baseline](implementation/production-capacity-baseline-20261115.md)
  identifies three minute-based WhatsApp receipt jobs sharing the web cgroup;
  their execution overlaps both new OOM incidents. Separate their budget and
  assess concurrency without disabling receipt work or changing send authority.
  Preserve live PostgreSQL/Caddy despite rehearsal names. Treat Docker reclaim
  labels and disconnected old databases as candidates, never deletion approval.
- Receipt isolation is installed during the [15 November efficiency work](implementation/development-deployment-efficiency-20261115.md).
  One isolated sequential cycle replaces the three web-cgroup jobs. Real
  cancellation and supervised/natural cycles pass; final capacity observation
  is recorded with that operation. Metadata preflight alone is not performance acceptance.
  The mail watchdog's `recent_bounced` flag reflects a suppressed real verification
  bounce on 14 November; do not clear it by silently moving the review cutoff,
  unsuppressing a recipient or replaying mail. Preserve explicit source review.
- Follow the [development-to-production flow](flows/development-to-production.md):
  scoped local checkpoints, selected batched publication, accepted committed
  source and one externally built/verified artifact, controlled migration-aware
  promotion and explicit retirement. The scheduled backup parent holds one existing
  kernel file lock across generation/publication/retention. Preserve the selected
  four-hour RPO and protected historical/image/configuration holds; an upload is
  not a restore.
- Freeze the selected release commit/artifact while its deployment is pending;
  development may continue locally for the next batch. Keep the approval/rollback
  record retained, use one coherent follow-up branch/checkout, and publish in
  batches. New work does not silently join an already accepted deployment.
- The owner selects [one four-hour backup routine](adr/2026-11-16-lean-four-hour-backups.md):
  gzip level 1 and low priority for the actual dump client, two local copies plus
  uncovered holds, all remote points within 24 hours and latest available UTC-daily
  points for 30 days. Keep one tested rollback bundle and monthly sampled recovery;
  do not expand one-time historical archival into normal backup work. Read Status
  for rollout acceptance; a source change alone is not installed production policy.
- `rokkad-production-backups` holds rotating operational points and separate
  protected historical/release custody. Moving verified copies off the server
  increases R2 use; it does not close remote retention. Give protected holds a
  named recovery purpose and finite review date, preserving unique unresolved
  work and migration/runtime dependencies before selecting exact expiry. Never
  apply a blanket bucket-age rule. See the
  [bucket explanation](implementation/development-deployment-efficiency-20261115.md#why-the-backup-bucket-grows-during-cleanup).
- The [remaining storage audit](plans/production-storage-retirement-20261115.md)
  distinguishes original/import JSONL evidence from generated copies. Current
  operational dumps cover only the live DB; old rehearsal states require separate
  custody.
  Historical 64-character image revision values can be documented source-overlay
  fingerprints, not missing Git commits. Preserve exact executable/source custody
  and reader/recovery holds before local or R2 retirement.
- Runtime image identities can be OCI indexes, distinct from config digests.
  Verify descriptor hashes/sizes and ordered layer bindings before accepting an
  engine-specific ID. Authenticated archive decryption is separate from independent
  Docker import on a compatible engine. Retain deep-layer recovery failures;
  do not flatten historical images merely to qualify them for expiry.
  Artifact profile `/2` derives the raw config digest, records engine IDs separately
  and streams a target export if import normalizes the index. Stage both release
  tool files together; bind runtime to the verified target ID. See the
  [local release rehearsal](implementation/release-workflow-rehearsal-20261116.md).
- The owner selects [direct recording and reversal](adr/2026-11-16-direct-loan-recording-and-reversal.md):
  capture the existing immutable agreement inside new recording/renewal, then
  DRAFT -> ACTIVE without the intermediate APPROVED write. Eligible native payout
  reversal returns to numbered DRAFT under existing administrator/dependency checks;
  edit and recording grants remain independent. Retrieve existing issued ticket
  bytes, but never issue a new official ticket for an editable draft. Read Status
  for implementation acceptance; no schema or old evidence removal is selected.
- Internal APPROVED-state retirement is distinct from retaining frozen agreement
  snapshots and historical approval vocabulary. Renewal, payout reversal,
  documents and exact recovery depend on those contracts. Reverse-to-draft is
  now selected through the bounded decision above. Recovery's field-shape signature
  omits Django choices, so enum removal alone is not an archive compatibility
  gate. See the [dependency audit](implementation/approved-state-retirement-audit-20261115.md).

- Eligible unpaid legacy valuation refresh now prepares a numbered DRAFT for the
  ordinary Record loan review; it does not append a replacement approval or
  payout. Preserve saved LTV exceptions, independent grants and current evidence
  binding. Its existing return-to-draft audit row owns retries; recognize applied
  old approval receipts too, including after recording or exact recovery. Retain
  compatibility services and issued document bytes. See the
  [bounded decision](adr/2026-11-16-unpaid-valuation-returns-to-recording.md) and
  Status for publication/deployment acceptance.

- The owner selects one ordinary **Record loan** action. Recording ACTIVE is the
  payout declaration; do not add another payout checkbox or duplicate payment-date
  field. Save draft remains available. Retire separate workflow selection and the
  approval-only web writer while preserving existing operation grants, frozen
  agreement/payout evidence and exactly-once atomic completion. APPROVED and old
  snapshot/schema values are compatibility for retained records and specialist
  recovery, not a separate ordinary entry stage. See the
  [decision](adr/2026-11-15-single-record-loan-action.md).

- Immediate loan completion must sign the persisted draft representation. Django
  can retain an input Decimal such as `0.90` after save while PostgreSQL returns
  `0.900000`; string-valued LTV contract evidence then falsely changes on reload.
  Refresh before the internal review, retain complete contract/authority checks,
  and test direct exception completion as well as the separate draft/review path.
  See the [local investigation](implementation/immediate-ltv-review-fix-20261114.md).

- Display calculated monitoring LTV as a percentage to at most two decimals;
  configured six-place ratios need up to four percentage decimals to preserve
  the actual limit. Keep unknown distinct from zero. Trim saved weight/rate
  padding, format money with existing paise/grouping rules, and preserve all
  calculation inputs, threshold decisions, fingerprints and frozen evidence.

- The owner rejects the universal form/per-loan checkbox and selects
  [series-first focused entry](adr/2026-11-16-series-intent-focused-loan-entry.md).
  Declare new advances or paper recording once in series configuration, using the
  existing exact series-scoped preference and audited setup writer. No Workspace/
  licence inheritance guesses intent. New loan selects the series and opens its
  essential form, with generated numbers for new advances or actual original
  numbers for paper records. No per-loan intent checkbox, duplicate sidebar or
  mode-expansion script belongs in the configured form. Keep optional details
  collapsed and errors/required facts visible. Date alone never chooses source.
  Configuration changes affect future entry, not saved loans; stale unsaved forms
  refuse reinterpretation, while completed retries recover their original result.
  Retain current-lending versus original-fact
  validation and authority, frozen cash/proceeds meaning and historical limits.
  Both presentations share one actor/Workspace-bound creation identity and must
  recover an existing save across source-detail changes. Keep selected photo
  inputs through browser refreshes; no opposite-form cache or browser storage.
  Old source URLs, signed confirmations and specialist recovery retain their
  existing guards. This supersedes the earlier original-details presentation.

- Translate/default original-detail fields only when expanding the native editor
  (`borrower`, or native `loan_date` without `borrower_id` when the empty customer
  Select2 omits a value). Already-issued original forms use `borrower_id` and must
  retain their explicit terms, routine marker and signed preview/confirmation
  shape. Injecting `routine_entry` into every source POST reinterprets old facts
  through standing defaults and can block supported historical activity.
- Operator acceptance must use Record loan for new ordinary loans. Layout checks
  may construct retained APPROVED fixtures through the existing authorized service,
  then assert their actual state/number before testing recovery presentation.
  The retired approval-only HTTP endpoint creates no approval. Draft queues use
  `display_reference`; an unnumbered draft must not display `None` as its identifier.

- The owner wants tenure collapsed by default on loan entry, with its value in
  the summary and manual expansion for changes. Validation errors open it; fields
  remain enabled and original-term edit rules still apply. Preserve expanded
  source-tenure details through calculation refreshes.

- An unavailable repayment servicing balance must render attention, never zero
  or an HTTP 500. On GET the form is unbound: expose the calculation error in
  context rather than calling add_error without cleaned_data. Preserve bound
  POST errors, disable recording without a supported balance, and retain the
  date-only opening cutover restriction. The local review pack catches this
  boundary without selecting a broader financial/state refactor.

- Earlier-receipt payment fields are a disclosure of the existing PAPER workflow,
  not a second payment engine. Keep bound fields enabled, open source-field errors,
  retain no-JS access, and preserve unknown fee components versus an explicit zero.

- Lending terms and Monitoring share the protected setup route but construct only
  their selected presentation. Retain old monitoring POST actions and amendment/
  cancellation links. All four policy histories use independent bounded pages;
  pagination must retain scope and make every historical row reachable.

- Simplification covers operator journeys and internal engineering/architecture.
  Remove proven redundant routes, wrappers, representations and build/runtime
  machinery in small verified changes. Fewer files alone is not acceptance:
  retain supported behavior, financial evidence, recovery and authority/isolation
  boundaries. Prefer ordinary Django and one clear owner for each responsibility.
  The owner reports no known generic Data tools use and selects the supported
  workflows; its retirement must cover every old alias, without replaying uploads
  or removing Party exports, reviewed import/recovery or published formats.
  To control CI costs, finish local checks and batch a coherent final PR revision;
  avoid separate cloud runs for intermediate changes or a documentation follow-up.

- The owner-selected CI optimization phase is complete after PR #45 and full
  PR/main acceptance. PR #46 now integrates the reviewed collateral UI and generic
  model Data tools retirement, with full PR/main acceptance and task-ref retirement.
  The approved PawnLoan batch is integrated through PR #47 after corrected full
  PR acceptance. The owner selects merge and clean local-main reconciliation;
  production deployment remains separate. Do not open a PR or start hosted CI for
  intermediate edits. Keep the integration documentation as one local checkpoint
  for the next approved batch when publication would add a result-only CI run;
  preserve that unique local ref and identify it explicitly at handoff. Previous
  profiling/backlog suggestions do not select another infrastructure task. Read
  Status for current Git, local UI and release identities.

- Current synthetic development uses the isolated `rokkad-dev` Compose database
  and media volumes, with ignored `.env.container` and owner/runtime separation.
  See the [14 November baseline](implementation/development-baseline-20261114.md).
  Preserve the old shared development database; its earlier 118-pending-migration
  finding is not authorization to upgrade it. Local fixture credentials stay private.
  The documentation/CI/simplification stack is integrated through PRs #43-46 after full
  validation and integration. Earlier
  branch-only/PR holds in dated records are historical for this completed stack.
  Read Status and its linked runs for exact source and acceptance identities.
  Completed documentation/CI task refs are retired after their history is verified
  in main, acceptance passes and no open PR uses them. Preserve
  the original UI history in main and compatible recovery checkout. Local
  commits, pushes, merges and pulls remain distinct from deployment; this CI/docs
  integration does not authorize a production operation. The PawnLoan batch now
  extends that integrated stack through PR #47; read Status for main validation.

- Separate Django web and standalone Kotlin/Compose Android loan prototypes have
  handover specifications dated 8 November. They are not implemented capabilities
  or replacements for maintained Rokkad. If pursued, use separate repositories,
  synthetic data and the documented fictional prototype profile; do not reinterpret
  current customer contracts.

- Rokkad is shared-schema pawn-lending SaaS. Party, Loans, Rates and Notify v2
  are the supported business apps. DEA/accounting, Girvi, Contact, Product and
  legacy Notify are retired. Compatibility names and redirects are not new apps.
- Use ordinary Django, services/commands for business writes and selectors/facades
  for cross-app reads. KISS must preserve authorization, audit, immutable financial
  evidence and tenant isolation. See the [constitution](constitution.md) and
  [dependency policy](implementation/dependency-policy.md).
- Workspace identity is explicit domain/path identity. Company.slug is the
  immutable routing key; schema_name is retained metadata, not database tenancy.
  Membership, ownership, authorization, lifecycle, billing, entitlements and RLS
  are separate checks. Follow [control-plane contracts](architecture/control-plane-contracts.md).
- Workspace-owned tables need direct non-null ownership, forced RLS, registry
  coverage and adversarial tests under a restricted role. Never infer authority
  from a profile preference, an owner label or a selected Workspace alone.

## Financial and physical evidence

- Loans is operational lending, not a general ledger. Completed actions retain
  immutable event evidence; corrections use explicit reversal/compensation.
  Never edit completed money, custody or document evidence in place.
- Preserve each saved calculator/policy version, dates, rounding, advance coverage,
  source lineage and reversal links. New policy defaults must not reinterpret old
  contracts. Unknown interest, receipts and refunds are not zero.
- Current full closing automatically records completed simple native policy-1/2
  periods before settlement within the existing transaction. Completed accruals
  survive release reversal; paired partial catch-up follows its existing reversal.
  Compound, renewal, auction and imported boundaries retain their own requirements.
  See the [closing decision](adr/2026-10-31-full-closing-completed-interest.md).
- An event recording a payout or return is different from physical cash/custody.
  A date alone is not payment evidence. Mistaken whole-closure correction requires
  explicit non-receipt, continuous custody, checked items and source/reason.
  RA00692 and duplicate draft #59947 are resolved; do not infer authorization for
  another live D00062 correction from the historical discussion.
- Drafts can be cancelled using the existing audited lifecycle. Do not turn cleanup
  into hard deletion of loan rows, media or financial history. Loan numbers remain
  stable across supported reversals. See [loan journeys](flows/loan-journey.md).
- Prospective origination and already-completed payouts use different evidence and
  permission checks within the current entry experience. Preserve actual-fact
  admission, saved recording input, submission identity and photo recovery.
  Unmerged preparation/FW-032 experiments are not capabilities shipped on main.
- Collateral fact correction has the PR #46 compact description form and
  changed-field review integrated in main. Measurements stay
  editable in a disclosure; reference, reason, explicit confirmation, signed review
  and existing money/custody/audit rules remain required. Native validation must
  reveal invalid controls inside nested disclosures. Read Status for integration
  state; local UI acceptance is not deployment or hosted-CI acceptance.
- Paper-entry readiness uses structured issue codes from the effective-term
  reader. Display messages are for people and must not determine workflow state.
- Draft preparation shares `save_draft_with_photos` and
  `persist_draft_collateral`; preserve their atomic photo compensation and item
  identity guarantees across prospective and completed-payout entry. They are
  internal implementation helpers imported from `services.pawn_drafts`, not
  package-facade APIs.
- The shared-layout native/HTMX form guard is pending-request feedback only.
  Preserve submit action values, form/file inputs and custom workflow guards;
  keep downloads and dedicated controllers explicitly exempt where navigation
  or request ownership differs. Server-side identity, authorization and replay
  protection remain action-specific and authoritative.
- Routine completed-payout draft saves and the routine entry's photo-bound
  preview/admission command selection are handled in
  `web/recording_preparations.py`; keep them separate from archive and correction
  dispatch in the historical recording view. Shared confirmation still calls the
  selected existing financial command.
- Original-detail browser refreshes retain entered values and move actual file
  inputs into the replacement editor. A full page reload requires reselecting new
  photos and warns about it. Shared field presentation adapts existing source
  validators; preserve entered tenure/rate exceptions, actual agreement facts,
  saved preparation revisions and photo compensation. Source-specific validation
  is not an additional operator workflow. Retired Workspace entry preference rows
  remain history/portability metadata; do not reintroduce their routing or setup UI.
- Current ordinary Record loan reuses the atomic completion engine. Historical
  SIMPLE/EXTENDED values and migration 0014 records retain their earlier meaning
  in recovery/portability; those values no longer choose separate entry stages.
- The Guided/Compact application-view preference was removed on 7 November 2026.
  Keep one consistent presentation across pages. It never affected authority or
  financial facts. Loan detail Tabs/Classic remains a separate, still-supported
  navigation preference.

## Monitoring, imports and documents

- Closed-position reading displays retained source amounts and inline/normalized
  jewellery without treating stored amounts as verified original principal, debt
  or release cash. Both embedded and compact evidence remain supported. Use the
  explicit source_sections sequence for grouped template iteration: the mapping
  has an items key that masks dict.items in Django. Preserve source_groups for
  archive consumers and exact source exports.

- Financial reads use canonical loan evidence and frozen contracts. Monitoring is
  a projection, never the owner of balances. Preserve assessment timestamps,
  quote provenance, invalidation, failures and authorized recovery. Broader worker
  load/capacity work remains separately selected; do not resume large local load
  runs from old plans. See [monitoring architecture](architecture/post-origination-loan-monitoring.md).
- Legacy/import/opening/history services remain supported where they preserve
  current customer records. Older wire formats, export schemas and migration
  support are not unused merely because their names contain legacy or old versions.
  See [portability](architecture/data-portability.md).
- Generic model import must not bypass reviewed Loans admission. Preserve original
  customer/source/media evidence, explicit gaps, reconciliation and actor authority.
- Discretionary portability expansion is frozen following the 7 November audit.
  Fixture-only extraction and generic model Data tools retirement are now integrated;
  dated pre-delivery descriptions in the audit are historical.
  Preserve existing formats, reviewed financial admission, retained evidence and
  recovery paths; see [the audit](architecture/data-portability-redundancy-audit-20261107.md).
- Khata, funding and pawn are distinct supported capabilities with their own
  boundaries. Templates may be selected dynamically; do not remove them based only
  on a literal-reference search.
- Printing uses versioned design/paper/workflow evidence. Starter samples do not
  establish customer declarations or physical-printer acceptance. Preserve issued
  copies, file hashes, activation checks and locking. See [printing](flows/document-printing-workflows.md).

## Billing, providers and private data

- Verified captured-payment evidence precedes paid access. Preserve immutable
  agreement/payment/refund/review history and unknown-outcome recovery. An active
  paid period takes precedence over a plain continuity extension; stronger lifecycle
  or read-only restrictions remain. See [billing](flows/subscription-checkout.md).
- Public monthly billing and routine receipts were accepted on 25 October. First
  payment is not renewal/failure/settlement acceptance. Historical offer amounts,
  balances, temporary extensions and pilot windows are dated facts, not current
  provider or commercial-state verification.
- Notify delivers authorized intent and never determines loan state. Delivery
  failure does not reverse a completed financial action. Owner/platform WhatsApp
  and customer/Workspace WhatsApp have separate identities, consent and controls.
- The latest recorded JCL Workspace tests on 28 October were consumed with Meta
  authorization rejection, no delivery evidence and no retry authority. Persistent
  send/customer gates were empty. The 27-29 October window is expired. Never resend
  old/unknown attempts, broaden grants, reset capacity or revive a dated window.
  See [review preparation](implementation/whatsapp-meta-review-preparation-20261028.md).
- Receipt reconciliation is independent of sending authority. STOP, consumed attempts
  and privacy removals survive recovery. Disconnect is not erasure; an independently
  held latest authenticated receipt is needed to establish journal freshness.
- Surepass attended sandbox retrieval/address saving and uncharged usage evidence
  do not authorize production or paid metering. Durable dispatch/delivery, provider
  terms, price/caps and retention remain separate acceptance work.
- Never print credentials, raw recovery keys, customer dumps or private media.
  Ignored outputs, backups, exports and snapshots can be irreplaceable evidence.
  Prior access/transfer approvals are specific to their destinations and scopes.
- The historical application has a separately verified offline restoration.
  Its Linode retirement was still pending in the 5 November record; do not remove
  shared DNS/mail or other instances. See
  [legacy preservation](implementation/legacy-offline-preservation-20261105.md).

## Development and repository practice

- The owner expects proactive commit/push/pull/PR/retirement recommendations at
  each meaningful task stage. Follow the active Git/worktree rules in AGENTS.md:
  account for existing dirty/local-only work first, keep one coherent active task
  branch, add checkouts only for real isolation, and report uncommitted/local/
  pushed/merged/deployed states separately. Keep preserved history/recovery refs;
  a low active branch/worktree target never authorizes discarding unfinished work.
- The production PostgreSQL and Caddy containers retain historical rehearsal
  names. They serve the live database and HTTPS; do not retire their whole
  containers/volume as obsolete rehearsals. Individual old database copies need
  their own reference/recovery review. The [13 November diagnosis](implementation/production-oom-and-cleanup-assessment-20261113.md)
  identifies eight web OOM kills overlapping daily storage reconciliation through
  `docker exec` sharing the web cgroup. On 13 November the approved inventory
  helper `/etc/rokkad/run-storage-inventory.py` replaced that service command;
  its disposable container has 512 MiB, no extra swap and half a CPU. Actor,
  image/configuration and timer are unchanged; cancellation and real-run
  acceptance passed without another web OOM. Its encrypted release-configuration
  supplement is outside hourly expiry; ordinary hourly backups do not capture
  these systemd/helper files. Preserve/review this reader at each release.
  Four explicitly approved local September archive duplicates were expired;
  their five R2 recovery objects and local manifest remain protected. Keep
  current runtime resources until the other seven incidents and full workload
  are measured. This approval does not authorize another cleanup batch.
- Python 3.14/PostgreSQL 16 are the development/CI baseline. Runtime, development
  and browser requirements have separate exact pins/locks. Do not upgrade packages
  during cleanup or freeze developer extras into runtime dependencies.
- Worktrees share the repository-root `.venv314`; invoke it by its relative path
  from a worktree. Django resolves `.env` from that worktree's `BASE_DIR`, so load
  the root `.env` into the test process when needed; never copy or print secrets.
- Migrations use django_project.settings.migration and owner credentials only.
  Web/workers use restricted runtime credentials. Tests use
  django_project.settings.test and a uniquely named disposable local database;
  never share one database between competing suites or test business databases.
- Image rollback requires a compatible schema and write contract. The
  [13 November origination recovery rehearsal](implementation/origination-upgrade-recovery-rehearsal-20261113.md)
  proves original-image incompatibility after accounts 0004 and no exact reversal
  of orgs 0014 defaults. The local compatibility recovery branch is a distinct
  release source, not a main feature. Preserve subsequent customer writes;
  pre-release database restore is a pre-reopen recovery path, not automatic
  rollback after activity resumes.
- Production has applied accounts 0004 and orgs 0014 in the
  [13 November deployment](implementation/origination-production-cutover-20261113.md).
  The original pre-upgrade image is not an image-only rollback for the current
  schema. A migration role's privileged schema/RLS capability does not imply
  SELECT on every retained legacy table: use the existing backup read path with
  forced read-only SQL for complete fingerprints, not blanket grants. Financial
  parity payloads need deterministic outer Workspace ordering. Production smoke
  checks must respect real subscription restrictions; owner status is not a
  commercial write bypass. Observe a slow active backup through genuine remote
  completion instead of inventing acceptance or blindly starting another dump.
- Desktop and server Docker archive readers can select different image manifests.
  The [13 November cutover preparation](implementation/origination-production-cutover-20261113.md)
  verifies an explicit streamed Docker-manifest import retaining all configuration
  and layer blobs; bind actual server image IDs to source, complete runtime
  configuration and ordered layers. A local config digest is not necessarily the
  server manifest ID. Do not silently substitute images or overwrite occupied
  tags. Derived operational configuration exports need their own payload/destination
  authorization; approval of the original snapshot does not automatically include
  a newly generated packet. Preserve the final quiesced backup before migration;
  background writers reopening also ends the pre-write restore boundary.
- The [13 November release-readiness check](implementation/release-readiness-20261113.md)
  restored the explicitly approved real encrypted snapshot into disposable local
  Docker, compared all table/sequence fingerprints and restricted-role reads,
  then removed that customer-data volume. Plaintext customer dumps/configuration
  must not enter the synced repository; encrypted transfer approval is specific
  to its payload and private destination. Configuration capture preserves the
  approved 127 files and current static assets, not exhaustive new-host bootstrap.
  The final recovery branch follows main's existing permission-test fixture by
  explicitly choosing EXTENDED before proving forbidden SIMPLE requests cannot
  change it. Keep fixture corrections separate from business-rule changes.
  Its later full recovery run had one obsolete UI-caption assertion; the exact
  main correction and complete hosted scenario follow-up passed. Acceptance
  retains the failed full run and combines its other passing cases with that
  follow-up, using explicit verification-only Git-tree equivalence. Never call
  the old run green or relabel the frozen runtime image as a later test commit.
- Migration tests restore the full original leaf graph. Fresh migration-seeded
  roles are not equivalent to a flushed/reused database missing those seeds.
- Loan CI discovers every test occurrence and balances complete classes; timing
  cannot select omissions. Docs-only selection is narrow and fails to full checks
  when history or change classification is uncertain.
  The 14 November extension permits reduced PR coverage only for five exact
  loan-detail presentation paths listed in the [CI guide](implementation/container-and-ci.md#ci).
  It retains foundation, boundary, portability, all three Loans shards and existing
  native/imported browser cases; only billing and Rates are omitted. Code pushes,
  manual runs and any unmapped/shared/financial/migration/RLS path stay full.
  Quality and selector/result/shard guards run independently of the selected
  matrix; the final result validates the complete plan and required statuses.
  Manual/uncertain-history runs include browser acceptance. Full hosted PR
  acceptance is recorded in Status; the reduced UI route has selector/gate and
  local native/imported browser acceptance, not its own hosted UI exercise yet.
  Shared portability setup now uses `LoanHistoryFixture`, `LegacyOpeningFixture`
  and `PortabilityConcurrencyFixture`; original parent test suites remain. Four
  fixture-reuse children supply only their own scenarios, guarded by
  `test_fixture_discovery.py`. The dated identity map accounts for 77 removed
  repeats and one new guard. Other inheritance variants have distinct setup/
  configuration and are not blanket deduplication candidates. Read Status for
  integration state and action-specific publication/validation authorization.
  The navigation index `docs/README.md` now joins eligible prose checkpoints;
  root agent instructions, architecture/domain contracts, executable changes,
  JSON/hash files and checkout attributes retain full checks. The selector change
  itself requires full CI. Batch local edits before publishing the final PR head.
  Read the [setup profile](implementation/ci-setup-profile-20261114.md) before
  changing CI database setup. The final bounded cut retains role provisioning
  in every `schema` step and limits base migration/drift/startup checks to mandatory
  foundation; every lane keeps ordinary test migrations and restricted-role RLS.
  The step itself must not be foundation-only because regression guards depend
  on its success. Read Status and exact PR/main runs for acceptance. After this
  cut, close CI optimization and return to preserved loan-detail work. Django outer
  `_pre_setup`/`_post_teardown` hooks can fall outside unittest per-case durations;
  residual runner time is not automatically class-fixture cost. No timing weights
  are changed by this cut; the earlier profiling checkpoint itself was docs-only.
  Use scripts/ci_loan_tests.py for complete Loans verification: the 31 October
  multi-label direct invocation found 1,943 combined tests, while the existing
  explicit-top-level CI discovery proves 3,188 Loans occurrences. Do not label a
  smaller direct selection as complete-suite evidence without comparing discovery.
- F401 findings can be intentional exports or signal registration. Django discovers
  apps, commands, templates, settings and formats dynamically. Inspect callers and
  clean-install compatibility before removing modules or dependencies.
- main is the maintained integration/default branch. Switching main does not deploy.
  Cleanup is isolated; preserve FW-032 c80b0d22, experiment ffa1c2e8 and preparation
  f881a6af. No push, merge, provider call or production deployment is implied.
- Keep logs in .tmp/<dated-task>/ and synthetic captures in outputs/<dated-task>/.
  Static source is static/ and app static folders; staticfiles/ is generated.
  Use pinned offline browser fixtures. See [contributing](../CONTRIBUTING.md).
- Worktree retirement requires a verified recovery checkpoint plus review of
  untracked/ignored contents and active processes. No blanket git clean, recursive
  artifact deletion or pruning of preserved/dirty worktrees.
- The [14 November retirement](implementation/worktree-retirement-20261114.md)
  preserves all branch/stash history, the root's uncommitted files and a complete
  Git-object recovery packet, including eleven unreferenced commits. Consult its
  progress register and archive dependencies before further cleanup. The older
  consolidation's expanded folders are expired; its compact artifact archives
  remain dependencies. Keep paused experiments as refs/evidence and do not merge
  historical variants or apply old stashes merely because they were recovered.
- Windows PowerShell previously exhausted memory. Prefer cmd.exe. The sandboxed
  cleanup baseline also had severe local file-I/O delays; use bounded logs and
  direct local test access rather than repeatedly launching the same suite.
