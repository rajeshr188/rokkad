---
status: active
owner: project
updated: 2026-11-21
tags: [status, release, housekeeping]
---

# Status

## Current-state lending direction (21 November 2026)

The owner selected a simpler ordinary Pawn product boundary. Current accepted
loan, payment, collateral, rate and valuation records will drive business behavior;
authorized corrections may update operational truth atomically and retain a
lightweight before/after audit rather than immutable compensation graphs. Explicit
payments and custody actions, Workspace isolation, authorization, backups and
required issued documents remain. Monitoring remains first-class and will consume
one canonical current loan position plus current valuation, rates and maturity/
default rules. Supported business exchange will become a validated, previewed,
atomic XLSX workbook rather than historical financial replay.

The accepted [architecture decision](adr/2026-11-21-current-state-lending-architecture.md)
and [transition plan](plans/current-state-lending-transition-20261121.md) supersede
further evidence-heavy expansion for ordinary Pawn. No application, schema,
production data, import, monitoring or retained evidence changed in this
documentation checkpoint. Existing records stay readable. The first application
slice is a canonical current-position read boundary with parity tests and Loan
Health adoption; writers and retirement remain later gated phases.

## Phase 1 web redesign audit (19 November 2026)

The owner requested a Product Design and FigJam audit of the current web-app
origination journey for an owner-pawnbroker and counter staff member. The local
fictional port-8004 review confirmed the customer directory, its broad borrower
search, first-time customer entry, and the returning-borrower result handoff. The
owner then authorized a new credential for the fictional review owner. Live entry
confirmed the active-debt warning, collateral measurements, staff appraisal,
policy interest, tenure disclosure, calculated Loan amounts, payout date and
explicit paid-and-reviewed confirmation. Record payout states that it saves and
approves the loan and records payout; no payout was submitted during the audit.
An existing active fictional loan confirmed that the official number is assigned
at approval and that its print action opens a two-page Pawn Loan Ticket PDF. The
Windows handoff reports that this app does not support print preview. Cancelling
the dialog leaves the loan and PDF available; no physical print was sent.

The resulting FigJam separates UI-observed behavior, current-branch behavior,
friction and proposed UX. It maps the returning and first-time borrower branches,
collateral and offer review, payout confirmation, ticket printing, and print-failure
recovery. Proposed changes affecting loan state, number allocation, permissions or
payout evidence are explicit owner-decision gates. On 19 November the owner
resolved the payout-evidence gate for the current redesign scope: retain only the
existing payment date and explicit paid-and-reviewed confirmation. Do not add a
payment method, bank reference, witness or separate receipt requirement. This
preserves current behavior and does not change the payout writer. The owner then
accepted the remaining recommended Phase 1 boundaries: ticket printing stays after
recorded payout, the official loan number remains allocated at approval, and current
payout and identical-reprint permissions remain unchanged. Phase 2 prototypes may
change presentation, navigation and guidance only; they have no authority to change
loan state, numbering, permissions, payout evidence or their existing writers.
The recommended first prototypes are the unified find-or-create borrower handoff,
the collateral-to-offer review, and ticket-ready print recovery. No application,
financial writer, permission or numbering behavior changed.

