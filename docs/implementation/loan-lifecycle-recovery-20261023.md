---
status: implemented-local
owner: project
updated: 2026-10-23
tags: [loans, corrections, custody, origination, verification]
related: [../plans/loan-lifecycle-consolidation-20261023.md, loan-lifecycle-consistency-review-20261023.md, ../adr/2026-10-23-mistaken-whole-closure-correction.md]
---

# Loan lifecycle recovery and New loan guidance

The owner authorizes implementation after lifecycle analysis and before/after
review. These changes are local code with disposable-database/browser verification.
Production deployment and a real D00062 correction remain separate actions.
RA00692 is already resolved and is not changed again. Existing unrelated WhatsApp
and loan-list work is preserved.

After local review acceptance, the owner resumes FW-031. The
[account-wide density decision](../adr/2026-10-23-personal-application-density.md)
supersedes the entry-only/browser-storage scope described for the first increment
below. Final review, corrections, servicing, release and handover now share the
personal account preference. Accounts migration 0003 is an additional deployment
requirement; production remains unchanged.

## Delivered behavior

- Reversal assessment shares release-document, lifecycle, custody and catch-up
  checks with confirmation, without acquiring write locks in the read assessment.
  Opening reversals retain their existing date/profile/schedule checks. Confirmation
  still locks and rechecks. The optimistic safe-target message is removed.
- An eligible fully reversed native payout exposes **Resume payout correction**
  using the retained-native review already implemented. Discovering the separate
  original-paper correction no longer hides this action. Guidance distinguishes
  money already paid from an unpaid draft without inferring cash from loan state.
- Release detail separates the original unspecified handover, later assertion
  date, actual recording time/actor and current recorded custody. Original records
  remain unchanged. A blocked release reversal links to whole-closure review when
  the actor holds the required grants.
- **Correct… → Mistaken whole closure** requires explicit non-receipt, continuous
  custody, every identified item, source and reason. Preview runs the real command
  in a rolled-back savepoint and signs its source/actor/date/facts/impact. Confirmation
  rechecks all bindings under the existing loan/item locks. An identical authorized
  retry returns the same result. No affirmative facts are preselected.
- The correction compensates the false receipt and paired catch-up from the
  erroneous effective date, reactivates the original schedule and restores recorded
  IN_VAULT custody. Legitimate completed/cumulative recognition and genuine earlier
  receipts remain. Existing continuation calculates the current debt. The actor and
  recording time remain current. No payout, receipt, approval, new tenure or actual
  physical return is invented. A removed storage location stays unconfirmed.
- Independent completed groups are recognized from retained writer profile, bound
  batch identity, date, ownership, membership and original amount reconciliation.
  A payer label alone cannot establish independence. A previously reviewed shared
  receipt keeps that meaning. Unrelated independent members and the original header
  stay unchanged; combined or unresolved collection stays held for full reconciliation.
- Future genuine servicing can continue. Later handover selects the current
  unreversed release rather than counting historical corrected releases as active.
- **Initial Guided / Compact increment:** applied only to New loan entry. Guided was the default;
  Compact removes routine explanations, navigation and duplicate principal summaries
  while retaining fields, required evidence, warnings, amounts and actions. The same
  DOM controls preserve entered values and selected files when switching. The
  user-keyed browser preference is presentation only and survives reload and editor
  replacement. Edit draft and final review retain their existing presentation.
- The journey guide now describes approval numbering, retained identity, unnumbered
  split drafts, configured photo requirements and applicable price freshness. Its
  outdated raster diagram is replaced by a semantic lifecycle sequence; the original
  image file is retained unchanged.

