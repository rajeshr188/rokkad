---
status: active
owner: project
updated: 2026-11-16
tags: [onboarding, workspace, loans, policies, owner-review]
related: [first-loan-setup.md, loan-workflow-choice.md, ../domain/loans-regulatory-setup-and-policy.md]
---

# Set up your business

This is the current-state refresher for the owner's setup/policy review. Loan
origination and lifecycle use the [restored production behavior](../adr/2026-11-16-restore-production-loan-behavior.md).
The held release is not resumed by this review. Current local setup additionally
retains separate lending/monitoring presentation and paginated histories; that
presentation is not claimed deployed. The owner-approved [focused setup batch](../adr/2026-11-16-focused-flexible-loan-setup.md)
changes onboarding/product presentation and initial draft preparation. Financial
policy values change only through existing reviewed settings actions; no model
or financial lifecycle rewrite is part of this work.

## 1. Workspace and access

Creating a Workspace establishes the business, Owner membership and isolation.
It prepares the existing flexible bullet product as a draft. It does not provision
confirmed lending/calculation, monthly-rate or monitoring policies. Creation does
not start a trial or charge the owner. Supported initial configuration can be saved
before access activation; ordinary customer entry, lending, funding and imports
still require applicable access and operation permissions. Staff invitations and
branding are optional. See [Workspace onboarding](workspace-onboarding.md).

## 2. Getting started and what its choices mean

The six guided steps are Your business, Getting started, Licence and numbering,
How you lend, Interest and charges, and Review and begin. They open existing
forms and resume from saved records; a progress checkbox grants no authority.

Three different choices currently coexist:

| Choice | Current effect |
| --- | --- |
| Getting started: new, paper or import | Navigation hint in the setup URL; it does not persist a loan-entry choice or authorize an import. |
| Workspace New loan entry path | Saved setting: prepare new lending or record completed payouts. Consistent legacy scoped values supply a fallback; conflicts need owner configuration. |
| Approval/payout workflow | SIMPLE combines saving, approval and actual payout recording; EXTENDED keeps approval and disbursal separate. Permissions remain independent. |

This distinction is intentional behavior but poorly connected presentation. Do not
introduce per-series intent or infer payment from the setup-navigation choice.

## 3. Licence and register numbering

The licence identifies the lending business and its validity/evidence. A register
or series groups numbered loans under that licence. Loan numbers and release
numbers have separate sequences. New lending needs an eligible running series;
retained historical references do not establish authority for new advances.

Configure prefixes, width, next available range and limits against the actual
books. Previews consume no number; changing settings does not reset counters or
reserve paper-book numbers. Existing paper entries keep their actual numbers and
source checks. See [series availability](../domain/loan-series-availability.md).

## 4. How repayments work: the loan product

A product version controls repayment structure, payment cadence, supported tenor
range and extra-payment behavior. New Workspaces prepare one flexible bullet
draft, allowing principal part-payments before final closure. Preparing a draft
is not activation. Other active products remain visible, while retained optional
versions are in a disclosure. Explicit historical catalogue seeding still supports
the older definitions; existing loan/product bindings are not rewritten.

A product's allowed tenor range and the lending rules' suggested tenor answer
different questions; the actual loan tenor must satisfy both. Product compatibility
also limits supported calculation and paper-recording behavior. Choosing a product
does not replace interest-rate or calculation setup.

## 5. Lending rules, monthly interest, fees and dates

Economic policy is the internal calculation/lending-rule record: valuation method,
maximum LTV, interest calculation, part-month rules, rounding, upfront interest
and default tenure. Lending policy is broader wording for the same lending rules,
not an additional setup entity. Lending terms is the assembled view of these
rules, the applicable monthly rates, fees and product support for a register/date.

| Saved responsibility | Scope and use |
| --- | --- |
| Calculation/lending rules | Series override, then licence, then Workspace default; valid on the requested date. A narrower rule is a complete policy, not field-by-field inheritance. |
| Monthly interest percentages | Separate per-metal dated rows; series, licence and Workspace precedence. Rates can change independently of calculation rules. |
| Fees | Separate named dated rows at Workspace/licence scope; not a generic per-series policy hierarchy. |
| Entry path and workflow | Operational choices; do not change interest, actual payment or historical agreements. |
| Current monitoring | Separate Workspace/licence policy; see step 8. |

