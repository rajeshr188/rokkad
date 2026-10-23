---
status: corrected
owner: project
updated: 2026-10-23
tags: [loans, drafts, duplicates, lifecycle, investigation]
related:
  - ../flows/loan-workflow-choice.md
  - ../adr/2026-10-17-loan-number-at-approval.md
  - ../constitution.md
---

# Saved duplicate preparation and draft cancellation review

The owner authorizes committing the verified staff-completion/handoff increment
first, then reviewing draft deletion and investigating Lakshmi Draft #59947 and
closed loan D02055 before PR/CI/release work. The implementation is committed as
`cf69a2f6` on `work/staff-loan-completion-20261023`. It retains 121 selected passing
checks; this investigation does not change application code or deploy that commit.

## Verified source history

A database-enforced, repeatable-read/read-only transaction through the deployed
restricted runtime role examines only the named pair in the explicit Lakshmi
Workspace. Two reads produce identical loan/evidence fingerprints. Detailed
private evidence remains in the ignored task directory; no customer names,
contact details or credentials are copied here.

| Time (IST) | Recorded action |
|---|---|
| 22 October, 16:29:16 | Loan 59931 saved as a completed-payout preparation for D02055 |
| 22 October, 16:29:25 | Its existing draft confirmed as the same active loan, recording the earlier payout |
| 23 October, 15:35:48 | That loan's settlement/release recorded and loan closed |
| 23 October, 15:44:35 | Separate Draft #59947 created, initially proposing D02056 |
| 23 October, 15:58–16:20 | The new draft edited while still proposing D02056 |
| 23 October, 16:38:53 | Its proposed number changed to D02055; source reference remained D02056 |
| 23 October, 16:39:40 | Last saved draft update observed in the source snapshot |

D02055 is loan 59931, not a second stage of loan 59947. It retains its payout,
settlement, release and closed-state evidence. Draft #59947 has a different
creation-submission reference, different collateral identity, no official number,
no approval, no financial event, no disbursal snapshot and no release. Its ten
change-log rows comprise creation and nine draft updates, with no activation or
return-to-draft event. Both records match the borrower, principal, loan date,
monthly rate and entered collateral facts, but are not identical evidence graphs.
The same recorded account performed the saved actions; that does not establish
which physical person operated a shared account.

The owner confirms **no second payout; the new draft is an unwanted duplicate**.
The evidence establishes a later, separate preparation, not an original draft
left behind by activation/closure. Audit data cannot establish whether opening a
fresh form, re-entering details, browser navigation or another user gesture led
to that new submission; do not claim that exact cause without evidence.

## Why the preparation could remain

`save_recording_preparation` deliberately saves unconfirmed facts without claiming
the proposed number or posting money. Reusing the same signed submission returns
the existing preparation or reports that it was already saved/recorded. A fresh
submission reference is treated as another preparation; matching borrower/date/
amount/collateral descriptions do not by themselves prove duplicate business.

The proposed paper number is stored in preparation metadata, while the ordinary
official number remains null. Thus it can be saved with a number already claimed
by a different loan. Completed-payout review calls `claim_number`, which rejects
an existing loan number across all states, including CLOSED; it must not activate
59947 under D02055. Changing a source-reference string is not a duplicate remedy.

The demonstrated usability gap is a late collision warning. A proposed follow-up
could show the existing loan link as soon as a saved preparation's proposed number
conflicts, and clarify Cancel draft for unwanted preparations. Similar-fact
matches should be review suggestions rather than unconditional duplicate blocks,
because separate legitimate agreements can share those facts. No such feature
is implemented or approved in this investigation.

## Approved correction and proposed deletion policy

After reviewing the investigation and confirming no second payout, the owner
explicitly approves cancellation of only Draft #59947 with reason
"Duplicate of D02055; no second payout." The existing deployed, reason-required
`cancel_pawn_loan` service applies the operation at 18:06 IST on 23 October.
The transaction locks the exact Workspace/loan pair and compares the complete
source graph to the reviewed preflight fingerprint before writing. Audit row 8589
records DRAFT to CANCELLED under the authorized Workspace owner account.

The draft retains its unallocated number, preparation, item and earlier audit
rows. Exactly one cancellation audit row is appended. No approval, payout,
financial event or custody movement is added. The original D02055 loan remains
CLOSED, with its complete loan/evidence graph equal before and after the operation.
A separate database-enforced read-only connection verifies the committed state,
audit reason and exact after-fingerprint. Cancellation is terminal in the ordinary
lifecycle; no hard deletion or restoration is performed.

| Lifecycle point | Recommended ordinary action |
|---|---|
| Unsaved entry | Discard the form |
| Saved unposted draft, including a duplicate preparation | Cancel with a reason; retain preparation/audit evidence |
| Approved but unpaid | Cancel when supported; retain issued number, agreement and documents |
| Draft reached through reversals/corrections | Review retained history and dependencies; never infer deletability from DRAFT alone |
| Active or closed loan | Retain it; use supported reversal/correction actions for mistaken facts |
| Cancelled loan/preparation | Keep historical evidence; exclude it from ordinary pending work |

This is a recommendation for discussion, not an adopted hard-deletion feature.
Current loan creation logs, collateral and financial evidence use protected
relationships; there is no ordinary hard-delete loan endpoint. Saved draft removal
should use cancellation rather than bypassing those relationships. Collateral
records from preparations have not established an additional physical pledge;
the All-status collateral browser may still show retained cancelled records.
No new custody event should be fabricated to make a duplicate preparation vanish.

## Verification and remaining work

The correction path passes a fictional rehearsal in a fresh disposable test
database: confirm and close an original preparation, save a separate matching
preparation under a fresh submission, test confirmation refusal and hard-delete
protection, then cancel only the duplicate and compare the original evidence.
The final case matches the live mismatch: an existing official number with a
different source reference. Confirmation refuses with "Loan number P-0010 already
exists. Open the existing loan instead." Cancellation retains preparation and
item rows, appends exactly one cancellation audit row, creates no financial
event/approval/disbursal, and leaves the original closed loan's event/release rows
unchanged. The earlier fixture invocation used an incorrect fictional recipient
name; it is corrected before the passing rehearsals, without an application change.

A fresh production read-only preflight confirms the draft is still unnumbered and
unposted, its collateral has no dependent history, and the Workspace owner has
data-view/edit authority and current write availability. Loan rows and retained
evidence remain equal across both production reads. The disposable rehearsal
database is removed and its catalog absence verified afterward.
The approved production change is limited to the duplicate's cancellation state,
ordinary updater/timestamp and one new cancellation audit row. Production financial
and custody evidence remains unchanged. PR/full CI/merge, candidate rebuild and
deployment remain held; cancellation approval does not authorize those later
steps. Deployment continues to require separate explicit approval.