Broader origination/final-review guidance, servicing/correction/release/handover
coverage and a global preference were initially deferred under
[FW-031](../plans/future-work.md#fw-031-broader-guided--compact-experience-retired).
The owner subsequently accepts the local increment and resumes that work. The
account-wide preference supersedes the original browser-local entry choice.

## Evidence, transfer and schema boundary

The [accepted correction contract](../adr/2026-10-23-mistaken-whole-closure-correction.md)
uses existing release reversal, obligation, custody and audit tables, with
`mistaken-closure-correction/1` evidence. Current dated custody excludes the exact
corrected assertions and retains the compensation. Regenerated release documents
disclose the false closure/return and use a changed fingerprint; original issued
copies remain exact.

[Servicing bundle 10](../contracts/loan-servicing-bundle-v10.md) adds explicit
validation/remapping for this graph while retaining the version-9 envelope and
underlying financial profiles. Earlier versions refuse the new correction claim.
Restoring a corrected later handover validates its retained assertion in its original
closed context before restoring the accepted current projection, atomically.
Exact native recovery retains its separate matching-schema/identity contract.

Loans **0101** binds and protects correction audit/custody/financial evidence,
requires a matching audit at transaction completion and prevents request reuse.
Data portability **0034** admits bundle 10. Both downgrades refuse retained new
evidence. There are no new business tables, roles or authorizations. These migrations
were first applied in the named disposable test database and subsequently in the
separate local browser-review copy described below. Production deployment
must use owner-only migration settings and compatible web/worker readers.

## Demonstrated source compatibility

A bounded production probe uses the existing restricted runtime role, database-
enforced READ ONLY and short statement/lock timeouts. It confirms D00062 has
`loan-opening-review/2`, `original-anniversary-upfront-inclusive/2`, one item, the
recorded-history-closure/1 PAPER_SETTLEMENT basis, and the later PAPER_CLOSED →
WITH_CUSTOMER assertion. Batch 46 has three independently evidenced settlements.
The probe neither previews nor posts a correction, calculates a real corrected
balance, changes defaults, nor rewrites any other historical record. The owner's
non-receipt/continuous-custody clarification remains operator evidence to review at
the real correction. The 21 October default-related adjustment does not prove a
physical handover or authorize a mass repair.

## Validation and limits

The named local database is `test_rokkad_lifecycle_implementation_20261023`.
The ignored runner and logs live under `.tmp/loan-lifecycle-implementation-20261023/`.
No suite runs against production or a normal business database.
After verification the named database is removed and its absence is confirmed in
the PostgreSQL catalog; `database-cleanup.json` retains that bounded result.

- The **115-test acceptance run** covers paper/native closure and batch behavior,
  opening continuation, retained payout recovery, delayed numbering, ordinary
  entry/review and the browser harness. The **51-test regression run** covers
  receipt/terminal/shared-batch correction and the combined opening/false-handover
  case. These are selected runs with some overlap, not a full Loans suite.
- Focused cases cover explicit facts, false affirmative types, real cash/uncertain
  custody refusal, preview rollback, changed review facts, late-failure rollback,
  exactly-once retries, blank HTTP attestations, CSRF and action authorization,
  immutable evidence and missing-context reads/DML under a restricted role.
- Native monthly policy 2, aggregate opening review 2 and recorded anniversary
  profiles 1, 2 and 3 retain their source-specific interest. The recorded cases
  continue through a genuine later repayment, closure and handover. Compound,
  legacy native, earlier financial revisions and connected unsupported histories
  remain held. No current interest is fabricated for an unsupported case.
- Both plain and later-handover correction shapes pass bundle-10 transfer,
  no-downgrade, re-export and exact Workspace recovery, comparing retained rows,
  files, reconciliation, schema and guard hashes. Recovery runs under the owner
  test connection; transfer and adversarial isolation retain restricted roles.
- The actual Django entry/edit/error/review/setup screens are checked at 1,365,
  1,024 and 390 pixels with intercepted offline assets, no duplicate IDs, no
  horizontal overflow and no page errors. Guided / Compact retains text/photo
  inputs, mandatory amounts and user choice on reload. Desktop/phone screenshots
  are inspected under `outputs/origination-guidance-20261023/`.

Source-level permission/boundary checks, Ruff/Black, migration drift, documentation
links and preserved originals are checked separately. Full production browser,
physical storage/print acceptance, deployment and a real customer correction are
not claimed by local automated verification.

## Local browser review

The current checkout runs at `http://127.0.0.1:8000`. Open
`http://127.0.0.1:8000/w/jcl-13/loans/internal/create/?entry=direct` and sign in
with the existing local development account. Guided / Compact appears at the top
of Workspace/account pages. The subsequent FW-031 increment extends it through
final review, corrections, servicing, release and handover.

The separate database is `rokkad_lifecycle_review_20261023`, restored from a
read-only local development snapshot. Owner-only migrations update this copy;
original loan identity/state, event payload and numbering fingerprints remain
unchanged. Web requests assert loopback and a restricted non-superuser,
non-BYPASSRLS role. Shared development and production are unchanged.

The copied jcl-13 trial had expired and no usable license was configured.
An ordinary audited access decision grants 14 days in this copy, and fictional
license/series/policy/borrower configuration makes entry review usable without
altering original licenses or posting a loan. Existing local account credentials
were initially retained. At the owner's local login-recovery request, only the
copied workspace owner's password is reset to a generated review password;
no password is recorded in tracked documentation. Ordinary password login with
CSRF protection reaches New loan successfully. This loopback HTTP profile
explicitly disables Secure cookie flags, with CSRF protection left enabled.
Cookies/cache/media are separate, mail is captured, payment and
platform WhatsApp dispatch are disabled, and no workers are started. Historical
media is not copied. Authenticated HTTP checks confirm dashboard and New loan
return 200, with guidance controls/script present; the temporary verification
session is removed. Prior browser interaction verification remains recorded above.

Task scripts, private snapshot, manifest, logs and PID are ignored artifacts in
`.tmp/loan-lifecycle-local-review-20261023/`. Restart from the repository root,
after stopping any existing server on port 8000:

```powershell
.\.venv314\Scripts\python.exe .tmp/loan-lifecycle-local-review-20261023/serve_review.py
```
