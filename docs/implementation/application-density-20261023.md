---
status: retired
owner: project
updated: 2026-10-23
tags: [accounts, loans, ux, preferences, verification]
related: [../adr/2026-10-23-personal-application-density.md, loan-lifecycle-recovery-20261023.md]
---

# FW-031: Guided and Compact across the application

> **Retired 7 November 2026:** The owner requested one consistent application
> presentation and removal of Guided/Compact everywhere. The preference control,
> account setting, endpoint, profile field and density styles were removed. The
> current decision is in [ADR 2026-11-07](../adr/2026-11-07-remove-application-density-choice.md).

This work was called FW-029 on the older local checkpoint. Current main already
uses FW-029 for larger report exports; integration preserves that published entry
and assigns Guided / Compact FW-031. Earlier user approvals retain their meaning.

After reviewing and accepting New loan locally, the owner resumes FW-031 and asks
for one combined commit with the lifecycle recovery work. This completes the local
presentation scope; deployment and any real customer correction remain separate.

## Behavior

Guided is the default. The Application view switch saves Guided / Compact to the
signed-in user's account, across Workspaces and devices. My account has the same
preference as an ordinary form, including without JavaScript. There is one
preference, with no automatic experience classification or per-screen mode.
The earlier browser-local New loan choice is retired without silently promoting
it to a broader account choice. Other open pages pick up a saved choice on their
next navigation/reload; there is no polling or cross-tab synchronization.

| Screen | Compact presentation | Facts that remain visible |
|---|---|---|
| New loan and Edit draft | Routine entry copy/navigation and duplicate principal summary removed | Same controls, photos, amounts, valuation errors and review actions |
| Final review | Optional calculation/source explanations collapse | Customer, date, terms, items, key charging rules, deductions, net payout and confirmation |
| Corrections | Optional document/history explanations collapse | Before/after debt, reason/reference, checked items, custody, blockers and confirmation |
| Repayment | Optional allocation-evidence explanation collapses | Dated balance, actual allocation, preview, warnings and receipt action |
| Full release | Optional memo-finding guidance collapses | Exact settlement, interest, collateral list, concession controls and actual collection/handover confirmation |
| Handover | Optional review-process explanation collapses | Financially closed status, actual date, recipient, source, items and confirmation |
| Other authenticated application pages | Tighter card/table/page spacing | Existing actions, fields, errors and content |

Guidance uses native details/summary controls. Guided expands marked optional
explanations; Compact closes them, and a keyboard user can reopen one without
changing mode. Density never closes disclosures containing business inputs or
errors. Paper final-review transaction amounts are always shown, rather than
being grouped inside the older collapsed recording-details disclosure.

The quick switch posts its own small form, leaving business inputs and selected
files in place. Buttons are disabled while saving to avoid racing changes. A
failed, rejected or expired-session response retains the last confirmed view and
shows a retry message. It never submits the underlying loan form or changes an
amount, date, source meaning, permission or command. Generated documents retain
their existing independent print/profile behavior.

## Persistence and release boundary

Accounts migration **0003** adds `UserProfile.ui_density` and its database enum
constraint. The authenticated POST validates the value and updates only the
current user's density column. Forged user/profile/Workspace inputs cannot target
another account or grant authority. CSRF remains required; GET cannot write.
The normal form validates errors and rejects external return redirects.

The preference is global personal state on the existing profile, not a new
Workspace table or business setting. No generic preference framework, financial
migration, servicing-bundle version or authorization is added for FW-031.
Deploy the owner-only Accounts migration along with the lifecycle work's Loans
0101/data_portability 0034, then compatible web/worker code. Web/workers must
continue using the restricted runtime role.

## Verification and local review

The final **77-test acceptance run** covers account/profile boundaries, saved
preference across independent sessions, ordinary no-JavaScript form behavior,
CSRF/invalid/forged input, unchanged Viewer restrictions, origination entry/edit/
review, paper recording and native/opening/recorded mistaken-closure workflows.
Two additional bundle-transfer/re-export/exact-recovery cases pass with the new
account schema, including the later-handover correction shape.

Two browser checks capture actual Django fictional fixtures for 14 screens
at 1,365, 1,024 and 390 pixels. Intercepted offline requests replay actual density
endpoint responses. They check values/photos, unchanged business controls, visible
financial/custody facts, keyboard disclosures, failed-save recovery and no page
errors, duplicate IDs or horizontal overflow. Desktop/phone renders are inspected
under `outputs/application-density-20261023/` and
`outputs/application-density-lifecycle-20261023/`. These are browser-layout checks,
not production or physical handover acceptance.

The actual loopback review server separately passes a real CSRF-protected density
POST and independent-session account/New loan reads under its restricted role.
The original preference is restored and temporary verification sessions removed.
The existing review login is unchanged. Review at
`http://127.0.0.1:8000/w/jcl-13/loans/internal/create/?entry=direct` or
`http://127.0.0.1:8000/orgs/account/settings/#application-density`.

Checks/logs and disposable database artifacts are ignored files under
`.tmp/fw029-20261023/`. Selected tests use only `test_rokkad_fw029_20261023`,
subsequently removed with catalog absence verified. The separate
`rokkad_lifecycle_review_20261023` review copy remains available.
Ruff/Black, application boundaries, migration drift, local documentation links,
preserved originals and whitespace checks pass separately.
