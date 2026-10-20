---
status: verified-local
owner: project
updated: 2026-10-20
tags: [loans, origination, drafts, verification]
related: [../adr/2026-10-20-loan-preparation-and-payout-timing.md, ../flows/unified-loan-recording.md]
---

# Shared preparation and completed-payout recording

Implementation uses an isolated `work/payout-timing-20261020` checkout from local
integration checkpoint `2635d642`. Concurrent WhatsApp work in the main checkout
is outside this change. No customer data or production configuration is used.

The existing New loan form now offers Save draft for a completed payout. Review
saves the same draft and opens its ordinary Edit draft URL with `?review=1`.
The saved input contains actual agreement terms, original number/reference,
history completeness and any known receipts/closure, with a revision. Item and
photo identities remain ordinary draft evidence. Confirmation uses the existing
recorded-history command, signed review, number claim and recorded-disbursal
snapshot; it posts once without a fabricated approval or second payout.

Preparation permissions remain data.create/data.edit. Preview and confirmation
retain data.create/loan.disburse and the extra action permissions required by
entered receipts/closures. The ordinary current-payout approval path rejects a
pending completed preparation at service and database boundaries. Older completed
payout links lead to the saved full review. Draft splitting cannot silently drop
that agreement/history. Loan detail recommends the appropriate saved review.

The new routine path uses ordinary POST/redirect, so a saved draft has a stable
URL and persisted photos before review. Legacy no-draft review submissions and
their photo/signed-wire contracts remain supported. Direct/recorded calculation
profiles are preserved. Repayment no longer inherits an old origination default;
current versus already-received payment is an explicit action choice.

Migration `loans.0098_recording_preparation` adds one existing-table JSON column
with an empty database default and narrowly scoped guards. No loan conversion,
new tenant table or policy mutation occurs. Apply with the owner-only migration
settings. Reverse migration deliberately refuses while any pending facts remain;
resolve or preserve them rather than discarding them during rollback. Exact native
archives remain tied to the schema/guards of the exporting application.

Verification uses isolated fictional PostgreSQL databases, with restricted-role
adversarial DML and ordinary owner-only migration settings:

- 589 distinct test identities have a passing final result. The initial 523-case
  regression run passes 520: two new resume cases expose implicit legacy inputs
  and saved-reference replacement, and one existing assertion expects the old
  monthly-contract wording. The final 90-case preparation/UI run passes after
  fixing the resume boundaries; all 18 servicing-eligibility cases pass after
  updating the wording assertion. A retained per-test result audit checks all
  three logs, with no unresolved failing identity. This is local regression
  evidence, not a claim that the complete Loans CI suite has run.
- The 26 new cases cover same-loan edits, original date/number, frozen actual item
  rates, incomplete-book cutoff on a later day, read-only review, posting once,
  stale revisions/reviews, photo retries and failed-storage compensation, financial
  permissions, restricted-role admission/RLS, downgrade refusal and exact native
  pending-draft recovery with guards restored.
- 29 Node interaction checks and 20 CI/boundary/hygiene unit guards pass. Supported
  import checks cover the 1,304 tracked Python sources and the three new source
  files separately. Ruff checks all changed Python; pinned Black formats the new
  and already formatted files. Five legacy files retain their surrounding style
  after AST-identical removal of unrelated formatter noise.
- Owner-only empty-schema upgrade/reverse/upgrade and model-drift checks pass.
  The populated older migration regression retains existing loans/sequences.
  Reverse migration refuses any saved pending preparation. Production-settings
  startup uses the restricted login successfully; the existing debug-toolbar
  middleware warning remains unchanged.
- Current documentation links, all 22 preserved originals and their reading
  copies, repository hygiene and whitespace checks pass.

Saved actual terms/reference facts are retained on resume. Current setup remains
separate monitoring context; it cannot silently replace the preparation. Known
payment history can be staged by preparers but still needs the existing financial
action permissions at preview/confirmation. The existing supported monthly
admission and historical replay limits remain. No new started-week historical
contract, generic workflow, role assignment or loan conversion is introduced.

The task's test runner containers are stopped after verification; fictional databases
and ignored diagnostic evidence are retained. Concurrent main-checkout WhatsApp
work remains untouched. The owner subsequently requests committing the combined reviewed origination
work locally; push and deployment are not included. A release
must integrate the isolated source, run full CI and apply migration 0098 using the
owner-only settings before starting the new reader.

## Owner's local review

The owner subsequently requested an interactive local preview. The separate
`rokkad-payout-timing-preview-20261020` reader serves this worktree at
`http://127.0.0.1:8020`, with localhost-only host binding, restricted database
credentials and local persisted demo media. It uses the task's already migrated
fictional base database; existing developer/production databases are untouched.
No worker, external mail or WhatsApp dispatch is enabled.

Payout timing review has an ordinary owner membership, a local 30-day trial ending
19 November, one active flexible monthly product, appraisal-based new lending,
current-metal monitoring and fictional quotes. Series AA retains a demo historical
range through AA05000; new approval begins at AA05001. Three sample borrowers,
one earlier-payout draft (original number AA00025) and one unpaid current draft are
ready for editing. Both initially remain unnumbered, with no financial events.
Trial setup uses the ordinary subscription service, without changing its gates.

Real HTTP login, New loan, both saved editors, rollback-only earlier-payout review
and the current JavaScript/CSS assets all return 200. The sample login and startup
helpers stay under the ignored task directory. Review credentials are fictional,
separate from all existing accounts. The preview and its database are deliberately
left running for the owner; the combined reviewed application changes are committed locally at the owner's
request, without a push or deployment.
