---
status: active
owner: project
updated: 2026-11-21
tags: [agents, context, architecture]
---

# Agent memory

Read [Status](STATUS.md) for current source/release identities and the
[active plan](plans/active.md) for selected work. This file holds durable rules,
not an execution log. The [17 November snapshot](archive/context/2026-11-17/INDEX.md)
preserves all earlier wording, including superseded experiments. Its historical
approvals are not authority to repeat an operation.

## Current product direction

- The owner selected the [current-state lending architecture](adr/2026-11-21-current-state-lending-architecture.md)
  on 21 November. Ordinary Pawn is an owner-operated register, calculator,
  monitoring assistant, document system and portable store of accepted current
  records. Keep explicit payments and custody actions, authorized atomic
  corrections, a lightweight before/after audit, Workspace isolation, backups and
  required issued documents. Do not expand immutable evidence, historical replay,
  source-identity or version-matched recovery architecture for ordinary Pawn.
  Transition reads first through one canonical current position, then monitoring,
  writers and XLSX exchange. Existing records remain readable until separately
  reconciled and retired. Khata, Funding, auctions, Notify and statutory retention
  require separate decisions.

  The older bullets below remain compatibility and release context during the
  transition. Where they require expanding immutable evidence, replay or
  provenance for ordinary Pawn, this 21 November decision takes precedence.

- Ordinary loan detail has one enhanced Tabs layout; do not restore an owner-facing
  layout choice. Keep complete Classic rendering only as the no-JavaScript/error
  fallback. Daily work has one state-aware primary action plus an Actions menu.
  When interest periods await finalization, interest review owns the primary action
  and displayed recorded amounts must explicitly say they are not a final
  collection quote. Active detail starts with a Daily position and uses four
  sections: Overview, Payments, Collateral, and Documents & history. Recording,
  corrections and technical evidence belong with records, not routine Overview.
  Actions are grouped by servicing, customer communication, advanced operations
  and records/corrections; Workspace recovery backup does not belong in a single
  loan menu. Approved loans explain valuation review then actual payout. Mobile
  keeps the primary action and Actions menu sticky. This presentation never
  changes financial or evidence writers.

- The proposed JCL pre-auction reminder is a separate customer-grouped print
  workflow, not the statutory auction notice and not generic Notify delivery.
  Preprinted mode may overlay only reviewed variable facts; full-content mode
  needs exact approved Unicode wording and physical-stock evidence. A perspective
  photograph is a visual reference, not production artwork or legal authority.

- Ordinary new-loan entry must re-resolve the selected series/date's standing
  tenure when the series changes. The form may start without a series when more
  than one register is running. When the complete effective policy has no
  standing tenure, leave the agreement field blank and require the actual term;
  never present an invented three-month fallback. Staff may use the existing
  explicit Change control after a standing term is loaded. Broader setup reviews
  must prominently disclose narrower complete policies that remain unchanged.

- Owner portfolio presentation uses canonical recorded principal for active-loan
  money and usable current saved assessments for collateral value/economic-exposure
  LTV. Per-metal dashboard rows classify a single-metal loan once, place multi-metal
  loans in an explicit Mixed metals bucket, and never duplicate a whole loan across
  metals. Weighted portfolio LTV is total economic exposure divided by total
  collateral value, not an unweighted mean. Any missing group evidence withholds
  that group total. Borrower/loan rankings are bounded views over the same reads;
  Khata remains separate.

- The selected MVP navigation direction prioritizes Dashboard, New loan, Loans,
  Customers and Loan health as daily work. Collateral, release and customer-message
  destinations remain supported registers under records; Rates and the staff guide
  are reference destinations. Workspace settings are grouped by business, lending
  configuration, data/operations and lifecycle. These are presentation boundaries,
  not authority to remove routes, specialist workflows, Khata or retained evidence.

