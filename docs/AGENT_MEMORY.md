---
status: active
owner: project
updated: 2026-11-07
tags: [agents, context, architecture]
---

# Agent memory

Read [Status](STATUS.md) for current source and release identities. This document
holds durable rules; the full previous chronology is preserved in the
[31 October snapshot](archive/context/2026-10-31/INDEX.md). Dated authorizations
in that archive are historical, never permission to repeat an operation.

## Product and ownership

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
- Purpose-switch browser swaps retain entered values and move the selected file
  input into the replacement editor. A full page reload still requires selecting
  photos again; the UI warns about that boundary.
- The shared routine editor presents customer, register, product, loan date,
  tenure and Save/Review concepts over workflow-specific field names and actions.
  `entry_presentation.py` is the field/state adapter; retain separate prospective
  and actual-agreement validation and confirmation commands. Do not transfer
  actual paper tenure into prospective draft defaults when users switch purpose.
- The New loan payout-history path is one Workspace-wide default. License and
  register scopes still govern numbering and economic terms, not whether staff
  prepare a pending payout or record a completed one. Do not offer a per-loan
  route switch in ordinary entry. The Workspace default is a navigation choice,
  never proof that a payout happened; current factual admission and payment rules
  remain authoritative. Archive, old-series, and incomplete-history admission
  routes retain their distinct evidence rules.
- SIMPLE loan workflow saves a new current loan, approves it and records actual payout in one explicit confirmed action; Save draft remains available. EXTENDED retains separate approval and payout. The simple workflow is the default. Migration 0014 preserves audited workflow choices and records automatic default updates; historical no-change EXTENDED selections cannot be distinguished from the old default.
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

## Development and repository practice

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
- Migration tests restore the full original leaf graph. Fresh migration-seeded
  roles are not equivalent to a flushed/reused database missing those seeds.
- Loan CI discovers every test occurrence and balances complete classes; timing
  cannot select omissions. Docs-only selection is narrow and fails to full checks
  when history or change classification is uncertain.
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
- Windows PowerShell previously exhausted memory. Prefer cmd.exe. The sandboxed
  cleanup baseline also had severe local file-I/O delays; use bounded logs and
  direct local test access rather than repeatedly launching the same suite.
