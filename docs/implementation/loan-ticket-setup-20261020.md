---
status: implemented-locally
owner: project
updated: 2026-10-21
tags: [loans, documents, printing, onboarding]
related: [../STATUS.md, ../adr/2026-10-20-ticket-setup-samples-and-paper-presets.md, ../flows/loan-document-printing.md]
---

# Guided loan-ticket setup

Implemented in isolated branch `work/ticket-setup-20261020`, worktree
`.worktrees/ticket-setup-20261020`, based on `2635d642`. Root WhatsApp work remains
untouched. This follows the [dated review](loan-ticket-setup-review-20261019.md);
its original findings and historical test counts remain unchanged.

## User experience

Settings → Documents & printing now explains the built-in ticket and offers a
prominent **Set up loan-ticket printing** path. Customization remains optional.
The landing page shows the effective template and paper together for a selected
Workspace/series scope. Existing overrides are explicit. Legacy embedded paper
settings are described separately from configurable print profiles.

The guided path uses a customer-facing ready-made ticket, a name and two ordinary
paper choices: one A4 landscape sheet with Original/Duplicate, or two A5 portrait
pages. The logical ticket is A5 to retain readable text in either composition.
Customer and pawnbroker signature spaces are separate. Internal source IDs and
approval fingerprints remain required in the real issue payload without being
printed as primary customer fields.

Updating the sample selection does not save configuration. Continue saves only
an editable layout draft and opens the existing paired activation review. Standard
paper presets are available even when the Workspace has no saved profiles. The
review explains page/copy order, physical printing settings, scope and unchanged
old PDFs. Its preview/download links use fictional values and the reviewed paper.
Explicit activation atomically materializes/reuses the preset and publishes/
assigns the pair through the existing services.

Existing custom starter creation opens its visual editor. JSON editing and
layout-pack/diagnostics tools remain accessible in advanced sections. Revision
and designer pages offer fictional ticket samples even without approved loans.
Custom images/backgrounds still require valid same-Workspace assets; a sample
does not fabricate unavailable required media.

The schema-3 selected-profile bug is repaired: explicit profile selection applies
to both v3 and v4. Real previews resolve series paper defaults; fictional revision
previews without a choice resolve Workspace defaults. Explicit profile/preset
conflicts fail rather than silently selecting one. Real draft-loan printing and
approval-number rules are unchanged.

## Verification

- 172 focused Django cases cover setup UI, print-profile persistence/contracts,
  history/evidence guards, fictional previews, layouts, precision overlays and
  issuance. The suite includes activation retries, stale hashes, rollback including
  newly created profile/audit records, CSRF/setup permissions, cross-Workspace
  profile rejection, selected/resolved v3 geometry and exact saved-PDF reprints.
  The final guide/profile-template changes additionally pass their two affected
  UI cases; these are reruns within the same suite, not additional unique tests.
- An empty-Workspace test proves sample selection/download creates no loans,
  Parties, issues, layouts or paper profiles. Draft source previews remain denied.
- Restricted-runtime preview checks use a separate synthetic database and a login
  with neither superuser nor BYPASSRLS. A4 produces one 297 × 210 mm page; A5
  produces two 148 × 210 mm pages. Preview requests leave all record counts
  unchanged; loan/Party/official-issue counts remain zero.
- The actual local browser walkthrough verifies discovery, A5 selection update,
  layout preparation, A4 review, explicit activation and the effective-settings
  landing page. The role is restricted for web requests; owner credentials are
  used only for isolated database provisioning/seeding.
- The setup page is visually checked at the normal desktop size and at 390 × 844;
  its document width equals the viewport width. Temporary viewport emulation is
  reset. Screenshots retain desktop setup, mobile setup, activation success and
  effective printing settings; the review tab is left open.
- PDF page images are inspected for readability, copy identity, signature areas,
  sample labeling and layout. Browser download capture timed out in the automation
  API; authenticated backend HTTP checks independently verify and retain the same
  sample endpoints' PDF bytes. No physical print job is sent.
- Supported-app import boundaries pass for 1,304 tracked Python files, current
  documentation links pass, and Git whitespace checks are clean.
- Ruff and changed/new-file Black checks run against the actual source. The Black
  CLI worker processes stalled on Windows; the same formatter API is run serially
  with verification, and only the verified task helper trees are stopped.