- The 17 November [MVP reassessment](implementation/mvp-consolidation-reassessment-20261117.md)
  replaces the earlier pre-release sequence. Setup consolidation is deployed and
  the bounded prospective policy-caller pass is complete: setup requirements and
  its detailed checklist share one dated series-policy/rate helper, while appraisal,
  transaction, historical and saved-agreement contracts remain separate. Next
  continue ordinary Pawn presentation/read ownership: both supported detail layouts
  now use one canonical server-rendered header, with Classic still the no-JavaScript
  fallback and Tabs moving the same blocks client-side. Ordinary detail actions
  now have one server-rendered owner; imported openings no longer repeat their
  close/release action. Keep collectible servicing position distinct from finalized
  recorded balance. Evidence behind these amounts is the detail-page owner for
  optional book-reconciliation status, explanation and controls; retained source
  facts and unavailable-history warnings remain separate. Ordinary detail no longer
  repeats a Classic-only sticky summary: its canonical header owns identity,
  principal and rate, while original terms own tenure/licence/product. Action and
  confirmation forms retain their contextual summary. The redundant Workspace
  `/loans/` application-choice page is
  retired; it redirects to the loan directory, which retains New loan. Obtain the privacy-bounded
  production inventory separately. Funding, Khata, auctions,
  imports, document versions and Notify remain supported until source/data/recovery
  evidence and an owner decision select stop-create/read-only/retirement. Never
  use file counts, hidden navigation or a point-in-time zero as deletion proof.
- The Phase 4 ordinary servicing audit confirms one atomic writer per repayment,
  full release, renewal, recognition/capitalization and reversal responsibility.
  Paper, batch, correction, aggregate-renewal and mistaken-closure paths are narrow
  evidence adapters, not duplicate engines. Do not replace small action queries
  with the heavy detail loader or add prepared-read APIs without measured need.
- Phase 5 keeps Loan Health as the owner of saved assessment freshness, refresh
  work, worker readiness, alerts and detailed saved evidence. Everyday loan detail
  keeps a concise live maturity/DPD/overdue/valuation/LTV/severity summary plus the
  independent evidence disclosure. Dashboard GETs aggregate saved assessments;
  monitoring setup owns warning configuration. Do not add another risk store,
  scheduler, queue or cache without measured need.
- Notify v2's demonstrated MVP kernel is Loans intent plus frozen recipient/content,
  template version, scheduled job, delivery-time Loans readiness, digital artifact,
  attempt/provider outcome and idempotent provider identity. Non-loan domains,
  SMS/letter/post/in-app, generic renderers/admin creation and batch creation lack a
  current runtime creator. Preserve historical readers. Workspace WhatsApp outbound
  customer delivery remains closed, but its authenticated inbound callback also
  supports Party phone verification and cannot be removed as an isolated feature.
  Use `check_notify_v2_inventory --all-workspaces` for the preferred aggregate-only
  production evidence shape; it merges scoped RLS reads without emitting Workspace
  identity. `--workspace-id <id>` is for fictional or explicitly approved scoped
  diagnosis. Both run repeatable-read/read-only and exclude identities, content,
  payloads, paths and provider identifiers. A local empty result is never
  production retirement evidence.
- The owner approved the Notify MVP boundary on 17 November. The aggregate-only
  production run covered six Workspaces and found no batches, policies, artifacts,
  email jobs or webhook receipts; only two failed General/WhatsApp acceptance jobs,
  one enabled integration and retained acceptance evidence existed. Generic admin
  is therefore inspection-only and Workspace WhatsApp setup/test creation is closed.
  Keep Loans creation, authenticated webhook/Party verification compatibility and
  all historical readers. This is stop-create/read-only authority, not schema or
  stored-row deletion authority.
- On 17 November the owner explicitly removed Khata from the MVP consolidation
  sequence and selected leaving it as-is. Do not inventory, hide, stop creation,
  narrow servicing or propose Khata code/schema retirement as part of this plan.
  Its financial, custody, Party, dashboard, document, export and recovery contracts
  remain supported. Reopening that scope requires a new owner decision.
- The owner also excludes Funding/repledging from this MVP. It is intentionally
  not enabled now but is required for a later release. Retain its models, writers,
  readers, custody/reversal evidence, tests and recovery compatibility; do not run
  an MVP production inventory, expose/activate it, or retire it under the current
  consolidation plan. Later activation requires its own release acceptance.
- The final MVP pass is limited to creation breadth for product versions, advanced
  lending policy scopes/methods and configurable layout/print-profile authoring.
  Product bindings, frozen policies, assignments, issued documents, artifacts,
  reprints and recovery are retained evidence. Use
  `check_mvp_configuration_inventory --all-workspaces` for the anonymous aggregate
  evidence shape; it excludes identities, references, financial values, names,
  definitions, payloads and paths. Production execution and every resulting
  stop-create decision require explicit owner authority.
