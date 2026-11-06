---
status: in-progress
owner: loans
updated: 2026-11-06
tags: [loans, origination, simplification]
---

# Finish ordinary loan preparation incrementally

Use `work/origination-simplification-20261105` from current main in
`.worktrees/origination-simplification-20261105`. It starts at `f5c09a1b`; the
preserved history worktrees remain separate.

This worktree is the single active location for origination changes. The root
`main` checkout is at the same base commit and retains separate local operational
documentation; do not copy that unrelated material into this feature branch.

## First implementation slice

Progress: source tracing confirms both preparation paths use ordinary PawnLoan
and collateral rows, with shared revision and transactional photo persistence.
The first code change replaces paper-entry readiness inference from display
message wording with structured agreement issue codes; it preserves the messages
for presentation and includes each collateral metal's rate issue. The shared
photo compensation and collateral persistence helpers now have public service
names used by both preparation workflows. Their behavior is unchanged. The
routine completed-payout draft save action now lives in its existing web module,
separate from archive and correction dispatch; its permission, identity, photo,
message and redirect handling is unchanged. The shared routine editor now exposes
customer, register, product, date, tenure and Save/Review concepts over the two
existing field/action vocabularies. The paper routine boundary translates common
actions locally; archive and correction requests stay outside that translation.
Actual paper tenure does not replace prospective tenure when switching modes.
Switching back restores the prospective policy default for the selected date.
All 119 tests across the five affected Loans modules pass on a unique disposable
database. The browser-controller tests, formatting, document links, archive
integrity and repository hygiene checks pass. The shared root `.venv314` was used via
`../../.venv314/Scripts/python.exe`; the Windows `python` command itself
resolves to the Store alias, and `py` does not enumerate project virtual
environments. The root `.env` was loaded into the test process without copying or
printing secrets. No confirmation, numbering, posting, setup default or import
boundary has changed.

The workflow chooser now begins with a short route table distinguishing new
prospective lending, completed payouts, a saved draft with an already-completed
payout, retained native approval with an earlier payout, opening-position imports
and complete-history imports. Unapproved source agreements use the same factual
recording route whether the payout was same-day or earlier.

Trace checkpoint: pending lending enters through `pawn_draft_actions` and the
ordinary draft-submission service; a new completed agreement enters through
`paper_history_entry` and `recorded_entry` admission; a saved completed-payout
preparation uses `recording_preparations`; retained native approval uses the
separate earlier-payout review; opening import stays in `data_portability` and
the bounded `opening_import` service. Keep these evidence boundaries distinct.

The routine unprepared-entry adapter now selects its existing preview/admit
commands and binds reviewed photographs in `web/recording_preparations.py`.
The shared confirmation path remains in place; archive, saved-preparation and
origination-correction selection is unchanged. This routing-only refactor passes
all 119 focused Django tests on unique disposable database
`test_rokkad_origination_flow_20261106_01` and all 5 browser-controller tests.

The proposed common-input slice is already present: the shared editor exposes
customer, register, product, date and tenure over `ENTRY_FIELD_NAMES`, and the
browser adapter retains entered fields and selected file inputs during supported
purpose/review swaps. The remaining field-name translation is justified by
different prospective versus actual-agreement validation. Do not add another
common form abstraction unless a concrete duplicated rule with identical behavior
is identified. The rendered New loan, Edit draft and completed-payout screens were
reviewed at 1440px desktop and 390px phone widths. All document widths match their
viewports, the Save/Review actions remain visible at the end, and no visual fix was
indicated. Synthetic fixtures lack current Rates records and use generated licence
identifiers, so their unavailable-price warning and long series label do not
represent a production workspace. Full CI remains deferred until final review.

1. **Complete (6 November):** Trace current models, forms, routes, services,
   templates and tests for pending payout, completed payout, retained native
   earlier payout and opening import. The route and evidence boundaries are
   recorded above and in the [workflow chooser](../flows/loan-workflow-choice.md).
2. Give the existing shared draft persistence/photo helpers a small stable
   interface. Preserve item identities, audits, transactions, locks, revisions and
   media compensation. Keep workflow-specific checks in their current commands.
3. Replace message-wording readiness inference with structured results from the
   existing effective-term reader. Keep final authoritative validation.
4. Separate routine completed-payout preparation from archive/history/correction
   orchestration incrementally; consolidate common fields and Save/Review. Keep
   existing URLs, signed requests, retained profiles and recovery readers.
5. Finish simplifying the remaining ordinary origination code, end-to-end
   workflow and documentation before running full CI. Desktop/phone layout review
   is complete. Focused regression checks may run for individual changes. Defer
   the complete multi-suite and
   three-shard Loans CI until the simplification is ready for final review; then
   run it once against the complete branch before integration. Old experiment
   counts do not validate new changes against current main.

## Acceptance

Pending lending saves the same unnumbered draft and rechecks authority, valuation,
photos and numbering at confirmation. Completed entry preserves actual agreement,
dates, source number, cash and known later history without an invented approval
or another payout. Opening imports retain explicit cutover and unknown-history
limits. All paths retain stale-edit rejection, submission/retry identity, review
binding, photo recovery, Workspace authority, rollback and immutable evidence.
The routine entry screens should guide staff through one clear sequence, share
ordinary field and action presentation, and keep prospective lending distinct
from recording a completed payout. Docs should explain that flow from canonical
workflows and current implementation without repeating the same details across
multiple pages.

Use test settings and uniquely named disposable databases. Do not target preview
or business databases. Preserve [canonical preparation](../adr/2026-10-20-canonical-loan-preparation-and-review.md)
and the boundaries in the [coupling review](../implementation/loan-origination-coupling-review-20261028.md).

## Separate increments

Register setup/import mapping follows ordinary entry cleanup. FW-032 same-screen
completion remains separate. Do not merge the broad experience experiment,
transfer/import schemas or global submission guard as prerequisites. Preserve
Tabs/Classic. Apply no RA settings or old-agreement conversions. Measure
historical-preview cost before optimizing it.

This plan selects continuation. Repository consolidation changes no application
behavior, financial record, grant, provider state or production deployment.
