---
status: accepted
owner: project
updated: 2026-10-19
tags: [loans, lending, ltv, authorization, portability]
---

# Explicit one-loan lending-limit exceptions

The owner approved this design after reviewing its effects on approval,
monitoring, partial release and historical recording. A lending exception changes
one loan's accepted lending limit; it does not revise standing setup or create
another origination/lifecycle workflow.

Drafts may carry an optional ratio and required reason. Only the separately
delegable `loan.ltv.override` action may set, change or clear these inputs. Owners
receive it; existing Admin/Member/Viewer grants do not expand automatically.
Ordinary editors retain a saved proposal, but cannot grant themselves authority
through HTTP or direct commands. Final approval of an exceptional loan requires
both ordinary approval and exception authority. No additional approval queue.

The exception must exceed the resolved dated series/licence/Workspace policy
limit and be at most 100%, the existing technical ratio ceiling. This is not an
assertion of a legally permitted lending ratio. It cannot bypass applicable
price/appraisal/photo, allocation, eligibility, scope, or cash-evidence checks.
One applied ratio covers the loan; every collateral allocation still passes its
own value test. No pooling or automatic principal increase.

Approval freezes the original policy reference and normal ratio alongside the
accepted effective ratio and reason, in `loan-ltv-exception/1`. A frozen authorization claim retains the authorizer identity/time alongside the
approval actor, including after user removal and source remapping. Signed reviews bind the proposal
and resolved contract. Disbursal persists the effective ratio in the ordinary
LoanPolicySnapshot. Existing headroom and partial-release readers then use that
accepted loan limit. Current monitoring valuation and risk-warning thresholds
remain independent; accepting extra lending exposure cannot silence warnings.

Reopening permits a new reviewed decision, preserving previous approvals. Active
exceptions are not editable in place. Existing correction commands retain the
saved limit; this feature does not authorize retrospective LTV changes. Earlier
paper/imported agreement recording retains source facts and reference semantics,
never a fabricated new approval. Renewals do not inherit an exception. Split or
replacement preparations require clearing the source proposal within normal
limits first, so authority cannot silently spread to new identities.

Existing loans default to no proposal and preserve financial behavior. New
financial evidence travels under servicing bundle 9; published versions 1–8 keep
their row formats and cannot claim this new exception support. Restore retains
source authorization claims separately from the local admission actor. Exact
recovery requires its usual matching schema. Downgrade refuses retained new
evidence. Matching web/worker/export/recovery readers must precede enabling
exception writes in a coordinated release.

See the [implementation record](../implementation/loan-ltv-exceptions-20261019.md).

Standalone partial release remains disabled. Existing retained-collateral
calculations (including release-and-renew preparation) read the accepted saved
limit. A renewal successor still resolves its own current lending setup; it does
not inherit an exception. This implementation enables no new release workflow.