- The authorized final production aggregate covered six Workspaces. Every
  product-bound loan uses flexible partial payment; installment, single-payment
  bullet and periodic-interest bullet exist only as unbound drafts. Retain 39,196
  older unbound loans and all flexible active/retired bindings. Policies are active
  at Workspace and Series scope, including PAPER and STARTED_WEEKS cohorts, so no
  policy reduction is supported. Custom layout/profile evidence is live: 1,265
  official tickets reference both and active assignments remain, so document
  authoring/readers must remain. The owner approved the sole evidence-backed
  reduction on 17 November: only flexible partial-payment versions may now be
  created or activated. Preserve all stored versions, active historical
  configurations, bindings, servicing/readers and recovery; this is not deletion
  or automatic retirement authority.
- The source-only [MVP capability inventory](implementation/mvp-capability-inventory-20261117.md)
  is complete. Funding is retained disabled for a later release; Khata is retained
  as-is by explicit owner decision; auction/import/document compatibility
  remain specialist; Notify has a real Loans delivery boundary but generic domains,
  SMS and customer WhatsApp breadth are unproven. Keep these states until a
  privacy-bounded restricted aggregate production inventory and owner decision.
- Maintain existing Rokkad, with clear setup and fewer duplicated responsibilities.
  Party, Loans, Rates and Notify v2 are the supported business apps. General-ledger
  accounting, DEA, Girvi, Contact, Product and legacy Notify are retired.
- The owner rejected the origination redesign and selected
  [restored production behavior](adr/2026-11-16-restore-production-loan-behavior.md).
  Workspace entry preferences and SIMPLE/EXTENDED approval/disbursal remain live
  behavior. Preserve reversal-to-APPROVED, renewal, issued documents, unpaid
  valuation and action-specific authority/retry contracts. Single Record loan,
  universal-form, direct-state and per-series intent experiments remain history.
  The old release candidate and its 16 November deployment approval remain held.
- Improve the existing application incrementally. Do not start a fresh lending
  engine, rewrite financial history or silently join new work to a frozen release.
  Refactoring must name the replaced responsibility and remove its duplicate.
- The owner confirms flexible bullet allows principal part-payments before closure.
  Use GOLD-FLEXIBLE/FLEXIBLE_PARTIAL_PAYMENT. New Workspace creation prepares only
  its DRAFT; explicit activation remains. Historical/operator catalogue seeding
  stays compatible. Preserve other active products and old loan bindings.
- [Focused setup](adr/2026-11-16-focused-flexible-loan-setup.md) uses reviewed
  Workspace defaults, essential-first fields and explicit advanced scope/errors.
  Suggestions are unsaved. Do not seed over existing settings or backfill earlier
  financial terms. Keep fractional input/signature contracts and dated overrides.
- Business setup owns the live summary. The dashboard retains a lightweight
  authorized reminder with existing dismiss/complete/reopen state; it does not
  calculate another checklist. Team invitations remain optional. Keep active
  borrower guidance and command checks. Loan health owns detailed portfolio
  evidence/worker diagnostics. One reviewed rate writer serves all scopes, with
  a small old paired-metal POST/signature adapter preserving open forms/retries.
- Quote age concerns collateral buying prices, not monthly interest. Retain the
  owner-selected seven-day prospective fallback and existing saved limits;
  monitoring freshness is independent. Completed paper recording preserves actual
  source facts. New financial defaults require review and explicit confirmation.
- Preserve independent fixes: persisted-decimal LTV review, compact numbers, ticket
  contact-frame autofit, shared collateral conversion, repayment-balance attention,
  earlier-receipt disclosure, paginated lending/monitoring history and supported
  workflows replacing generic Data tools. The print fix `2bc3e9af` searches a real
  readable fit; font measurements need not be monotonic. Fail rather than clip.
- Immediate completion signs the persisted draft representation: reload before
  internal review so `0.90` versus `0.900000` does not falsely change evidence.
  Preserve contract checks and both immediate and saved-draft regression cases.
- Calculated monitoring LTV uses at most two percentage decimals; configured
  six-place ratios may need four percentage decimals. Unknown is not zero.
  Display formatting never changes inputs, thresholds, fingerprints or evidence.