Tests run under `django_project.settings.test` against unique
`test_rokkad_ticket_setup_20261020`, with local media/mail and no providers. Local
helpers/logs are in `.tmp/ticket-setup-20261020/` within the worktree. Synthetic
PDF/PNG, restricted-role/count evidence and browser screenshots are under
`outputs/ticket-setup-20261020/`; these are ignored review artifacts, not fixtures
required by CI. The committed tests own the reproducible sample inputs.

## Local review and limits

### JCL/JSK follow-up review

The owner's follow-up asks how a new Workspace can reproduce either existing
printing approach. Inspection of the retained final September cutover layout
packs/profile JSON confirms both use v4 absolute overlays on logical A5 pages:

| Accepted example | Stock/output | Copy-specific content |
| --- | --- | --- |
| JCL | PLAIN, ACTUAL_SIZE, A4 landscape, simplex; Original left and Duplicate right | Original/Duplicate artwork prints with fields; shared frame positions; signature areas supplied by the backgrounds. Four assets include Terms/D3, but the selected front-only profile does not print backs. |
| JSK | PREPRINTED, ACTUAL_SIZE, two A5 portrait simplex pages; Original then Duplicate | Data only; independent positions and a Duplicate summary label. Business name and signature areas are declared already on both physical copies; no background assets in the accepted pack. |