The existing full lending-setup command already saves a calculation configuration
and selected-metal rates atomically. Separate tables do not require separate
operator tasks. Fees and monitoring use their existing services. A narrow
rate-only action does not copy calculation rules. A tenor/upfront change copies
the applicable complete calculation policy, so a series override can retain old
LTV/calculation values after the Workspace default later changes.

An applicable row must cover the requested date and scope. A start date with no
end continues to apply; a new daily policy is unnecessary. Having today's gold
price or a monthly interest percentage does not establish calculation-rule
coverage. The local missing-rule error identifies the date and register/licence;
the previous generic message omitted that context.
Do not invent earlier configuration or change an actual paper-loan date to make
it pass. Supported paper entry can require actual agreement terms when dated
digital defaults are absent; native retained-evidence routes keep their guards.

Approval/recording freezes the accepted agreement. Later lending setup does not
reprice an existing approved/active loan. See [policy rules](../domain/loans-regulatory-setup-and-policy.md)
and [the restored workflow](loan-workflow-choice.md).

## 6. Metal prices, appraisal and entry requirements

A monthly interest rate is the percentage charged. A metal buying quote is INR
per gram of pure metal, effective on/before the valuation date. They are separate.
Calculated-metal lending needs usable quotes, appraisal-only needs appraisal, and
lower-of needs both. Paper photographs are current evidence, not proof of original
approval. Photos are optional by default; an owner can require them before approval.
The prospective quote-age fallback is seven inclusive calendar days.

Maintain [metal prices](metal-rate-entry.md), using a new quote or supported
unchanged-price confirmation. Live preflight keeps entered facts/files in place;
server commands recheck evidence. Manual appraisal cannot replace a required
metal quote under a lower-of rule.

## 7. Review readiness and record the first loan

The general setup check is a today-based summary. It can be complete because one
running series and one configured metal are usable. It does not establish that
every series, metal, product or historical date is ready. Release numbering,
monitoring and commercial access have their own checks. The New loan gate checks
licence, numbering, calculation/rates, product and an active customer; the selected
loan's final checks remain authoritative. A dismissed reminder changes none of this.

In SIMPLE, review amounts/date, confirm actual payment and use Save, approve and
record payout. Save draft retains unfinished work. In EXTENDED, approve then
record disbursal separately. Completed-paper entry preserves original number,
date, rates and amounts through its existing review; it never hands out cash again.
Review built-in/custom document layouts and physical print output. Custom layouts
are optional; a number preview or fictional cash example issues no document.

## 8. Existing loans: servicing and current monitoring

Repayments, closure and corrections use the saved agreement and immutable events.
Current monitoring uses today's supported evidence to identify overdue obligations,
approaching maturity and collateral/LTV risk. Its warning thresholds are not the
maximum LTV permission for a new loan. Monitoring amendments can change present
risk results for existing loans without changing their debt or interest contract.

A monitoring setup needs an applicable saved policy, evidence that is fresh enough
and actual assessment coverage. A configured worker assignment alone is not a
heartbeat. Monitoring readiness is separate from permission to record loans.
Notification delivery is another downstream facility; recording an alert does not
prove an email or WhatsApp message was sent. See [reassessment](collateral-reassessment.md).

## Defaults: current behavior and review proposals

These are observed application values, not a recommendation of financial terms.
A form initial or model default is not proof that a usable policy row exists.