The owner subsequently shelved Phase 2 on 19 November. Three visual explorations
exist, but no direction is selected and no prototype or application code is started.
Resume only through [FW-035](plans/future-work.md#fw-035-web-origination-experience-prototype)
with fresh branch/UI review and the accepted boundaries above.

This file owns the current source/release ledger. Use the [active plan](plans/active.md)
for selected next work and [Memory](AGENT_MEMORY.md) for durable rules. Historical
execution is preserved in the [17 November snapshot](archive/context/2026-11-17/INDEX.md);
its old approvals and next-step headings are not active instructions.

## Source and release ledger

| State | Identity | Meaning |
| --- | --- | --- |
| Production, deployed 17 November | Source `f5e98bd9`, engine `e52c137086c2` | Three readers, exact static bytes, HTTPS, restricted RLS role, zero migrations, post-switch backup and timer restoration pass. |
| Integration main, fetched 17 November | `5201b75756d6db62fd52f4ea931507801cebffdd` | PR 49 merged; tree exactly matches accepted source `f5e98bd9`. Automatic main checks `44028747657` pass. |
| Current application source | `3676e837`, with monitoring test follow-up `f5e98bd9` | Deployed accepted application behavior. |
| Accepted application artifact | `f5e98bd95c5ccaceec3b3ef538f66d37211b4f86`, [PR 49](https://github.com/rajeshr188/rokkad/pull/49) | Integrated, built once and deployed. Config `f035a70f4c78`; production engine `e52c137086c2`. |
| Root task branch | `work/loan-lifecycle-followup-20261116` | Local MVP workflow, usability and financial privacy changes await integration. The fictional port-8004 review has migration `orgs.0016`. |
| Compatible recovery checkout | `.worktrees/release-recovery-20261113`, `7f0721aa` | Retain for schema-compatible recovery; not an ordinary feature branch. |
| Held release | `d1349fc8` application artifact | Its earlier 16 November, 22:00 IST approval was superseded by the owner's explicit hold. It must not deploy from an old schedule/note. |

The owner explicitly moved the window forward and `f5e98bd9` deployed at 09:08 UTC /
14:38 IST on 17 November. Production acceptance completes at 09:14 UTC / 14:44 IST.
See the [deployment record](implementation/integrated-release-deployment-20261117.md).
A local commit, merge or pull remains distinct from deployment. Follow the
[release flow](flows/development-to-production.md) for the next release.

## Current application behavior and acceptance

Workspace Owners and Admins can see Business overview, Today's combined payout
and receipt figures, and Loan health's financial totals. The same grant protects
aggregate reports, prepared reports, Khata money summaries, and bulk financial
downloads. Migration `orgs.0016` removes any staff delegations. The dashboard
charts show principal by metal, overdue age linked to its worklist, and weekly
recorded payouts and receipts. Staff retain the daily transaction log, individual
records and worklists. See the [access decision](adr/2026-11-18-business-dashboard-access-and-charts.md).

The local Ordinary and Paper entry usability pass starts from
`checkpoint/loan-entry-before-20261118` (`89e67453`). Ordinary entry shows
**Record payout** as the primary action where immediate payout is authorized.
The payment date and explicit confirmation stay visible beside the draft options.
Changing the loan date refreshes the applicable terms and keeps a
tenure entered by the operator. Live amounts name missing inputs for the specific
collateral item. Paper entry labels the original date and number, shows one
**Review paper loan** action, and links transaction errors to their fields. Both
screens use the main Loan amounts section as the financial summary. Workspace
entry preference, review and posting commands continue to govern both forms.
All 103 focused Django tests pass. Authenticated Chromium checks both forms at
1440 and 390 pixels on the fictional port-8004 app, including live amounts, date
refresh, manual appraisal retention, error-link focus and the recalculation
fallback without JavaScript.

The Customers & parties list supports sorting by name, date added or party
code in either direction. Name A–Z is the default. Sorting works with search
and filters, and the list preserves the chosen order in pagination and
filtered CSV/XLSX exports.

Loan Overview shows the licence and series together and links directly to
Business events. The event timeline explains effective-date ordering and shows
events before the supporting correction histories. The loan list gives its sort
control a visible label and preserves its selected order when returning from
loan detail.

Loan detail now keeps the **Print loan ticket** icon to the right of the loan
number, below Previous and Next, for eligible loans. Eligible
loan-list rows use the same label and icon inside **Actions**. Both open the
existing ticket PDF in a new tab.

The first reversible loan-detail usability slice is implemented locally from
checkpoint `checkpoint/loan-detail-usability-before-20261118` (`0ec78a05`). Tabs
is now the single enhanced layout with Classic retained only as the complete
no-JavaScript/error fallback. The top bar exposes one state-aware primary action
and one Actions menu; print moves to Actions/Documents and corrections move to
History. Unfinalized interest now makes **Review interest before payment** primary
and labels the displayed recorded amount as not being a final collection quote.
Ruff, JavaScript syntax, Django checks, template compilation and live authenticated
Chromium acceptance for active/draft/approved loans at 390 px pass without
horizontal overflow. The focused Django assertion is updated, but its runner is
blocked by the existing disposable-test-database migration stall reproduced in
both host and isolated Docker owner environments.

The next separately committable loan-detail slice adds an active-loan **Daily
position** for recorded amount, maturity, overdue days, collateral value/LTV and
last payment; unknown facts stay unknown. Six enhanced tabs are consolidated to
Overview, Payments, Collateral and Documents & history. Recording provenance,
correction controls and technical evidence move from Overview into records. Live
authenticated Chromium acceptance passes for active, draft and approved loans at
390 px with the four exact sections and no horizontal overflow.

The final separately committable loan-detail usability slice groups Actions into
servicing, customer/communication, advanced operations and records/corrections;
the Workspace recovery backup remains supported from operations but no longer
appears as a per-loan action. Approved loans state the normal valuation-review then
actual-payout sequence, while earlier-payout recording stays secondary. At mobile
widths the primary action and Actions menu use a compact sticky bar. Authenticated
Chromium acceptance confirms the groups, sequence, sticky position and contained
390 px width across active, draft and approved loans.

The loan directory now consolidates each row's Open/Review, Payment, Close /
release, Reminder and eligible Print shortcuts under one compact **Actions**
dropdown. Existing permissions and review destinations remain authoritative;
Print opens the existing audited ticket PDF in a new tab, while drafts and rows
without approval evidence do not receive a misleading Print item.

The next local usability slice adds direct reviewed servicing shortcuts to each
active loan row: Payment, Close / release and Reminder, each retaining its existing
permission and review endpoint. New loan's missing-tenure guidance now links to the
exact selected register/date instead of the broader default. The public landing
hero is refocused on pawn-broker outcomes, with a concrete daily-work preview and
clear trial proof points. Three focused directory/direct-entry/public-render tests,
Ruff and Django checks pass. The actual Chromium landing acceptance passes at
1440 px and 390 px without horizontal overflow after the Windows browser connector
was unavailable. The proposed JCL pre-auction
reminder print boundary is documented separately; implementation awaits a flat
blank-stock scan, physical dimensions and approved fixed wording.

The ten-item MVP navigation review is reconciled against source. Items 1-8 are
implemented in shared Workspace/Settings navigation; item 10 was already
completed by the canonical ordinary-loan header/action/detail consolidation.
Item 9 is now complete: the ordinary directory keeps result count and sorting
visible while balance calculation and Excel export sit under List options. A
separate new-loan regression is fixed: selecting a running series now applies
that series/date's effective standing tenure, so an updated 12-month lending
configuration no longer leaves the form's former three-month presentation
fallback in place. The follow-up removes that fallback entirely when the complete
effective licence/register policy has no tenure: New loan leaves the required
field blank and explains that staff must enter the actual agreement. Applicable
lending rules link directly to the register-scoped tenure action, and broader
configuration review now warns prominently that listed narrower policies remain
unchanged. The existing explicit Change control still permits a supported
operator-entered tenure after a standing value loads. Ruff passes; five focused
regressions pass after one corrected HTML-escaping assertion, and its exact rerun
passes.

The committed local MVP presentation also adds owner-facing
portfolio reads. Dashboard Business view groups active ordinary loans by their
single recorded metal (with explicit Mixed metals and Unspecified buckets), shows
canonical principal outstanding, usable saved collateral value and weighted
portfolio LTV, and withholds incomplete group money. The loan directory has an
allowlisted sort control shared by screen and export ordering. Operational reports
add bounded borrower and loan rankings for active-loan count, principal owed,
original/current principal, economic exposure, collateral value and LTV. Khata
remains separate and unchanged. Focused Ruff, Django checks and 12 selector/view
tests pass. Navigation is committed at `a283c011`; portfolio reporting and sorting
are committed at `f58d0ff0`. Neither commit is pushed, merged or deployed.

The reversible MVP navigation presentation slice is committed on
`work/loan-lifecycle-followup-20261116`, with rollback ref
`checkpoint/mvp-navigation-before-20261117` fixed at `111d2549`. The shared
Workspace sidebar now prioritizes Dashboard, New loan, Loans, Customers and Loan
health; moves collateral, release and customer-message registers below daily work;
and groups Workspace settings into business, lending configuration, data/operations
and lifecycle sections. This changes labels and placement only. Permissions,
routes, Khata behavior, statutory guides, financial workflows and stored records
are unchanged. Focused static navigation coverage, Ruff and Django checks pass,
and the local desktop presentation was reviewed before commit. Push and
exact-revision CI remain pending.

The owner selected [restoration](adr/2026-11-16-restore-production-loan-behavior.md)
after rejecting the accumulated origination redesign. Workspace entry preferences,
SIMPLE/EXTENDED approval/disbursal, reversal-to-APPROVED, renewal, document eligibility
and unpaid valuation follow the production baseline. Rejected experiments remain
preserved history. No fresh lending-engine rewrite is selected.

Retained improvements include persisted-decimal LTV review, compact numeric/LTV
presentation, ticket contact autofit `2bc3e9af`, shared collateral conversion,
repayment-balance attention, earlier-receipt disclosure, separated/paginated
lending/monitoring setup, collateral corrections, retired generic Data tools,
CI selection and operational/release tooling. See the
[restoration record](implementation/production-loan-restoration-20261116.md).

The [focused setup decision](adr/2026-11-16-focused-flexible-loan-setup.md) supports
flexible bullet principal part-payments. One DRAFT product is prepared for new
Workspaces; other products/history stay intact. Essential-first lending setup
preserves saved defaults, actual dates and signed review. One live setup summary
and one reviewed monthly-rate writer replace duplicate checklists/editors; old
paired-metal submissions retain a narrow compatibility adapter. Detailed portfolio
diagnostics remain in Loan health. Quote-age limits and financial values are
unchanged. See the [assessment and delivery](implementation/setup-to-monitoring-simplification-assessment-20261116.md).

Recorded local acceptance: restoration 788 selected tests; focused setup 308;
final setup consolidation 480 tests in 210.341 seconds and 29 desktop/mobile/
no-JavaScript browser checks. These selections overlap and are not a combined
unique count or a full hosted matrix. Initial stale assertions and reused-database
fixture failures remain diagnostic evidence; the final consolidation suite passes
on a fresh exact disposable DB. That test DB is retired. Formatting, lint, app
boundaries, documentation and repository checks pass at the recorded checkpoints.
Final-revision PR and automatic main checks now pass. The first PR run remains
failed diagnostic evidence; all identified corrections were locally verified
before one combined follow-up push. No required gate was weakened.

## Local environments and retained progress

- Review: `http://127.0.0.1:8003/w/origination-review/settings/setup/`, fictional data,
  source snapshots bound to `3676e837`; its DB/media remain for owner review. It is
  a source overlay on an existing verified image, not a newly built release image.
- Ordinary synthetic development: isolated `rokkad-dev`, localhost port 8000,
  separate database/media. Its existing image differs from the port-8003 review.
  See the [development baseline](implementation/development-baseline-20261114.md).
- Keep the compatible recovery checkout, original private recovery packet, three
  old stashes and all unique experiment/history refs. Do not apply old stashes or
  merge experiments merely to reduce the list. The [14 November preservation](implementation/worktree-retirement-20261114.md)
  and [pre-housekeeping ref inventory](archive/context/2026-11-17/git-refs.json)
  retain their provenance. No new checkout is needed.

## Housekeeping checkpoint, 17 November

The owner selects a bounded housekeeping pass before more application refactoring.
Four context documents have exact-byte originals, rebased reading copies and
checksums in the [snapshot](archive/context/2026-11-17/INDEX.md). Current Status,
Memory, active plan and roadmap separate present decisions from dated execution.
Seven completed local branch names are retired after full ancestry/upstream/
checkout checks: 42 names become 35. All other refs, both checkouts and three
stashes remain; no Git object or remote ref is pruned. The
[retirement receipt](archive/context/2026-11-17/local-branch-retirement.json)
records exact restoration identities. The [environment map](implementation/development-baseline-20261114.md#17-november-intentional-environment-map)
classifies the two intentional local environments and protected shared resources.
This original housekeeping checkpoint made no production/provider change, push,
hosted CI, database migration or application change.

The local Docker inventory is shared across projects: 238 images in total,
including 100 Rokkad-tagged images, 96 other/shared and 42 untagged. Four running
containers provide the two intentional local environments. Global image/cache
usage is not a Rokkad deletion scope; do not add shared-layer size figures or
claim physical host disk reclaimed. Unknown-source builds, offline legacy custody,
recovery/runtime images and data volumes remain protected pending exact review.

The subsequent source audit inspected `/code` in all 96 unreferenced Rokkad images
without starting them. Thirty-three match their labelled Git project content
after selected text line-ending normalization; this is not executable recovery
proof. Eight old images additionally match independently decrypted, layer-checked
and Docker-loaded encrypted exports. Fresh R2 completion/ETag/length checks confirm
their existing protected custody. Only those eight local identities are expired:
238 global images become 230; the other 88 unreferenced Rokkad images and all 13
original containers remain. No volume, cache or remote expiry and no new upload.
Physical host reclaim is not measured. The [exact custody receipt](implementation/local-image-custody-20261117.json)
preserves every reviewed identity, decisions and proof hashes. Unresolved source
builds stay held; resolving every historical hold does not block release review.

The post-deployment [local and capacity review](implementation/local-environment-and-2gb-capacity-review-20261117.md)
confirms VS Code, the clean root checkout and pushed task branch are aligned. Both
local port-8000 development and port-8003 owner review environments retain current
purposes; the compatible recovery checkout remains separate. A fresh production
sample does not justify the $12 shared 2 GB/one-vCPU plan: current disk allocation
cannot fit, used bytes leave no safe 50 GB reserve, and representative CPU/backup
headroom is not yet established. No local deletion, service stop or provider change
is made by this assessment.

The follow-up [cleanup, backup and policy-readiness checkpoint](implementation/local-cleanup-backup-retention-and-policy-readiness-20261117.md)
classifies 15.68 GB under `.tmp`, 4.04 GB under `outputs`, all 231 local Docker
images and 880 BuildKit records without deleting them. Protected release/recovery,
source/customer evidence and shared Docker ownership prevent a blanket cleanup.
The installed four-hour backup policy remains lean: the latest ordinary cycle
takes 130 seconds, peaks near 513 MiB and leaves two R2-covered local points plus
one protected failed-publication point. Operational R2 currently uses 9.37 GB for
33 completed points and remains bounded by the selected 24-hour/30-daily policy.

The full private backup bucket audit found two incomplete operational uploads
with no completion authority. After exact owner approval and live identity,
missing-marker and cross-marker reference checks, both were expired and verified
absent, reclaiming 500,387,472 R2 bytes. The bucket now uses 34,420,003,494 bytes
across 345 objects; operational storage is 8,869,095,168 bytes. All 33 completed
operational points, all 133 completion markers and the unchanged 25,550,908,326-
byte release/history cohort remain. Backup health is OK. Protected historical
bundles preserving 59 retired server snapshots remain a custody-review cohort,
not an orphan deletion cohort.

Local backup tooling now detects schema-valid incomplete operational R2 uploads
during the locked retention scan, records count/bytes and raises a credential-free
health warning without automatic deletion. Thirty Linux operator tests pass. Use
a staged production rollout: retention worker before the next ordinary scheduled
cycle, stricter health reader only after that cycle emits the extended evidence;
do not create an extra full dump for telemetry. Historical manifest review finds
59 unique hashes across ten bundles, with 22 snapshots on 9 October and 16 on 25
October. Individual expiry is impossible inside those ciphertexts; anchor
selection, repacking and restore proof must precede any whole-bundle deletion.

Prospective rate readiness now preserves the canonical resolver's register/date/
metal guidance and uses the current **Lending rules** vocabulary. Paper admission,
monitoring and financial writers remain separate and unchanged. All 45 combined
readiness, paper-entry and monitoring tests pass locally. The change remains
task-branch scoped; it is not merged or deployed.

Release review reproduced a restoration regression: three slug-based generic
Data tools aliases imported removed handlers. They now retain the supported
retirement notice instead. Existing retirement tests cover these exact routes;
no importer/exporter capability is restored. Publication used one combined
batch with one correction update, without unrelated PawnLoan refactoring.
All eight retirement tests pass after reproducing the three broken aliases;
39 JavaScript checks, 350 internal import statements, seven core production-writer
syntax trees, 16 retained files, ticket-fix preservation and pinned formatting
also pass. See the [release review and remaining gates](implementation/pending-release-review-20261117.md).
The first combined PR run additionally exposes two old shell-checklist fixtures,
the MVP journey's old product selection and the restored collateral button label.
The correction retains the existing translated `Correct details` action and
updates tests to the selected single summary/reminder and flexible product.
All 35 local shell/MVP/native-and-imported browser regressions pass in 128.021
seconds; their exact disposable DB is removed. Financial services are unchanged.
The remaining first-run loan failure was old monitoring warning copy. Follow-up
`f5e98bd9` verifies the current review text and that GET preserves the exact saved
policy/version count; all 17 portfolio tests pass in 22.716 seconds. The first run
`44022034975` remains failed evidence; its other loan shards, billing, Rates,
portability and quality passed. Do not carry those results to the changed head.

The exact candidate image is `f035a70f4c78`; one 203,725,169-byte executable archive
has SHA-256 `fc5c8e8bebaa9a849cce89f502b3a249cce0b71b477d8cee5834c4106a075380`.
Fresh import, restricted runtime/owner rejection, approval/payout/retry/reversal,
unchanged financial events and issued ticket bytes pass. Actual DRAFT ticket
refusal is checked separately from APPROVED reversal. Encrypted independent
synthetic restore matches all 459 table/sequence fingerprints before further
probe writes; retained production source reads the post-change data. All 929
collected static files match their package/tree proof, and standalone two-file
archive verification passes. The temporary DB and ten identified synthetic
payload/credential files are retired; original environments and 230 protected
image identities remain, plus the selected candidate. Keep the canonical image,
archive/static package and acceptance receipts under the dated local Temp task;
the local artifact phase alone does not assert CI/integration/deployment approval.

The same archive remains under the production release directory for
`f5e98bd9`. Target verification binds engine ID `e52c137086c2` to original config
`f035a70f4c78` and ordered layers; the IDs must not be substituted. One unused
static volume contains all 929 verified files. A non-root, restricted read-only
probe under the actual R2 production settings finds **zero pending migrations**.
The prepared Compose diff changes only three images and the static-volume alias.
Original settings/environment/network remain unchanged; an exact rollback Compose
copy and previous reader image are retained on the server. The proxy forwards
static to Django; its legacy static mount is unused, so it needs no restart.
No new media volume is created. Production now selects the verified image/static
binding. The server retains about 33.6 GiB free after the post-switch backup, above
its 8 GiB reserve.

## Operational and deferred boundaries

The post-release [MVP reassessment](implementation/mvp-consolidation-reassessment-20261117.md)
updates the next application sequence. Setup consolidation and restored production
lifecycle are complete; do not repeat them as future work or revive rejected
origination experiments. The [active plan](plans/mvp-consolidation-20261117.md)
starts with a read-only capability inventory, then prospective policy-caller and
ordinary Pawn responsibility consolidation. Funding, Khata, auction, import,
document and Notify capabilities are not declared optional/dead without current
source, stored-data and recovery evidence. This documentation change performs no
production read, application mutation, provider action or deployment.

The first Phase 1 [capability inventory](implementation/mvp-capability-inventory-20261117.md)
maps current source and retained aggregate evidence. Pawn lifecycle, servicing and
monitoring are ordinary; paper/import/archive/auction remain specialist contracts;
Funding/repledging is intentionally not enabled in this MVP and is retained for a
later release by explicit owner decision; it is no longer a usage-inventory or
retirement candidate in this consolidation. The owner explicitly keeps Khata as-is
and removes it from the MVP consolidation sequence, irrespective of its earlier
production-activation evidence gap. Notify's delivery kernel is real
while its generic domains/channels and customer WhatsApp breadth remain unproven.
No capability is retired by this source pass. A privacy-bounded restricted
aggregate production inventory remains pending.

The Khata evidence slice proposed after Notify is cancelled by owner decision on
17 November. No Khata inventory, navigation, creation, servicing, model, document,
export or recovery change is selected. Khata remains a supported specialist
capability; reopening its consolidation scope requires a new owner decision.

Funding/repledging is likewise skipped. Its complete lifecycle, custody, reversal,
reader, test and recovery code remains dormant for a later release. No production
inventory, activation, navigation change, stop-create work or physical retirement
is selected here; later enablement requires a separate release decision and
acceptance.

The final consolidated MVP source pass now isolates three remaining creation
questions: additional product versions, advanced lending-policy scope/method
breadth, and configurable document layout/print-profile authoring. Historical
product bindings, frozen financial policies, assignments, issued artifacts,
reprints and recovery remain non-negotiable readers. The PostgreSQL-only
`check_mvp_configuration_inventory --all-workspaces` command runs repeatable-read/
read-only across explicit RLS scopes and emits one anonymous aggregate containing
only enums/statuses, counts and maximum dates. It excludes identity, references,
money, rates, limits, names, definitions, payloads and paths.

Seven inventory tests pass, including a real scoped ORM query and a two-Workspace
anonymous merge under a `NOSUPERUSER NOBYPASSRLS` role; Ruff and Black pass.
The fictional port-8004 rehearsal succeeds for one Workspace and validates query
shape only. No production command has run, and no creation or navigation boundary
has changed. Production access and all three product-scope decisions remain owner
gates.

The owner authorized the final production aggregate on 17 November. The reviewed
SSH-stdin operator asserted repeatable-read/read-only inside the existing web
container, merged six Workspace RLS scopes and made no production change. Every
product-bound loan uses flexible partial payment; installment, single-payment
bullet and periodic-interest bullet have six draft versions each and zero loan
bindings. Flexible versions account for all 8,429 bound loans across active,
closed, cancelled and draft states, including retained retired versions. Another
39,196 older loans have no product binding and remain untouched compatibility
evidence.

Policies and configurable printing are demonstrated production capabilities, not
MVP reduction candidates. Twelve active economic policies use Workspace and Series
scope, including PAPER entry and STARTED_WEEKS; 22 metal-rate and four fixed-fee
rows remain active. Of 1,268 official documents, 1,265 loan tickets reference both
custom published layouts and profiles; active assignments remain and activity is
current through 17 November. Preserve their writers, assignments, immutable
revisions, artifacts, diagnostics and reprints. The sole remaining owner decision
was approved: future creation and activation of the three unused product types
stops in the MVP. Catalog services, direct setup routes and the operator recovery
command enforce flexible-only creation/activation; the UI labels non-flexible
drafts as retained history. Existing rows, active versions, readers, loan
bindings, servicing and recovery remain unchanged. The consolidation branch is
pushed and draft PR #50 targets `main`; it is not merged or deployed. Twenty-seven focused catalog/setup tests pass;
the adjacent operator, Workspace-creation and setup-action checks pass. Ruff,
changed-file formatting, documentation links and migration drift also pass.

The bounded Phase 2 policy-caller audit is complete. Compact setup requirements
and the detailed checklist now share one private prospective series-policy/rate
resolver and catch only the domain configuration exception. Appraisal,
transaction economics, historical admission, monitoring and saved-agreement
summaries remain separate responsibilities. Six focused directory/readiness tests
pass; no loan values, writers, transitions or stored evidence changed.

The first Phase 3 ordinary-detail slice replaces the duplicate Classic and Tabs
loan headers with one canonical server-rendered header. Classic remains the
no-JavaScript fallback and Tabs retains its browser preference while moving the
same header block. The reference, state, dates, series navigation and borrower
summary therefore have one presentation owner. One focused lifecycle test and 63
counter/completed-payout/monitoring presentation tests pass; no financial read,
command, permission, lifecycle state or stored evidence changed.

The second Phase 3 slice moves the ordinary recommended, lifecycle and overflow
controls into one server-rendered action partial consumed by both layouts. An
imported opening loan now presents its recommended close/release action once
instead of also rendering a separate identical button. Native active loans retain
their distinct repayment and close/release tasks. The audit keeps the collectible
servicing position and finalized recorded balance because eligible unposted
interest makes their meanings intentionally different. Three focused opening,
closing and native-active lifecycle tests plus 21 submission-guard/CI-selection
tests pass. The new partial remains in the reviewed loan-UI browser-check set; no
financial selector, writer, permission, route or stored evidence changed.

The third Phase 3 slice removes the two adjacent duplicate optional-book blocks
from ordinary detail and puts their review and Loan health links inside the
existing Evidence behind these amounts disclosure. That disclosure already owns
the independent transaction-coverage, optional book, valuation, calculation and
saved-assessment meanings. Recorded-paper source identity, actual collection
position and unavailable earlier history remain visible separately. One focused
review/retry/detail regression and 44 monitoring, servicing-eligibility and paper-
repayment tests pass. The evidence partial is included in the reviewed loan-UI
browser-check set; no selector, review record, authority or stored fact changed.

The fourth Phase 3 slice removes the Classic-only sticky Loan summary from ordinary
detail. Its borrower/reference/state/principal/rate fields duplicated the canonical
header, while its collateral rows duplicated the full collateral section. The
header now also preserves opening-checkpoint and verified-terminal principal labels;
the compact original-terms card owns only tenure, licence and product. Repayment,
release, transition and review forms continue using their contextual summary.
Two native/opening lifecycle tests and two actual-browser suites pass across native
and imported records, desktop/mobile widths, Tabs, Classic, storage failure and the
no-JavaScript fallback. No financial fact, selector, command or permission changed.
The selected ordinary-detail presentation consolidation is complete; Phase 4 begins
with a read-only repayment/full-release ownership map before any code is removed.

The Phase 4 [ordinary servicing ownership audit](implementation/mvp-servicing-ownership-audit-20261117.md)
is complete across repayment, full release, renewal, interest recognition/
capitalization and reversal. Each action already converges on one atomic writer.
Paper receipt/closure, grouped release, recorded correction, renewal aggregate and
mistaken-closure paths preserve distinct review, date, custody or dependency
evidence and are retained. The audit rejects substituting the heavy detail loader
for small action queries and rejects a new optional prepared-read API without a
measured problem. No financial selector, writer, route or stored evidence changed;
Phase 5 monitoring ownership is next.

Phase 5 [bounded monitoring ownership](implementation/mvp-monitoring-ownership-20261117.md)
is complete. Loan Health remains the owner of saved assessments, refresh work,
worker readiness, alerts, filters and detailed saved evidence. Ordinary loan detail
now shows one concise live health summary with maturity, overdue/DPD, severity,
valuation availability, LTV and saved-assessment freshness; its independent
evidence disclosure and fallback collateral observation remain. The duplicate
economic-exposure, item-valuation and full-assessment cards were removed from the
ordinary detail presentation. No monitoring selector, policy, snapshot,
invalidation, worker, financial command, auction check or notification behavior
changed. The focused 128-test slice had one expected wording failure; its updated
regression and both native/imported browser layout suites pass. Phase 6 Notify v2
responsibility reduction is complete locally and is not deployed.

The Phase 6 [Notify v2 responsibility audit](implementation/mvp-notify-v2-responsibility-audit-20261117.md)
is complete at source level. The active minimum is Loans intent, frozen recipient
and payload, template/job identity, delivery-time Loans readiness, digital artifact,
attempt/provider outcome and retry identity. No non-test runtime creator was found
for non-loan domains or delivery batches; SMS has no provider; letter, post and
in-app have no dispatcher; generic staff admin still exposes arbitrary creation.
These were stop-create candidates, not deletion proof. Workspace WhatsApp remains a
mixed boundary: outbound customer dispatch is closed, while authenticated inbound
callbacks also support Party phone verification.

The Phase 6 production-evidence mechanism is now implemented as
`check_notify_v2_inventory --all-workspaces`. It runs only on PostgreSQL outside an
existing transaction, establishes repeatable-read/read-only, visits each explicit
Workspace RLS scope and emits one merged report with grouped enums, counts and
maximum dates but no Workspace identity. The scoped `--workspace-id` mode remains
for fictional diagnosis. Six contract/query/merge/command tests and Ruff pass. The
fictional port-8004 merged run covered one Workspace and returned an empty aggregate
report; this verified the mechanism, not real usage. The owner then approved the
recommended boundary and aggregate-only production read. A one-shot SSH-stdin
operator asserted repeatable-read/read-only and merged six Workspace RLS scopes.
It found no batches, policies, artifacts, email jobs or webhook receipts. The only
delivery records were two failed `GENERAL/WHATSAPP` acceptance jobs from 28 October,
with one enabled integration and two claimed acceptance runs. No identity, content,
source/provider identifier or payload was emitted and production was not mutated.

The selected stop-create slice is now local: generic Notify admin preserves GET
inspection but refuses add/POST-change/delete; settings exposes no generic or
Workspace WhatsApp creation action; direct WhatsApp setup/test GET and POST routes
return 404. Loans-owned notice creation, the authenticated webhook and Party phone
verification handoff, existing configuration/evidence, and historical batch/job/
attempt/artifact/receipt readers remain. No schema or stored data was removed. All
74 Notify tests pass on the isolated PostgreSQL runner; Ruff passes and Black is
clean after formatting. This branch is pushed in draft PR #50 and remains
unmerged and undeployed. The owner requested cost-deferred exact-revision CI.
The automatically queued PR run was cancelled; its lightweight quality job first
identified seven mechanically unformatted earlier-slice files. Those files are
formatted in the follow-up draft revision, while the database matrix remains
deferred until the PR is intentionally made ready for final review.

The redundant Workspace Loan applications launcher is removed. `/w/<slug>/loans/`
now redirects to the supported Pawn loan directory, where the existing New loan
action remains available. The port-8004 fictional review initially appeared to
lose production appraisal automation because its selected series resolved
`LATEST_APPRAISAL`; application code correctly hid calculated-metal guidance and
waited for staff appraisal. A new immutable fictional series-policy revision now
uses `LOWER_OF_CALCULATED_AND_APPRAISAL`, matching the production interaction.
The fictional Gold quote remains its own ₹13,850 dated 17 November value, not a
copy of production configuration. No production data or policy changed.

The subsequent read-only MVP usability pass confirms the ordinary directory,
detail, repayment, release, live appraisal/LTV calculation, amount summary and
Notify inspection boundary are coherent. Loan Health no longer presents unknown
collateral coverage as zero when no assessment is current; it reports the value as
unavailable and directs staff to the missing or old evidence below. The first pass
also found that the retained fictional database still had an active GOLD-BULLET
version, making its new-loan product choice unlike the production inventory, where
no legacy product is active. No financial action, notice, risk refresh or
production write occurred.

The expanded first-business usability pass follows setup through business identity,
entry choice, licence/numbering, repayment type, lending rules, final review,
customer creation and first-loan entry. The six-step path and customer form are
usable, but the retained setup still advertised closed Workspace WhatsApp setup,
described an already-active repayment type as awaiting enablement and exposed the
internal `GOLD-FLEXIBLE v1` code on ordinary loan entry. Those presentation gaps
are removed: setup stays focused on lending, enabled status is explicit and loan
entry shows `Flexible bullet loan · version 1`. The fictional review Workspace was
aligned through audited services by retiring its active GOLD-BULLET version and
activating its existing GOLD-FLEXIBLE draft; existing loan bindings and production
were unchanged. Broader terminology simplification remains a later usability
backlog, not authority to weaken dated policies, licence evidence or review gates.
See the [onboarding usability review](implementation/mvp-onboarding-usability-review-20261117.md).

Recorded installed operations: shared 4 GB/two-CPU/$24 base compute, isolated
sequential receipt cycles and the owner-selected four-hour backup routine.
These are operational changes, separate from application deployment. The 17 November
read-only preflight passes, with about 34.0 GiB free after staging, backup health OK, matching web/
monitoring/report readers, restricted non-superuser/non-BYPASSRLS DB access and
HTTPS 200. It ran the reviewed current preflight through stdin without installing
over the older host copy. Stage accepted release tools at deployment, and repeat
time-sensitive health, capacity, timer and backup checks immediately before promotion.
See [efficiency work](implementation/development-deployment-efficiency-20261115.md)
and [four-hour backup decision](adr/2026-11-16-lean-four-hour-backups.md).

Keep protected historical R2/source/image/journal custody and its existing holds;
the owner stopped expanding one-time historical archival. The known suppressed
verification-mail bounce still needs source review; do not clear/replay it.
Workspace WhatsApp authorization, billing renewal/failure/settlement, paid identity
metering, physical print/regulatory acceptance and broader monitoring capacity
retain their specific gates in [future work](plans/future-work.md). Old provider
windows and D00062 discussions grant no new sending or financial authority.
Large local load runs and discretionary portability expansion remain deferred.

Housekeeping acceptance checks context/source/evidence hashes, current links,
repository hygiene and unchanged application paths. Its code/records are integrated;
the subsequent release-status records remain on this task branch for batched
documentation integration. The exact eight-image expiry, application review,
integration, deployment and production acceptance are complete. Next close the
local working set and inspect duplicate ordinary Pawn action/balance presentation.
Keep result-only notes on this task branch until their next intentional integration;
do not open a CI run solely for deployment prose.