Both accepted layouts explicitly omit a dynamic printed interest-rate frame while
retaining approved financial evidence. These are retained accepted configuration
examples, not a fresh read of live assignments. See the
[transfer record](linode-production-cutover.md#accepted-template-transfer-bundle).

The follow-up now implements all three requested choices on the first screen.
Custom-form and preprinted paths prepare neutral v4 A5 drafts, provide validated
upload-and-select artwork for Original/Duplicate/both, link the existing per-copy
editor and use matching actual-size paper presets in paired review. Stock,
business-name and signature choices remain explicit operator decisions. Existing
published layouts require cloning before artwork changes. No other Workspace's
branding/licence wording is copied into a new business.

The identified photo-preview gap is repaired: fictional `DocumentMedia` entries
produce clearly labeled preview placeholders; they do not claim authorized image
evidence and fail official rendering. Standard/long cases and a deliberate
approved-source selector are available. Setup-only actors retain fictional samples
but cannot query the new real-source choices or invoke real-source projection;
existing detail/editor source selectors receive the same data-view restriction.

Final acceptance supersedes the earlier 172-case checkpoint: all **218 focused
tests pass**, including setup, paper profiles, issuance, overlays, layout models,
history/evidence, imported copies and autofit. New cases cover both custom paths,
per-copy artwork selection, published/invalid upload rejection, photo placeholders,
long-text samples, guide suppression, preprinted paired activation and setup-only
versus real-data access. Ruff and changed-file Black serial verification pass.

In the separate restricted-runtime review Workspace, the browser confirms the
three choices, preprinted A5 default, draft preparation, neutral-guide upload to
both copies, matching paper review and successful paired activation. Authenticated
HTTP checks retain eight standard/long × plain/preprinted × Design/Print PDFs:
plain artwork prints on both copies, preprinted guides appear only in Design,
and each pair has four photo placeholders. Page geometry is one A4 landscape or
two A5 portrait pages. Preview requests change no configuration/business counts;
loan, Party and official-issue counts remain zero. Representative page images
are visually inspected for content/copy identity and clipping.
The three-choice page also passes a 390 × 844 narrow-screen check without
horizontal overflow (375 px document width within the 390 px viewport, including
the scrollbar). The temporary viewport override is reset. The detailed guide's
workflow/printing/recovery sections are verified in the browser, and the refreshed
three-choice setup page is left open for review.

The [detailed operator guide](../flows/document-printing-workflows.md) covers all
three paths and the broader supported document workflows. The
[system review](document-printing-system-review-20261020.md) separates delivered
fixes from prioritized improvements: physical alignment aids, complete workflow
packs, editor assistance, broader samples, scope visibility and storage recovery.

### Next improvement delivery, completed 21 October

The owner-authorized follow-up adds selected-paper alignment PDFs, complete
workflow ZIP export/import, constrained editor grid/nudges, seven sample cases
and the bounded series impact preview. The
[decision](../adr/2026-10-20-ticket-workflow-packs-and-alignment.md) records the
envelope contract and unchanged activation/evidence boundaries. The operator
guide and system review now distinguish these delivered features from later work.

Final acceptance is **228 focused tests**, passing in 56.220 seconds, including
the existing printing/history/imported-source/autofit coverage. New tests check
physical ruler geometry and page sequence, all sample cases and deliberately
undersized content rejection, old layout-pack compatibility, complete pack
round-trip/stock/asset ownership, malformed archives/hashes, repeated-import name
collisions, rollback/audit, CSRF and cross-Workspace/actor denial. The scope
reader's configuration-only path is checked at four queries.

Restricted-runtime HTTP checks export the selected workflow and generate all
seven sample PDFs without changing counts/assignments. A5 and A4 duplex alignment
PDFs, Tamil and large-amount pages are visually inspected. HTTP import creates
exactly two inactive drafts, with existing active layout/paper assignments
unchanged; loan, Party and official-issue counts remain zero. Its imported paper
name receives a distinct suffix instead of replacing a published same-name profile.

Browser review confirms the imported draft/paper selection, alignment/sample
controls, effective-scope and reuse disclosures. The editor grid and keyboard
increments work, positions clamp to 0–16 mm for the tested 132 mm frame on A5,
and a saved 8.1 mm X coordinate survives reload. A move-button click also advances
the coordinate by 0.1 mm; that unsaved
test is discarded. At a 390 px viewport the review remains within 375 px document
width, and the viewport override is reset. Static boundaries pass for 1,304 tracked
and eight new Python files; the editor's JavaScript syntax, Ruff/serial Black,
2,800 documentation links in 801 files and Git whitespace checks pass. These are
checks on a fictional draft, not physical printer acceptance. The browser file
chooser stalls despite its requested timeout and selects no file; upload is
therefore verified through authenticated HTTP and service tests, not claimed as
a completed browser upload. It is not retried. No printer job is sent.

Review artifacts remain in `outputs/ticket-setup-20261020/`: alignment PDFs/page
images, all seven samples, complete workflow ZIP, runtime before/after evidence
and `workflow-paired-review.jpg` / `editor-grid-nudges.jpg`. Ruff, serial Black,
supported-app boundaries, documentation links and whitespace checks are retained
as acceptance checks. Binary storage cannot be rolled back with a database
transaction; complete-pack validation precedes writes and profile creation
precedes asset storage, without broad cleanup of existing files.

The dedicated loopback review server is
`http://127.0.0.1:8131/w/ticket-setup-review/loans/setup/documents/`, using a separate
fictional Workspace and local cookie names. Its account is `ticket-review-owner`;
the disposable local password is recorded in the ignored provisioning helper.
Runtime credentials remain in the task's ignored private configuration and are
not production credentials.

The review saves only configuration in that fictional Workspace. No production
settings, loans, published historical documents or provider integrations change.
The owner requests a local commit on 21 October; the printing source, tests and
documentation are committed together on `work/ticket-setup-20261020`. Unrelated
root-checkout work and ignored runtime/visual artifacts are excluded. No push,
integration or deployment is included.
Physical printer alignment and driver acceptance remain operator work. Preview
watermarks/fictional data are never evidence of a real agreement or legal compliance.


## Printing-only PR integration, 21 October

The owner subsequently authorizes PR preparation and CI. The original local
checkpoint `a07d96e0` remains available with its review server and artifacts.
Only that printing commit is applied to current remote main `25c330ab` on
`work/ticket-printing-pr-20261021`, in `.worktrees/ticket-printing-pr-20261021`.
Earlier WhatsApp commits and unrelated dirty root work are excluded. The only
cherry-pick conflict is STATUS; its printing section is retained over current
main without importing unrelated local reconciliation status. The dated printing
review is included because the new guide and ADR cite it. Application changes
apply cleanly. Integrated checks are recorded below. Merge, deployment and
physical printer acceptance remain separate.

The integrated branch passes the same 228 focused tests in 56.731 seconds using
the isolated local test database, with no Django system-check issues. All 14
changed Python files pass serial Black checks; maintained Ruff/dependency pins,
1,312-file app boundaries, 2,781 local documentation links in 798 files, 22
preserved originals, repository hygiene, 16 CI guards and Git whitespace checks
pass. The original clean printing checkpoint, 20 unrelated dirty root files,
shared-status tail and empty root index remain exactly preserved.

The validated printing-only branch is pushed and
[PR #5](https://github.com/rajeshr188/rokkad/pull/5) is open against `main`.
Its checks track full remote CI for the current PR head, including all three
Loans shards and the boundary, billing, rates, portability and foundation suites.
The PR has no merge conflicts at creation. No merge or deployment occurs in this
phase; hardware acceptance remains open.