- Tenure on ordinary loan entry is collapsed by default with a summary; users can
  expand it. Validation errors open controls. Preserve enabled fields, saved-term
  edit restrictions, exceptions, actual files and no-JavaScript access.
- An unavailable repayment balance renders attention, never zero or HTTP 500.
  An unbound GET exposes the error in context rather than calling form.add_error.
  Preserve date-only opening cutover restrictions. Earlier-receipt fields disclose
  the existing PAPER workflow and preserve unknown fees versus explicit zero.

## Workspace and application boundaries

- Follow [control-plane contracts](architecture/control-plane-contracts.md).
  Workspace identity is explicit domain/path identity; Company.slug is immutable.
  schema_name is retained metadata, not database tenancy. Membership, ownership,
  authorization, lifecycle, billing, entitlements and RLS are separate checks.
- Workspace-owned tables require direct non-null ownership, forced RLS, registry
  coverage and adversarial tests under a restricted role. Profile preferences or
  owner labels never establish authority. Preserve matching request/DB context.
- Use ordinary Django services/commands for business writes and selectors/facades
  for cross-app reads. Templates do not calculate/post financial actions. See the
  [constitution](constitution.md) and [dependency policy](implementation/dependency-policy.md).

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

## Development, operations and preservation

- Follow AGENTS.md and [Contributing](../CONTRIBUTING.md). Account for dirty,
  local-only, pushed, merged and deployed work separately. Use one coherent task
  branch/checkout plus the currently needed recovery checkout. No blanket stash,
  reset, clean, force pull, history rewrite or pruning as routine housekeeping.
  Delete a local branch only after its history, files, processes and recovery
  purpose are accounted for. Keep unique experiments and all three old stashes.
- The [14 November preservation](implementation/worktree-retirement-20261114.md)
  retains exact local files, branch/stash history and eleven unreferenced commits
  in a verified recovery packet. Its compact archives remain dependencies after
  expanded source folders were expired. Never apply old stashes or merge variants
  merely because they were recovered. Preserve FW-032 `c80b0d22`, experiment
  `ffa1c2e8`, preparation `f881a6af` and compatible recovery `7f0721aa`.
- Local synthetic development uses the isolated `rokkad-dev` Compose DB/media and
  private `.env.container`; the current owner review is a separate source overlay
  on port 8003. See [development baseline](implementation/development-baseline-20261114.md)
  and Status. Preserve the old shared development DB; its earlier schema gap is
  not permission to migrate it. Worktrees share root `.venv314`; environment files
  resolve from each checkout. Never copy/print credentials as a shortcut.
- Use Python 3.14/PostgreSQL 16 and exact runtime/development/browser locks. Do not
  upgrade packages during housekeeping. Migrate only with owner settings; web and
  workers use the restricted role. Test with test settings in an exact disposable
  DB. Do not run competing suites on one DB. Reused fixtures/roles can differ from
  a fresh migration-seeded database; final checks must account for that distinction.
  Migration tests restore the original full leaf graph.
