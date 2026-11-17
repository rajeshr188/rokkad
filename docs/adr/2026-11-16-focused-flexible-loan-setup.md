---
status: accepted-local
owner: project
updated: 2026-11-16
tags: [onboarding, loans, defaults, products, setup]
related: [2026-11-16-restore-production-loan-behavior.md, 2026-10-17-business-lending-terms-and-entry-preferences.md]
---

# Focus setup on flexible bullet lending and reviewed business defaults

The owner approves improving all eight setup-to-monitoring sections and confirms
that flexible bullet loans allow principal part-payments before final closure.
Use the existing GOLD-FLEXIBLE/FLEXIBLE_PARTIAL_PAYMENT definition. Keep restored
production loan origination, financial events, approval/disbursal/reversal/renewal,
frozen agreements, permissions, RLS and recovery contracts. The release stays held.

New Workspace creation prepares only the flexible product as DRAFT. Activation
still requires its existing authorized action. An optional primary-only argument
reuses the existing idempotent seeder; explicit historical catalogue/operator
seeding remains compatible. Do not delete other products, retarget old loans,
retire active products automatically or change existing product terms. Existing
active products stay visible; other retained versions are available in a disclosure.
Use annotated loan counts instead of prefetching every loan into the setup page.

Present saved entry intent separately from onboarding navigation. The setup page
shows actual Workspace defaults and links to existing reviewed settings actions.
Do not add a per-series intent, a new workflow stage or a new setup-completion
model. Commercial access, configuration permission and lending readiness remain
independent. Optional WhatsApp setup is a disclosure, not an early lending hurdle.

Use Lending rules for the owner-facing calculation configuration. Essential-first
form groups show monthly interest, usual tenure, collateral value/limit and start
date. Licence/register/end-date overrides and detailed calculation/rounding remain
available; applicable overrides and field errors expand their disclosure. Existing
field names, validation, signed review and service inputs are unchanged. Keep the
ratio input contract explicit and show formatted percentages in summaries; do not
silently reinterpret existing numeric submissions or signatures.

Suggested financial values are visibly unsaved. Confirmation uses the existing
atomic calculation-plus-selected-rate service. Existing settings prefill from
their resolved source. No GET creates policies, activates products, starts trials,
adds charges, changes numbering or fills historical coverage. Fees are an explicit
separate charge action. Do not infer that missing fee rows establish a business's
actual historic charges. Preserve genuine historical paper agreement handling.

Missing lending-rule errors identify the actual date and register/licence where
available, explain start dates/overrides and retain actual paper dates. Missing
monthly-interest errors distinguish those percentages from buying prices. Keep
series/licence/Workspace precedence and all financial eligibility checks intact.
Explain general readiness as today's available configuration, not a guarantee
for every series, date or metal. Numbering guidance protects previously used ranges.

Metal prices are labelled buying prices for valuation; entry requirements explain
their distinction from monthly interest. Monitoring is a separate current-warning
setup, using existing reviewed policy services. Correct the guided monitoring link
to its actual section. First-time setup opens the proposed warnings; existing
policies retain their values and amendment path. Policy coverage does not claim
fresh evidence, assessment execution or notification delivery.

Implement through current Django views, selectors, services and templates, with
no new framework, policy table, migration or separate lending engine. Validate
new/existing Workspace setup, explicit product activation and retry/rollback,
saved defaults, dated overrides, source-aware errors, financial/recovery guards,
permissions/RLS and desktop/mobile/no-JavaScript access. Record actual acceptance
and Git/publication state in Status; no hosted CI or deployment is selected here.

## Authorized consolidation follow-up

After the [eight-stage audit](../implementation/setup-to-monitoring-simplification-assessment-20261116.md),
the owner selects removal of unused onboarding work, duplicate navigation,
unnecessary portfolio reads and the redundant register-rate editor/writer.
Business setup owns the live summary. The dashboard retains an authorized,
dismissible reminder linking there; it no longer calculates a separate progress
score or scans lending/monitoring on each visit. Existing manual complete,
dismiss and reopen state is retained. A configured Workspace may still see this
lightweight reminder until it is dismissed or marked complete. Team invitations
remain optional; borrower guidance and command-side borrower checks remain.

Portfolio assessment/evidence diagnostics belong in Loan health. Basic setup
retains monitoring-policy coverage, independently of permission to lend, without
loading the full portfolio. No cache or persisted readiness model is introduced.
One reviewed rate writer serves Workspace/licence/register changes. A narrow
adapter retains the old paired-metal POST fields and signed review kind for open
forms and successful retries; it does not retain a second editor or writer.
Preserve atomic writes, actor/scope/date audit, locks, stale-review checks and
frozen financial agreements. Quote-age settings and their existing defaults are
unchanged; explain their buying-price purpose and historical exceptions.
