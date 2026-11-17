---
status: active
owner: project
updated: 2026-11-17
tags: [mvp, onboarding, usability, loans]
related: [../adr/2026-11-16-focused-flexible-loan-setup.md, ../flows/loan-journey.md, ../STATUS.md]
---

# MVP onboarding and first-loan usability review

## Review boundary

The fictional port-8004 Workspace was reviewed as a new owner would encounter it:
business identity, starting path, licence and numbering, repayment type, lending
rules, final review, customer creation, first-loan entry and the handoff into
servicing and monitoring. The existing active-loan repayment and release journeys
were also checked. No loan, payout, repayment, release, notice or risk assessment
was submitted. Production was not accessed or changed.

The fictional Workspace was made representative of the approved MVP through the
existing audited product services: its active single-payment bullet version was
retired and its existing flexible partial-payment draft was activated. Historical
loan bindings were not changed.

## Outcome

The MVP has a usable first-business path. The six guided steps have one clear
progression, distinguish required lending configuration from optional finishing
work and end with an obvious first-loan action. The customer form is especially
strong: it asks for a name and record type first, keeps contact, relation, photo,
address and identity evidence optional, warns about duplicates and explains the
next step. New-loan entry then keeps valuation guidance, LTV, staff appraisal and
payout review together without silently recording money.

The review found four concrete presentation gaps. Unknown collateral coverage
looked like zero when no assessment was current. Closed Workspace WhatsApp setup
was still promoted above every onboarding step. An already-active repayment type
was described as awaiting enablement. Ordinary loan entry exposed the internal
`GOLD-FLEXIBLE v1` code. These are corrected locally without changing a financial
rule, permission, stored agreement or workflow transition.

## Remaining usability backlog

### Before final MVP acceptance

1. Complete the focused PostgreSQL regression run for the Loan Health empty-current
   assessment case and the two new onboarding presentation assertions.
2. Re-run the established desktop, mobile and no-JavaScript setup/new-loan browser
   checks on the exact PR revision.
3. Use a clean first-Workspace fixture in final acceptance so readiness starts
   incomplete and the reviewer must complete each required step. The retained
   configured fixture proves continuation, not first-time completion.

### Worth improving after the verified checkpoint

- Prefer “customer” in ordinary lending navigation while retaining Party as the
  broader domain model where non-customer roles genuinely appear.
- Explain “licence / register series” once in plain business language and keep
  internal-looking fictional identifiers out of owner-facing acceptance data.
- Shorten monitoring copy in onboarding to the decision an owner must make. Keep
  saved-policy versions, evidence freshness and assessment diagnostics in Loan
  Health, where they are operationally relevant.
- Standardize the visible noun spelling to “licence” for the India-facing UI while
  leaving model and API identifiers unchanged.
- Consider showing completed step marks in the six-step header. The saved summary
  already has authoritative readiness; any visual marks must reuse it rather than
  create another completion state.

These items are presentation work. They do not authorize simplifying dated policy
resolution, licence evidence, numbering safeguards, approval/payout confirmation,
tenant isolation or immutable loan agreements.
