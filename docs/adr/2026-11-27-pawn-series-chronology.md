---
status: accepted
owner: project
updated: 2026-11-27
tags: [loans, numbering, migration]
---

# Pawn ticket identity and issuance chronology

The [unified MVP decision](../rokkad-mvp-unified-goal.md#phase-1--licence-series-numbering-and-chronological-integrity)
sets the target. Within a licence register, numeric sequence is the identity
alongside the existing printable reference. Ordinary and historical issuance
share the same number/date rule. The issue date remains the actual date of
payout, and redemption date follows its own business event.

Within one series, higher numbers may have the same or a later issue date.
Retain issued identities across state changes. Locking a series stops new
recording while existing servicing remains available. The next suggestion
comes from saved identities rather than a persistent loan counter. A staff
member can confirm a different eligible number and date. Recheck eligibility
under a series lock and reject stale conflicts with the entered values intact.
When the sequence is already loaded, chronological previews and writes use
that row for both validation and printed formatting. Issuance uses the locked
row and checks the retained ticket identities before saving.
When New Loan shows a chronological ticket editor, it reads only the selected
register's ticket inventory. The counter preview list serves the legacy form.
Date validation returns the same neighbour bounds shown by the editor.
Business Data restore and historical import use the same printed-number
format. Sequence width sets minimum padding. A number that has grown past
that width retains its original printed reference, and each import still
checks the applicable range and dates.
Current-state New Loan issues by chronological identity or by the live
counter for an unconverted register. The supported historical import
workflow remains available for earlier paper references in an unconverted
register.

## Compatibility sequence

1. Inventory existing printed numbers and issue dates without modifying them.
   Treat current formatting as a candidate conversion and reconcile exceptions
   with actual register evidence. Track legacy archive references separately.
2. Add a numeric identity and uniqueness before switching callers. Verify
   authentic backfill and unchanged displayed/reprinted references. Keep
   unresolved historical rows readable and prevent them from silently
   supplying unreliable bounds.
3. Give origination, renewal issuance, correction, series configuration and
   workbook preview/apply the same validation and transactional lock order.
   Audit current Workspace-wide string uniqueness consumers and unscoped
   lookups before changing any existing constraint.
4. Switch UI suggestions and stop relying on the loan counter and paper cutover
   after parity, concurrency and recovery pass. Keep release references and
   legacy readers within their existing contracts. Review physical retirement
   separately under the roadmap's acceptance gate.

The inventory implements step 1. Migration `0114` begins step 2 with a nullable
numeric identity and database constraints. Existing rows stay null until a
reviewed mapping and compatible writers are available. The migration preserves
printed references, issue dates and counters.

The new mutation boundary must cover New Loan, successor issuance in renewal,
date corrections, series settings and workbook apply. Existing origination
locks the series before allocating the counter. Correction and renewal already
lock the affected loan and balance; they must keep their stale-balance checks.
Direct sequence configuration currently locks the sequence row, and workbook
apply locks the Workspace before its sequence changes. Reconcile those lock
paths in the write slice. Validate against neighbours under the series lock
without acquiring locks on unrelated loans.

Migration `0115` gives pawn ticket sequences a configurable minimum and an
explicit transitional chronological mode, disabled on upgrade. Activation
requires current-state lending, setup authority, and a clean register whose
recorded numeric identities match the existing printable references. Empty
registers may start at their configured minimum. Enabled current-state issue
and renewal use numeric identities under the series lock. Workbook apply uses
the same number/date rules and validates each affected chronological register
before data is written. Historical workbook preview uses the same validation.
Production activation waits for reviewed mapping and release acceptance.
Release numbering retains its independent sequence.

`reconcile_pawn_ticket_register` supplies the reviewed mapping for existing
tickets. Its digest covers the printable ticket, actual date, numeric
assignment and relevant register settings. Apply uses the Workspace → series
→ sequence lock order, then fails promptly if an issued loan is busy. This
avoids waiting on a loan already locked by a correction. It maps and enables
in one transaction and records the reviewed digest in the setup audit.

New registers created in a current-state Workspace start in chronological mode.
Existing registers keep their mode. Setup edits the ticket range and release
sequence separately, displays availability, and protects issued formatting
and both edges of the used range. Migration `0116` lets a converted register
retain its old counter and cutoff as historical settings even when its new
maximum is lower, provided all issued numeric tickets fit.

### December 2026 consolidation decision

The handover F01 supersedes the earlier cross-register permission below
for new chronological tickets. Preview and final issue compare the canonical
printed reference across every register under the licence. The writer locks
the licence before the check, including for renewal. A different licence can
reuse the reference. Preserve the register on every historical ticket and
retain ambiguous archive blocks. Resolve overlapping ranges with distinct
prefixes or disjoint ranges before rollout. Never silently skip or rewrite a
claimed number. Rehearse imports and reconcile paper aliases before activation.

### Earlier storage and compatibility rules

Migration `0117` enforces printed ticket uniqueness within each series. Books
with distinct licence/series identities can issue the same printed ticket.
Records without numeric identities keep their compatibility uniqueness check
across the Workspace. Chronological issuance and workbook import check mapped
source aliases in the selected series. Unmapped archive evidence still blocks an
ambiguous admission until the source is reconciled.

The Loans directory identifies the licence and register and can filter by both.
Workspace-wide paper backlog selection refuses an ambiguous exact-number match.
Workbook rows relate by `loan_id`. The built-in current-state ticket shows its
register. Custom layouts and physical print samples need rollout review.
New renewal and auction references for numeric tickets use the loan ID so that
repeat printed numbers do not collide. Previously issued references remain intact.
The old Workspace-wide constraint cannot be restored after repeat printed
numbers are recorded. Keep the forward schema and preserve post-release writes
when preparing rollback or recovery.

Migration `0118` prevents updates to an assigned numeric ticket's identity and
deletion of its loan row, including after release. The reviewed backfill can
still fill an unassigned numeric identity. Permitted date corrections continue
to use the series chronology checks.

Current-state tickets supply the collateral columns expected by precision
layouts. A custom layout can bind `loan.register` to identify the book. The
populated rehearsal issued a custom ticket and verified byte-identical ticket
and release reprints after conversion. The synthetic PDF passed digital review.
Physical paper and deployed layout assignments still require rollout review.

## Forward-only transition within an existing register

An existing register with historical date reversals must keep its printed
references, issue dates and original records. The owner's operating
requirement is to continue the same register. Review a forward-only cutoff
above all reserved ticket numbers and the saved next counter, allowing the
saved counter itself when it is already clear. The cutoff must be no earlier
than the most recent saved issue date. An unrecognized issued reference or a
conflicting assigned identity requires register evidence before approval.
A review that maps two separate issued loans to the same paper number lists
both loan IDs under `conflicting_slots` and blocks activation. A fresh review
must reconcile the claimed number before either record can count toward an
approved cutoff.

`reconcile_pawn_ticket_register --forward-cutoff YYYY-MM-DD` previews the
boundary with the existing Workspace, series and minimum options. It hashes
the reviewed records, retained aliases and legacy reservations without assigning
numeric identities to historical loans. Previously skipped paper numbers still
reserve their slots. A change to those reservations requires a fresh review,
even when the saved counter is unchanged. Run the same command with `--apply`,
the exact reviewed `--expected-digest` and `--actor-id` to request activation. The command
rechecks readiness under lock and saves the new boundary on the existing
sequence. Origination and renewal share sequential issuance, and correction
and workbook writes check the same boundary.

The cutoff must be stored on the existing pawn sequence and reviewed under
the Workspace, series and sequence locks. New loan and renewal writes should
take the next sequential number under those locks. The issue date must be on
or after the cutoff and at least the last governed ticket's date. A preview
may become stale by the time the write locks the register. Retain the existing
printed-reference and numeric-identity collision checks.
When the cutoff is in the future, setup shows the scheduled date and
New Loan offers the register only on or after that date. Number previews
apply the same boundary; release numbering stays independent.

Use the reviewed first number as the boundary for the numeric cohort.
Historical tickets remain outside that cohort even if an operator corrects
their recorded date. A correction to a governed ticket must stay within the
cutoff and its neighbouring governed dates. Workbook admission must use the
same boundary under its locked apply path. An exact recovery must preserve
the cutoff and the prior printed identities. Older records for pre-cutoff
business events must enter through the supported historical workflow.

JCL LINODE-4, JCL LINODE-8 and Lakshmi LINODE-3 require a review of their
number ceilings. JSK LINODE-2 requires a reviewed mapping for two irregular
printed references. The operator must capture the paper evidence before
authorizing a boundary for those registers.

When paper evidence identifies the numeric position of an irregular printed
reference, include `--retained-reference PRINTED=NUMBER` in both review and
apply. Use `PRINTED=outside` only when the evidence establishes that the
reference occupies no number in the continuing series. These decisions enter
the review digest and activation audit. They reserve any confirmed numbers
without rewriting the printed reference or assigning an identity to the old
loan. Adding older tickets to that register through Business Data checks the
saved review in both preview and locked apply. A second printed reference for
the same reviewed paper slot is rejected. A full PostgreSQL restore carries
the activation audit with the register. A standalone workbook carries the loan
references, while the cutoff review belongs to the source Workspace.
