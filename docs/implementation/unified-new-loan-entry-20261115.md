---
status: verified-local
owner: loans
updated: 2026-11-15
tags: [loans, simplification, origination, validation]
related: [../adr/2026-11-15-unified-new-loan-original-details.md, single-record-loan-action-20261115.md, pawn-lending-simplification-audit-20261114.md]
---

# Unified New loan and original record details

The owner reviews the first local Record loan increment, identifies remaining
entry paths around payout evidence, and authorizes the recommended unification.
This extends `b77be01d` on `work/pawn-simplification-batch-20261114` in the same
checkout. Remote integration information remains cached. No publication, hosted
CI, main integration, production operation or business database migration is selected.

## Operator behavior

New loan always starts with the ordinary ticket editor. **Original loan details**
accepts an existing record's original number and reveals its actual agreement and
source fields in that editor. **Record loan** and **Save draft** apply to both.
There is no Workspace path selector, separate approval/disbursal action, new payout
checkbox or duplicate payout date. The loan date remains the actual business date;
recording time and actor remain separately auditable.

Entering an original number preserves customer, register, product, date, collateral,
principal and entered tenure/rate exceptions. Default suggestions cannot silently
replace typed terms. Different actual terms retain the existing source-explanation
requirement. Current collateral photos remain current evidence, not proof of an
original capture date. Historical amounts distinguish proceeds from physical cash;
unknown cash must not become an invented payout. Earlier receipts/closure remain
optional supported history, with the same financial and custody requirements.

JavaScript refreshes move actual selected file inputs into the updated editor.
Without JavaScript, Apply original details submits the same form; a full reload
requires reselecting newly attached files and displays the existing warning.
An old completed-entry form whose required number is cleared stays source entry
with validation errors; it must not silently become new lending.

Saved original-record drafts offer Record loan and retain their loan/item/photo
identities, saved original data and revision checks. Changed facts/photos still
need saving before recording. Old signed review/confirm requests, old explicit
source links, archive admission and specialist native recovery keep their original
validation; they are not reinterpreted as a new ordinary recording instruction.

At the owner's subsequent request, tenure is collapsed by default in both entry
presentations, showing its existing value and Change in the summary. Errors open
it automatically; fields remain enabled and editable under the existing rules.
Paper calculation refreshes preserve an expanded tenure disclosure. Six
subsequent database-forbidden render checks verify unbound, valid and invalid
forms. This presentation follow-up occurs after the 236-case run below; it does
not change financial inputs or validators.

## Engineering and server impact

- Removed the entry-path setup form/navigation and orphaned conflict-block page.
  Old entry-setting POSTs return 410 without changing saved settings.
- New loan and effective lending-term presentation no longer query the Workspace
  entry preference or resolve it across running registers. Conflicting legacy
  settings cannot block entry or setup. The new optional number field has no
  database lookup. No measured server-memory reduction is claimed.
- Both presentations use the existing creation UUID. A signed native form can
  produce a source intent with that same actor/Workspace-bound UUID. Existing
  Workspace locks serialize the writers; completed saves are recovered before
  changed values or files are revalidated. Changing original details cannot
  create a second loan from the same form.
- The recording service invokes existing preview and guarded admission together.
  Their financial calculations, source validation, signed review checks, permanent
  numbering, rollback and external photo compensation remain authoritative.
  Views do not perform posting. No new engine, model, worker, package, browser
  storage or opposite-form cache is introduced.
- Eleven financial/model/calculator/reader files are byte-identical to `b77be01d`.
  Existing creation and photo functions are AST-identical; only the bridging and
  single-action helpers are added. Schema and control-plane source are unchanged.

Preference rows/portable formats and compatibility readers remain for historical
recovery; this is not deletion of old source evidence. APPROVED and internal
approval-linked contracts retain the compatibility boundary of the first increment.
Unsupported historical agreements/graphs remain blocked by their existing rules.

## Local validation and delivery

The first current-lending/setup/preparation selection passes 92 tests. Follow-up
checks find and correct a setup template conditional, missing source-entry defaults
and outdated fixture assumptions/retired-label assertions. Raw unsuccessful receipts
are retained. The final relevant selection passes **236 tests**, with zero failures, errors or
skips. It includes the 14 new unified-entry cases, current/original recording,
draft revisions, numbering/concurrency, LTV, closing, recovery/portability and
two maintained setup/origination browser layout checks.

Two real-browser cases pass all six current/original-record journeys at 1440px,
390px and 390px without JavaScript. Each records one ACTIVE loan with one payout,
the correct date and its photo; original records keep their original numbers and
have no invented native approval. There is no extra payout checkbox/date,
horizontal overflow or JavaScript error. The generated journey image is inspected.

Local quality, JavaScript syntax, 36 CI/shard/result/boundary guards, dependency
pins, preserved archive originals and repository hygiene pass. Database-forbidden
discovery verifies 3,243 Loans cases / 374 classes and full three-shard coverage;
discovery is not execution of that full suite. Private task receipts and fictional
screenshots stay in local Temp/ignored task folders, never versioned customer data.

Keep all changes local until publication is selected. After the verified scoped
commit, rebuild the existing `rokkad-dev` review service at that revision, check
its migration plan and HTTP/static identity, and retain its existing synthetic
database/media volumes. A future fresh integration review precedes one final PR
with exact-revision checks. A local commit or image rebuild does not deploy production.


The scoped source checkpoint is **`9106aa45`**. At that checkpoint, the local web image
`9348cb83caefef331f85f96e9cdf80a9300fc18ac35db1d73b2fe561b39e2a1d`
is labelled with that full revision and serves `http://localhost:8000` at the
initial review checkpoint. The [release review pack](local-release-review-pack-20261115.md)
tracks the later current candidate. The
owner migration plan is empty; web still uses `rokkad_runtime` without superuser
or BYPASSRLS. Existing synthetic data/media remain. Password login and five
changed/adjacent pages pass HTTP checks; the submit scripts and journey image
match source over HTTP. Four further read-only Chromium checks confirm current
and original-record tenure collapse/expansion at desktop/mobile, including
preservation through source recalculation. No financial submission is made by
those final presentation checks. The task-owned temporary test database and its
credentials are removed after acceptance; receipts remain privately retained.
The following scoped documentation checkpoint records this completed local
refresh. Git/source publication and all production operations remain held.
