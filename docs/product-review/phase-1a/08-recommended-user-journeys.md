---
status: review
owner: project
updated: 2026-12-22
tags: [phase-1a, product-review]
---

# Proposed paths to test

These are design sketches using existing pages. Compare [current user journeys](03-current-user-journeys.md) and [workflow efficiency benchmarks](05-workflow-efficiency-benchmarks.md). Brackets denote links or actions. Values illustrate separate fixtures.

## Morning review

Today, Home → Monitoring or Loan health → interpret coverage → find rate impact separately. Proposed, Home → named exception → affected ticket → return with filters.

~~~text
[Ticket / name / phone             ] [Find] [New pledge]
Today     [Update rates]     Price date and missing quotes
Outstanding principal       Collected interest • period
Maturity overdue 2,066      Interest age • not assessed
[Check coverage]            [Review unresolved packets]
[Gold / Silver] [Current / −5 / −10 / −15 / −20 / −25%]
Comparable n/N    Excluded debt ₹…    Positive deficits ₹…
Reason       Ticket    Borrower    Due    Value    Shortfall
[Open]       …         …           …      …        …
~~~

Use separate links to missing, unpriced and undersecured sets. A scenario never writes rates. Return preserves metal and shock. Keep aggregate debt independent of visible page.

## Customer arrives

Today, search → cards → balance mode or detail → profile → issue. Proposed, search → confirm identity and debt → service or repeat pledge.

~~~text
[Search] [Active] [Filters]                  [Back to results]
Ticket   Name + masked phone    Due as of date   Packet   [Open]
Selected borrower • open principal • held items    [New pledge]
Metal | gross − deductions | net | purity | pure g | rate date
Indicative value    Requested sum    LTV    Existing exposure
[Review terms] → [Issue once] → [Print / label]
~~~

For a new borrower create once after duplicate review and return selected. On mobile use two lines per result, then one full-width action. No default choice among similar names. Historical entry keeps its explicit date and source reference.

## Servicing and pickup

Today, open form → confirm handover → discover hold. Proposed, eligibility → review money → eligible pickup. Preserve valid payment-only and later collection paths.

~~~text
Ticket • borrower          Due today ₹…      [History]
Packet BOX9    HOLD • unresolved discrepancy   [View evidence]
Interest ₹…    Principal ₹…    Concession ₹…    Remaining ₹…
[Review payment]     Pickup unavailable while held
~~~

For clean tickets show selected items and remaining articles before confirmation. Renewal previews old settlement and successor terms. Show receipt and linked correction eligibility after save. On conflict return focus to the new reason. Never encourage repeating a payment on an uncertain result.

## Batch, vault and close

~~~text
[Paste tickets] → [Review prerequisites] → [Save eligible]
20 reviewed    13 ready    1 hold    6 need numbering
Ticket | Due | Received | Difference | Pickup | Reason / fix
After save     13 receipts    [Review unresolved only]
~~~

Retain independent saves. For vault work, locate → scan → confirm result and operator → inspect duplicate or discrepancy → owner reviews exceptions → sign → resolve separately. Show earlier unresolved holds separately from this count's results. At close, reconcile receipts and pickups → check exceptions → preview scoped report → prepare copy → verify recovery separately. Do not add a second register.
