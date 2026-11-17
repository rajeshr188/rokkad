---
status: verified-local
owner: loans
updated: 2026-11-15
tags: [loans, origination, simplification, regression, compatibility]
related: [../adr/2026-11-15-single-record-loan-action.md, loan-origination-lifecycle-review-20261115.md, pawn-lending-simplification-audit-20261114.md]
---


**Superseded implementation direction (16 November):** the owner selects
[restoration of production loan behavior](../adr/2026-11-16-restore-production-loan-behavior.md)
and holds the pending application release. The findings/checkpoints below remain
historical evidence; they do not authorize continuing or deploying the redesign.
# One ordinary Record loan action

The owner clarifies that recording an ACTIVE ordinary loan is itself the
declaration that its payout occurred, then authorizes careful implementation.
This is the first verified increment after review `d9f5e235`, on the existing
`work/pawn-simplification-batch-20261114` branch. The earlier five-cut batch,
LTV fix, display changes, image cut and Lakshmi operational note remain retained.
This code is local: no push, PR, hosted CI, main merge or deployment occurred.
Remote integration information remains cached from the earlier main checkpoint.

## Delivered behavior and removed responsibility

- New current entry offers **Record loan** and **Save draft**. Record loan uses
  the ticket's loan date; it has no second payout-date input or payment checkbox.
  A saved draft can be reviewed and recorded through one final action.
- The mode-selection form, setup radios/navigation and SIMPLE/EXTENDED gates on
  ordinary completion are removed. Retained configuration values no longer add
  stages to current entry. The old owner URL explains retirement and rejects an
  EXTENDED POST with 410, preserving setup/access restrictions and old SIMPLE
  continuation submissions.
- The approval-only web endpoint no longer calls the approval writer. An old
  approval POST redirects to review without allocating a number, approving or
  recording payout; an approval-only request is never treated as a payout claim.
- The submit guard preserves `action=record` when disabling buttons. Otherwise
  the new button would have fallen back to Save draft. Pending feedback describes
  recording the loan, not navigating multiple stages.
- Existing current-lending validation, grants, frozen terms, dated payout,
  obligations, numbering locks and photo rollback remain. The final action
  rejects a future payout date; already completed exact retries retain outcome.
  Old `complete` forms and signed review requests retain their original validation.
- Operator guides and the generated journey image describe the one-action path.

Implementation uses the existing [atomic command](../../apps/tenant_apps/loans/services/draft_submissions.py),
[review/recording service](../../apps/tenant_apps/loans/services/loan_workflow.py),
[entry adapter](../../apps/tenant_apps/loans/web/pawn_draft_actions.py),
[saved-draft review](../../apps/tenant_apps/loans/web/workflow.py) and
[submit guard](../../static/js/pawn-draft-submit.js). No new workflow engine,
agreement store, package, background job, permission or schema migration is added.

## Compatibility is retained deliberately

This retires the separate ordinary operator workflow, not immutable historical
evidence. The internal atomic engine still freezes approval-linked terms and
records payout before returning ACTIVE. It never returns a newly recorded loan
in the intermediate APPROVED state. Old APPROVED rows, documents and specialist
correction/reversal paths remain readable and recoverable. Opening imports and
renewal carry-forward are not relabelled as invented original cash payouts.

Removing APPROVED from storage or replacing the internal contract representation
requires separate schema/recovery work. That is not claimed here. Existing
published exchange settings, signed tokens, permanent numbers, role grants and
financial snapshots keep their meanings. See the
[decision](../adr/2026-11-15-single-record-loan-action.md).

## Inventory and boundary proof

A bounded aggregate production read on 15 November uses explicit read-only
transactions and timeouts. All six Workspaces are SIMPLE, there are no APPROVED
loans, and the two remaining drafts are unnumbered with no approval, unreversed
payout or official PawnLoan document issue. No loan is reclassified or changed.
Effective authority still comes from WorkspaceAccess, not an empty direct-grant
aggregate. Raw receipts contain no borrower identities/media and stay in Temp.
Repeat the pending-state check at eventual release; this is a dated observation.

Source comparison against `d9f5e235` keeps twelve financial/model/calculator/
reader files byte-identical, including approval, payout, reversal, renewal,
recorded admission, collateral economics, financial inputs, continuation and risk.
Signed-review helpers and contract digests have identical ASTs. In combined
completion, the only command changes are removing the workflow-mode gate and
rejecting a new future-dated payout. HTTP write retirement is checked separately.
Schema, owned-table registry and existing role grants are unchanged.

## Local acceptance

- The broad affected selection exercises **262 checks**. Its **259 maintained
  project cases plus two private economic/template checks pass**. The remaining
  browser case initially errors in its harness; its final separate rerun passes
  all desktop, mobile and no-JS scenarios below. This is reconciled acceptance,
  not a claim that the initial 262-check run was wholly green.
- Those backend checks cover operation-grant denial/revocation, actor and foreign
  scope, old signed reviews, stale policies/quotes, frozen deductions/LTV reasons,
  retry/rollback, numbering races/populated migration anchors, native restore,
  earlier/recorded payouts, renewals, reversals and restricted-role RLS DML.
  Nine added cases cover the new action, source date, existing-form compatibility,
  non-mutating old approval request, role boundaries, rollback and future dates.
- The private exact-input check recreates both requested loans through the new
  Record action, including separate register/licence validity/number mappings.
  Each reaches ACTIVE and matches the complete retained economic payload after
  identifier remapping. Customer identities/photos remain synthetic.
- One restricted-role real-browser case passes at 1440px and 390px with JavaScript,
  and 390px without it. Each form has no extra payout confirmation/date, submits
  a photo, reaches ACTIVE and records exactly one payout on its loan date. All
  three database outcomes are verified, with no entry overflow or JS error.
  Private screenshots are inspected. The local harness opens native disclosures,
  keeps synchronous ORM outside Playwright's loop and waits for the final loan
  URL rather than requiring a particular intermediate response event. Explicit
  IPv4/Connection-close test transport changes no production configuration.
- Another **64 onboarding/access/counter checks pass** with canonical role fixtures
  seeded in the reused disposable test database. Counts from overlapping fixture
  selections are not added into a full-suite claim.
- Ruff, Black on 27 changed Python files, JS syntax, 36 local CI/boundary guards,
  dependency locks, archives, hygiene and current documentation links pass.
  Printed CI-selection examples are local unit tests; they start no hosted jobs.
- Database-forbidden complete Loans discovery verifies **3,227 cases / 373
  classes** and complete three-shard coverage. This is collection verification,
  not execution of the entire suite. Required exact-revision hosted checks remain
  for eventual publication.

The first run also exposed an unbalanced sidebar block during removal, corrected
before acceptance. Existing tests that arranged retained approvals now use the
real internal approval command for those downstream fixtures; assertions about
money, history, grants and recovery remain. A stale `2.000000%` expectation from
the earlier display cut is updated to its intended `2%` output. Failed receipts
are retained privately; they are not relabelled successful.

## Cleanup and next Git step

The verified task-owned tmpfs database/container and its credentials are removed
after checks. Existing business databases, production, Docker volumes/caches,
recovery checkout, historical refs and all three stashes remain untouched.
Receipts and synthetic browser output stay in local Temp outside OneDrive.

Retain this verified increment as a scoped local commit on the same batch branch. Next:
fresh fetch, whole-batch review and one combined PR when publication is selected,
with required checks on the exact final revision. Rebuild its revision-labelled
image before eventual release; the earlier wheel comparison is not that artifact.
No server-memory or throughput saving is inferred from the removed workflow code.
