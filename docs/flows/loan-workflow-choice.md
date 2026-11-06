---
status: active
owner: project
updated: 2026-11-06
tags: [loans, workflow, roles]
---

# Choose a loan workflow

## Choose the entry that matches the facts

| What happened | Start here | What the action means |
|---|---|---|
| You are preparing a new loan and have not paid the borrower | **Loans → New loan**; keep payout as not yet paid | Save an unnumbered draft, then review and confirm through the Workspace's approval/payout workflow. Preparation alone creates no debt or payment. |
| The borrower was already paid today or earlier and this loan is not yet recorded | **Loans → New loan**; set “Has the money already been paid?” to **Yes — payout already completed** | Record the original agreement and the payout that already happened. Confirmation does not approve a new loan or pay again. |
| A Rokkad draft exists, but its payout already happened | Open that draft and choose **Record completed payout** | Complete the existing draft while preserving its identities, photos and history. Do not start a second loan. |
| A Rokkad approval exists, and the borrower was already paid on the loan date | Open that loan and choose **Record an earlier payout** | Review and record the actual payout against retained approval evidence; this specialist path preserves the original approval and does not pay again. |
| You are bringing in a source loan's opening balance and available evidence | Use [legacy opening import](legacy-opening-import.md) | Admit the scoped opening position with source lineage; this is not ordinary new lending or a claim that missing earlier events are known. |
| You need to preserve a complete source transaction history | Use [complete-history import](loans-history-import.md) | Stage, validate and reconcile the supported history before its separate commit. |

Same-day and older completed payouts use the same completed-fact route when no
Rokkad approval is being retained. A loan with native approval evidence uses the
specialist earlier-payout review above. Enter the actual source date and payment
evidence; do not move an old payout to today to make it fit current lending rules.
For the full journey and its boundaries, see [The loan journey](loan-journey.md)
and [earlier payout evidence](earlier-payout-and-daily-prices.md).

The loan detail page places a **Check before continuing** summary before the next
action: customer, loan date, tenure, principal, advance interest, deducted fees and
net amount to pay. Review collateral/photos through the nearby link. Draft amounts
are a current preview; approval still validates the latest evidence. On approved
loans, the breakdown comes from frozen approval evidence rather than current rates.
An unavailable breakdown is shown explicitly, not replaced with guessed deductions.

An owner opens Settings > Loan workflow (also linked in Loan setup). Choose
Complete approval and payout together for a combined authorized-staff action, or Separate approval and
disbursal for separate operations. Save the choice explicitly. Adding staff does
not change it. Existing Workspaces retain separate operations until changed.

In combined mode, staff need data view, approval and payout permissions. Use
**Review loan** from New loan. This saves one draft/reference and
opens its agreement review without creating debt. Check customer, original date,
series/number, tenure, item principals/rates, advance interest, deducted fees and
net amount to pay. Confirm the reviewed payment date and actual payment, then use
**Confirm payout**. Approval and payout are recorded atomically. **Save draft**
remains available when preparation should stop before payment; a saved draft can
use its existing Review and disburse action later. A repeated creation form does
not apply edited inputs; use Edit draft on the saved loan instead.
The local [routine editor consolidation](../implementation/origination-ux-20261018.md)
also provides **Save and review** from Edit draft. Preparers can review the
agreement without acquiring approval or payout authority; final actions follow
their actual permissions. Direct entry automatically shows
the server-calculated Loan amounts below collateral; **Recalculate** retries a
failed estimate without saving. Incomplete or changed fields withhold old amounts.
Appraisal-only lending explains the staff-appraisal basis beside the field;
price-based lending shows compact price readiness and expands any problem. Neither action alone approves or
pays the loan. Its permanent number is assigned at approval; printing is available
only after approval, even if payment will be recorded separately.
This records payment; it does not transfer money. Success opens the active loan;
Print/PDF remains available separately. A changed review or a review older than
one hour must be refreshed; repeated submission does not record a second disbursal.
For valuations using metal quotes, approval requires positive quotes within the
Workspace's maximum age (seven days by default) and today's loan/disbursal dates.
A changed quote requires another review even when
its price is unchanged. Appraisal-only loans keep their existing date behavior.
New reviews also bind the signed-in actor, reviewed payout date and complete
economic/photo policy. If the payment date changes, refresh the review rather
than submitting an old confirmation. Previously issued signed reviews remain
accepted under their original validation contract.

Completed paper entry uses the same agreement/amounts layout, followed by its
original source and any known transactions, completeness and custody information.
Its final action is **Record completed payout**: no new payment or retrospective
digital lending approval is performed. Saved-draft recording and explicit
origination correction use the same summary, keeping retained attempts visible.
This does not remove source-specific checks from retained-native reviews.

Both payment forms label the effective date **Payment date** and link validation
errors to fields. Empty submissions show errors without recording payment. In
combined mode a missing/expired review needs **Refresh review** and another deliberate
confirmation; reloading never silently confirms payment. The separate-disbursal
page uses the same approved monetary breakdown as the command, which rechecks
eligibility on submission. These form improvements do not alter existing roles.

In separate mode, a preparer creates/edits the draft, an approver approves its
terms, and a disburser records payment. Roles need data view plus the relevant
data create/edit or Can approve loans / Can disburse loans permission. Owner and
Admin have approval/disbursal by default; ordinary Member does not. Assign an
appropriate role with both permissions for renewal, which activates a successor.
Assign an appropriate existing role through Team; custom role permissions are managed with
the Workspace's owner-managed role-permissions screen. Changes affect every member
assigned that role in the Workspace. There is no requirement for separate individuals.
**Draft — awaiting approval** and **Approved — awaiting payout** explain ordinary
handoffs even when the current reader lacks the next action's permission.
The owner retains workflow selection; staff with both operation grants can use
combined completion without ownership powers. No existing grants are changed by
the implementation. Optional enforced independent approval remains future work;
see the [staff-completion decision](../adr/2026-10-23-authorized-staff-loan-completion.md).

Switching either way preserves all history and pending states. An already
approved loan remains in the separate disbursal flow even after choosing combined mode.
If its market quote is outdated or replaced, return it to draft and obtain a
fresh approval. Old approvals lacking market quote evidence also need reapproval;
previous approval history remains intact. See [Metal prices](metal-rate-entry.md).
If a workflow changes while a review page is open, the combined submission checks
the current setting and rejects it when separate operations are required.

The original workflow setting uses orgs.0006 and its operation permissions use
orgs.0007. This staff-delegation increment adds no migrations or new grants;
no runtime web/worker role receives migration authority.

The local [one-loan LTV exception](../adr/2026-10-19-loan-ltv-exceptions.md) is an
optional advanced section in the ordinary direct editor. Only separately
authorized staff can set/clear it. Final approval requires both grants and
freezes the normal limit, accepted loan limit, reason and authorizer. It does
not change standing setup or risk-warning thresholds, and a renewal successor
needs its own lending decision. Existing standalone partial-release restrictions
remain. Historical recording needs its genuine source evidence, not a newly
invented approval exception. Export loan records chooses the compatible profile.