- CI discovers all test occurrences and balances complete classes; timing cannot
  omit tests. Selected local coverage is not a full hosted matrix. Preserve failed
  run evidence and report overlapping coverage honestly. Shared fixture reuse is
  guarded by discovery checks; do not blanket-deduplicate inherited tests.
  See [CI guide](implementation/container-and-ci.md#ci) and
  [setup profiling](implementation/ci-setup-profile-20261114.md). CI optimization is
  complete; publish coherent batches and run required exact-revision checks.
- F401 can represent exports/registration. Django discovers apps, commands,
  templates and formats dynamically; literal-reference search alone cannot prove
  code unused. No new framework, queue, cache or permanent staging server without
  a demonstrated need. Separate Django/Android rebuild handovers are specifications,
  not implemented replacements or authorization to reinterpret customer contracts.
- [Development to production](flows/development-to-production.md) selects an accepted
  commit, builds one artifact outside production and promotes the same verified
  bytes. Archive descriptor/config/layer hashes and engine IDs are different
  identities; preserve `/2` verification and compatible target import. Do not
  overwrite occupied tags or relabel failed recovery as acceptance. Preserve all
  web/worker/timer readers and release-specific static/configuration bindings.
- accounts 0004 and orgs 0014 are applied in the recorded production baseline.
  The old pre-upgrade image is not an image-only rollback for that schema. A
  pre-release DB restore is a pre-reopen path; preserve writes after reopening.
  Follow [recovery rehearsal](implementation/origination-upgrade-recovery-rehearsal-20261113.md)
  and [cutover evidence](implementation/origination-production-cutover-20261113.md).
  Owner migration authority is not blanket legacy-table SELECT authority; use the
  existing read-only backup path for fingerprints. Owner status does not bypass
  commercial access during production checks.
- The owner prioritizes low recurring cost. Shared 4 GB/$24 compute, isolated
  sequential receipt cycles and [four-hour backups](adr/2026-11-16-lean-four-hour-backups.md)
  are recorded installed operations, separate from app deployment. Do not infer
  Nanode readiness or CPU savings from code deletion or job counts. Preserve the
  isolated storage-inventory reader and assess capacity from fresh measurements.
  Live PostgreSQL/Caddy have historical rehearsal names; do not retire them as
  obsolete. Preserve owner-paused large local load tests.
- Four-hour backup RPO is explicit: gzip level 1, low-priority dump client, two
  local copies plus uncovered holds, all remote points within 24 hours and latest
  available UTC-daily points for 30 days. One parent lock covers generation,
  publication and retention. Keep tested rollback custody and monthly sampled
  recovery. Upload success is not restore proof. Do not expand closed one-time
  historical archival into normal backup work or apply blanket bucket-age expiry.
- The private R2 bucket is `rokkad-production-backups`. Protected historical,
  release and journal custody needs a named recovery purpose/review date before
  expiry. Old 64-character revision values may be source-overlay fingerprints,
  not missing commits. Preserve executable/source reader dependencies. See
  [efficiency record](implementation/development-deployment-efficiency-20261115.md)
  and [remaining storage audit](plans/production-storage-retirement-20261115.md).
- The known mail watchdog bounce is a suppressed verification failure; do not
  clear it by moving cutoffs, unsuppressing or replaying mail. Receipt processing
  and sending authority remain independent. Provider acceptance needs explicit
  source review, not assumptions from a configured account.
- Keep logs in `.tmp/<dated-task>/` and synthetic captures in `outputs/<dated-task>/`.
  `static/` is source; `staticfiles/` is generated. Ignored data, backups, customer
  imports, media and recovery packets are not disposable. Never print raw secrets,
  recovery keys or customer dumps; plaintext customer DB/configuration must not
  enter this synced repository. Transfer approvals are destination/payload-specific.
- Docker resources are shared with other projects. Global reclaimable figures
  are not a Rokkad deletion list. Preserve active review/dev resources, offline
  legacy custody, recovery images, unknown-source builds and all data volumes
  until their exact dependencies/custody are verified. No blanket Docker prune.
- Use bounded, serialized filesystem inventories on Windows; earlier PowerShell
  and concurrent broad scans exhausted resources. Never compose destructive moves
  across shells. Verify exact resolved workspace paths before recursive operations.
- Use the established pinned offline Linux formatter path with one worker when
  Windows Black multiprocessing stalls. Mount the local pinned tool packages and
  source read-only for checks; do not download/rebuild tools or start many workers.
- Setup changes need their real first-loan caller, shell rendering and relevant
  browser contracts checked before publication. Selected service tests alone miss
  old product-selection fixtures, removed-checklist contexts and retained action
  labels. Keep these caller checks; do not weaken CI to hide a coverage gap.
- The existing production host uses its R2 `production_settings.py` binding;
  preserve it and the effective environment/network. Do not create a local media
  volume to satisfy the generic Compose template. Inspect actual proxy routes:
  its legacy static mount is unused; Django serves the current static volume.
  Verified target engine IDs can differ from archive config IDs. Use the target
  verifier's returned binding, and retain the config/layer proof.
- The operational backup publisher requires a running accepted web image and
  rejects a dump that predates that runtime start. For an image-only, zero-migration
  release, pause scheduled writers, take the normal consistent snapshot while the
  accepted web runtime remains available, then stop/switch readers. After switching,
  bind recovery acceptance to the exact verified image and complete a post-switch
  backup before restoring timers. Never weaken these guards or rewind the database.
