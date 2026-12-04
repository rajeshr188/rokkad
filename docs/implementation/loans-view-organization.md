---
status: active
owner: project
updated: 2026-12-03
tags: [loans, architecture, maintenance]
---

# Loans view organization

Loans URLs and Workspace route wrappers import the decorated handlers directly
from their feature modules. The earlier `views.py` re-export module has been
removed. URL names, patterns and callback bindings are preserved.
Business rules remain in existing services, selectors, forms and domain code.

## Where to make changes

All paths below are relative to `apps/tenant_apps/loans/web/`.

| Responsibility | Module |
| --- | --- |
| Product catalog | `product_setup.py` |
| Economic, interest, fee and monitoring setup | `economic_setup.py` |
| License evidence, renewal and series numbering setup | `license_setup.py` |
| Print-profile creation, publication, assignment and preview | `print_profile_setup.py` |
| Layout setup, flow/overlay editors, assets, packs and preview | `document_layout_setup.py` |
| Shared preview asset loading | `document_assets.py` |
| Issued-document list, detail and stored artifact download | `document_issues.py` |
| Loan, repayment, release, auction and renewal PDF responses | `loan_documents.py` |
| Loan list, detail, primary action and event rows | `pawn_reads.py` |
| Shared loan lookup and display permission checks | `pawn_read_helpers.py` |
| Collateral photos/labels/scans, storage and physical verification pages | `pawn_custody_views.py` |
| Batch/single risk refresh | `risk_refresh.py` |
| Draft transfer to active license/series setup | `pawn_setup_actions.py` |
| Operational-notice retry for both licenses and custody | `operational_notice_actions.py` |

The feature modules also own draft, financial, release, auction, renewal,
custody mutation, communication, funding, reports and operations handlers.

## Dependency rules

- Keep public URL names stable and import callbacks from their owning modules.
- Put shared helpers in the module that owns their responsibility.
- Keep Workspace lookups and permission decorators with their handlers. Moving
  files does not authorize changing role grants, license scope or data isolation.
- Patch service dependencies in tests at the module where the handler uses them.
- Import interest, full release and renewal from their owning service modules
  (`pawn_interest`, `pawn_release` and `pawn_renewals`).
- Import draft split, obligation and reversal helpers from their owning service
  modules. The package initializer dropped unused forwarding names for those
  workflows and other services.
- Rendering, publication, document evidence and financial rules still belong to
  the existing services; the extraction does not change them.

## Forms and validation

Feature handlers import their form classes from the owning modules.

| Responsibility | Module |
| --- | --- |
| Layouts, editing blocks, assets and print profiles | `web/document_forms.py` |
| Licence creation, renewal and register setup | `web/license_forms.py` |
| Calculation rules, fees and monitoring policy | `web/economic_forms.py` |
| Calculation inputs shared by current defaults, dated rules and earlier agreements | `web/lending_rule_fields.py` |
| Funding draft, activation, repayment, closure and correction | `web/funding_forms.py` |
| Storage and physical verification | `web/custody_forms.py` |
| Pawn intake and lifecycle forms | `forms.py` |

The form modules depend on models and their validation contracts.
Services own record changes, numbering and workflow authorization.
Each form gets its own copy of a shared field so it can set its own labels,
required values and inheritance choices.

## Verification

The original extraction moved 56 functions into nine modules with identical
function and decorator ASTs. The re-export retirement verified all 243 Loans
paths and 19 top-level Workspace loan wrappers against their previous routes
and decorated callbacks. Regression results are recorded in [Status](../STATUS.md).

This completes the selected Loans view cleanup, not every possible R12 refactor.
The broader [review](../architecture/2026-09-09-project-review.md) also identifies
orgs views and large model/form/renewal-service files. Those require separate
responsibility and dependency reviews; size alone does not justify splitting them.
Razorpay, optional license scoping and physical-device acceptance remain deferred
under the [hardening plan](../plans/project-hardening.md).
