---
status: verified-local
owner: loans
updated: 2026-11-15
tags: [loans, release, review, synthetic-data]
related: [unified-new-loan-entry-20261115.md, development-baseline-20261114.md, ../plans/active.md]
---

# Local release review pack

The owner accepts stabilization and local review as the next priority. The same
`work/pawn-simplification-batch-20261114` checkout is retained; publication,
hosted CI, main integration and production deployment remain held. No new feature
or architecture increment is selected.

Open [Synthetic Development](http://localhost:8000/w/synthetic-development/).
Use the existing fictional owner login from the local development baseline.
The review borrower is **RV15 — Fictional review borrower**. No customer records
or production media are copied. The three previously entered local loans are
preserved, with their loan/collateral/event/approval/payout/policy fingerprints
checked before and after initial preparation. Adding the ready opening also
preserves all nine then-existing loan rows.

These are starting states on 15 November. Your local review may change the draft
or add fictional payments. Do not reseed/reset the pack over those changes.

| Record | Starting state and expected facts | Review |
| --- | --- | --- |
| PL-A-00004 | ACTIVE; principal 45,000; one upfront month at 2% = 900; net payout 44,100. Standing LTV 80%, authorized exception 90% with its fictional reason. | [New loan with exception](http://localhost:8000/w/synthetic-development/loans/internal/4/) |
| PL-A-00005 | ACTIVE; principal 10,000; net payout 9,800. First saved as an unnumbered draft with no payout, then recorded on that same loan. | [Resumed draft result](http://localhost:8000/w/synthetic-development/loans/internal/5/) |
| Draft #6 | DRAFT; principal 20,000; no official number or payout. Kept for your interactive review. | [Inspect draft](http://localhost:8000/w/synthetic-development/loans/internal/6/), [review and Record loan](http://localhost:8000/w/synthetic-development/loans/internal/6/review-disburse/) |
| RV15-BOOK-001 | ACTIVE; original date 1 November; principal 12,000.50; monthly rate 1.5%; tenure six months; no upfront interest; deducted document charge 25; proceeds 11,975.50. Physical cash remains unconfirmed. | [Original book record](http://localhost:8000/w/synthetic-development/loans/internal/8/) |
| RV15-READY-001 | ACTIVE imported position; principal 1,000, interest/fees zero at review; checkpoint 14 November. Earlier transactions unavailable; no new payout. | [Imported active loan](http://localhost:8000/w/synthetic-development/loans/internal/14/), [ordinary payment page](http://localhost:8000/w/synthetic-development/loans/internal/14/repay/) |
| RV15-CLOSED-001 | CLOSED imported position; zero debt. Original principal, dates and earlier financial transactions remain unknown; returned custody is explicitly declared in the fictional owner review. | [Imported closed loan](http://localhost:8000/w/synthetic-development/loans/internal/12/) |
| RV15-OPEN-001 | ACTIVE imported position at a 15 November checkpoint; principal 1,000. This older date-only profile permits servicing after the checkpoint date. On 15 November the payment page must explain the restriction and block recording. | [Cutover boundary](http://localhost:8000/w/synthetic-development/loans/internal/10/), [restricted payment page](http://localhost:8000/w/synthetic-development/loans/internal/10/repay/) |

## Four review journeys

1. **New lending:** inspect the exception, principal, deductions and net amount.
   [New loan](http://localhost:8000/w/synthetic-development/loans/internal/create/?party=3&series=1)
   has one Record loan action and optional Save draft. Tenure starts collapsed;
   expanding it retains the entered value and existing validation.
2. **Save and resume:** compare the already resumed result with Draft #6. The
   latter must remain unnumbered and unpaid until you deliberately record it in
   this fictional environment. There is no extra approval/disbursal stage or
   second payout date/checkbox.
3. **Original agreement:** inspect RV15-BOOK-001. Its original number/date, 1.5%
   rate and six-month tenure must not become today's 2%/other defaults. It has
   recorded source proceeds, no invented native approval or confirmed physical
   cash. Current photos do not claim an original capture date.
4. **Imported positions:** review ready active, closed and cutover-boundary
   records. They use ordinary loan screens. The opening establishes a known
   balance without replaying an original payout; closed zero debt does not turn
   unknown original principal into zero. Date restrictions remain enforced.

The local Workspace has no monitoring policy configured. A No monitoring policy
message is its existing setup state; this pack checks entry and servicing rather
than claiming assessed collateral health. Original proceeds and today's collection
amount have different dates/purposes: RV15-BOOK-001 retains proceeds of 11,975.50,
while its collection amount on 15 November is 12,180.51, including 180.01 interest.

Make one punch list of incorrect amounts/states/dates, lost facts/photos,
confusing text or unnecessary steps. New features and deeper state/schema work
remain outside this release candidate.

## Preparation and concrete finding

Current and original-record cases use supported entry/review actions. The active
imports use fingerprinted opening preview/commit commands; closed entry uses the
published closed-position file parser, signed preview and admission. Import
source Party bindings are explicit and fictional. The one historical servicing
product is retired, so it adds no active choice to ordinary new lending.

Creation/import retries return their existing records. Only the two current loans
and original-book record have payout events. Imported positions use opening
evidence; the pending draft has no financial event. Generated source documents,
receipts and screenshots remain in local Temp/ignored task folders.

Review discovers HTTP 500 on the same-day opening payment GET. The servicing
reader correctly rejects that date, then the adapter calls `add_error` on an
unbound form. Django has no `cleaned_data` on that form, causing an AttributeError.
The narrow fix exposes the calculation error through page context on GET, retains
bound form errors on POST, and disables recording without a supported balance.
The cutover rule, financial services, contracts, grants and schema are unchanged.
All 37 selected opening/paper repayment cases pass, including three new HTTP
regressions for blocked GET, blocked POST without events and normal next-day GET.

An origin fetch on 15 November confirms main is still `5d88750b`, already an
ancestor of this task branch. Fetching performs no publication or hosted CI.
After verification, retain the scoped fix and this review record locally, refresh
the existing review image, and complete the owner's punch list before selecting
one PR revision for required hosted acceptance. This pack does not claim a
complete-suite run or production deployment.


## Verified local handoff

Fix source **`d8ac7392`** is committed locally and running at localhost in image
`bbb2b1b96a36df6db2486798870aad27730e0dcabb1b0139df9cc54e1d8a741a`.
The owner migration plan is empty. Runtime remains `rokkad_runtime`, without
superuser or BYPASSRLS. The existing database/media volumes and all three original
local loans remain; the temporary regression database/container and credentials
are removed. Draft #6 still has no financial event; imports each have one opening
event and no payout. The browser verification makes no financial submissions.

Password login and all 13 detail/review/payment URLs return HTTP 200. Twenty-six
fully styled desktop/mobile checks pass without horizontal overflow or JavaScript
errors. Browser fixtures supply the repository's exact SHA-384-verified Bootstrap
assets when the headless environment cannot reach the CDN; initial unstyled probes
are not the layout acceptance. Mobile screenshots of the closed position and
blocked payment page are inspected. The ready opening has payment enabled; the
cutover-date record displays its restriction with recording disabled.

Whole-candidate Ruff/Black passes for 42 changed Python files. Database-forbidden
collection verifies 3,246 Loans cases / 375 classes and complete three-shard
coverage; this is discovery, not full-suite execution. The local CI selector
correctly selects full acceptance with eight database jobs for the eventual PR;
none is dispatched. The final human punch list remains the owner's next step.
No further feature expansion, remote publication, merge or production deployment
occurs in this handoff.
