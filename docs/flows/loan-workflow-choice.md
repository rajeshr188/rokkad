---
status: active
owner: project
updated: 2026-11-15
tags: [loans, workflow, roles]
---

# Record a loan

## Ordinary entry

Enter the customer, register, loan date, collateral allocations and terms. Check
the calculated amounts on the same form, then choose **Record loan**. That action
declares that the borrower was paid on the loan date and records the loan as
ACTIVE. It records the fact; it does not send a bank transfer. There is no second
payout-date field, payout checkbox or separate approval action in ordinary entry.

**Save draft** retains unfinished work without recording payout or consuming an
official number. To resume a saved draft, review its saved agreement, then choose
**Record loan**. Edits require the existing edit permission. A repeated creation
form recovers its original outcome and never applies changed values; use Edit
draft to change a saved preparation.

Recording freezes the validated terms, rates, fee deductions and accepted LTV
exception, allocates the official number and records payout/obligations in one
transaction. The loan date is the actual business date; system timestamps retain
when the recording happened. Unknown historical time is not invented.

## Authority and validation

Staff need view, approval and payout operation permissions to record a current
loan, plus the LTV-exception permission when applicable. Data-entry permission
alone does not authorize activation. These existing grant names remain for
compatibility; this change grants nobody additional access. Workspace membership,
commercial/lifecycle availability and forced row isolation remain independent.

Current lending keeps its licence, product, collateral, photo, valuation, LTV and
quote-freshness checks. Review is actor/Workspace/loan/date/source bound; changed
or expired reviews must be refreshed. A price replaced at the same amount still
needs review. Current quote-based lending uses today's actual agreement date;
do not move an earlier actual payment to today to pass validation.

New loan has no Workspace entry-path setting. In the single **Loan number** section,
select **Record an existing paper loan** and enter its actual original number.
The new-number preview is hidden; a blank original number cannot record a new
ordinary loan or acquire an invented original number. The same editor
shows the original agreement/source fields and still ends with **Record loan**.
A date alone does not decide whether a loan is historical. Register/licence scopes
resolve economic terms and numbering; source admission retains its factual checks.
Both kinds of new entry share one creation identity, so changing original details
after a completed save recovers that loan instead of posting another origin.

## Earlier records and recovery

| Existing facts | Supported route |
| --- | --- |
| An earlier completed payout has not been recorded | Completed-payout entry with its actual number, date, amounts and source evidence; no invented retrospective approval or second payment. |
| A saved original-record draft exists | Record loan against that same preparation; preserve item/photo identities and the original agreement. |
| A retained APPROVED loan exists from an older workflow | Complete or correct it through its guarded existing route, preserving frozen approval and issued documents. Never mark it paid merely to remove a stage. |
| Source history begins at an opening checkpoint | Reviewed opening import; unknown earlier transactions remain unknown. |
| Complete source history is available | Supported history validation, reconciliation and commit; no duplicate financial origin. |

SIMPLE/EXTENDED is retired as an ordinary workflow choice. The old owner settings
URL explains the single action; an EXTENDED POST is rejected. An old approval-only
POST redirects to review without approval, numbering or payout. Existing `complete`
form submissions and issued review tokens keep their original validation contract.

APPROVED and approval-linked snapshots remain compatibility storage for retained
records, internal atomic completion and specialist corrections/reversals. They
are not an independent new operator stage. Earlier approvals, permanent numbers
and documents remain immutable; cancellation and supported compensation preserve
history. See the [decision](../adr/2026-11-15-single-record-loan-action.md) for the
subsequent schema-retirement boundary. This local implementation has not deployed.
