---
status: accepted
owner: project
updated: 2026-10-23
tags: [loans, workflow, authorization, staff]
related:
  - 2026-08-17-workspace-authorization-contract.md
  - 2026-10-17-loan-number-at-approval.md
  - ../flows/loan-workflow-choice.md
---

# Delegate existing combined loan completion through operation permissions

The owner approves the first increment after reviewing combined completion and
separate stages. Reuse SIMPLE/EXTENDED and existing Workspace role grants.
SIMPLE's final confirmation requires data view, loan approval and loan disbursal
authority, plus the separate LTV-exception grant when applicable. Ownership
authority is no longer required for this financial operation. Workflow selection
and role management retain their existing owner controls.

One shared action list governs combined-button visibility, POST authorization and
the locked service. The service rechecks effective grants and business-write
availability before interpreting the confirmation or accepting an active retry.
Entry and draft editing keep their independent create/edit permissions; an
authorized completer may finish a colleague's draft without editing it.

The existing actor/date/loan/Workspace-bound signed review, fresh evidence,
valuation/photo rules, atomic approval/numbering/payout, rollback and exactly-once
retry contract remain. Preserve the signing salt and issued token formats.
Confirmation records actual money already paid; it does not send funds.
Completed-payout recording and correction retain their existing distinct rules.

EXTENDED continues to check preparation, approval and payout independently.
Staff may hand work over or perform multiple stages when they hold the necessary
grants. Show unposted drafts awaiting approval and approved loans awaiting payout,
including to staff who cannot perform the next action. These are explanatory
labels, not new persisted states. Retained payout corrections keep their specific
recovery guidance.

No permission records, memberships, role names, workflow values or existing loan
evidence are migrated. Existing staff who already hold both operation grants can
use combined completion in SIMPLE when this code is released. The owner-facing
settings explain that consequence; switching workflow never grants permissions.
Named staff roles (FW-025) remain deferred and are not a dependency.

Mandatory independent approval is deferred. The broader proposed Workspace choice
is to allow authorized staff across stages or require different people, including
preventing a preparer from approving their own draft. Define the preparer/reviewer
identity after edits, reapproval and corrections, and decide independently whether
payout requires a third person before implementing that rule. Guided / Compact
remains a personal presentation preference, independent of operational authority.

Current implementation, integration and release authorization are tracked in
[Status](../STATUS.md) and the [dated release record](../implementation/loan-lifecycle-release-preparation-20261023.md).
Deployment, production role/workflow changes,
customer corrections and messaging remain separately authorized actions; this
decision does not grant operational authority.
