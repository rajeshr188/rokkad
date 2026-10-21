---
status: active
owner: project
updated: 2026-10-21
tags: [loans, printing, integration, ci]
related: [loan-ticket-setup-20261020.md, ticket-starter-library-20261021.md, ../flows/document-printing-workflows.md]
---

# Printing PR follow-up integration

The owner approves preparing the completed printing changes for release: review
locally, commit the follow-ups, reconcile current main, update PR #5 and run fresh
CI. Physical printer acceptance requires an operator and remains distinct from
software checks. This scope does not merge the PR or deploy production.

## Candidate contents

The existing guided setup/preview/profile fix, complete workflow reuse, alignment
PDFs, seven fictional cases and editor nudges remain. The follow-ups add:

- safe reviewed deletion of never-published unused layout/paper drafts, active
  assignment labels and signed retirement-impact confirmation;
- preserved Classic A4 fixed-renderer and Compact A5 editable ready-made samples;
- complete neutral JCL-style plain-form and JSK-style preprinted examples, copied
  through the existing pack importer into two inactive destination-owned drafts.

Existing source approval, data-view permission, tenant scope, evidence checks,
paired activation and saved exact-PDF reprints remain authoritative. No migration,
dependency, production setting, client layout or business-record change is included.

## Preservation and starting evidence

The original `a07d96e0` printing checkpoint and review port 8131 remain intact.
The PR branch starts this update at `53e5d6f2`, with 34 follow-up paths saved in an
ignored byte-copy/hash checkpoint before Git changes. The fetched main baseline is
`5b9d5ac6`. The dirty root checkout and its unrelated WhatsApp work remain separate.
Local ports 8133/8134 use a restricted role against fictional review data; the
latest read-only check retains active assignments 57→80 and 39→63 and zero loans,
Parties and official issues. No existing review draft is discarded.

Before integration, 259 focused printing/setup/concurrency/navigation cases pass,
as do Ruff, changed-file Black, dependency pins, application boundaries, current
documentation/archive/hygiene checks and 16 CI guards. Earlier PR CI at `53e5d6f2`
does not cover the follow-ups. Integration checks and the new remote run are
recorded below when complete.

## Physical acceptance

The operator is asked to print the selected A4/A5 alignment aid and fictional
sample on the actual printer using Actual size / 100%, one PDF page per sheet.
Record paper/printer, horizontal and vertical 100 mm ruler measurements, both-copy
placement and stationery alignment. Test intended feed/flip settings for any
duplex variant separately. A browser/PDF review does not establish these results.
The owner reports: "both 100 mm rulers measure correctly". Record this as a
successful physical scale check only. The printer/paper, copy placement and
stationery alignment were not specified and remain unconfirmed.

## Follow-up checkpoint and main reconciliation

The 35 reviewed follow-up paths are committed as `c64a49af`. The merge with fetched
main `5b9d5ac6` preserves its released preparation/report/monitoring changes. The
sole textual conflict is Status: retain both the printing and delivered-main
sections. The Loans URL additions merge automatically. Integrated checks and
fresh PR CI follow this merge.

An operator encounters `NoReverseMatch` for `ticket_starter_library` on local
Documents & printing. Port 8133 was still running an older no-reload Python URL
configuration against newer template files. Restart only that identified printing
review process. The documents page and starter-library link now resolve in the
browser; no printing configuration or business records are changed to repair it.

## Integrated acceptance

Merge `a3524625` incorporates main `5b9d5ac6`. All 259 focused printing/setup,
issuance/history, imported-source, autofit, concurrency and Khata navigation tests
pass on this combined source in 74.085 seconds using the isolated test database.
Serial Black on 21 PR Python paths, Ruff, dependency pins, app boundaries, current
documentation/archive/hygiene checks and all 16 CI guard tests pass. The PR diff
contains no migration, dependency, CI policy or WhatsApp path. Exact-source fresh
remote checks are tracked on [PR #5](https://github.com/rajeshr188/rokkad/pull/5);
the earlier `53e5d6f2` CI result remains historical.

Before further browser review, take a verified custom-format backup of the named
fictional loopback database. Apply main's existing Loans 0098/0099/0100 through
`django_project.settings.migration`; preserve every existing revision/asset hash,
assignment and the zero loan/Party/issue counts. The web role remains restricted.
This updates the rehearsal schema to match the integrated source; it adds no
migration to this printing PR and does not touch any development/production
business database. Reloading an already-open pre-migration detail error now shows
the ordinary revision page. Both review ports retain their existing session and
local artwork storage; original port 8131/source checkpoint remains independent.

## Concurrency correction during final review

A new real two-connection probe reproduces a deadlock between draft deletion and
paired activation: deletion holds the revision and commits an audit FK check,
while activation holds the Workspace with `FOR UPDATE` and waits for that revision.
Change only the Workspace serialization lock to `FOR NO KEY UPDATE` in ordinary
paired activation, preset materialization and complete-workflow import. Competing
configuration writers remain serialized; audit FK `KEY SHARE` checks can complete.
Revision/parent locks, authorization, immutable evidence and stale-review checks
are unchanged. No schema or financial changes are needed.

Add durable two-connection tests for deletion versus saved-pair and preset
activation, and simultaneous example imports retaining distinct layout/profile
names and inactive drafts. The existing competing-activation test still verifies
one complete active pair. The initial CI run at `6b61e61e` is superseded by the
corrected candidate; current exact-source results are tracked on PR #5.

The corrected combined source passes all 262 focused tests in 112.515 seconds,
including the three new real-connection regressions and the existing competing
activation/issuance coverage. Black covers 22 PR Python paths; Ruff, dependency,
boundaries, documentation/archive/hygiene and 16 CI guard checks also pass. After
refreshing the no-reload servers, repeat the authenticated GET checks against the
same preserved fictional review configuration. No additional migration is needed.

## Retention correction during final review

An executed-callback probe also reproduces global `django-cleanup` bypassing the
draft service's storage guards: deleting a legacy draft asset that shares a
published storage name unlinks that published artwork. Clear file names on the
doomed draft asset rows inside the existing transaction before collecting their
deletions. The existing vetted exact/unshared after-commit callbacks then remain
the only removals, and rollback restores the names. Do not disconnect global
signals or change ordinary asset replacement behavior.

Two added tests execute real callbacks and retain (1) artwork in the deleted
draft's own namespace referenced by a published clone, and (2) unshared artwork
outside the deleted revision's namespace. Strengthen rollback coverage to check
restored database file names as well as rows/audit/files. The four targeted
retention/rollback/ordinary-cleanup checks pass. Earlier candidates are superseded;
current source and fresh full CI remain tracked on PR #5.

The final retention-corrected source passes all 264 focused tests in 78.407
seconds. Black on 22 PR Python paths, Ruff, dependency pins, boundaries,
documentation/archive/hygiene and all 16 CI guards pass. No global cleanup setting,
dependency or migration changes. Earlier runs remain historical; PR #5 links the
fresh exact-source acceptance for the complete correction.