| Setting | Current behavior | Proposed improvement for owner review |
| --- | --- | --- |
| Scope | Business/Workspace default is offered; optional narrower overrides exist. | Start with one clear Workspace default. Show narrower exceptions and their actual sources only when needed. |
| Lending rules/rates | Form offers lower-of valuation, 80% LTV, simple interest, one upfront period, full-month treatment and paise rounding; gold 2%, silver 4%. Owner must save/review. Default tenor is blank. | One readable review of the business's actual choices; create a complete usable configuration on confirmation, with advanced calculation fields disclosed. |
| Fees | Separate form suggests INR 10 deducted at payout; no fee row is auto-created. | Explicitly choose charges or no charges. Do not silently add a fee or infer an existing business charges nothing. |
| Workflow/entry | SIMPLE is the model default; Workspace entry has its own saved setting and legacy fallback. | Show the saved choices together in Getting started and explain what Save changes; navigation alone should not imply configuration. |
| Products | One flexible bullet DRAFT is prepared; no automatic activation. | Review its allowed tenure and enable once. Other active/historical definitions remain retained. |
| Photos/quote age | Optional photos and seven-day quote-age fallback. | Display these current defaults clearly and retain owner changes. |
| Monitoring | New form suggests current calculated metal value, 70/80/90% LTV thresholds, seven-day quote freshness and 90-day appraisal freshness; a policy still must be reviewed/saved. | Explain risk warnings separately and offer one reviewed initial setup, preserving all existing Workspace/licence policies. |
| Start date | New configuration starts today unless deliberately configured otherwise; no end date can remain open. | Explain coverage, identify uncovered dates/scopes and preserve actual source terms rather than blanket backfill. |

For existing Workspaces, first inventory saved settings, effective dates,
overrides and gaps. Preserve them; propose explicit repairs to demonstrated gaps.
Do not reseed over their rules, auto-activate products, change quoted business
rates, backdate policies or alter historical agreements. Initial setup should be
resumable and repeated saves must not multiply equivalent policy revisions.

## Current local improvements for owner review

The owner approves improving all eight stages and confirms flexible bullet
repayments. The local batch addresses the following source-backed gaps; use
steps 1-8 above to review the changed screens and any remaining confusion:

1. Internal economic-policy jargon and two different meanings of rates.
2. Suggested form values that look configured before any saved policy exists.
3. Navigation intent, saved entry preference and workflow presented separately.
4. Product tenor limits versus suggested tenure and actual loan terms.
5. Whole-policy overrides that look like individual-field inheritance.
6. General readiness that does not explain selected-date/series/metal coverage.
7. Loan-recording readiness versus monitoring policy/evidence/assessment readiness.

The ordinary UI uses Lending rules, essential-first forms and clearly unsaved
suggestions. Getting started shows saved entry/workflow choices; it does not write
settings from navigation. Existing scoped rules and actual date errors remain
visible. Metal buying prices and monthly percentages are named separately.
Monitoring setup opens for a new scope and links to its actual section. No new
engine/framework or automatic financial backfill is selected. Review the local
screens before publication; the pending release remains held.

Source anchors: [Workspace creation](../../apps/orgs/services/control_plane.py),
[setup navigation](../../apps/onboarding/services/business_journey.py),
[readiness](../../apps/tenant_apps/loans/selectors/setup.py),
[forms](../../apps/tenant_apps/loans/web/economic_forms.py),
[atomic setup](../../apps/tenant_apps/loans/services/economic_policies.py),
[monitoring](../../apps/tenant_apps/loans/selectors/monitoring_readiness.py).

The subsequent authorized cleanup removes the parallel general checklist and its
unused event count. This page owns the current summary; the dashboard keeps only
a dismissible reminder linking here. Dismiss, mark complete and reopen affect
reminder visibility only. The dashboard no longer automatically scans setup to
hide its reminder. Team access stays optional and borrower guidance remains.
Detailed portfolio diagnostics are reached through Loan health, not calculated
inside each setup page. Monthly-rate changes use one reviewed editor/writer;
the old paired-metal form is accepted only through its compatibility adapter.

Quote age measures the age of a buying price used for collateral, not a monthly
interest rate. The inclusive seven-day default prevents an arbitrarily old price
from supporting a new metal-dependent lending decision. Owners retain existing
limits; zero requires today's effective quote. Record a current quote or use the
supported unchanged-price confirmation in Rates when the price has been checked.
The check is an ordinary read/date comparison, not another scheduled job. Current
monitoring has an independent evidence-age setting; an old price does not change
an existing agreement's debt. Completed paper recording retains actual source
facts and is not a request to approve a new advance using today's prices.
