---
status: active
owner: project
updated: 2026-12-30
tags: [plans, future-work, ideas]
related: [active.md, completed.md, ../ROADMAP.md, ../STATUS.md]
---

# Future work

The main register for ideas we deliberately shelve and may pick up later. Record
enough context here to resume without reconstructing the conversation. An entry is
not a commitment, a scheduled task, or approval to implement it.

Use [active work](active.md) for work selected for delivery, [the roadmap](../ROADMAP.md)
for priorities, and [completed work](completed.md) for delivery history. Detailed
designs and decisions stay in their linked plans and ADRs. The older
[backlog](backlog.md) is historical input to review, not a second current idea queue.
Release requirements such as production media verification stay in their
acceptance plans. Keep release blockers visible until verified.

## Milestone 0 deferrals

On 30 December 2026 the owner approved [parallel development and production
readiness](milestone-0-consolidation.md#parallel-milestones). The items
below are open. Each row states when to resume it. Keep measured results
in the linked acceptance plans and [Status](../STATUS.md).

### Required for production readiness (0B)

These checks can run alongside further development. Keep each affected change out of
production until its evidence is accepted. No access to production or
new data transfer is authorized here.

| Outstanding work | When to resume and what closes it |
|---|---|
| 2 GB whole-server trial and monitoring walkthrough (E3, G3) | On isolated Linux with sufficient disk, run the [timing and workload checks](phase-1a1.md#next-milestone), including missed runs, alerts, owner review and daily fallback. Include Jewellery JD06, JA30 and AT09. Keep current capacity and daily monitoring pending acceptance. |
| Independent two-hour restore (D6, E5) | When an approved off-site set is available, verify isolation and blocked outbound communications first. Restore matching database, media, configuration and runtime independently and reconcile access and totals within two hours. The fictional set cannot close this. |
| Backups and migration (B4) | Before rollout verify a full backup with readback and retention under the normal timeout. Rehearse [forward-only 0144 and recovery](milestone-0-consolidation.md#migration-and-recovery-gate) on an approved populated copy and retain the matched rollback set. |
| Counter and vault (E7) | Before counter rollout have an operator verify scanner input, blind count, handover, keyboard and spoken screen reader behavior. Record the outcome. |
| Jewellery workflows and hardware (F5) | Before enabling Jewellery obtain [JW01-16 and AT11](jewellery-phase-1b.md#remaining-gates) sign-off for pricing, rounding, slips, printers, QR, labels and scanners. Keep pilot access off meanwhile. |
| Strict Jewellery-only access (F4) | Before offering this mode, separately implement explicit Workspace selection, hide Loans and deny direct access, writes, reports, exports and jobs. Verify existing servicing and mixed books still work. Never infer this mode from a Jewellery grant. |
| Release verification (G5) | Before deployment verify full checks, mixed-workspace behavior and the matching image on the exact approved main revision. Recheck expired or changed artifacts. Obtain separate deployment and Workspace enablement decisions. |

### Deferred until a specific decision or event

| Item | Resume when |
|---|---|
| Old branches, stashes and worktrees | Keep restricted recovery evidence until the owner approves cleanup. Verify unique work, processes, recovery copies and ignored assets first. |
| Closing old pull requests | Review each disposition and preserve unique evidence before seeking explicit closure approval. |
| Moving out of OneDrive | Verify space, permissions, recovery and server handoff before moving any existing working files. Start development in a clean clone. |
| GitHub Support follow-up | Deferred by the owner. Resume the private review of retained references, cached views and edit history through the support portal. Keep original clones isolated. |
| Four-hour backup frequency (E6) | Review the [recovery point and schedule](#backup-reliability-and-recovery) separately at release review. Keep existing backups, warnings, retention and readback active. |
| 1 GB capacity trial | Only after representative 2 GB evidence and a separate decision to evaluate downsizing. |
| Repeating the entire local regression | The [hosted matrix passed](../STATUS.md#phase-1-integrated-on-main---30-december-2026) on the corrected combined main revision. Repeat local groups for failures, environmental differences or new changes. |

## Phase 1A follow-up

The owner closed Phase 1A on 22 December 2026. The [PR 88 release
receipt](../STATUS.md#phase-1a-production-release---27-december-2026)
records the 27 December deployment. The items below were deferred on
28 December. Scheduled backups, daily loan monitoring and alert response
remain active. Preserve the PR 87 rollback image, paired static assets,
encrypted checkpoints and other recovery anchors.

### Backup reliability and recovery

1. **Review the service timeout first.** On 27 December the 15-minute
   limit interrupted publication readback and then retention readback
   on separate runs. Both release runs passed under a temporary 45-minute
   limit. The post-release run took 25 minutes 17 seconds. The original
   15-minute limit was restored. Check unattended runs for publication,
   readback, matching applied retention receipts and free space. Evaluate
   a permanent timeout using observed slow transfers and expiry checks.
   Preserve independent verification and existing retention protections.
2. **Review backup frequency separately.** Twice-daily backups cannot
   guarantee a four-hour recovery point. Measure the age of the last
   verified off-site generation and review schedule options with the owner.
3. **Rehearse independent recovery.** The release verified runtime
   recovery and encrypted checkpoints. A full restoration on an isolated
   host with production-scale private media remains unproven. Verify the
   database, media, runtime, access restrictions and financial totals
   together. Record recovery time and the recovered data timestamp.

### Counter performance and operations

- **Repeat representative peak-load testing.** Measure memory pressure,
  swap, worker backlog and counter latency on the current 2 GB profile.
  Include end-to-end New Loan timings. In a controlled comparison,
  ticket lookup reuse reduced preparation from 46 queries to 34 and
  2.885 s to 1.412 s. Live samples varied and exclude browser rendering.
- **Investigate mail delivery.** The `recent_bounced` warning predated
  PR 88 and persisted after deployment. Review provider events and
  suppression evidence before clearing the warning or retrying delivery.
- **Defer further Lean Cloud optimisation.** Keep the selective reassessment
  experiment at `807f2bc6` inactive. Before retiring daily reassessment,
  compare alerts, communication eligibility and missed work through date
  changes and recovery. Preserve proactive monitoring throughout.
- Reconcile unclassified R2 objects and incomplete uploads against recovery
  receipts, media references and protected history before proposing any
  deletion. Preserve uncertain objects pending explicit authorization.
- Keep the isolated 1 GB Nanode trial on hold. If resumed, follow the
  [capacity checks](nanode-production-deployment.md#phase-1a-acceptance).
  Even a successful trial requires a separate owner decision to downsize.

## Current review: 15 November 2026

The [operational efficiency work](../implementation/development-deployment-efficiency-20261115.md)
completes receipt isolation, atomic single-lock backups, verified protected custody
of all 59 historical snapshots, exact expiry of eleven runtime duplicates and
the approved shared 4 GB/$24 resize. Available disk is 17.67 GiB and backup health
OK. This supersedes older numerical disk warnings below; the historical delivery
entries retain their dates. Keep the hourly/remote/local retention contract.

Remaining capacity work is representative daytime/concurrent-job observation,
weekly storage/hold review, then separately scoped exact image/database retirement
where independent recovery is proven. The 26 old DB copies and unresolved image/
source holds are retained. A 2 GB/Nanode purchase or disk shrink is not selected.
The known suppressed verification bounce needs explicit source review; changing
cutoff/suppression/retry is not an optimization. APPROVED-state dependency work
stays separate from compute savings. Keep accepted main and the running image
distinct; publish the local operator/documentation batch only when selected.

## Current review: 31 October 2026

The ordered [project cleanup](../implementation/project-cleanup-20261031.md) is
locally implemented and verified, including all 3,188 Loans checks, 140 additional
checks, clean-image/schema/static and browser gates. It covers
regression/CI coverage, preserved current guidance, verified unused-code removal,
separate dependency verification and individual local retention review. Current
[Status](../STATUS.md) distinguishes main from production and unmerged branches.
FW-032 c80b0d22 is committed separately and remains unmerged; the rejected broad
experience experiment is preserved at ffa1c2e8. Neither is production acceptance.
The former dated WhatsApp window has expired; no old send/retry authority revives.
All existing task identifiers and their detailed acceptance limits remain below.

Cleanup maintenance follow-up retains the old navigation shell fixtures until
their tests are deliberately retargeted, the three tiny private helper candidates
until their service-file cleanup is selected, and 21 clean merged worktree
candidates until active-use and recovery acceptance. Existing compatibility,
historical calculation/import formats and financial evidence remain supported.

## Current review: 24 October 2026

**26 October deployment amendment.** After PR 20 merges as `3f32c80d` with all
eleven required checks passing, the owner approves the prepared six-migration
release. It is [deployed at 07:07 IST](../implementation/integrated-release-deployment-20261026.md)
on image `8d14e684b714`. Source/schema, recovery, paused financial/data parity,
read-only pages, reader/sender bindings and full pre/post backups pass. Identity
features remain off and the dated JCL setup permission is unchanged. The old
three-migration baseline is superseded; D00062 and paid identity remain separate.

**26 October activation amendment.** The owner resumes the held WhatsApp rollout.
The five-file web overlay and separate restricted sender/timer are deployed,
replacement credentials pass exact provider checks and encrypted recovery, and
the owner saves genuine pairing/setup-only consent at revision 9. Scope is JCL
setup only, 26 October 09:00–18:00 IST, one first attempt / INR 10 after a fresh
owner-confirmed request. No message is sent by activation. Full pre/post backups
pass after stale image acceptance is repaired; the disk warning remains. See the
[activation record](../implementation/whatsapp-setup-activation-20261026.md).
This supersedes the 25 October held-rollout wording below and changes no unrelated
release, identity, lifecycle-correction or category permissions.

**25 October reconciliation.** The later payment and WhatsApp records supersede
the earlier pending-pilot checkpoints: JSK's first payment/access/receipt and
public monthly billing are accepted, and JCL's delivery/link/STOP pilot passes.
The next WhatsApp setup rollout is explicitly held staged by the owner. Identity
retrieval/address save is accepted only for the attended self-test; uncharged
usage tracking is local and paid metering still needs durable dispatch/delivery.
The current repository task preserves these changes as a reviewed candidate and
runs integration checks; see the [active sequence](../archive/context/2026-10-31/plans/active.md#current-sequence).
No fresh production/provider inspection or external activation is implied.

This review reconciles all 32 existing entries with maintained/remote `main`
`9917fc03`, the dated release records and a restricted read-only production check
at **11:59–12:01 IST on 24 October**. It updates planning; implementation,
deployment, provider pilots and customer corrections retain their existing
approval boundaries. External provider consoles and reply inboxes were
not rechecked; their last verified outcomes remain explicitly dated.

**Later operational follow-up, 24 October:** the selected review identifies the
old 15 October feedback startup timeout, verifies current worker/queue recovery,
preserves the original incident and archives only its stale alert. At 12:39 IST
mail health is clear and the external heartbeat is sent; independent verification
passes at 12:40 IST. Backup health remains WARNING on 7.54 GiB free with fresh
completion evidence. Capacity inventory is complete; remediation selection remains
open. See the [operational outcome](../implementation/backup-mail-operations-review-20261024.md).

**Earlier capacity proposal, 24 October at 14:38 IST:** a [verified exact cleanup proposal](../implementation/redundant-recovery-copies-review-20261024.md)
identifies two redundant unpacked rehearsal directories, about 2.09 GiB allocated.
All 117,830 files match retained archives; all five local/R2 recovery objects pass
fresh full-byte checks and no active-use reference is found. At 14:38 IST free
space is 7.53 GiB; approximately 9.62 GiB is the no-other-change estimate after
removal. Exact-scope approval and fresh execution checks remain; no files are deleted.

**Approved cleanup complete, 24 October at 15:08 IST:** after the folder
explanation, the owner explicitly approves removal of the two unpacked copies.
Fresh local/R2 hashes, complete file identity/content and active-use checks pass;
only `baseline/` and `hosted/` are deleted, reclaiming about 2.09 GiB. All five
server/R2 recovery objects and parent records remain. Independent acceptance
confirms retained hashes, unchanged readers/timers, HTTPS success and backup health
**OK**, no issues, **9.58 GiB free**. Mail health/heartbeat remains healthy.
This completes the selected operational/headroom slice; the earlier warning and
pending-proposal wording above is history. See the
[execution and acceptance](../implementation/redundant-recovery-copies-review-20261024.md#execution-and-independent-acceptance-24-october-1508-ist).
No retention change, deployment, financial/custody action or message is performed.

### Current system and delivery boundaries

| Area | Current verified state | What remains |
| --- | --- | --- |
| Production Loans, Party, Rates and Notify v2 | Web, monitoring and reports run reviewed source `b09f3fb4` / image `8d14e684b714` after the 26 October release. Four scheduled-mail readers are compatible; seven operational timers are active. | Preserve ordinary preparation/closing, owner reports, monitoring due-work/retries and printing already delivered; these are not new implementation tasks. |
| Loan directory and performance, FW-022 | Active default, historical matching, lightweight readiness and batched balance evidence deployed on 23 October. | Measure any remaining broad-query/request latency before another optimization; no claim of a universal two-second response. |
| Lifecycle correction, FW-026 and FW-031 | Deployed in the approved 26 October integrated release, including Accounts 0003 / Loans 0101 / data_portability 0034 and the disabled Party schema. All eleven required final-head checks and protected cutover acceptance pass. | D00062 still needs its separate graph review and explicit correction confirmation. Named roles, independent approval and FW-032 retain their deferrals. |
| Customer-specific corrections | RA00692 is owner-confirmed active; duplicate Draft #59947 was cancelled under separate approval on 23 October, retaining closed D02055 and its evidence. | D00062 needs its separate current-graph review, compensation preview and explicit correction confirmation after release acceptance. Do not repeat completed corrections or infer hard-deletion authority. |
| Backup operations, FW-023 | The earlier approved cleanup is complete. Actual encrypted-backup restore, exact runtime/configuration recovery and full pre/post backups pass for the 26 October release. Current health has only the existing disk warning at 6.19 GiB free. | Broader growth, scheduling and alert-route choices stay separate. Preserve existing thresholds/reserves and accepted retention; no ad hoc cleanup is selected. |
| Platform email, FW-014 | Recovered feedback incident preserved/acknowledged. The first JSK receipt is delivered once with correlated SES evidence; routine receipts are activated on 25 October. | Wider receipt/provider acceptance remains; the reviewed stale watchdog alert is no longer an open task. |
| Billing, FW-002/FW-019 | First JSK live capture/access/receipt and public monthly activation are accepted. Subscription journey/invoice screens are deployed 26 October with existing paid access and policy preserved. Generic checkout remains off. | Settlement, actual renewal/failure and held-period acceptance remain; annual prepaid stays JSK-only. |
| Existing Workspace continuity | JSK has verified paid access through **24 November 2026, 00:00 IST**. JCL and Lakshmi retain audited extensions through **29 October 2026, 23:39 IST**. | JCL/Lakshmi may choose monthly billing with their own consent, or need a separately reviewed continuity decision before expiry. This review neither charges nor extends access. |
| WhatsApp, FW-011 | The 25 October JCL delivery/read/link/STOP pilot passes; journal custody is sequence 4. The owner-approved 26 October pairing/queue web release and separate sender are deployed; current pairing/setup consent is revision 9. | JCL setup only, 26 October 09:00–18:00 IST, one first attempt / INR 10 after a fresh confirmed request. No send by activation; no broader category/date/cohort authority. |

The accepted manifest, six applied migrations, recovery and current bindings are
in the [deployment record](../implementation/integrated-release-deployment-20261026.md).
The earlier three lifecycle/density/portability migrations ship alongside Party
0004–0006 with identity features off. Staff completion adds no migration, and the
software release does not itself correct a customer loan.

### Recommended attention order

The repository checkpoint, integration and owner-approved full-source release are
complete. The [active sequence](../archive/context/2026-10-31/plans/active.md#current-sequence) records the deployed
result. The possible next items below retain their individual selection/approval
boundaries; no new correction, purchase, cleanup or identity activation is inferred.

| Order | Task needing attention | Smallest useful next step / completion boundary |
| --- | --- | --- |
| 1 | Observe the bounded WhatsApp setup rollout: FW-011 | The approved JCL timer waits for a fresh owner-confirmed request during 26 October 09:00–18:00 IST; one first attempt / INR 10. Assess actual delivery before any expansion. |
| 2 | Resolve the confirmed D00062 mistake | Release acceptance is complete. Select its separate current-graph review, present the supported financial/custody compensation and obtain specific correction confirmation. No automatic correction is authorized. |
| 3 | Time-bound billing/continuity: FW-002/FW-019/FW-014 | Preserve accepted JSK payment/access/receipt and public monthly billing. Observe renewal/failure/settlement; JCL/Lakshmi need their own purchase consent or a separate continuity decision before 29 October expiry. |
| 4 | Maintain backup capacity: FW-023 | Monitor the existing 6.19-GiB warning under the accepted stop/staging/retention rules; select bounded remediation from fresh evidence rather than repeating completed cleanup. |
| 5 | Identity readiness: FW-009 | Await provider answers and select durable dispatch/delivery reconciliation before pricing or paid activation. Deployed sandbox schema does not activate a provider or bill usage. |
| 6 | Measure residual performance: FW-004/FW-022/FW-029/FW-030 | Select a representative foreground/worker workload only if current users remain blocked. Existing asynchronous statements, due-work indexing and retries are already delivered. Large capacity runs remain paused; no projection or worker pool is selected. |
| 7 | Choose the next product acceptance/refinement from evidence | Broader portability/source and statutory/physical acceptance (FW-007/012/013) follow an actual customer need. FW-032 single-click completion, enforced independent approval, named roles (FW-025) and Khata (FW-021) retain their owner-selection/deferral boundaries. |

Do not reopen completed manual paper entry, loan-list fixes, normal staff handoffs,
the manual backup-health reader or repository/main cleanup merely because their
older local notes survive below. Ordinary saved drafts already have audited
cancellation; hard deletion and earlier duplicate-number feedback are not delivered
features. The [duplicate review](../implementation/loan-draft-duplicate-review-20261023.md)
records the resolved incident and the remaining design limits.

License scope, formal regulatory classification, identity-provider integration,
servicing-only access, blog/forum/helpdesk, storage billing/online cleanup, company
registration, workflow adoption and the cloud-development pilot retain their
existing decisions. No external provider answer, physical acceptance, capacity
claim or implementation approval is inferred from this reconciliation.

## Register

The [14 October onboarding audit](../implementation/new-user-journey-audit-20261014.md)
records the tested empty-business journey and proposed repair/refinement order.
The owner subsequently approved NJ-01 through NJ-05; the
[completed refinement](../implementation/new-user-journey-refinement-20261014.md)
is verified locally. Deployment, real staff and mail-provider acceptance remain
separate; the original audit is retained as before-change evidence.

| ID | Idea | State | Resume trigger | Where it stopped |
| --- | --- | --- | --- | --- |
| FW-001 | Optional owner-configurable license scope | Shelved; review and owner approval required | Owner chooses to revisit staff access across licenses | Direction documented; no license assignments or restrictions implemented |
| FW-002 | Razorpay setup and provider acceptance | Merchant setup, Test Mode rehearsal and first JSK live payment/access/receipt accepted; public monthly billing activated | Remaining renewal/failure/settlement acceptance under FW-019 | Do not redo merchant setup or first capture; generic checkout remains off and annual prepaid stays JSK-only |
| FW-003 | Formal lender-specific NPA classification | Unscheduled design review; no implementation approval | Intended lender type needs regulatory NPA reporting | Existing per-loan operational DPD and collateral-risk classifications documented |
| FW-004 | Launch-scale loan monitoring capacity | Claim/read and due-work/retry slices deployed 21 October; capacity unproven | Measure live freshness/backlog/foreground cost before selecting further reuse or pooling; large load runs remain paused | Indexed due hints, capped retries and source/reset recovery are live; do not reimplement these slices |
| FW-005 | Broader historical loan admission and quote-age policy | Supported earlier-payout recording and unified preparation deployed; broader exceptions unscheduled | A concrete unsupported evidence/calculation profile needs review | Ordinary and earlier completed loans share preparation/servicing; missing historical facts still require explicit evidence, not a date-based bypass |
| FW-006 | Party bundle history progress filter | Shelved at owner request; optional usability | Operators need to find unfinished attempts in a larger history | Saved history and cancellation work; filtering not implemented |
| FW-007 | Guided customer-facing legacy migration and ordinary paper recording | Unified ordinary/earlier-completed entry deployed; bounded portability increments retained | New vendor/calculation profiles or remaining source/operator acceptance | Ordinary paper entry is not outstanding work; universal transfer and unsupported graphs remain distinct FW-012 boundaries |
| FW-008 | Servicing-only subscription restriction | Deferred beyond the pre-cutover continuity increment | Owner selects a collections-only stage after read-only/grace acceptance | Full access, seven-day grace, read-only and audited administrator decisions implemented; action-level servicing exceptions undesigned |
| FW-009 | Consent-based borrower identity verification / Aadhaar-assisted onboarding | Owner accepts attended DigiLocker retrieval and explicit address review/save | Complete production consent/retention, provider terms and durable dispatch contracts | Address plus minimal evidence approved; HOME/default preservation confirmed; production disabled |
| FW-010 | Platform administrator role, operational workflows and UI | Console and guided lifecycle increment delivered; broader scope remains | Owner selects next action/delegation increment | Overview, directory/detail, suspend/restore review and operator guide; existing authority retained |
| FW-011 | Platform and Workspace WhatsApp messaging and phone verification | Setup/subscription rollout deployed; JCL setup + subscription consent verified 26 October | Observe genuine in-window sources; finish separate service notice and Workspace sender/customer acceptance | Shared 27-29 October, 09:00-18:00 IST cohort/caps installed. Service/customer dispatch stays off; SMS is FW-034 and login FW-033 |
| FW-012 | Complete Workspace export and guided restore into a fresh Workspace | Bounded portability/setup/continuation work retained; universal customer transfer unaccepted | Select an actual unsupported graph or guided-transfer acceptance scope | PC-01 through PC-06 are not a blank slate; servicing bundle 10 belongs to the pending lifecycle release, not current production |
| FW-013 | Tamil Nadu prescribed forms and pledge book in English/Tamil | Compact current Form E and large-report preparation deployed 19 October; broader suite/physical acceptance deferred | Owner selects remaining statutory/physical-book acceptance | Both permanent books and on-demand current PDFs remain; do not redo compact/background generation or infer physical acceptance |
| FW-014 | Domain-owned email and reliable platform/Workspace communication | Account/invitation sending and routine receipts enabled; JSK receipt delivered once with SES evidence on 25 October | Wider dispatch/provider acceptance separately | Original feedback timeout/evidence retained; recovered watchdog incident acknowledged and heartbeat verified |
| FW-015 | Safe orphan-media cleanup and Workspace storage usage | Core delivered; commercial extensions deferred | Select pricing/quotas/billing or online cleanup separately when needed | Inventory/usage, retention protection, offline reviewed cleanup and restoration delivered; no automatic purge or charges |
| FW-016 | Product blog | Recorded at owner request; unscheduled | Owner selects publishing scope and editorial workflow | Product stories, guides and release updates captured; implementation approach undecided |
| FW-017 | Community forum | Recorded at owner request; unscheduled | Owner selects community scope and moderation responsibilities | Questions, discussions and feature suggestions captured; access and moderation need design |
| FW-018 | Support ticket system | Recorded at owner request; unscheduled | Owner selects support workflow and operator responsibilities | Private customer support, tracking and resolution captured; integration approach undecided |
| FW-019 | Workspace subscription monetization and Razorpay automatic renewal | Public monthly billing and routine receipts activated; JSK paid journey verified and display fixed | Observe JCL/Lakshmi owner-led purchases; settlement and actual renewal/failure/held-period acceptance | JSK paid through 24 November 00:00 IST; JCL/Lakshmi extensions remain through 29 October pending their own payments |
| FW-020 | Company registration and GST-ready seller transition | Recorded at owner request; unscheduled | Owner decides to register, or professional review identifies an earlier obligation | Current individual/PAN merchant setup retained; registered-seller invoicing and provider migration need a reviewed transition |
| FW-021 | Khata agreements with staged withdrawals and collateral exchange | Implemented locally; remaining development deferred at owner request, 3 October | Owner resumes a specified enhancement or selects pilot/release acceptance | Nine ordered local checkpoints delivered; broader exceptions/reminders and physical/hosted acceptance remain recorded; no production activation |
| FW-022 | Main Loans-list search and browsing performance | Active default and three follow-ups deployed/verified, 23 October | Measure residual request/broad-query latency if staff remain blocked | Historical anti-joins, blocking-only readiness and batched page balances are delivered; preserve complete matching and Active/All scope |
| FW-023 | Database backup capacity and evidence storage | Planned maintenance remains open; latest verified 26 October backup health warns at 6.15 GiB free | Review current disk usage, then choose safe scoped cleanup or additional capacity while preserving required backups | The 24 October cleanup is complete; no new cleanup, retention change or capacity purchase is selected |
| FW-024 | Repository hygiene and reproducible development artifacts | Cleanup complete 17 October; canonical main transition also complete | Individually reviewed routine artifact retention when needed | Original documents/Git recovery retained; main is the maintained default, not a pending migration |
| FW-025 | Owner-managed named Workspace staff roles | Shelved at owner request; unscheduled | Owner resumes staff authorization improvements | Existing per-Workspace role grants and member assignment work; creation of named Preparer/Approver/Cashier roles is not implemented |
| FW-026 | Combined approval and payout for authorized staff | Deployed in the approved six-migration release, 26 October 07:07 IST | Observe ordinary authorized staff use; select refinements from actual evidence | Existing grants support combined or separate handoffs; mandatory independent approval remains future work and named roles remain deferred |
| FW-027 | Adopt and enforce a common development and agent workflow | Deferred at owner request, 19 October; proposal retained | Owner selects workflow adoption and enforcement | Draft covers task isolation, acceptance, PR/CI integration, dependency updates, releases and hotfix/data-repair boundaries; broader policy and GitHub protections remain unadopted |
| FW-028 | Evaluate Codex Cloud for Rokkad development and PR review | Recorded at owner request, 19 October; unscheduled | Owner selects a bounded cloud-development pilot | Benefits and initial setup captured; no repository connection, environment, review automation or cloud task configured |
| FW-029 | Larger owner-report exports | Monthly/summary background delivered on 21 October; wider detailed exports unscheduled | Production latency triggers the approved background monthly/summary boundary | JCL's full statements exceed the web limit; ageing retains 1,000-loan and other detailed downloads 10,000-row bounds |
| FW-030 | Dashboard/report read efficiency | First measured slice deployed, 22 October | Measure request/concurrency and residual source cost before selecting another slice | Imported overview N+1 removed; no persistent projection, full due-queue paging or extra worker introduced |
| FW-031 | Broader Guided / Compact experience and application density preference | Retired at owner request, 7 November 2026; removed from the app | No follow-up; see the replacement decision | One application presentation; migration 0004 removes the saved personal preference |
| FW-032 | Single-click New loan completion within the combined workflow | Recorded at owner request, 23 October; unscheduled | Owner explicitly resumes after reviewing the same-screen agreement and payout confirmation | One final Save and record payout action; no third workflow mode; preserve permissions, financial confirmation, atomic completion and retry protection |
| FW-033 | Optional WhatsApp login for existing owners and staff | Recorded at owner request, 26 October; unscheduled | Owner selects an authentication design/release after reviewing account-number binding and provider requirements | Preserve email/username/password fallback; dedicated authentication challenges/template, budget and account linking are not implemented or activated |
| FW-034 | SMS phone verification and MSG91 onboarding | Deferred at owner request, 26 October; WhatsApp workflows take priority | Owner explicitly resumes SMS setup after reviewing provider/DLT costs and pilot scope | MSG91 remains the selected candidate; PR 28 and 246-test implementation are preserved. Signup, DLT, funding, credentials and live SMS stay on hold |

## FW-034: SMS phone verification and MSG91 onboarding

**State:** Deferred at the owner's explicit request, 26 October 2026.
**Priority/date:** Unscheduled. Complete WhatsApp workflows first.

Preserve MSG91 as the selected provider and the tested disabled SMS implementation
in [draft PR 28](https://github.com/rajeshr188/rokkad/pull/28), source `88cd64a5`.
All hosted checks now pass, in addition to the recorded 246 local tests. This is
retained work, not a reason to activate SMS or bundle its eight migrations into
the next platform-owner WhatsApp release.

Remaining SMS work is account email/mobile verification, exact account terms and
pricing, existing/new DLT Principal Entity review, sender/header/content template
and chain binding, limited credential custody, compatible schema release and an
explicitly bounded consented pilot. No account creation success, purchase, key,
DLT application or paid SMS has been observed. The previous signup-verification
question is withdrawn; no further owner action on MSG91 is currently requested.

The [MSG91 plan](msg91-phone-verification-pilot.md) retains the CAPTCHA blocker,
cost observations and precise resumption steps. SMS confirmation stays distinct
from WhatsApp channel proof, customer consent, identity/KYC and the separately
deferred FW-033 login. The
[WhatsApp completion sequence](whatsapp-workflow-completion-20261026.md) is active.

## FW-033: Optional WhatsApp login for existing owners and staff

**State:** Recorded for future work. **Captured / last reviewed:** 2026-10-26.
**Decision owner:** project owner. **Priority/date:** Unscheduled.
**Implementation approval:** Not granted. The owner asks to add the proposed
WhatsApp login option to future work and separately investigate phone verification.

Offer an optional WhatsApp one-time-code sign-in method for existing Rokkad user
accounts, initially Workspace owners and staff. Retain email/username/password
and the existing recovery path. First link a personal number through a signed-in,
explicit account-confirmation flow; a phone on a Party/customer record or an
editable profile field must never select an account or grant access automatically.
Existing owner messaging pairing is possession evidence for its recorded purpose,
not automatic enrollment in login. Preserve allauth sessions, invitation/email
gates and ordinary Membership, lifecycle, permission and RLS checks.

Use the Rokkad platform sender with an approved Authentication template and a
dedicated account-bound challenge/delivery workflow. Setup/utility templates,
dated setup timers, customer-notice jobs and current INR 10 setup allowances do
not authorize login codes. Define authentication-specific availability and budgets;
a user-requested login must not inherit routine 09:00-18:00 notification hours.
Require short expiry, single use, keyed code protection, bounded attempts/resends,
generic account-discovery responses and explicit number-change/recovery handling.
Account recovery and platform-administrator MFA need their own reviewed controls.

Successful number verification changes no Workspace roles, billing, access grants
or loan facts. Customer-portal authentication, new-user phone-only signup and
borrower messaging remain separate scope. No Meta template, account/permission
change, OTP send, schema change or production activation follows from this entry.
See the [phone-verification investigation](phone-number-verification-20261026.md)
for the three distinct number roles and evidence boundaries, and
[Meta's authentication overview](https://whatsappbusiness.com/products/conversation-categories/authentication/).

## FW-032: Single-click New loan completion

**State:** Recorded for future work. **Captured / last reviewed:** 2026-10-23.
**Decision owner:** Workspace/product owner. **Priority/date:** Unscheduled.
**Implementation approval:** Not granted. The owner explicitly asks to defer this
after noticing that combined completion still uses Review loan followed by
Confirm payout. FW-026's implemented staff delegation remains the current increment.

Offer **Save and record payout** on the New loan screen within the existing SIMPLE
combined workflow. Staff enter customer, collateral and agreement details, review
principal, deductions and net payout on that same screen, explicitly confirm the
actual payment date and that the borrower has been paid, then use one final action
to create the draft, approve, allocate its permanent number and record payout.
The person reviews the displayed agreement before clicking; an automated operation
does not constitute human review or evidence that money was paid.

Keep Save draft and the existing separate review/confirmation journey available.
EXTENDED retains its staged handoffs. Do not introduce a third Workspace workflow
mode, automatically grant staff permissions or tie authority to display settings.
Mandatory independent approval and named staff roles remain separate future work.

The final command must require ordinary creation/data-view authority, approval,
disbursal and applicable special authority such as loan.ltv.override. Recheck
current effective access, Workspace write availability, terms, valuation and photo
requirements. Bind confirmation to the financial values the staff member saw;
changed terms or prices require renewed review, never silent acceptance of a
different payout. Preserve entry fields and photos when validation needs correction.

Creation, approval, numbering and payout must complete together with no partial
financial posting on failure. Duplicate clicks, retries and concurrent submissions
must produce exactly one loan and one payout using the existing submission/retry
foundations. Review number-allocation rollback and uploaded-media handling before
choosing the smallest implementation. Earlier completed-payout recording retains
its source-evidence meaning; this action records actual payout and does not
initiate a bank transfer.

**First step when resumed:** review the same-screen agreement/amounts presentation
and explicit payment confirmation with the owner, then inspect the existing draft
submission, signed review and atomic combined command boundaries. Agree the
visible-value binding and failure/retry behavior before coding.
**Acceptance:** an authorized staff member completes an eligible new loan with
one final action after reviewing the same-screen amounts; missing/revoked grants,
changed terms and missing evidence cannot post; double submission and injected
payout failure preserve the exactly-once/atomic guarantees. Verify keyboard,
desktop/phone behavior while keeping required facts visible.

References: [current staff-completion decision](../adr/2026-10-23-authorized-staff-loan-completion.md),
[workflow guide](../flows/loan-workflow-choice.md), and FW-026 above.
**Outcome:** captured only; no additional application or production change.

## FW-031: Broader Guided / Compact experience (retired)

This preference shipped in PR 16 and was removed at the owner's request on
7 November 2026. One consistent application presentation is now used everywhere;
the saved account field, account setting, shell control, endpoint and density
styles are removed. See the [replacement decision](../adr/2026-11-07-remove-application-density-choice.md)
and the [historical implementation record](../implementation/application-density-20261023.md).

## FW-030: Dashboard/report read efficiency

**Current, 22 October:** the first measured slice and task dashboards are deployed
at `cdd39842`, with exact-source CI/recovery and protected-record acceptance.
The [release record](../implementation/dashboard-release-20261021.md) owns that
result. The remaining measured follow-ups below stay open; prior review text is a
dated checkpoint, not the current deployment status.

**Reviewed:** 2026-10-21. **State:** first measured slice committed at `f822ad5f`,
integrated with the task dashboards in [draft PR #8](https://github.com/rajeshr188/rokkad/pull/8)
at `b3ece110`; not merged or deployed at this review. This entry carries forward
the separate candidate's future-work record; it does not merge its code here.

The candidate removes the imported-overview opening-correction N+1 and reuses
validated financial inputs within one source read. Three-Workspace exact-output
comparisons preserve amounts, unavailable history and saved-health meanings.
Separate local checkpoints and integration evidence remain with the PR.

After that slice, measure real request/browser/middleware and simultaneous-reader
latency, retaining cold samples, native/recorded/imported/corrected histories and
CPU versus SQL/materialization costs. Query reduction is not a capacity guarantee.
Counter due/overdue queues still reconstruct complete current obligations before
display slicing: do not page away financial aggregation. Draft/approved lists can
be paged directly; a due-queue summary requires a proven canonical selector or a
small rebuildable projection with source/date identity, correction/reversal/
backdating invalidation, stale states, reconciliation and forced RLS.

Historical month summaries/checkpoints likewise require measured benefit and
explicit rebuild/invalidation. Risk assessments and expiring report files cannot
become balance authority. Keep large monthly reports asynchronous. This review
does not select a projection, extra worker or the paused FW-004 load programme.

### Original measured-slice plan

**State:** Active, measurement-first; first slice implemented locally on 21 October.
The owner authorizes the recommended order: measure current sections, eliminate
repeated/nonnarrow reads, bound displayed work, consider a maintained read model
only where residual cost justifies it, and retain asynchronous large statements.
See the [implementation](../implementation/loan-read-performance-20261021.md) and
[read-reuse boundary](../adr/2026-10-21-bounded-financial-read-reuse.md).

The local slice removes the imported overview's opening-correction N+1, shares
immutable opening validation between monthly dates, avoids unused tranche ORM
construction and groups saved-health predicates in one consistent SQL statement.
Canonical amounts, unavailable positions, corrections and risk freshness remain
the authority. Existing large-report jobs remain expiring private output.

Remaining work is explicitly gated by measurements after the narrow slice:

1. Measure real request/middleware/browser latency and simultaneous readers, with
   representative native, recorded, imported, corrected and long-lived histories.
   Preserve cold samples and CPU versus SQL/materialization time; do not select
   only warm favorable timings or treat query counts as a latency guarantee.
2. Counter queues still derive complete current obligations before slicing the
   displayed rows. Draft/approved lists can be paged directly, but a bounded
   due/overdue queue needs a canonical maintained obligation summary or a proven
   equivalent database selector. Do not limit financial aggregation to a page.
3. If remaining repeated balance/obligation reconstruction dominates operational
   targets, design the smallest rebuildable projection with source revisions,
   calculation/date identity, atomic correction/reversal/backdating invalidation,
   explicit stale/unavailable states, reconciliation and forced-RLS coverage.
   Risk snapshots and temporary report results cannot supply its authority.
4. Historical monthly reports still read the selected source cohort; checkpoints
   or period summaries require measured benefit and the same source invalidation
   contract. Do not skip closed-loan validation, silently change report semantics,
   or raise web timeouts to disguise the cost.

This does not resume FW-004's separate, shelved monitoring-capacity programme or
change FW-029's detailed-export bounds. No permanent projection, extra worker or
cache framework is part of the first slice.

## FW-029: Larger owner-report exports

**State:** Monthly/summary background delivered on 21 October; larger ageing/detail
exports remain unscheduled. **Captured / last reviewed:** 2026-10-21.
The [owner reports](../implementation/owner-operational-reports-20261020.md) use
bounded synchronous downloads: interest ageing supports 1,000 active loans and
other detailed downloads 10,000 rows. Screens page expensive collection reads at
50 loans. A 10,000-import monthly statement passed the local request gate after
query refinement, but this is not a production throughput guarantee or validation
of every 1,000-loan collection history. Production acceptance finds JCL's full
monthly statement and portfolio summary exceed the web limit. The owner approves
background full monthly preparation on 21 October; the existing worker also
covers the measured slow summary, under the
[delivery decision](../adr/2026-10-21-background-owner-summaries.md). This narrower
activation is now deployed and verified under the
[release record](../implementation/owner-reports-release-20261021.md). It does not
authorize a new worker or wider ageing/detail exports.

If owners need larger ageing exports, measure representative complete/opening/
corrected histories and PDF memory first. Reuse the established private report
job/download patterns where background execution is justified, with its own
report identity, scoped source/permission/lifecycle rechecks, safe retries and
retention. Preserve exact selection and explicit unavailable coverage. Do not
silently truncate, post charges, reuse stale assessment values, increase timeouts
without evidence, or create another balance system. The remaining larger-export
follow-up does not authorize production activation or a new report worker.

## FW-025: Owner-managed named Workspace staff roles

**State:** Shelved. **Captured / last reviewed:** 2026-10-19.
**Decision owner:** Workspace/product owner. **Priority/date:** Unscheduled.
**Implementation approval:** Not granted; the owner explicitly requested future-work
capture before proceeding with implementation.

Owners can already edit a Workspace's stored role permissions and assign staff
to a role. Editing a role affects every member with that role in that Workspace.
The standard profiles are Owner, Admin, Member and Viewer. There is no ordinary
owner screen to create separately named roles such as Preparer, Approver and
Cashier, or to give two Members different grants through individual checkboxes.

Add a small owner-managed named-role capability so staff responsibilities can be
expressed clearly without repurposing broad Admin/Member/Viewer labels. Reuse the
existing Workspace role/grant, membership-assignment and audit foundations where
suitable. Review global Role identity/naming and export/restore compatibility
before deciding the smallest implementation; a Workspace-specific role must not
accidentally create shared authority or change another Workspace's names/grants.
Do not introduce per-person exceptions, role inheritance or a new authorization
framework without a concrete need.

Preserve protected ownership and Owner-only role management/assignment. Existing
memberships and default grants must remain unchanged until the owner explicitly
changes them. Show the grants and affected members before saving role changes;
retain stale-edit protection, audit records and effective permission revocation.
Existing LTV-exception authority remains separately delegable. Decide how an
assigned custom role can be renamed or retired without silently removing access.

**First step when resumed:** review the existing role settings, invite/change-role
selectors, control-plane contracts and role portability coverage; propose the
minimum owner create/edit/assign experience. Confirm role names and intended
grants using a preparer/approver/cashier example.

**Acceptance:** an owner can create and assign distinct named responsibilities;
staff cannot grant themselves authority; role changes affect only the intended
Workspace/members; ownership protection, isolation, audit, revocation and
supported recovery/portability remain valid. Verify the screens with fictional
staff before changing any production role.

References: [control-plane contracts](../architecture/control-plane-contracts.md),
[authorization decision](../adr/2026-08-17-workspace-authorization-contract.md),
`apps/orgs/web/role_settings.py`, `apps/orgs/services/workspace_roles.py`,
`apps/orgs/services/role_policy.py`, and `apps/orgs/web/team_members.py`.
**Outcome:** recorded only; no active delivery or role changes.

## FW-026: Combined approval and payout for authorized staff

**Current:** merged in [PR 18](https://github.com/rajeshr188/rokkad/pull/18) at
`d5b64aeb` after green full CI, then [deployed with explicit approval on 26 October](../implementation/integrated-release-deployment-20261026.md).
Existing grants and Workspace workflow choices are preserved. The earlier local
checkpoint below remains historical evidence.

**State:** Implemented and verified locally. **Captured / last reviewed:** 2026-10-23.
**Decision owner:** Workspace/product owner. **Implementation approval:** Explicitly
granted after reviewing the two existing completion flows and staff permissions.
Deployment and production role/workflow changes remain separate.

Before this increment SIMPLE already saved/reviewed a draft and atomically
approved, numbered and recorded payout, with an owner-only screen/command gate.
Staff can hold approval and disbursal grants for the
existing separate operations. This increment extends the combined flow to staff with ordinary
entry access and both `loan.approve` and `loan.disburse`, without granting ownership
powers. Keep the two existing SIMPLE/EXTENDED workflows; the owner continues to
select the Workspace workflow and manage role permissions.

The intended counter journey is **Enter details → Review agreement/net payout →
Confirm actual payout → Active loan**. Save draft remains available for stopping
or handing work over. Explain handoffs as **Draft—ready for approval** and
**Approved—awaiting payout**, with the next action appropriate to the current
actor. These are presentation refinements, not new lifecycle states. Keep the
essential agreement and payout prominent with detailed calculations/evidence
available underneath. Separate stages do not require different people; independent
approval would need a separately selected business rule.

Final confirmation must recheck current permissions, terms, valuation, photos,
signed review and applicable special authority, including `loan.ltv.override`.
Retain atomic approval/numbering/payout, rollback and duplicate/retry protections.
Recording payout establishes money actually paid; it does not transfer money.
Earlier completed paper entry still records source facts rather than implying a
new payout or retrospective approval. Frozen agreements, correction boundaries
and subsequent monitoring rules remain unchanged.

**Selected scope:** use existing role grants and owner-managed assignment; FW-025
named-role creation remains deferred. The shared capability applies to visibility,
POST and the locked command. No new grants or default workflow values are applied.
Already authorized staff become eligible for SIMPLE on release. Staff who prepare,
approve and pay may be the same person, with each operation independently checked.

**Deferred broader choice:** optionally require different people across stages,
including blocking self-approval. Define the relevant preparer after edits and
reapproval, and decide separately whether the payout actor must also differ.
The default remains flexible authorized handoffs. No enforced-separation setting
or new workflow engine belongs to this increment.

**Verification:** check the shared capability across the combined service, review
endpoint and action visibility, and exercise actual preparer/approver/cashier
journeys with fictional staff.
**Acceptance:** authorized staff complete the existing combined flow; missing or
revoked approval/disbursal/special grants block UI and direct commands; owners
retain workflow control; stale reviews, concurrent/repeated confirmation and
later failures never produce duplicate payouts or partial approval/numbering.
Separate workflow and paper recording continue to work with unchanged financial
and monitoring meanings.

References: [workflow guide](../flows/loan-workflow-choice.md),
[origination recovery decision](../adr/2026-10-17-origination-review-and-safe-recovery.md),
[approval numbering](../adr/2026-10-17-loan-number-at-approval.md),
[LTV exception decision](../adr/2026-10-19-loan-ltv-exceptions.md),
`apps/tenant_apps/loans/services/loan_workflow.py` and
`apps/tenant_apps/loans/web/workflow.py`.
**Outcome:** implementation and verification are tracked in Status and the
[staff-completion decision](../adr/2026-10-23-authorized-staff-loan-completion.md).

## FW-027: Adopt and enforce a common development and agent workflow

**Recorded:** 19 October 2026, at the owner's request to shelve adoption after
reviewing inconsistent feature, bug-fix, branching and release practices.
The [proposed guide](../implementation/development-workflow.md) is retained so this
can resume without reconstructing the conversation. Recording this entry does not
adopt the proposal or activate new merge, release or production-data permissions.

**Intended result:** one practical agent/person workflow from a bounded request
through an isolated task branch, proportionate local validation, exact-revision
PR/CI review, a frozen release artifact, rehearsal and verified production promotion.
Cover dependency upgrade acceptance, urgent hotfix reconciliation and separately
authorized data repairs. Preserve existing domain/RLS/accounting/recovery rules.

**Where it stopped:** the guide is proposed. The dependency/tooling increment is
already reviewed and released, and canonical integration/default has separately
transitioned to `main`; those completed steps do not imply broader workflow adoption.
No new branch protection, reviewer policy or release approval process is selected
by this future-work entry. Repository privacy is a separate owner-requested setting.

**Resume trigger:** owner selects this work and confirms the intended review and
release responsibilities. Revalidate the current branch/release/CI state first.

**Acceptance when resumed:** review and adopt the guide; reference the accepted
requirements from AGENTS.md/Contributing; add an appropriately small PR template;
inspect/configure and verify actual GitHub checks/review/protection where supported;
exercise a representative change through the process and record remaining limits.
Track available dependency upgrades with concrete consumer checks and an outcome
or defer reason, rather than an indefinite "pending compatibility testing" label.

## FW-028: Evaluate Codex Cloud for Rokkad development and PR review

**Recorded:** 19 October 2026, after explaining Codex Cloud and its possible use
with Rokkad's private GitHub repository. The owner requests future-work tracking,
not setup or activation. Related process work remains under
[FW-027](#fw-027-adopt-and-enforce-a-common-development-and-agent-workflow).

**Intended benefit:** evaluate remote background bug fixes, isolated dependency
upgrade trials, reusable development environments and an additional PR review pass.
Use repository instructions and return reviewable code/test evidence. Cloud tasks
would support the selected workflow; they do not replace CI, domain safeguards,
review or existing production/data authority.

**Suggested first pilot:** connect only the authorized private Rokkad repository,
prepare and verify a reusable environment, then evaluate one small bug fix and
a PR review. Scope later dependency trials separately. Recheck current product
availability, account permissions, usage limits and costs before setup; this entry
is not approval for spending, repository access grants or automated actions.

**Environment requirements:** Python 3.14, pinned runtime/development dependencies,
project tools and a disposable PostgreSQL 16 test database with separate owner and
restricted-runtime roles. Verify migrations, Workspace context/RLS and applicable
tests rather than assuming generic Django setup suffices. Keep task databases and
working state isolated. Use synthetic data and test-only settings; production
credentials, customer dumps and recovery keys are outside the initial pilot.
Local uncommitted files/configuration must not be assumed present in a cloud task.

**Acceptance when resumed:** demonstrate reproducible setup and relevant test
execution; review a bounded fix and useful PR findings; verify applicable AGENTS.md
guidance, repository access scope, data/network boundaries and observable usage;
record limitations and a keep/defer decision. Merge/deployment and automatic reviews
remain separately selected actions. No speed/capacity or production-readiness claim
is established by cloud availability alone.

**References:** [Codex Cloud overview](https://learn.chatgpt.com/docs/cloud),
[cloud environment setup](https://learn.chatgpt.com/docs/environments/cloud-environments)
and [GitHub reviews](https://learn.chatgpt.com/docs/third-party/github).

## FW-024: Repository hygiene and reproducible development artifacts

**21 October current status:** cleanup remains complete and the canonical-main
transition is also complete: maintained/default `main` includes `005cb6e5`. The following
17 October cleanup account is historical; its then-open main transition is not
remaining work. Routine mixed-artifact review still requires its own exact scope.

The owner recorded the [cleanup review](../implementation/repository-cleanup-review-20261016.md)
on 16 October, then authorized execution on 17 October with explicit document
preservation. The [implementation record](../implementation/repository-hygiene-20261017.md)
and manifests retain all originals, reference assets and local retention decisions.
**Closed 17 October:** `693031a7` passes all six CI groups, including 2,695 Loans
tests in 2,069.620 seconds. The core cleanup and selected artifact/local-branch
pruning meet the recorded acceptance. See [completed work](completed.md#fw-024-repository-hygiene-and-reviewed-retention-2026-10-17).
Ongoing retention and any canonical-main/default transition remain separately
reviewed maintenance, not unfinished cleanup or authorization to discard evidence.
The core source/organization pass is committed/pushed at `d4a5d5ed`: offline fixtures, clean
static regeneration/untracking, compact current context, archived obsolete material,
checksummed reference/log moves, source-bytecode cleanup and CI coverage. The owner
then selected [individual retention/pruning](../implementation/repository-retention-20261017.md):
restore-verified preservation of all 17 branch tips, eight merged local names and
two clean worktrees retired, and dated expanded build duplicates reviewed against
retained originals/overrides. Dirty/unmerged work and mixed recovery/source evidence
stay preserved. Remote-default transition and other mixed-artifact review remain open.

The local inventory finds 661 tracked collected-static files, required-reading
STATUS/MEMORY at 14,319/4,561 lines, and 9.16 GiB under ignored `.tmp`/`outputs`.
That space mixes reproducible snapshots with customer-source exports, recovery
artifacts and unreleased acceptance evidence. Several browser checks depend on
Bootstrap cached under ignored outputs. Old worktrees include dirty/untracked
content. The locally recorded default branch and checked-in push-CI filters differ
from the branch currently used for development.

Recorded order and acceptance (see implementation record for evidence):

1. Preserve pending source, independent verification notes and dirty worktrees.
2. Provision pinned/verifiable browser fixtures independently of old outputs;
   demonstrate clean-checkout acceptance. Untrack `staticfiles`, retain real
   source assets and prove clean `collectstatic`; prevent generated files returning.
3. Archive dated execution history using existing context snapshots. Keep STATUS
   current and MEMORY durable, repair current links/anchors, reconcile release
   identities, and refresh CONTRIBUTING/editor/repository-map guidance.
4. Prepare a path/size/provenance/reference manifest before selective local removal.
   Retain active evidence, source/media, keys and recovery copies under their
   existing custody/retention rules. Retire only reviewed worktrees through Git.
5. Choose the maintained integration/release branch and align required CI. Prune
   only reviewed obsolete refs, preserving checkpoints and other sessions' work.
   Include the directory and unsaved-entry JavaScript regression scripts in the
   recurring CI selection; the counter release runs these explicitly locally.

Do not use blanket `git clean`, age-only deletion, history rewriting, dependency
removal or production/media cleanup as shortcuts. Confirm clean Git status for
each finished slice, functioning fixture/static generation and maintained links.
Local logical sizes are not allocated disk space or immediately reclaimable bytes.

## FW-022: Main Loans-list search performance

**Current review, 24 October:** the 23 October production release adds Active
default, validated historical matching, blocking-only readiness and batched page
balance evidence. The read-only runtime check confirms that accepted source
`5ec176e2` is still live. The earlier IP-05/proposed search steps below are historical
inputs; do not reimplement them as outstanding work. Further changes require
current residual latency measurements and unchanged financial/search semantics.
See the [deployed improvements](../implementation/loan-list-production-release-20261023.md).

**Owner-selected IP-05, 9 October; verified 10 October:** query correction and
ordinary browsing are implemented under the [position-import plan](loan-position-import.md).
All 294 fresh-PostgreSQL checks, 39,196 isolated real-source admissions, 78 read-only
searches and 39 complete-query comparisons pass. Narrow queries improve; broad
lists still take several seconds. See the [IP-05 delivery](../implementation/loan-position-import-ip05.md).
Production search correction and all eligible closed admissions are deployed and verified; see the [release record](../implementation/loan-position-import-release-20261010.md). Broad queries can still take several seconds.

**Owner deferral, 9 October:** retain the measured search recommendation as future
work while reviewing how historical loans arose. Investigation and an isolated
query experiment are complete; no search implementation or production change is
authorized by this deferral. Resume when the owner selects this improvement.

All-record search is slow in JCL, JSK and Lakshmi. Exact count and selected-page
queries repeatedly scan retained historical JSON and evaluate source identity,
latest-snapshot and admission checks. Results fragments also run unnecessary
new-loan setup/readiness reads. Six narrow-number experiments preserve identical
HTML while substantially reducing server time. This is diagnostic evidence,
not broad-query or release acceptance. See the [measured investigation](../implementation/loan-directory-search-investigation-20261009.md).

Proposed order:

1. Find matching archive candidates first, then apply existing identity rules.
   Use a complete fallback for broad matches; never truncate real results.
2. Skip new-loan readiness work on results-only HTMX fragments while preserving
   full-page guidance, authorization and normal financial entry checks.
3. Measure residual historical JSON-search cost. Introduce an index or searchable
   projection only after proving its benefit under the restricted runtime role.
4. Verify numbers, customer names, source IDs, prefixes, no matches, blank lists,
   dates, states, record modes, local mappings, broad fallback and later pages.
   Check superseded matching snapshots against the full identity universe,
   admission de-duplication and Workspace isolation. Benchmark all three real
   cohorts read-only before a separately verified production rollout.

Preserve unified browsing, current result semantics and retained documents.
Changing the default to Ordinary or disabling historical search is not the
selected remedy. Global JIT changes and a new search service are not the first
step. Staff may temporarily select Records > Ordinary loans for operational
searches; All records and Historical records remain available.

The [historical-loan origin review](../implementation/historical-loan-origin-review-20261009.md)
explains why source archives coexist with ordinary loans. Archive reconstruction
is a different decision and is not needed to implement this search improvement.

## FW-021: Khata agreements

### Improvement delivery sequence

**Owner stop point, 3 October:** the owner considers the current Khata improvements
sufficient and requested that the rest be saved for future work. Do not continue
enhancement implementation from a generic prior “next” instruction. Resume only
when the owner selects a remaining item. Keep broader compensating correction
outcomes first, optional reviewed collection reminders second, and any remaining
large-source-selector usability next, based on actual operator need. None changes
the agreed economics without a separate decision. Named operator trials, physical
camera/printer/QR checks, off-device recovery and hosted release checks remain
unperformed acceptance gates before real use; deferring development does not certify
these gates. Both loan workstreams are being prepared as one scoped repository
checkpoint; follow the [joint release guide](../flows/khata-and-paper-first-release.md).

The owner selected phased delivery on 2 October after the completeness review.
The scope is too broad for one coherent change: new correction outcomes, reporting,
load measurements and real operator/hardware acceptance need separate evidence.
Existing first-version economics and ordinary/flexible loan preservation remain
requirements. Starting a phase does not authorize production activation.

| Order | Work | State and completion boundary |
| --- | --- | --- |
| 1 | Exception handling and support | First slice delivered/verified locally: readable supported/refused correction guidance, exact-source entry, linked blocking operations and operator runbook. Broader payout/collateral-fact/revision/settlement/handover corrections require specified cash, interest and custody outcomes before their compensating commands are added. |
| 2 | Pending returns and searchable servicing | Delivered/verified locally (406 regressions and browser checks): searchable/photo-assisted pending returns with the reservation source preselected; reuse selection for reduction returns and later photo attachment. Preserve actual recipient/reference, revalidation and per-item handover facts. |
| 3 | Large-account performance | Delivered/verified locally (412 regressions and browser checks): 25/250/1,000-item restricted-role measurements support lazy panel data, compact canonical balance reads, database register filtering and 25-item custody pages. Four simultaneous readers are measured. Native dropdowns/document lists and more financial sources still scale; persistent money caches/projections are not introduced. |
| 4 | Collection and event follow-up | Delivered/verified locally (424 regressions and browser checks): next/upcoming/due/overdue worklist, receipt shortcuts, separate current LTV and recorded exchange warnings, readable event/group/valuation/policy detail. Optional reminders remain queued for a separately reviewed Loans notice-intent/audience/consent/idempotency/delivery contract through Notify v2. No penalties or automatic top-up debt. |
| 5 | Khata cash and custody reports | Delivered/verified locally (435 regressions, 23 existing archive checks and browser checks): date-filtered source-linked cash daybook, corrections, custody/pending-return exports; historical outstanding requires a separately tested as-of replay contract. Operational reporting, not a general ledger. |
| 6 | Action prerequisites and draft experience | Delivered/verified locally (469 regressions including archive checks and browser checks): distinct proposal/approval/current terms, stale/used approval filtering, next-action guidance, searchable borrower/outstanding, canonical monthly/annual illustration and receipt catch-up explanation. Opening agreement acknowledgement is documented design only. |
| 7 | Series status control | Delivered/verified locally (480 regressions and browser checks): authorized signed pause/resume and permanent retirement, immutable actor/time/reason history, tenant isolation and native recovery. Existing servicing, consumed numbers and frozen association remain; no reset/reassociation shortcut. |
| 8 | Bounded label batches | Delivered/verified locally (489 regressions and browser/PDF checks): searchable selected/100-item chunks above 100 held items, saved membership/order and exact reprints, readable 100 x 60 mm labels and private QR routes. See the [checkpoint](../implementation/khata-label-batches.md). |
| 9 | Remaining presentation and document navigation | Delivered/verified locally (498 regressions and desktop/mobile/no-JavaScript checks): active mobile tab visibility/section chooser, contextual return links, saved-document search/type/date/order filters and 25-row pagination. Original sources/media and native guards remain unchanged. See the [checkpoint](../implementation/khata-document-navigation.md). |
| Parallel release requirements | Living docs, operators and deployment acceptance | Reconcile stale current checklists; record named approver/cashier/releaser trial, WARN/BLOCK scenarios, reviewed release/CI identity, hosted role checks, off-device backups/restore and physical camera/printer/QR acceptance. Do not mark unperformed manual gates complete. |

See [active work](active.md), the [completeness review](../implementation/khata-release-review-20261002.md#current-completeness-review)
and [exception/support workflow](../flows/khata-servicing-and-recovery.md#exceptions-and-support).
Record each delivered phase and its verification in Status before moving on.

**Current review, 2 October:** the agreed first-version lifecycle, shared summaries,
documents/recovery, camera receiving, search/history and detail tabs are implemented
locally. The earlier incremental notes below are historical delivery boundaries.
The [completeness review](../implementation/khata-release-review-20261002.md#current-completeness-review)
prioritizes exception/support handling, pending-return/reduction usability,
representative load checks, collection/notice and operational-report follow-up,
series/label conveniences and named operator/hosted acceptance. These are
recommendations, not authorization for additional financial rules or production.

**Captured:** 2026-10-01. The owner requested documentation and ongoing scenario
discussion before implementation. A khata has an agreed limit, gradual secured
withdrawals, interest on the full limit from first withdrawal, monthly or annual
interest payments, formal limit increases/reductions and valuation-based collateral
substitution. It is not revolving repay-and-redraw. Actual principal remains
separate from the limit. Follow the [living plan](khata-agreements.md) and
[proposed ADR](../adr/2026-10-01-khata-agreement-design.md). Round 2 confirms split
interest at increases, actual-withdrawal LTV, formal reductions only, current-rate
valuation and payment in arrears. Exchange-value shortfalls warn and proceed by
default; owner-selected strict mode blocks them. Round 3 confirms anniversary
dues, four months' interest for four-month early closure, one exchange policy
covering both value and LTV shortfalls, and owner-selected overdue warn/block.
Dedicated top-up follow-up is deferred. Round 4 confirms monthly-only percentage
entry, independent of payment frequency; annual-rate entry is a future extension.
Round 5 confirms simple interest, full first-month minimum, actual-day later
fractions, short-month clamping, overdue block scope and same-number/anniversary
revisions with repayment above a reduced limit. Round 6 confirms annual billing
includes month one, early closure collects the full minimum, actual-period day
fractions and symmetric limit changes, current policy for later operations and
no fixed maturity. Round 7 confirms overdue warnings by default, same-metal grouped
exchanges, reduction/settlement returns and dated rate revisions. Round 8 makes
reduction-return LTV mandatory, independent of exchange warning mode. Detailed
calculation boundaries and screen flow remain for review; standalone excess
returns are not selected. The original discovery-only boundary is superseded by
the later foundation implementation instruction below.
The [screen/calculation review](khata-screen-review.md) now records explicit owner
acceptance of D1-D5 in round 9; screen arrangement remains proposed.
The [delivery design](khata-delivery-design.md) adds repository-grounded boundaries,
integration work and staged acceptance. Existing flexible products/loans and new
flexible originations in JCL, JSK and Lakshmi must retain their current rules.
The owner subsequently authorized the first local foundation/calculator slice;
production deployment is not part of that instruction.
Round 10 confirms separate khata series, existing authorised approvers, new
accounts without historical/paper import, today-dated routine entries and no
additional charges/penalties or funding/repledging. The delivery design now has
the consolidated scope and engineering checklist with foundation progress.
The [technical design](../architecture/khata-technical-design.md) now provides
candidate schema, numbering, states, permissions, calculations and command/test
inventory. Remaining edge proposals are explicit. The
[foundation/calculator checkpoint](../implementation/khata-foundation.md) records
the first local implementation and 42 passing tests; full servicing is pending.
Round 11 confirms workspace-owned series with optional same-workspace licences,
workspace-wide khata number uniqueness and association freeze after first issued
account number. Independent khatas require no dummy licence; both modes appear
in reports and retain lender identity in documents. K39-K42 cover these outcomes.
The later continuation adds the [opening backend](../implementation/khata-opening.md):
separate receipt/approval/payout evidence, same-day valuations, photos, policies
and canonical opening balances. Remaining servicing, integration and production
activation are not represented as complete by this local increment.
The [interest collection checkpoint](../implementation/khata-interest-collection.md)
adds frozen completed-month charges, exact segments and partial oldest-due receipts.
The next [agreement-change checkpoint](../implementation/khata-agreement-changes.md)
implements approved limit/rate activation and financial reductions. The
[custody/settlement checkpoint](../implementation/khata-custody-settlement.md)
implements grouped exchanges, hard-LTV reduction returns and full financial
settlement with pending physical handovers. The
[correction checkpoint](../implementation/khata-corrections.md) adds supported
whole receipt and unhanded exchange compensation. Unsupported complex correction
coverage, UI/documents, shared summaries and recovery remain pending.

## FW-020: Company registration and GST-ready seller transition

**Captured:** 2026-09-29. **State:** Future work, unscheduled. The owner may later
register Rokkad as a company and obtain GST registration. Until then, retain the
confirmed individual seller **Rajesh Rathod H**, personal-PAN merchant KYC and
unregistered GST treatment used by FW-019. No PAN number is requested, recorded in
the repository or printed on customer invoices. This product decision does not
determine registration obligations; company incorporation and GST registration
must each be reviewed when applicable.

Resume with the actual legal entity, effective date, registered address and GSTIN,
plus professional confirmation of required tax/invoice treatment. Review Razorpay
merchant/KYC and settlement-bank changes, existing mandate portability or fresh
customer authorization, and other vendor billing profiles before switching.
Do not assume an individual merchant's mandates transfer to a new company.

Registered-supplier invoicing is currently unsupported and fails closed. Implement
and test the necessary GST invoice fields, applicable tax calculations, numbering,
credit/refund documents and display/consent terms before enabling that treatment.
Review new catalog bindings and agreement terms at the effective cutover; preserve
every historical seller snapshot, invoice, payment and refund under its original
issuer. Do not rewrite old records or silently move active mandates. Include
reconciliation, rollback and customer communication in the selected delivery plan.
No corporate registration, GST submission, tax switch or customer communication
is authorized by this future-work entry. See the
[frozen-seller contract](../adr/2026-09-28-frozen-billing-seller.md) and
[current pilot](monthly-billing-pilot.md).

## FW-019: Workspace subscription monetization and Razorpay automatic renewal

**Current review, 25 October:** JSK's real INR 1,499 UPI payment is Captured;
webhooks created one local invoice/payment/cycle and applied six-seat paid access
through 24 November 00:00 IST. The temporary-access notice was masking that paid
state; the policy fix is deployed and 52 tests pass. The first receipt is Delivered
once after explicit approval, with correlated SES Send/Delivery. Public-scope
read-only preview verifies JCL/Lakshmi eligibility and monthly pricing. Routine
receipts/public monthly configuration is explicitly approved and activated at
10:43:55 IST. JCL/Lakshmi can choose the monthly offer; no payment is initiated
on their behalf. Settlement and actual renewal/failure/held-period acceptance
remain open. See the [current pilot checklist](monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october).

**Historical review, 24 October:** JSK's named monthly and annual-prepaid gates are
deployed/enabled; generic checkout is off. Its existing 15 October monthly
agreement awaits owner authorization and reserves new purchases on both paths.
The actual owner page renders Authorize; provider state is Created with no payment
attempts. Production has zero Invoice and Payment records in the read-only check.
First real customer capture, invoice, paid-period/access, receipt and settlement
acceptance remain open, along with separately unresolved naturally due recurring
and actual failure/recovery scenarios. Annual recurring remains separate; fee
clarification is not a newly reinstated launch gate.

JCL, JSK and Lakshmi currently have full access through 29 October at 23:39 IST
under existing audited extensions. Review the JSK pilot or a separately authorized
continuity decision before that date; this register update neither initiates a
payment nor extends access. Both preserved future-cycle early-access guards pass
with real provider reads on 24 October; their actual 28 October due application
and a shorter replacement rehearsal remain unverified. Follow the
[current pilot checklist](monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october)
and [rollout](subscription-monetization-rollout.md). The older all-paid-paused/
local-only statements below are chronological checkpoints, not current settings.

**29 September provider check:** ticket 21146138 was marked Resolved after an
Active-state check and Live Mode recommendation, but fresh API evidence still has
the final annual payment Created and invoice Issued. The failure simulation remains
Captured/Paid; applicable acceptance remains open. The owner-authorized follow-up
was sent at 10:21 IST; provider-side reopening is not yet verified. See the
[verification](monthly-billing-pilot.md#support-resolution-verification-2026-09-29).

**Captured:** 2026-09-26. **State:** Active: owner selected delivery on 2026-09-26.
Latest implementation: immediate recurring creation, authorization, paid-cycle
recovery, cancellation and explicit held/refund review now support matching live
mode in local code. Fictional/mocked tests cover the boundaries; activation stays
off. Scheduled live starts and live reservation release remain blocked. Next is a
reviewed paused production release/evidence inventory, with outstanding provider
and commercial acceptance preserved. See the
[live workflow checkpoint](../implementation/billing-provider-readiness.md#live-recurring-workflow-support-2026-09-28).

Previous receipt continuation: the exact-recipient command and 56 targeted tests pass.
One owner-approved receipt for the new monthly Test Mode payment reached
admin@rokkad.com's mail server, with one attempt and correlated SES Send/Delivery.
Temporary worker credentials/tunnel are removed; the settled test mandate is
cancelled with paid time/history preserved. Gmail Inbox, SPF/DKIM/DMARC and the
independently logged billing reply now pass; general activation remains open.
Scheduled agreement 6 is Expired while its INR 5 token remains Created; the
reservation stays held. See [receipt acceptance](../implementation/billing-provider-readiness.md#received-receipt-and-billing-reply-acceptance-2026-09-28).

Earlier continuation: the fully refunded annual test agreement is now explicitly
closed after settlement review, with dates/history and read-only access preserved.
Replacement exact-period handling passes local tests; actual replacement payment
and broader settlement policies remain. Both unresolved provider attempts are
preserved, and production remains disabled. See the
[release checkpoint](../implementation/recurring-agreements.md#refunded-agreement-release-and-replacement-2026-09-28).

Working prices are confirmed at INR 1,499/month and INR 14,990/year, with the owner
plus five staff (six members total). The offer remains unpublished. Razorpay
has reclassified Rokkad as software/SaaS; the owner reports application submission
and completed KYC. The owner confirms test-key generation and Subscriptions
are accessible; regenerated keys are verified through Payments and encrypted
locally. On September 27 the owner reported approval and Live/Test activation;
Payments/Plans/Subscriptions test APIs all return HTTP 200. Workflow acceptance
remains open; live-key generation is unknown. See the [active rollout](subscription-monetization-rollout.md)
for implementation stages and provider acceptance. The original proposal follows.

September 27 continuation adds the local recurring contract foundation: immutable
provider-plan bindings, durable creation attempts, explicit provider-ID recovery
and one open agreement per Workspace. It is operator-only, Test Mode-only and
default-off; provider status alone grants no access. See the
[runbook](../implementation/recurring-agreements.md). Verified paid-cycle processing
and recovery are now locally tested, including replay, delayed events, refunds and
restricted-role concurrency. Prepared owner authorization/cancellation is now
locally implemented, including durable uncertain cancellation recovery. September
28 actual Test Mode initial authorization/payment, signed replay, invoice recovery
and cancellation passed. Cancellation preserved six-member paid access and the
held agreement reservation. The accelerated renewal-failure attempt stayed Created
with an unpaid future invoice; renewal/failure recovery acceptance remains open.
Temporary callbacks are stopped and recurring authorization is disabled again.
Self-service creation, settled reservation release and scheduled transitions also
remain open; this is not production activation or full FW-019 completion.

A fresh September 28 diagnostic agreement proved recovery of a real Test Mode
initial capture with the webhook disabled. Its accelerated success attempt captured
after about six minutes. Its future invoice is now recorded once locally with
access held for review; existing Subscription fields and entitlements are unchanged.
Replay, including after period start, does not apply the hold. Owner/invoice/receipt
wording explains the separate review, and older agreements' review payments remain
visible. An authorized, audited Test Mode command now applies eligible started,
unexpired holds using fresh provider/refund/current-term checks and one immutable
resolution. Actual future provider evidence correctly remains unapplied. Naturally
due provider acceptance and failure/recovery remain next. Both test
mandates are cancelled after settlement; see
[current evidence](../implementation/recurring-agreements.md#future-period-financial-recording-2026-09-28).
Unpaid recovery also explains its status and preserves access. Validation covers
98 distinct held-access/recurring-cycle/owner/refund-review/checkout tests across
the two latest runs. Migration 0017 is applied only to the isolated rehearsal DB.
No live activation or production deployment occurred.

Latest continuation used a third fictional agreement to select **Charge as failure**
once. The payment instead progressed Created -> Authorized -> Captured while the
agreement stayed Active, so actual failure/Pending/Halted recovery remains open.
Reconciled the captured future period once with access held, then cancelled after
settlement. All three test mandates are cancelled and test authorization/mail/
callbacks remain off. Pending/Halted owner guidance and 50 cycle/owner tests pass.
Provider diagnostics and an unsent support draft are retained; see the
[latest rehearsal](../implementation/recurring-agreements.md#failure-simulation-continuation-2026-09-28).

Annual continuation passed actual initial capture/recovery/replay and cancellation
in a fourth fictional Workspace. The observed midnight-IST annual boundary is now
accepted with exact timestamps; six-seat paid access survives cancellation. All
four mandates are cancelled and authorization/mail/callbacks remain off. Annual
renewal/completion, actual failure recovery and naturally due application remain
open. See [annual evidence](../implementation/recurring-agreements.md#annual-provider-acceptance-2026-09-28).

The fifth fixture now has a captured/recovered initial annual period and one pending
final renewal attempt. At 01:34:08 IST it remained Created/Issued with the agreement
Active; preserve it for GET-only reconciliation. Four old mandates are cancelled;
the pending fifth is not. All 56 cycle/owner tests pass, including new completion
and contract-count boundaries. Production remains gated by the
[critical path](subscription-monetization-rollout.md#production-critical-path-reviewed-2026-09-28),
with no committed launch date. See [current evidence](../implementation/recurring-agreements.md#annual-final-charge-attempt-and-production-critical-path-2026-09-28).

The latest continuation submitted both provider reports (tickets 21146138 and
21146171), added immutable scheduled Test Mode starts, and passed actual full
recurring refund/owner end-access/replay acceptance on the earlier annual fixture.
All 127 focused recurring/review/recovery tests pass. A sixth short scheduled
fixture's INR 5 authorization remains Created despite Checkout reporting failure;
no paid invoice/access exists. Preserve that and the older annual pending attempt.
The earlier refunded annual Workspace is read-only with dates/history intact;
reservations stay held. Live operations, replacements and due-period acceptance
remain open. See the [latest checkpoint](../implementation/recurring-agreements.md#scheduled-start-support-and-refund-continuation-2026-09-28).

**Commercial direction.** Charge per Workspace, paid by its owner, with included
staff seats. Start with one core paid plan and monthly/yearly choices. Separately
quote assisted migration, reconciliation, configuration and training; price
WhatsApp/SMS usage or packages separately with a clear margin. Larger plans should
follow demonstrated customer needs and cost differences. SaaS fees remain separate
from borrower loan repayments and lending accounting.

| Proposed offer | Starting price to validate | Scope |
| --- | --- | --- |
| Rokkad monthly | INR 1,499 per Workspace/month | Core loans, customers, rates, documents and reports; 5 staff seats |
| Rokkad annual | INR 14,990 per Workspace/year | Same package; approximately two months free |
| Assisted onboarding | Separately quoted one-time fee | Migration, reconciliation, setup and training |
| Messaging | Separately priced usage/package | WhatsApp/SMS provider costs plus margin |

Display applicable taxes clearly. Validate willingness to pay, seat allowances,
support effort, hosting, storage and messaging costs before publishing prices.
At the proposed monthly rate, 100 paying Workspaces produce INR 149,900/month
before taxes, payment fees and operating costs; this is an illustration, not a
forecast. Storage billing depends on FW-015's auditable metering and a separately
agreed billable-usage policy.

**Existing foundation and gap.** Workspace plans, entitlements, invoices,
verified captured-payment activation and expiry access already exist. The
[current checkout](../flows/subscription-checkout.md) uses Razorpay Orders for
individual monthly/yearly paid terms; it does not implement automatic renewal.
New checkout is gated off pending deployment-specific provider acceptance.
FW-002 provider setup/test-mode acceptance is active under selected FW-019. Receipt delivery depends on FW-014's activation.

**Proposed recurring journey and implementation scope:**

1. Owner selects the Workspace plan/cycle. Server fixes the price and links a
   Razorpay subscription to the correct Workspace and local commercial contract.
2. Owner authorizes recurring payments through Razorpay Checkout using supported
   cards, UPI AutoPay or eMandate. Recheck account eligibility, method support,
   limits and current provider terms when selected for delivery.
3. Verified provider payment evidence activates/renews the purchased term and
   records payment, invoice, dates and audit evidence atomically. Browser success
   or mandate authorization alone must not grant a paid term. Deduplicate events
   and reconcile missed, delayed and out-of-order delivery without duplicate terms.
4. Allow cancellation of future renewal while retaining already-paid access until
   its end date. Define renewal reminders, failed-collection recovery, refund
   handling and plan changes before launch; keep the first version simple.
5. Preserve seven-day normal-access grace after natural expiry, then read-only
   access and permitted exports. Explicitly map recurring failures: current stored
   PAST_DUE enters read-only directly, so copying provider states blindly could
   interrupt paid access or bypass intended grace. FW-008's servicing-only stage
   remains a separate deferred capability.

Extend existing billing transitions and entitlement services; provider events must
not change Workspace identity, membership, permissions, lifecycle or RLS. Retain
owner-authorized billing recovery and immutable payment/refund evidence. Coordinate
operator recovery with FW-010 and messaging/email with FW-011/FW-014.

**Provider references, checked 2026-09-26.**
[Razorpay Subscriptions](https://razorpay.com/docs/payments/subscriptions/) describes
scheduled recurring billing and supported methods. Its
[pricing explanation](https://razorpay.com/blog/?p=26027) describes a 0.99%
subscription fee plus the underlying payment-method fee and applicable GST; the
2% gateway example is approximately 3.53% including GST on those fees. This is a
planning reference, not an account quote; recheck actual commercial terms before
setting margins. GST on provider fees is distinct from taxes on Rokkad's invoices.

**Delivery order when selected.** Finalize the offer; resume FW-002 merchant setup
and existing checkout acceptance; implement recurring subscriptions, cancellation
and recovery; complete provider rehearsals; then run a small paying pilot.
Validated prepaid monthly/yearly checkout can support first revenue before
automatic renewal. Acceptance must cover initial payment, successful renewal,
failed/retried collections, cancellation at term end, duplicate/delayed/out-of-order
webhooks, local rollback/reconciliation, invoice/receipt delivery, expiry/grace,
refund behavior and cross-Workspace isolation. Select an active delivery plan
before implementation; no provider setup, charges or production activation occur
as part of this documentation entry.

## FW-016: Product blog

**Captured:** 2026-09-26. **State:** Future work, unscheduled; no implementation approval.

Provide a public Rokkad blog for product stories, practical guides, announcements
and release updates, discoverable from the landing page. Potential scope includes
categories, search, illustrations, author/date information and shareable URLs.
Define an editor/publisher workflow for drafts, review, publication and corrections.
Reuse and link the existing user handbook where appropriate rather than maintaining
conflicting instructions. Do not publish customer or borrower data as examples.
Choose between a small native implementation and an existing publishing tool when
this work is selected; no provider or architecture has been chosen.

## FW-017: Community forum

**Captured:** 2026-09-26. **State:** Future work, unscheduled; no implementation approval.

Provide a place for customers to ask questions, share workflow advice, discuss the
product and suggest features. Candidate scope: searchable topics/categories,
replies, accepted answers and links to relevant guides. Decide public versus
signed-in visibility, posting eligibility, moderation ownership, reporting/spam
controls and notification preferences before launch. Participation must not expose
Workspace business records or confer access to another Workspace. Direct private
account, billing and borrower-specific issues to the support ticket system rather
than public discussions. Evaluate integration versus building when resumed.

## FW-018: Support ticket system

**Captured:** 2026-09-26. **State:** Future work, unscheduled; no implementation approval.

Allow customers to raise private support requests and follow their progress;
give platform support staff a manageable queue and a record of resolution.
Candidate scope: ticket reference, subject/category, description, controlled
attachments, assignment, priority, replies, internal notes and status transitions
such as open, awaiting response, resolved and reopened. Define requester versus
Workspace-admin visibility explicitly; internal notes remain staff-only, and
support access to a ticket must not grant unrestricted access to lending data.

Review how the existing `support@rokkad.com` inbox connects to ticket creation and
replies, including duplicate prevention, verified requester identity, notification
delivery and retention. Choose a hosted helpdesk integration or a minimal native
workflow only after reviewing needs. No vendor purchase, response-time promise,
automatic mailbox ingestion or additional data access is authorized by this entry.
Coordinate with FW-010 for operator roles/UI, FW-014 for email, and FW-015 for
attachment storage/cleanup. Link solved general questions to guides or forum
answers only after removing private information and reviewing publication.

For FW-016 through FW-018, select a bounded delivery plan and acceptance criteria
before implementation. These are separate capabilities and may be delivered
independently; recording them does not schedule or activate them.

## FW-015: Safe orphan-media cleanup and Workspace storage usage

**Captured:** 2026-09-26. **State:** Owner selected inventory, usage display and
read-only cleanup preview on 2026-09-29; deployed on 2026-09-30. The owner then selected
the remaining reviewed cleanup workflow: a bounded offline operator command is now
implemented, tested and available in a separate operator image on the server.
See the [cleanup runbook](../implementation/reviewed-media-cleanup.md).
First production-prefix scan found 29,770 objects
with no missing/unreferenced keys in that scope. The subsequent rehearsal/preservation
review found six unreferenced rehearsal files (2.53 MiB), with preserved evidence
accounted for. Committed Party/collateral retention is corrected and deployed.
The owner subsequently approved whole-rehearsal retirement after verified recovery:
both historical databases and 58,899 media objects are removed; five private recovery
archives remain without automatic expiry. This is separate from production orphan
cleanup. See [retirement evidence](../implementation/rehearsal-retirement-20260930.md),
the [recovery plan](recoverable-media-cleanup.md) and [rollout](storage-inventory-rollout.md).

**Problem.** The owner reports many orphaned images in R2 and no usable cleanup
workflow. Workspaces also need to see how much media storage they occupy, with
reliable usage history if storage-based billing is introduced later. The initial
inventory/reconciliation and offline reviewed cleanup are complete. Online cleanup
and commercial extensions remain future work.

**Explicitly deferred: Storage pricing, quotas and billing.** The owner reconfirmed
this on 30 September. A future increment must decide included storage, prices,
soft/hard quota behaviour, notifications, billable versus displayed bytes, shared
files, retained history, recovery archives and billing periods/corrections before
implementing limits or charges. Existing usage measurements do not authorize billing
or restrict lending/uploads. No automatic storage charges or quota enforcement.

**Other deferred extensions:** cleanup while writers remain online, a web approval
queue, scheduled deletion and recovery-archive expiry. The delivered command requires
an explicit maintenance window; it does not enable a recurring purge job.

**Who benefits.** Platform operators can reclaim genuinely unused storage and
investigate unassigned objects; Workspace administrators can understand their own
usage; future subscription plans can use an auditable storage measure.

**Scope and extension reference:**

1. Inventory existing media references, upload/delete paths and R2 objects before
   choosing a schema or cleanup mechanism. Cover Party photos, collateral photos,
   licence documents, template assets, issued PDFs, import/export artifacts and
   temporary uploads. Reconcile object ownership with Workspace records; unknown
   ownership must remain explicitly unassigned, not guessed from a filename.
2. Identify cleanup candidates through a dry-run report with object count, bytes,
   age and reason. An image absent from the current UI is not necessarily unused:
   preserve historical references, issued-document evidence, retained archives,
   shared references and uploads/imports in progress. Keep production, rehearsal,
   migration and backup prefixes separate.
3. Provide an operator-reviewed cleanup workflow with a grace/quarantine period,
   recoverability appropriate to the storage setup, a final reference recheck,
   bounded retry-safe deletion and an audit of what was removed and bytes reclaimed.
   Handle concurrent saves and partial failures; do not make a bucket-wide delete
   or age-only lifecycle rule the default. Explain how new orphan creation is prevented.
4. Track actual stored object bytes and counts per Workspace, reconcile totals
   periodically against storage, and show usage with a last-updated timestamp and
   useful categories. Workspace administrators see only their own usage; platform
   operators see totals, unassigned bytes and cleanup candidates through explicitly
   authorized operations. Avoid listing the whole bucket on each page request.
5. Define displayed versus billable usage before introducing charges: treatment of
   thumbnails/derivatives, shared objects, temporary uploads, quarantine, exports,
   historical evidence and backups; units, allowances and metering period. Keep
   dated usage snapshots and correction evidence. Storage usage is distinct from
   request/transfer costs. No pricing, quota enforcement or automatic charges are
   approved by this entry.

**Delivered acceptance.** Inventory/RLS isolation, repeated reconciliation and
offline reviewed cleanup/recovery are tested. The cleanup increment passed 30 new
tests, 19 storage/retention regressions and the architecture-boundary check. Real R2
synthetic acceptance verified conditional reads, overwrite refusal, recovery,
deletion and restoration without touching production objects. The latest production
candidate query was empty. Before online cleanup, demonstrate coordination with live
uploads/imports rather than relying on the current stopped-writers acknowledgement.
Billing and quotas remain a later decision.

Coordinate with FW-010 for the platform operations UI and FW-012 for archive/media
coverage and retention. The selected delivery plan is [storage visibility](storage-inventory-rollout.md).

## FW-014: Domain-owned email and reliable platform/Workspace communication

**Current review, 25 October:** JSK's first paid receipt is delivered once with
correlated SES feedback. Routine live payment receipts are explicitly approved
and activated at 10:43 IST; the recovered watchdog incident remains closed.
Wider provider/dispatch acceptance remains separate. See the
[monthly pilot](monthly-billing-pilot.md). This supersedes the receipt-excluding
scope in the earlier review below; no new email is sent by this reconciliation.

**Historical review, 24 October:** ordinary account/invitation dispatch remains
enabled, with its original timers and receipt-excluding scope unchanged. The
15 October feedback startup timeout is investigated; the next scheduled run and
current workers/queue are healthy. Its original alert/journal are preserved and
only the reviewed stale alert is archived. At 12:39 IST health has no flags and
the external heartbeat is sent; independent 12:40 verification passes. This closes
the watchdog incident, not first real customer receipt or wider email acceptance.
See the [operational record](../implementation/backup-mail-operations-review-20261024.md)
and [mail rollout](platform-email-rollout.md#current-checkpoint). Older disabled-mail
and unresolved-alert checkpoints below retain their dates.

**Captured:** 2026-09-26. **State:** Active; owner selected SES and approved focused improvements.
See the [active rollout](platform-email-rollout.md) and
[email communication review](email-communication-review.md).

The owner wants proper invitation and communication sending independent of his
personal email. Read-only verification found production's deployment settings use
an in-memory, non-sending backend and a `rokkad.com` sender domain. This differs
from the remembered personal SMTP configuration and is a current delivery gap,
not merely an optional future feature. Do not rely on sent flags as delivery proof.

Approved first scope: domain-owned support/billing inboxes, authenticated
transactional sending through SES, typed configuration,
branded invitations/account/billing mail, durable post-commit retries and provider
delivery/bounce evidence. Public DNS points to Google for inbound mail; confirm
mailbox ownership rather than replacing MX blindly. Keep platform mail separate
from borrower traffic, custom Workspace sender domains and marketing. The owner
created Google Workspace and AWS accounts. Aliases are saved; SES identity/DKIM
and custom MAIL FROM are verified. Durable invitation/receipt delivery is deployed
with scoped AWS credentials and private feedback resources. Worker units validate
but dispatch/feedback/recovery timers remain disabled; separate health monitoring
is enabled. Controlled invitation/billing-sender inbox tests
passed with SPF/DKIM/DMARC and correlated delivery events. Simulator bounce/complaint
and suppression checks passed. Google-verified invitation acceptance passed.
SES case 179042575700203 approved production access on 28 September at 11:20:42 IST
in Mumbai, with 50,000/day and 14/second; independently read in the support console.
General sending and actual paid-receipt acceptance remain open. Explicit billing
mode and test receipt safeguards are implemented locally; see
[billing readiness](../implementation/billing-provider-readiness.md).
The combined external alias test reached the admin inbox (scope in rollout).
Operator stop-mail, pause and sticky-alert acceptance passed; 61 focused tests
include isolated receipt delivery with mocked providers. Monitoring is local,
with manual SQS/DLQ review; external alert routing remains to be agreed for broader
unattended traffic. Provider approval and supervised activation remain gates;
account-security mail remains a separate integration gate.
FW-010 covers operator visibility; FW-011 covers WhatsApp and does not substitute
for reliable email. Next step and acceptance gates are in the linked review.

## FW-013: Tamil Nadu prescribed forms and pledge book in English/Tamil

**21 October current status:** the owner resumed the bounded Form E improvements
on 19 October. Compact variable-height current PDFs, all existing columns and
private background preparation for large selections are deployed as `17df4ee2`.
Permanent books and exact reprints remain available. This supersedes the old pause
for that slice only; wider statutory/source and physical-book acceptance are not
complete. See [the release](../implementation/counter-workflow-release-20261019.md)
and [background decision](../adr/2026-10-19-background-current-form-e-reports.md).

**Current decision, 30 September:** pause further implementation/source reviews/
permanent printing while the [portability confidence work](portability-confidence-and-completion.md)
establishes migration correctness and actual evidence gaps. Retain deployed features.

**Captured:** 2026-09-26. **Decision owner:** project owner.
**State:** Selected for staged implementation on 2026-09-30. The owner requested
the complete scenario-based statutory suite and statutory-notice workflow, with
auction readiness and manual postal evidence first. See the
[active delivery plan](statutory-forms-and-notices.md) and
[operator guide](../flows/statutory-auction-notices.md). The local first increment
implements that auction handling path; production/template acceptance and the
remaining form generators are outstanding. Earlier capture notes below describe
the original proposal and pre-change review, not the current implementation status.

**Problem and intended value.** Every applicable business/Workspace should be able
to generate the prescribed forms and pledge book when required, in English and
Tamil, using its own licence and business records. Provide discoverable statutory
documents with reviewed content, rather than requiring each customer to design
forms from scratch. This is a compliance-support objective, not a present claim
that Rokkad or its existing loan tickets satisfy every statutory obligation.

**Owner-supplied source.**
[Tamil Nadu Pawnbrokers Rules, 1943, CRA PDF](https://www.cra.tn.gov.in/tnscs/Files/act/003b_Tamil%20Nadu%20Pawnbrokers%20Rules%201943.pdf).
The linked document is the Rules under the Act, not the Act itself. Initial text
review on 2026-09-26 identified this inventory; current amendment completeness and
official Tamil wording have not been established:

| Prescribed form | Subject in the supplied Rules |
| --- | --- |
| A / B | Licence application / authority-issued licence |
| C, D and D-1 through D-8 | Declarations and notices for specified circumstances |
| E | Pledge book (Rule 7) |
| F | Pawn ticket (Rule 8) |
| G | Sale book of pledges (Rule 8) |
| H | Redemption receipt (Rule 8) |
| I / J | Account-copy certificates (Rule 9) |
| K | Pass-book (Rule 11A) |
| L | Auction register (Rule 14; auctioneer context) |
| M | Half-yearly advances return (Rule 4B) |

Rule 10 specifies Tamil and additional languages for listed localities. Do not
assume an English-only form meets its language requirement. The supplied Form F
also contains reverse-side interest wording: reconcile applicable current terms
and charging rules before approving a statutory template. No lending policy is
changed by this entry. Cross-check the
[Act on India Code](https://www.indiacode.nic.in/bitstream/123456789/20521/1/1943tn23.pdf)
and applicable amendments/notifications during the substantive review.

**Existing foundation.** Loans has configurable layouts, print profiles, licence/
series assignment, document snapshots and preserved issued PDFs. Tamil font support
is described in the configurable-document plan. Reuse those capabilities where
appropriate; existing JCL/JSK custom tickets and Tamil artwork are not evidence
that every prescribed field or register is implemented. No dedicated future-work
entry for the full statutory suite was found.

**Proposed scope and workflow.**

1. Build a rule/form/version matrix with a qualified local review: applicability,
   initiating event, required fields, wording, language, signatures/attestations,
   service/submission requirements and supporting evidence. Distinguish documents
   a lender can prepare from those an authority or auctioneer must issue/maintain;
   the app must not manufacture an official Form B licence or attestation.
2. Start with reviewed E/F/H/M output and the associated data gaps, then select
   the remaining applicable forms. Treat this order as a proposal for later review,
   not approval to implement only a subset of the requested suite.
3. Provide a **Statutory forms & registers** entry point: choose licence/place of
   business, date or reporting period, form and language, inspect coverage, preview
   and generate a printable PDF. Add contextual actions on relevant loan/release
   screens. Decide whether bilingual side-by-side output is appropriate in addition
   to separate English/Tamil copies; preserve prescribed structure and pagination.
4. Map every field to source evidence or an explicit authorised completion step.
   Review owner versus pawner identity, addresses, collateral detail/weight/value,
   interest basis, dated payments, redemption and purchaser/recipient information.
   Do not substitute current prices for historical evidence or infer missing facts.
   Show incomplete imported/paper-history coverage instead of declaring a complete
   statutory register from the digitally recorded subset.
5. Reconcile register/return totals to immutable loan and collection evidence,
   including reversals, corrected payouts, renewals and actual business dates.
   Derive reporting-period definitions and treatment of principal/interest/fees
   from reviewed rules. Do not treat outstanding balances as period cash collections.
   A later print must not pretend missing entries were recorded contemporaneously.
6. Provide versioned, ready-to-use templates and professionally reviewed Tamil
   statutory wording. Test font embedding, shaping, line wrapping, long names,
   addresses and multi-page books. Preserve original customer details; do not silently
   machine-translate legal names or invent Tamil spellings. Allow reviewed local-
   language details where needed. Existing dd/mm/yyyy and Indian amount display
   preferences apply only where compatible with prescribed formats/precision.
7. Explain each form's purpose, prerequisites and next action in the user guide.
   Generation, signing, issuance, acknowledgement, service and filing are distinct
   events; printing or WhatsApp delivery alone must not mark a legal duty fulfilled.
   Confirm acceptance of electronic records versus physical books/signatures before
   proposing retirement of paper registers or automated filing.

**Acceptance and boundaries.** Require field-by-field source mapping and reviewed
English/Tamil samples against current prescribed forms, then visual/physical print
checks and reconciliation tests. Include multiple licences, mixed series, partial
payments, cancellations/reversals, long content, missing legacy evidence and correct
Workspace authorization/RLS. Preserve issued bytes and actual actor/time/version;
reprints and later corrected statements must remain distinguishable. No fabricated
signatures, backdated issuance, cross-Workspace data or silent alteration of approved
loan economics. A source/model gap may require separately reviewed domain work,
not a misleading blank or invented default. Do not claim universal compliance from
successful PDF generation.

### Statutory notices and postal-service evidence

**Pre-implementation source/code review, 2026-09-30.** Distinguish ordinary repayment/
overdue reminders from a legally prescribed notice or statement. The official
Rules linked above identify auction catalogue service under Rule 12(7), surplus
intimation under Rule 12(14), requested account statements under Rule 11, and
special section-8 circumstances using D-5 through D-8. These are not interchangeable
with a generic reminder. In particular, Rule 12(7)(v) contains a 45-day RPAD provision
and an undelivered-notice/official-service procedure; the compilation also retains
a one-week provision in (iv). Reconcile current amendments and the full auction
procedure with qualified local review before encoding deadlines. Do not reduce
auction eligibility to overdue status and an electronic message marked sent.

Current repository support is partial:

- `loans/domain/notices.py` and `services/pawn_notices.py` support repayment,
  interest-due, overdue, release-confirmation and auction intents, with scheduled
  delivery, request deduplication, source snapshots and actor attribution. The
  loan notice channels are EMAIL/SMS/WHATSAPP, without a postal-service workflow.
- Notify v2 has generic LETTER/POST vocabulary, recipient postal-address storage
  and batch Printed/Posted handling timestamps. Those manual batch markers neither
  book postage nor prove individual service. Digital batch dispatch can also mark
  a batch Posted; it must never be treated as evidence of physical posting.
- `loans/documents/payloads.py` provides an auction-notice PDF projection, but not
  a reviewed Rule 12 catalogue/service package. `services/pawn_auctions.py` checks
  a future scheduled date at initiation and a SENT delivery job before starting;
  it does not enforce the statutory notice interval, postal proof, returned-service
  procedure, authority permissions or publication evidence.
- Borrower email uses Django `send_mail`, independently of the platform SES outbox;
  SMS has no configured provider implementation and WhatsApp needs Workspace/provider
  setup. Code support is not evidence that a channel is enabled or delivered in
  production. This review did not connect to production or send any notices.

Proposed bounded increment: reviewed notice/catalogue templates and recipient/
address snapshots; downloadable print package; staff-entered postal article number,
posting date, receipt and acknowledgement/POD or returned-cover evidence; then a
reviewed legal-service outcome and deadline check. Keep generation, posting,
receipt/return and legally sufficient service distinct. External auctioneer and
authority actions must remain attributed to the responsible party, not manufactured
by a Workspace user or inferred from provider delivery. Ordinary reminders and
WhatsApp/email copies do not replace prescribed service.

India Post lists registration and proof of delivery as Speed Post add-on services:
[official service description](https://www.indiapost.gov.in/mailproducts/premiumservices).
Confirm the current postal product and applicable statutory service treatment during
template acceptance; do not treat unqualified Speed Post tracking as RPAD evidence.
This gap belongs in FW-013 with FW-011 channel integration, before representing
the auction workflow as Tamil Nadu statutory-compliance support. No code change or
implementation approval is implied by this review.

### Form E: daily maintenance and printing by licence/series

**Owner resumption, 19 October:** retain both permanent physical books and the
on-demand current-report shortcut. The owner selected compact A4/A3 reports with
all existing columns, direct download and measured/batched generation for a
10,000-loan series. This bounded increment is implemented locally; see the
[record](../implementation/form-e-compact-20261019.md). Existing physical-book
layouts, source reviews, allocated pages and saved exact PDFs remain unchanged.
The register uses recorded releases, without a collateral-movement ledger;
expressly unconfirmed handover remains disclosed. Broader statutory forms,
Tamil heading review and unrelated acceptance work remain outside this resumption.
Large-report production release remains gated on deployed timeout/memory/concurrency
acceptance: local 10,000-loan runs vary from about 17 to 69 seconds. If representative
reports cannot reliably fit request limits, add background generation using existing
job/artifact patterns before exposing whole-series capacity; do not infer production
speed from the short-row fictional cohort.

**Selected and started, 2026-09-30:** the owner accepted both two facing portrait
A4 pages and one landscape A4 sheet, selectable by the user in the local preview.
Finalised batches now retain their selected layout and exact PDF for reprints.
The workflow, deployed on 30 September, includes source review, permanent full/partial batches and a daily
annotation aid, alongside the read-only register. See
[implementation and remaining steps](../implementation/form-e-pledge-book.md).
JCL C's owner accepted the landscape sample and opened E-1 from 01/01/2026,
starting at page 1; source review precedes its first saved batch. Other branch
physical acceptance/book opening, reviewed Tamil headings and unsupported
historical/renewal reconciliation remain; this is not a complete historical statutory book. The
requirements below remain the delivery contract; the earlier planning-only label
describes their initial discussion.

**Auctioneer handover follow-up, 30 September:** fixed per-licence cohorts and
immutable reviewed versions now support the owner's initial-list → collections/
releases → remaining-list process, with manual print/CSV sharing and explicit
holds/changes. See [the guide](../flows/auctioneer-handover.md) and Status for
rollout. This administrative list is separate from the still-pending prescribed
multi-pledge catalogue and full bilingual statutory suite.

**Expanded at owner request, 2026-09-30; planning only.** Replace duplicate manual
transcription with a continuously maintained pledge register derived from recorded
loan activity, with on-demand ledger-style printing. The owner supplied
`C:\Users\rajes\Downloads\form-e-pledgebook-format.jpeg` as a layout reference.
It shows a facing-page ledger with handwritten customer data; the original image
and personal rows are not copied into repository documentation or sample fixtures.
Use fictional records for future mockups. Its printed interest/term values are not
application defaults or evidence of universally applicable terms.

**Source distinction.** Rule 7 identifies Form E. The supplied official Form E
includes dated payments and later redemption/sale details, alongside the original
pledge information; its note distinguishes those later entries from information
required on the pawning day. Separate series books are an owner-requested product
view, not a legal requirement established by this review. Confirm current amendments,
local-language requirements and acceptance of the proposed printed-book arrangement
before describing it as a substitute for the physical statutory book.

**Proposed user journey:** **Reports → Statutory registers → Pledge book (Form E)**.

1. Select a licence/place of business, all series or a specific series, reporting
   dates, information cutoff and reviewed language option. Preserve full loan
   numbers, leading zeroes and prefixes; an unnamed numeric series remains a real
   selectable series. Offer separate series output while retaining a complete
   all-series licence view and explicit coverage, avoiding omitted or duplicate
   entries when numbers overlap across licences/series.
2. Build entries from actual recorded payouts, including authorised earlier payouts;
   an unfinished draft or approval without payout is not a new pledge entry.
   Show actual business dates separately from when staff recorded events. Later
   payments and closures, including paper-based batch releases, update the linked
   pledge using their evidenced dates. Keep closed loans available in historical
   books; do not derive the register from only the currently active loan list.
3. Preserve evidenced original borrower/address, owner where different, collateral,
   valuation and agreed terms. Later profile or price edits must not silently
   rewrite the original pledge particulars. Map every payment and its date, plus
   release/auction and recipient details, to underlying records. Partial payments,
   interest-only collections, renewals, reversals, corrections and collateral changes
   need explicit source mapping; do not flatten them into a misleading final total.
4. Preview the current register and a **Needs attention** list before printing.
   Identify missing fields, unsupported events and incomplete imported/paper history.
   Existing balances alone cannot recreate every historical payment or establish
   that the original book was maintained on time. Missing evidence must remain
   visible; any preview with gaps must be clearly distinguished from a reviewed
   complete output. Do not invent historical addresses, valuations or transactions.
5. Generate a dated PDF with licence/series scope, book/page references, template
   version and generation actor/time. Keep original generated bytes for exact
   reprints; later corrected/current versions are separate artifacts. Previewing
   consumes no permanent page numbers. Finalising a print batch must be safe to
   retry without duplicate pages or ledger entries. Generating a PDF does not prove
   it was physically printed, signed or filed.

**Owner's simplification, 2026-09-30: handwritten updates after printing.** Print
and file new pledge entries, leaving adequate room for later payments/redemption
details. Staff manually update the original physical entry when those events occur.
Keep the digital register current through the normal payment/release workflows;
handwriting in the book does not replace recording the business event in Rokkad.
For a fictional Monday pledge redeemed on Thursday, staff record its release in
the app and annotate Monday's printed entry. Routine releases need no replacement
Form E page, automated page revision or supersession workflow in the first version.

Provide **New entries not yet included in a print batch** and a simple printable
**Daily payments and releases** list to assist manual updating. Include full loan
number, licence/series, original loan date, available book/page reference and the
relevant payment/date or release/recipient details. Cover partial and interest-only
payments as well as final closures. The activity list is an aid for staff to update
the book, not a substitute for doing so or proof that annotation is complete.
Do not introduce a mandatory per-entry acknowledgement workflow for this first
version. Late entries/corrections must be discoverable by recording date as well
as business date so yesterday's event entered today is not overlooked.

Preserve the original PDF for exact reprints. Clearly distinguish a current digital
report from that original print snapshot; handwritten notes are not present in
the stored PDF. A lost physical book therefore cannot be reproduced with its exact
handwritten annotations from that PDF alone. Review the accepted annotation and
continuation procedure, including space exhaustion and corrections, with the
physical filing arrangement. Automated revised-page handling is deferred unless
operating experience establishes a need.

**Page capacity and ready-to-print queue (owner proposal, 2026-09-30).** Each
approved paper/layout profile should have a default entry capacity, fixed for that
book's pages and chosen after a legibility/handwriting sample print. For illustration,
20 entries per page would show `13 / 20 entries ready`, then `1 full page ready`
at 20, or `2 full pages + 5 entries` at 45. Twenty is an example, not an agreed
default; define whether a page means one sheet or a facing-page spread in the
chosen format. Count loan entries, not collateral rows or later release events.
Long addresses/items must use reviewed additional space or continuations rather
than clipping content or shrinking it to meet the target count. Readiness must
reflect actual layout fit, not just a raw loan count.

Keep the unbatched queue separate for each selected licence/series book, ordered
deterministically by actual loan date and loan number. Offer **Preview next page**,
**Print full pages** and **Print partial page**. A full page is a convenience cue,
never a prerequisite to printing or a reason to defer required daily upkeep: the
supplied Form E note requires initial particulars on the pawning day. Recommend
printing outstanding partial pages during end-of-day work unless another reviewed
same-day maintenance procedure applies; do not assume the digital queue alone
satisfies the physical-book obligation. Show pending entries and their dates.

Finalising a batch freezes its entries, scope, page numbers and PDF. Repeated
requests return that same artifact; later entries start the next page. A partial
page is closed with visibly unused rows and is not silently filled by a later PDF
or fed through the printer again. Separate-page books and an all-series report
must not accidentally assign the same pledge twice within one physical book.
Late-recorded earlier loans appear on the next available page with their true
business dates; do not renumber earlier pages to insert them. Failed/downloaded
but unprinted batches remain available for exact reprint; generation alone does
not establish physical printing or filing. No automatic printer integration or
new mandatory acknowledgement workflow is required for this first version.

**Print layout and scope.** Use the photographed grid/facing-page organisation as
the usability reference, then reconcile it with the prescribed fields. Test A3
landscape and paired A4 output, repeated headers, binding margins, legible Tamil
fonts and long addresses/multiple collateral items. Confirm physical dimensions
with a sample print before fixing pagination. Include quantity and weight units
where appropriate without displacing prescribed content; every dated payment must
remain readable, using referenced continuation pages when necessary. Preserve
required precision and reviewed dd/mm/yyyy/Indian-number formatting. Book opening,
period rollover and treatment of outstanding older pledges need a documented
procedure that preserves references without counting principal twice.

**Suggested delivery sequence, when selected:**

1. Verify the current legal/form sources and map Form E fields to actual models,
   immutable evidence and missing data; approve fictional English/Tamil print samples
   and the physical filing/update procedure.
2. Deliver a read-only current Form E view and on-demand full PDF by licence/series,
   with coverage warnings and reconciliation to loan/payment records.
3. Add preserved print batches, stable page/entry references, full/partial-page
   readiness and the daily activity list for handwritten updates. Pilot the
   print-and-annotate workflow and document
   a simple end-of-day checklist. Retain manual updates in the physical book;
   automated revised pages and paper-register retirement are outside this increment.

Acceptance must include overlapping numeric/prefixed series, unpaid approvals,
multiple items/payments, closed loans, earlier payouts and late batch closures,
reversals/corrections, incomplete imports, long bilingual pages, repeated print
requests, exact reprints versus current reports, room for handwriting, daily-list
coverage of older loans/late entries, and Workspace/licence scope checks. Verify
capacity boundaries, overflow/continuations, end-of-day partial pages, concurrent
finalisation without duplicate assignment, failed-print reprints and stable page
numbers when earlier-dated loans are recorded late.
This extends FW-013 rather than creating a duplicate item or implementing a new
accounting ledger. It does not schedule delivery or change production behaviour.

**Related work:** [document printing](../flows/loan-document-printing.md),
[configurable documents](loans-configurable-documents-plan.md),
[licences and series](../domain/loans-regulatory-setup-and-policy.md).
FW-012 should preserve statutory template versions and issued artifacts in its
future archive inventory. FW-011 messaging does not replace prescribed notice
service. Resume with current-law/Tamil-source verification and the form-to-data
inventory; no forms, filings or production changes are authorised by this capture.

## FW-012: Complete Workspace export and guided restore into a fresh Workspace

**Current review, 24 October:** supported bounded portable graphs, setup and
continuation work are retained in the current system; PC-01 through PC-06 are not
new work to repeat. Universal customer-controlled transfer, unsupported graphs
and representative source/operator acceptance remain separate. Servicing bundle
10 and its correction evidence belong to the merged, not-yet-deployed lifecycle
release. Earlier profile/local-only milestones below retain their dates; consult
the [current release boundary](../implementation/loan-lifecycle-release-preparation-20261023.md)
before choosing another profile change.

**MR-05 compatibility, 12 October:** add a reviewed new business setup profile for
explicit current monitoring valuation choices before claiming their fresh-business
package transfer. Published profiles 1/2 retain their exact schemas; original-method
policies remain compatible, but export is held when a policy contains an explicit
override, rather than silently losing its choice. Ordinary supported loan-file
exchange remains separate. See [MR-05](../implementation/current-monitoring-valuation-mr05.md).

**14 October follow-up:** the owner selected closing that monitoring-choice gap.
Setup/business-package version 3 is now implemented locally, retaining the exact
older contracts and preserving scopes, dates and predecessor links. See the
[follow-up evidence](../implementation/monitoring-portability-followup-20261014.md).
Production rollout, wider business graphs and real transfer acceptance remain
separate. Current monitoring configuration is still an explicit owner decision.

**10 October implementation selection:** the owner accepts the
[PC-01 through PC-06 plan](data-portability-completion-20261010.md).
The capability catalog and browser restoration of existing supported loan files
are implemented locally. Wider source adapters, representative-volume exchange,
configuration/package delivery and continuation acceptance remain ordered work.
PC-03 now adds explicitly reviewed active checkpoints and closed-position register
templates within documented bounds. PC-04 now adds verified operator-assisted
volume/resumable exchange. PC-05 now adds a verified bounded atomic operator
package with setup and customer files, reviewed reconciliation and an immutable
receipt. PC-06 now adds [verified wider graphs and continuation](../implementation/portable-graphs-pc06.md),
retained zero-item and source-only licence/quote adapters. All selected local
slices are verified within their bounds; complete customer-controlled transfer
is not yet accepted. Khata/physical-verification and broader source profiles remain held.
This supersedes the earlier unscheduled status below; production deployment is
not authorized by development alone.

**10 October review:** [current architecture and coverage](../architecture/data-portability-review-20261010.md)
is audited. Existing financial services exceed staff restore coverage; known
portfolios exceed Party and exact native recovery bounds. Whole-package
implementation remains unstarted. The recommended order connects existing
restore services, widens reviewed position adapters, then handles volume and
configuration/media before complete fresh-Workspace acceptance. Earlier coverage
notes below retain their dated checkpoint.

**Current sequencing, 30 September:** included after import confidence and guided
migration in the [portability completion plan](portability-confidence-and-completion.md).
Whole-Workspace design/implementation has not started; first establish existing
export/restore coverage. Earlier unscheduled notes below describe their checkpoint.

**Captured:** 2026-09-26. **Decision owner:** project owner.
**State:** Future work; unscheduled, no implementation approval.

**Owner scenario.** Export a Workspace's data in Excel or another suitable format,
save it to a personal Google Drive, create a new Workspace, import it and continue
operating on the same business data. The owner compared the desired experience to
Tally. The objective is a customer-controlled portable business snapshot, not just
a readable report or an infrastructure PostgreSQL backup.

**Already planned; this is the register entry for that scope.**
[M7: Complete Workspace archive and binary portability](data-portability.md#m7--complete-workspace-archive-and-binary-portability)
already proposes the full archive and media inventory. This entry captures the
explicit end-user restore/continuation acceptance scenario and links that existing
milestone rather than starting a competing archive project. FW-007 remains guided
legacy/paper/Excel migration; transferring Rokkad's own complete snapshot is a
distinct journey sharing the same domain-owned portability foundations.

**Current verified boundary.**

- `party-bundle/1` exports/imports six Party profiles with manifest, schemas,
  checksums, dependency-aware review and atomic combined commit. It declares
  PARTIAL coverage: no Loans, binary files/KYC, Party metadata, role-type definitions,
  Workspace settings/access or other apps. It is bounded to 1,000 rows per profile
  and 5 MiB per profile; it cannot represent arbitrary-size Workspace backups.
- Supported complete-history loans have per-loan JSONL export and staged import
  with explicit borrower/licence/series/product preparation and reconciliation.
  Unsupported histories are rejected, not silently reduced to simpler records.
- Imported opening positions have dedicated bounded export/restore; v2 preserves
  supported payments and allocations. Media bytes and pre-opening transactions
  remain outside that contract. Source actors are provenance, not new local users.
- Historical-only archives and source-specific media migration are separate paths.
  Their existence does not prove a single complete Workspace restore workflow.

**Proposed experience.** Export a **Workspace backup package**, show its capture
time/version, included record/file counts and any exclusions, then download it.
The user may store the downloaded artifact in private storage of their choice.
In a fresh Workspace, **Restore from Rokkad backup** validates compatibility and
integrity, previews mappings/coverage and financial totals, and obtains explicit
confirmation before restoring. After reconciliation and setup checks, the owner
can continue servicing existing loans and issuing correctly numbered new loans.

**Format direction to design.** Reuse the existing versioned JSONL contracts in a
package with manifest, relationships, checksums, necessary configuration and
referenced media/issued-document bytes. Excel/CSV views help inspection/reporting;
a workbook alone must not be advertised as a complete, lossless restore of files,
immutable events, snapshots and relationships. Decide package encryption and key
recovery deliberately, since customer-held archives contain private data. Manual
download/upload is the first candidate; direct Google Drive connection, scheduled
backups, OAuth permissions and retention are separate optional work, not implied
by this storage example. No real data transfer is authorised by this entry.

**Acceptance and boundaries before implementation.**

1. Inventory every applicable entity and file: customers/contacts/addresses/photos,
   native and imported loans, collateral/quantities, drafts/approvals, payments,
   releases/reversals/renewals, interest and policy evidence, custody, historical
   archives, issued documents, licences/series/counters, products, economic settings,
   Rates, ticket layouts and permitted notification history. Publish operationally
   restorable, archive-only and excluded coverage; neither FULL nor ready-to-operate
   may silently omit unsupported data. Widen contracts only through reviewed tests.
2. Capture a consistent business snapshot while handling concurrent writes and media
   changes. Define volume limits/chunking, safe interrupted retries, compatibility
   upgrades and corrupt/missing-file failure. Checksums prove integrity, not source
   authenticity. Fail clearly rather than export a misleading partial backup.
3. Support an empty compatible destination first. Existing/nonempty Workspaces need
   a separate reviewed merge/conflict workflow; no blind overwrite, name-only matching,
   double debt, sequence rewind or duplicate cash/custody events. Map all references
   to new local IDs within the selected Workspace under forced RLS.
4. Restore business configuration and historical evidence without importing login
   sessions, passwords, staff grants, provider secrets, subscription entitlements or
   automatic verification claims. Set up destination ownership/access/integrations
   separately. Preserve actual source actors as evidence and record the restore actor.
5. Verify balances and future interest behaviour, loan states, collateral custody,
   exact issued bytes and numbering continuity against the snapshot. Restoring must
   not charge/disburse cash, resend old notifications or issue replacement originals.
   Historical licence evidence must not silently grant present-day lending authority.
6. Distinguish a recovery snapshot from an operational move. Changes made after export
   are absent; do not let both copies become unnoticed competing books. For a live
   move, agree a final snapshot/handover and which Workspace receives future entries.
   Do not automatically delete, freeze or disable the source during import.
7. Define controlled publication of a fully reconciled restore and recovery from
   interruption. Prove export -> fresh restore -> re-export semantic equality and
   supported subsequent lending/servicing, with permissions, RLS, replay/conflict,
   malformed-package and private-download tests at representative volumes.

**References:** [Party bundle implementation](../../apps/tenant_apps/data_portability/bundles.py),
[complete-history workflow](../flows/loans-history-import.md),
[opening restore reconciliation](../adr/2026-09-12-opening-restore-reconciliation.md),
[opening export v2](../contracts/loan-opening-export-v2.md),
[customer exchange principle](../adr/2026-09-11-customer-data-portability.md).

## FW-011: Platform and Workspace WhatsApp messaging and phone verification

**Latest accepted deployment, 26 October:** source `25709faf` / merge `4b9f2ef5`
is live after all eleven hosted and actual host/recovery/parity/backup checks.
The owner approves setup + trial/paid/ending for the exact existing business cohort
on 27-29 October 09:00-18:00 IST, three total first attempts/day, two/contact and
INR 10/day reserved. JCL's owner saves subscription consent; setup remains true
and service false. No test/backfill/retry or additional outgoing message is created.
See the [actual deployment](../implementation/whatsapp-subscription-release-deployment-20261026.md).
The service-notice command has nine tests/draft PR 29; actual template/host acceptance
and Workspace sender/customer onboarding remain the next work. SMS stays FW-034.
Earlier staged/pending checkpoints below are historical, not current holds.

**Current review, 26 October:** the owner approves the application/receipt release
and the dated existing-Workspace rollout after reviewing PR 25. Image `7719ee8ea815`
is live without migrations, with visible setup feedback and receipt workers 1/2/3.
All 2,200 source files, canonical financial/data parity, actual hardened sender
validation, pre/post backups and active configuration recovery pass. The installed
setup-only window is **27-29 October, 09:00-18:00 IST**, naming JCL/JSK/Lakshmi,
three cohort first attempts/day, two/contact and INR 10/day. First check is
27 October 09:00 IST. JCL's Delivery 3 remains Read and is not repeated; its prior
reservation/attempts remain immutable. No new message is created by deployment.
JSK still needs its Workspace setup choice; Lakshmi's own canonical owner needs
pairing/consent. Owners confirm fresh requests during the window; test Workspaces,
replay, automatic retries and extensions remain excluded. The code was accepted
with 250 WhatsApp tests and six offline browser states; real delivery/read for the
new owner requests and separate subscription wiring/approval remain future work.
See the [actual deployment](../implementation/whatsapp-owner-release-deployment-20261026.md)
and [approved rollout](whatsapp-existing-workspaces-rollout-20261026.md).

**Phone-verification implementation, 26 October:** the owner accepts collecting
business numbers without blocking ordinary setup, separate personal account
checks, customer SMS/WhatsApp proof and independent consent. The
[local candidate](../implementation/phone-verification-20261026.md) implements
these flows with live flags off. No SMS provider account is available; provider
registration, actual Workspace sender acceptance and production release remain
pending. FW-033 login stays deferred. Existing platform-owner rollout is unchanged.

**Earlier phone-verification investigation, 26 October:** the owner requests assessment
of the business number collected at Workspace creation, personal owner/admin
numbers and customer contact numbers. The
[investigation](phone-number-verification-20261026.md) recommends distinct control
proof, sender authorization/readiness and recipient consent, with no legal-SIM
ownership claim from an OTP. Current Company creation has no phone field; owner
pairing exists, while staff/customer challenges and scalable sender onboarding
remain proposed. Optional account login is separately shelved as FW-033. No
provider, verification send, customer messaging or schema implementation is selected
by this research; the existing dated setup rollout is unchanged.

**Historical review, 25 October:** JCL's actual delivery/read, owner-opened setup
link and authenticated STOP pilot pass. Genuine re-enrollment restores only
setup opt-in; encrypted journal/latest-receipt custody is sequence 4. The next
pairing/first-attempt queue candidate is tested and staged, with the owner's
explicit **Keep everything staged** decision. No deployment, token installation,
timer/intake or send is authorized; the proposed 26 October window must not
auto-start. See the [completed pilot](whatsapp-launch-completion-20261024.md) and
[held rollout](../implementation/whatsapp-setup-rollout-20261025.md). Earlier
failed attempts/consumed allowances are retained, not reset.

**Historical review, 24 October:** receive-only privacy/recovery and attended
journal custody are delivered. The one approved JCL attempt failed with Meta
131042 on 22 October; its attempt remains consumed. The read-only runtime check
confirms inbound enabled and intent creation/dispatch off. Provider billing/
eligibility must be resolved before a newly approved dated/source-bound pilot.
Actual delivery/read/STOP remains unaccepted; no broad send or retry is authorized.
See the [actual pilot outcome](../implementation/whatsapp-jcl-live-pilot-20261022.md).
The older local/uncommitted and custody-pending checkpoints below are superseded.

**21 October status review:** separate local privacy/removal/recovery work and
isolated replay are verified, and the owner accepted encrypted online plus sealed
handwritten key-copy custody. Production decision-journal/latest-checkpoint
publication and recovery remain separate. The JCL pilot's template and planning
limits/retention direction are agreed, but no date/send/policy activation is
authorized by this review. The relevant root work is still uncommitted; preserve
it separately rather than treating this register update as an integration or
provider acceptance. Production stays receive-only. Earlier PW checkpoints below
retain their own source/test/acceptance boundaries.

**Captured:** 2026-09-26. **Decision owner:** project owner.
**State:** Product direction and delivery order accepted on 2026-10-14; phase-one
design subsequently requested and completed. PW-01 implementation was then
authorised and verified locally; PW-02 source intents are also verified after explicit instruction; PW-03 transport/status is also verified after continuation; PW-04 controls are also verified after continuation; PW-05 local tools are verified while live acceptance remains pending. The owner accepted the recommended
three audience/use-case groups and phased delivery order. This acceptance records
product scope; account connections, provider submissions, test messages and live
automation are separate execution steps.

**Problem and intended value.** The owner wants WhatsApp to become a useful product
differentiator: platform operators communicate operational/subscription events to
Workspace owners, while each lending business communicates with its borrowers
through its own business number. Phone verification is a related need. The overall
onboarding, workflows and UI are not yet defined. Validate customer value and
permitted uses before publishing the capability as an available USP.

**Phase-one design (2026-10-14).** The owner instructed the agent to proceed
with the stated design step. The [completed design](platform-owner-whatsapp-phase1-20261014.md)
defines optional owner enrollment/consent, setup/trial/paid confirmations, one
trial-ending reminder, reviewed service announcements and PW-01 through PW-05.
The [accepted ADR](../adr/2026-10-14-platform-whatsapp-delivery-boundary.md)
keeps platform WhatsApp delivery separate from SES mail and Workspace borrower
Notify. Support initially hands off to existing monitored channels; the shared
inbox remains phase three. No runtime/provider change or message send occurred.

**PW-01 implementation (2026-10-14).** The owner authorised the stated next
slice. [Local implementation/evidence](../implementation/platform-whatsapp-enrollment-pw01.md)
covers optional enrollment/consent, forced-RLS Workspace preferences/history,
signed inbound pairing/STOP and drafts with sending unavailable. All 102 distinct
regressions and six desktop/phone states pass; task databases are removed.
No provider setup, real delivery or review/production migration occurred.
PW-02 was subsequently authorised and verified locally.

**PW-02 implementation (2026-10-14).** The owner explicitly requested this slice.
[Source intents and verification](../implementation/platform-whatsapp-source-intents-pw02.md)
cover immutable forced-RLS setup/trial/paid previews in source transactions, signed
setup review, source/consent rechecks and independent existing email. All 313
distinct selected cases, populated PW-01 upgrade preservation and ten desktop/phone
states pass. Both task databases are removed; no provider send or deployment.
PW-03 was subsequently authorised and verified locally.

**PW-03 implementation (2026-10-14).** The continuation instruction authorised
[Cloud transport/status work](../implementation/platform-whatsapp-transport-pw03.md).
Durable restricted-role claims, minimal authenticated global receipts, scoped immutable
correlations and conservative unknown/retry rules pass 360 distinct regressions.
Populated source preservation and eight phone/desktop states pass. Both task databases
are removed. Native captures cannot become live; no flags bypass PW-04's missing
cohort/count/spend controls. No real message, provider setup or deployment occurred.
PW-04 was subsequently authorised and verified locally.

**PW-04 implementation (2026-10-14).** Continuation authorised
[current reminders, reviewed notices and caps](../implementation/platform-whatsapp-controls-pw04.md).
Four new directly owned/forced-RLS models retain reminder/target/reservation/cost
evidence; global publication and aggregates stay separate. Signed reviews bind
exact recipients; broadcast jobs use successive explicit scopes. Immutable atomic
reservations enforce named pilot/quiet/count/spend limits, with uncertain pricing
held. All 399 distinct selected cases, PW-03 populated preservation/blocked
PW-04 downgrade and eight desktop/phone states pass; task DBs are removed.
Creation/sending flags default off; old captures never promote. No provider setup,
actual send, shared migration or deployment. PW-05 diagnostics and a specifically
consented bounded pilot follow operational release review.

**PW-05 local tools (2026-10-14).** Owner/platform diagnostics, independent invoice
channel status, signed reviewed retries/reconciliation and masked preflight are
[verified locally](../implementation/platform-whatsapp-pilot-pw05.md). All 424
distinct selected cases, twelve desktop/phone states and populated source/email/
message preservation pass; exact task DBs are removed. No new schema is added.
Deployed JCL canonical owner matches the supplied account in a restricted read-only
check. The owner monitors support@rokkad.com. Production lacks app/tables and sender/
template setup is still needed. [Concrete handoff](platform-whatsapp-sender-setup-20261014.md)
precedes compatible deployment and real consented acceptance. Pricing uncertainty
remains held; no hold correction, billed-cost or retention automation is implemented.
No real send, provider registration, shared migration or deployment occurred.

**Accepted use-case groups (2026-10-14).**

| Audience | Accepted product direction | Intended benefit |
| --- | --- | --- |
| Platform administrators | Owner onboarding/support, subscription confirmations and service announcements; designated operator alerts and messaging health/spend visibility | Faster onboarding/support and operational response |
| Workspace owners | Eligible transaction receipts, requested documents and collateral pickup coordination; staff inbox, owner summaries, internal risk/task alerts and contact verification | Less repetitive communication and better oversight |
| Workspace customers | Convenient receipt/statement requests, confirmed pickup arrangements, human support and supported language/preferences | Easier access to records and clearer service |

These are three beneficiary groups, not three shared sender identities. Preserve
the two existing sender/audience scopes below: Rokkad to owners/operators, and each
authorised Workspace business to its own customers. Detailed ownership for internal
owner alerts remains to be designed.

**Accepted delivery order (2026-10-14).**

1. Platform-to-owner communication: onboarding, subscription confirmations, support
   and important service updates.
2. Small Workspace pilot: requested documents, transaction receipts and pickup
   coordination, after pawn-lending and individual use-case eligibility confirmation.
3. Two-way service: authorised staff inbox, customer preferences, contact verification
   and secure self-service document access.
4. Selective automation: owner summaries and internal exception alerts, with frequency
   and spending limits.

Prepare the first phase by mapping events, sender/recipient ownership, consent,
approved template needs, reply handling, access and spending controls. Reuse the
existing integration-acceptance dependency for the Workspace pilot. Do not publish
a capability as available before its actual provider/recipient acceptance.

Borrower messaging remains conditional on policy eligibility; approved templates
alone are not an exemption. Automated overdue demands, recovery campaigns and
auction threats are outside the initial scope. Read receipts are not statutory
service. Customer replies or payment screenshots must not establish repayment,
release collateral or change loan state; canonical source workflows retain authority.
Contact verification proves access to the account at that time, not legal identity.
Measure staff time saved, resolved requests, delivery success, opt-outs and cost per
useful interaction.

**Two distinct sender/audience scopes to design.**

| Scope | Intended sender and audience | Candidate messages, subject to eligibility |
| --- | --- | --- |
| Platform operations | Rokkad business identity to Workspace owners/designated billing or operational contacts | Subscription/trial status, invoice/payment confirmation, service/access changes and account-related verification codes |
| Workspace operations | Workspace's authorised business identity/number to its customers/borrowers | Requested loan-state updates, transaction receipts, approved service notifications and customer contact-verification codes |

The platform sender must not become a fallback for Workspace borrower traffic.
Define the global control-plane ownership and authorization separately; do not put
platform billing alerts in an arbitrary customer's Workspace to reuse the sender.
Specify who can connect/disconnect a number, approve templates, send/retry messages,
inspect recipient data and spend the messaging budget. Handle multiple branches
under one legal business explicitly rather than assuming unrestricted number reuse.

**Existing foundation and overlap.** A dedicated register entry for this combined
product need was absent, but
[Workspace WhatsApp Cloud integration acceptance](workspace-whatsapp-cloud-integration-acceptance.md)
already covers a narrower future test-and-readiness workflow. Preserve that plan
as a delivery dependency, not duplicate it. Current Notify v2 code includes a
Workspace-specific Cloud integration, encrypted secrets, setup route, template
delivery jobs, authenticated/replay-safe status receipts and readiness checks.
These do not prove live production delivery or a complete onboarding/OTP product.
The accepted provider remains Meta Cloud API only; provider changes require a
separate decision. Use current shared-schema/RLS contracts; older WhatsApp documents
contain historical tenant-schema and retired-app descriptions.

**Discovery and proposed workflow.**

1. Map allowed event/audience pairs and sender ownership, including actual lender
   use-case eligibility. Separate service notifications, authentication and marketing;
   do not assume calling something transactional makes it eligible.
2. Design **Connect WhatsApp** for each authorised business, number ownership checks,
   template/language setup, explicit recipient consent and a controlled delivery test.
   Evaluate Meta's supported onboarding and Business App coexistence/migration rules
   before promising that an existing shop number can stay unchanged. Do not automate
   personal WhatsApp sessions or introduce an unofficial browser-bot integration.
3. Define opt-in evidence, preference/category controls, opt-out processing and
   recipient selection. Existing/imported phone numbers are not messaging permission.
   Clarify how replies reach staff; decide whether a shared inbox is a later increment.
4. Let authorised users preview eligible messages, choose manual versus selected
   event-triggered delivery, and see queued/accepted/delivered/read/failed evidence.
   Add safe retries, event deduplication, quiet hours for routine alerts, throttling,
   spend limits, diagnostics and an explicit alternative when delivery is unavailable.
   A read receipt is not borrower agreement or statutory notice acceptance.
5. Treat contact verification as its own challenge flow: short-lived, one-use code,
   attempt/resend limits, authenticated binding to the intended contact and purpose,
   and no OTP logging. Successful code entry evidences access to that WhatsApp account
   at that time; it does not prove legal identity, SIM ownership or Aadhaar verification.
   Define reassessment when the number changes and a supported alternative channel.
   SMS currently has no delivery provider; do not promise automatic SMS fallback.
6. Define who pays Meta charges, any Rokkad markup/allowance and recipient-market/
   category pricing. Establish per-Workspace accounting of usage without changing
   loan accounting. Review the UI, staff guide and a consented pilot before rollout.

**Current policy checkpoint (2026-09-26).** WhatsApp requires recipient opt-in,
respect for opt-outs and approved templates for business-initiated messages;
free-form replies have a 24-hour customer-service window. Its prohibited-use list
includes debt collection and certain lending categories. Resolve eligibility for
pawn lending and each reminder/recovery use case with Meta before enabling them;
template approval alone is not a policy exemption. Do not disguise collections
as another message category. [WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/)
WhatsApp supports authentication messages carrying one-time codes, but Rokkad still
needs its own challenge-validation workflow.
[Official authentication overview](https://whatsappbusiness.com/products/conversation-categories/authentication/)

**Acceptance boundaries.** Source applications own business intent and committed
facts; Notify owns delivery. A failed or duplicate message must never disburse,
release, alter a subscription or otherwise decide business state. Keep Workspace
data/credentials isolated under existing RLS and authorization; authenticate and
bind callbacks before processing. Minimise sensitive loan data in messages and use
authorised document access rather than public media links. Verify opt-out enforcement,
sender isolation, stale/replayed events, OTP abuse, provider outages, cost controls
and genuine callback reconciliation. No mass messaging or automatic borrower contact
starts from this backlog entry.

**Related work:** [Notify domain](../domain/notifications.md),
[Cloud API-only decision](../adr/2026-08-14-whatsapp-cloud-api-only.md),
[Workspace integration ownership](../adr/2026-08-13-workspace-owned-whatsapp-cloud-integrations.md),
[current control-plane contracts](../architecture/control-plane-contracts.md).
FW-010 owns the platform-admin operating experience. FW-009 remains separately
shelved; phone verification does not resume Aadhaar work. Before implementation,
recheck current Meta requirements, supported API versions and pricing.

## FW-010: Platform administrator role, operational workflows and UI

**Captured:** 2026-09-26. **Decision owner:** project owner.
**State:** Console and guided suspend/restore increments approved on 2026-09-29; broader work remains. See Status for current release evidence.
The approved scope is a mainly read-only console: overview, searchable Workspace
directory, current access explanation, onboarding/invitation evidence, navigation
to existing management workflows and an operator guide. Implementation reuses
current superuser/global-context authorization and canonical access policy.
See the [console guide](../flows/platform-console.md) and current Status for release
evidence. The next approved increment adds reasoned suspend/restore confirmation,
canonical access preview, stale/replay protection and lifecycle history using the
existing service. It does not extend subscriptions or change billing evidence.
Broader delegation, ownership recovery, impersonation and deletion remain outside
these increments; the original discovery scope below is not all completed.

**Problem.** The owner reports that the platform administrator's role, day-to-day
operating workflows and UI are not yet clearly defined/implemented as a coherent
experience. Define who operates the SaaS, what they may do, and where/how they
perform those tasks without confusing platform administration with a customer's
Workspace Owner/Admin role.

**Existing foundation, not a blank slate.** No dedicated entry for this overall
problem existed in this register. There is already a superuser-only platform
override policy, explicit Workspace selection and audited access, control-plane
services for ownership/lifecycle/authorization, and dated administrator subscription
access decisions. The existing global/Workspace UI contracts also remain relevant.
These foundations do not by themselves establish a complete operator console or
operational handbook. Inventory actual screens, permissions, services and tests
before classifying individual capabilities as missing.

**Discovery and proposed scope.**

- Define platform responsibilities and the role/action matrix: platform owner,
  support, billing and operations are candidate responsibilities to evaluate, not
  approved new roles. Decide whether any non-superuser delegation is actually needed.
- Map common operational journeys: locate a Workspace, inspect setup/access issues,
  assist onboarding and ownership recovery, review subscriptions/entitlements,
  grant or end dated access extensions, and deliberately suspend/restore service.
  Identify which actions already exist and which need design or implementation.
- Define authorized support entry into a specific Workspace, visible acting identity
  and target, reasons/audit history, and a clear exit. Do not assume silent user
  impersonation or unrestricted borrower-data access is required.
- Design a discoverable platform console with navigation, Workspace search, status
  summaries, actionable queues, operation detail/history and clear confirmations
  for consequential actions. Decide which exceptional tasks remain in Django admin
  or operator commands; reuse existing services instead of duplicate business logic.
- Document operating procedures, escalation/recovery paths and staff guidance.
  Review mockups and end-to-end operator scenarios before implementing increments.

**Boundaries and acceptance.** Preserve canonical authorization, explicit Workspace
context, forced RLS and audited actor/target/reason. Global metadata access must not
silently imply access to tenant business data. Keep suspension separate from billing
expiry/extensions, and distinguish the operator from the customer being assisted.
No automatic superuser grants, new role system, impersonation or deletion workflows
are authorised by this entry. The focused console release is approved separately
above. Before delivery, validate
permission boundaries, denied actions, lifecycle effects and audit evidence as well
as desktop/mobile navigation and discoverability. Broader access changes need an ADR.

**References and related work:**

- [Control-plane contracts](../architecture/control-plane-contracts.md) are the current normative boundaries.
- [Platform override policy](../adr/platform-admin-override-policy.md) supplies the role-policy foundation; read historical implementation wording alongside current contracts.
- [Global and Workspace UI contracts](../implementation/control-plane-phase6-url-ui.md).
- [Subscription access continuity](../adr/2026-09-24-subscription-access-continuity.md); FW-008 remains the separate servicing-only restriction idea.
- FW-002 remains payment-provider acceptance, and FW-007 remains customer migration onboarding; this entry does not automatically resume either.

## FW-009: Consent-based borrower identity verification / Aadhaar-assisted onboarding

**25 October continuation:** the owner confirms successful end-to-end DigiLocker
self-testing and requests proceeding. Address plus minimal consent/source/audit
evidence is explicitly approved; do not retain Aadhaar image, XML or full number.
The self-test now supports a separate retention-consent review/save step, creating
an unverified, non-default KYC address with no HOME/name/phone changes. Production
remains disabled; provider terms, production consent/retention and durable remote
dispatch remain separate. See the [review/save decision](../adr/2026-10-25-sandbox-reviewed-address-save.md).

**24 October continuation:** following the earlier register-only reconciliation,
the owner resumes integration and the Rokkad reply inbox is read. Surepass's
22 October sandbox approval covers DigiLocker Via Link and Prefill by Mobile.
Proceed first with the consented DigiLocker investigation; production eligibility
and proposal acceptance remain unresolved. Owner sign-in subsequently resolves
documentation access; a no-PII console session initializes successfully. The connected
Party sandbox preview and RLS-protected session metadata now pass 27 focused tests.
No customer field or verification flag is changed. Live identity retrieval awaits
documented test fixtures; enablement defaults off. See the
[sandbox integration record](surepass-identity-sandbox.md).

**Captured:** 2026-09-26. **Decision owner:** project owner.
**State:** successful real-account self-test reported on 2026-10-25; connected
optional address review/save rehearsal implemented. Production customer collection,
consent/evidence lifecycle and production enablement remain pending.

**Historical checkpoint (2026-09-30), following the 26 September deferral.** The owner accepted
optional staff guidance with identity evidence/name-address prefilling and separate
optional phone verification, then requested comparison with Surepass and proceeding
with enquiries. J Champalal Pawn Brokers (JCL) is the proposed pilot; replies go to
support@rokkad.com. Digio and Surepass are leading evaluation candidates, with
Cashfree as the hosted DigiLocker comparison. No provider is selected. Public
capabilities were rechecked; exact lender eligibility, legal structure, hosting and
all-in prices remain unresolved. The [review](borrower-identity-feasibility.md)
contains the comparison and exact enquiry. Following an initial automatic approval
rejection, the owner explicitly approved the payload and all three recipients.
Separate enquiries were sent from admin@rokkad.com at 15:15-15:17 IST on 30 September,
requesting replies at support@rokkad.com; Gmail Sent verification passed.
Provider delivery, eligibility answers and quotes remain unconfirmed.

**Owner agreement (2026-09-26).** The owner agreed with the feasibility-first
recommendation and the potential product promise: **"Verify customer identity and
reduce manual entry."** The next step is a small feasibility review of permitted
lender/platform arrangements, customer effort and costs, followed by a recommendation
for the simplest consent-based workflow. This agreement establishes product direction;
integration selection and delivery remain pending. Market it as an available capability
only after implementation and validation.

**Review outcome (2026-09-26).** The owner authorized the review; see the
[feasibility recommendation](borrower-identity-feasibility.md). First investigate
registered-lender app credential sharing, with a provider-hosted DigiLocker route
as an alternative. Legal-entity/hosting eligibility and an all-in quote remain
unconfirmed. The review includes public sources, repository gaps, an unsent enquiry
and pilot gates. No provider selection, external contact or production integration
has occurred.

**Problem and intended value.** The owner wants greater confidence in borrower
identity, less manual entry, and essential official details such as name and address
to populate customer records with consent. He sees this as a potential SaaS selling
point. Validate that value with lenders and customers; do not promise fraud prevention,
creditworthiness, collateral ownership or complete regulatory KYC compliance from
an identity check alone.

**Existing foundation.** Party already has Workspace-owned identifiers (including
an Aadhaar type), documents, verification flags/timestamps, multiple addresses and
contacts, and a photo gallery/default photo. These are record-management foundations;
a saved identifier or verification flag is not proof of UIDAI verification. Review
`PartyIdentifier.value`, masking, hashes, metadata, exports and existing permissions
before accepting any new Aadhaar data. Reuse Party rather than create a parallel
customer registry.

**Proposed experience, subject to feasibility.**

1. Staff selects **Verify customer** while creating or updating a customer; explain
   what is requested, why, and what will be retained. Offer an alternative identity
   review route for customers unable or unwilling to use Aadhaar.
2. Customer consents and shares a supported credential, or completes an approved
   provider flow. Validate its authenticity and separately establish that it belongs
   to the person presenting it; a signed document alone does not establish presence.
3. Show the shared name/address and permitted photo alongside existing details.
   Staff resolves differences and possible same-Workspace duplicate customers before
   saving. Never silently replace current contact/address information.
4. Collect the usable contact number separately and, if selected for delivery, verify
   possession through a separate contact-verification step. Distinguish official
   credential address from current residence and phone possession from identity proof.
5. Save only approved necessary fields plus method, result, consent/evidence reference,
   time and actual authorized actor. Show precise labels for source-verified details,
   staff-reviewed evidence, pending/failed checks and later changes to verified fields.

**Routes to investigate, not selected architecture.** UIDAI documents digitally signed
offline XML containing identity details; its mobile/email fields are hashes, not
plain contact details that Rokkad can fetch. UIDAI also documents selective credential
sharing through the Aadhaar app. Compare app sharing, Secure QR and offline XML with
an authorised online e-KYC arrangement, including KUA/Sub-KUA eligibility. An arbitrary
Aadhaar-number lookup or purchase of a generic API is not sufficient authorisation.

**First discovery gate.** Establish the legal and operational roles of Rokkad and each
lender. UIDAI's current OVSE FAQ says offline verification cannot be performed on
behalf of another entity. Resolve the permitted SaaS processing/registration model
with UIDAI or qualified advice before assuming one Rokkad registration covers all
workspaces. For online e-KYC, verify provider authority, lender onboarding and onward
sharing restrictions. Compare costs, user effort, supported devices and failure paths
only within an eligible arrangement. Recheck current rules before implementation.

**Proposed retention and isolation boundaries.** Minimise collection and define lawful
retention/deletion and consent handling first. Do not add storage of full Aadhaar
numbers, biometrics, OTPs, share codes or raw credentials by default; transient
processing must not leak into logs, analytics, backups or public media. Retain only
permitted, necessary evidence/references under an explicit policy. Any new records
must follow existing Workspace ownership, forced RLS, private-media and audit rules.
No cross-Workspace identity search or platform-wide borrower registry is authorised
by this idea. Do not treat last-four digits as a unique customer identifier.

**Before delivery.** Define evidence states and presenter matching, field-level
provenance, retention, authorization and a non-Aadhaar/manual route. Test tampered
credentials, mismatches, duplicate customers, retries, unavailable providers/devices,
consent handling and tenant isolation. Use synthetic/provider test identities for
evaluation. Publish only the exact capability actually delivered.

**Official discovery references checked 2026-09-26:**

- [UIDAI offline e-KYC details and signature verification](https://www.uidai.gov.in/en/about-uidai/307-english-uk/faqs/aadhaar-online-services/aadhaar-paperless-offline-e-kyc.html).
- [UIDAI Aadhaar app and selective sharing FAQs](https://www.uidai.gov.in/en/faq).
- [UIDAI OVSE registration and entity restrictions](https://uidai.gov.in/hi/ovse).
- [UIDAI Authentication and Offline Verification Regulations, consolidated December 2025](https://uidai.gov.in/images/The_Aadhaar_Authentication_and_Offline_Verifications_Regulations_2021-_Clean_copy-30122025.pdf).

## FW-008: Servicing-only subscription restriction

**Captured:** 2026-09-24. **State:** Deferred; unscheduled.

The approved pre-cutover increment provides normal grace, read-only access and
dated administrator decisions. A later stage could allow repayments, collateral
release and the documents needed to service existing loans while blocking new
lending. Define exact allowed actions, reversals, renewals, backdated operations,
document issuance, notification delivery and import/operator behavior first.
Do not equate this with GET versus POST, loosen lifecycle/RLS, or accidentally allow
new financial exposure. Add action-level tests and an explicit customer/admin
explanation before enabling it. Razorpay provider acceptance remains FW-002 and is
required before real paid onboarding. See the
[continuity decision](../adr/2026-09-24-subscription-access-continuity.md).

## FW-007: Guided customer-facing legacy migration

**10 October implementation selection:** supported loan-file restore now has a
unified browser entry and capability guidance under PC-01/02. The existing
outstanding-register template remains bounded. PC-03 now offers versioned
essential-position adapters for reduced-principal checkpoints and closed loans,
reusing the existing financial commands. No vendor mapping or new interest
calculation is inferred from this interface work. See the
[selected plan](data-portability-completion-20261010.md).

**10 October coverage update:** supported ordinary paper servicing and source/staff
acceptance have proceeded through the production releases. The
[fresh review](../architecture/data-portability-review-20261010.md) records the
remaining staff restore, reduced-principal register and broader source-profile
gaps. The 3 October local/pending notes below are historical checkpoints.

**3 October checkpoint:** independent paper loan entry, dated total-only receipts,
supported corrections/renewals/closure, transaction review, native recovery and
recorded-origin auction are implemented locally. Remaining additional actual paper
profiles need representative source evidence and a separate selection; do not infer
new rules from unexplained totals. Real-book and rollout acceptance remain pending.
The owner requested a combined repository commit with Khata; use the
[joint release guide](../flows/khata-and-paper-first-release.md).

**Combined recovery finding, 3 October:** the local combined candidate passes
physical full recovery and both native formats. Logical `pg_dump`/`pg_restore`
deparses two ordinary CHECK cast expressions differently, so its exact native
guard check correctly refuses the destination. A separately selected improvement
may investigate a safe stable representation with adversarial guard tests; do not
relax fingerprint validation or start that code change implicitly. Until then,
select/rehearse a matching recovery method for rollout. Evidence is in the
[combined candidate record](../implementation/joint-loan-candidate-20261003.md).

**2 October selected direction:** manual paper entry is now selected as an extension
of the ordinary Loans workflow, including mixed later payments, renewals and
closures, total-only receipts and conditional admission of reconciled archive
history. See the [accepted design](../flows/unified-loan-recording.md) and
[delivery plan](unified-loan-recording.md). This supersedes the unscheduled status
below for that slice. Implementation is authorized and begins with
[dated paper receipts on existing opening loans](../implementation/unified-loan-recording.md);
broader history admission remains pending. Generic migration and restoration
scope is not implicitly selected.

**30 September increment:** [Guided outstanding-register import](../flows/guided-outstanding-register-import.md) now provides a template, XLSX/CSV upload, explicit existing/new customer matching, licence/series/handover setup, loan/item/totals preview, grouped exceptions, atomic confirmation and durable results. This first adapter supports unchanged-principal, upfront-first-month, original-anniversary bullet loans only. It reuses the existing opening engine. Broader rules, arbitrary vendor/sheet mappings, manual paper entry, address/media preparation and full Workspace restoration remain separate work. The older scope below remains the broader target; see Status for release evidence.

**Selected audit-first, 30 September:** the owner wants to establish that the
current legacy import is sound before further statutory features, then make
portability robust and easy to use. The
[active plan](portability-confidence-and-completion.md) supersedes the earlier
unscheduled state below. Begin with read-only source/destination reconciliation;
do not start a generic wizard or re-import the live database first.

**Audit delivered, 30 September:** the [confidence report](../implementation/import-confidence-audit-20260930.md)
reconciles the frozen financial/archive cohorts and media evidence. The bounded
repair queue is now delivered: JCL numeric continuation, 6,411 quantities, retained
source-reader facts and future Party-change attribution. Eight older changes stay
preserved with incomplete attribution. No re-import or statutory attestation was
performed. The first guided customer register profile has subsequently shipped;
see the increment above for its supported scope.

Reconfirmed on 2026-09-25 in the [loan journey reference](../flows/loan-journey.md#7-imported-history-and-deliberate-digitization)
and in-app staff guide. Manual old-paper admission and broader Excel mappings
remain future work; the first bounded guided register profile was added on
30 September. The product story must distinguish that scope from universal import.

**Captured:** 2026-09-24. **Last reviewed:** 2026-09-25. **Decision owner:** project owner.
**State:** Future work; unscheduled. **Implementation approval:** not granted by
this entry. The owner explicitly requested that this gap be retained in the backlog.

**Problem.** Customers should be able to bring supported legacy data and complete
a guided migration without writing canonical JSONL, invoking server commands or
depending on an operator for every source mapping and reconciliation decision.
Existing portability is not a universal upload-any-spreadsheet-or-database importer.

**Existing foundation to reuse.** Party CSV/XLSX/JSONL mapping, previews, identity
checks, reusable presets and bundle commits; complete-history loan admission;
reviewed opening balances; historical-only archives; source-specific PostgreSQL
dump preparation; and the separate media migration pipeline. The hosted Linode
rehearsal used these capabilities plus operator preparation, not a generic customer
migration wizard. Preserve existing financial services and evidence contracts.

**Proposed user journey.**

The owner's two onboarding scenarios are explicit acceptance examples:

- **Start fresh digitally:** use a new series under an existing verified licence
  for new customers/loans; earlier paper loans remain outside Rokkad. No legacy
  import is required. Reporting covers only recorded loans, not the whole physical
  business portfolio.
- **New lending plus gradual paper migration:** continue normal lending while
  bringing earlier physical loans into the same Workspace, either by manual entry
  or Excel. Both proposed input paths must use the same historical admission and
  reconciliation services. A guided manual legacy-entry screen and generic loan
  spreadsheet preparation are future work, not the ordinary new-disbursal form.

For the second scenario, propose an **Add existing loan** entry point with manual
and spreadsheet options. Support explicit matching to borrowers already created
during new lending; the current import identity foundation does not itself provide
a customer-facing existing-Party binding editor. Preserve old licence/series/loan
references and protect the new live number range. Classify evidence as complete
supported history, a reviewed outstanding opening, or archive-only closed history;
active status alone does not select opening mode. Each admitted loan/batch needs an
explicit financial handover date and reconciliation so a payment is recorded once,
old interest is not charged twice, and original loan age is not reset. Different
loans may be prepared in later batches while new lending continues. Current opening
servicing requires dates strictly after the opening date; the proposed journey must
explain this boundary or separately review an extension. Show migration coverage
so partial digitisation is never presented as the complete business portfolio.

1. Choose a supported source format/template or adapter, see its coverage and limits,
   and upload source data into private Workspace staging.
2. Map columns and source identities; resolve borrower matches and duplicates;
   map destination licences, series, numbering and products through guided forms.
3. Classify each loan as supported complete history, a reconciled active opening,
   historical-only evidence, or blocked/unsupported. Explain the reason in ordinary
   business language; never infer eligibility from active/closed status alone.
4. Guide missing-evidence decisions and reconcile principal, interest, fees, original
   dates, continuation rules, collateral/custody and supported media references.
   Show source-to-destination totals and every unresolved exception before approval.
5. Preview without creating operational financial records, obtain explicit approval,
   and import through existing atomic, idempotent services. Show progress, safe retry,
   retained audit/source evidence, result links and post-import reconciliation.

**Acceptance boundary.** Start with an explicitly selected source/template and a
representative customer completing the flow without hand-written JSON or CLI work.
Test permissions, Workspace isolation, conflicting/repeated identities, changed
source files, missing versus zero values, partial failures, retry and reconciliation.
Show unsupported data/attachments honestly. Never execute an uploaded SQL dump
against the application database, invent historical transactions, overwrite posted
evidence, silently merge borrowers, or recycle reserved numbers.

**Open decisions / first step when resumed.** Inventory current adapters and import
screens, select the first supported customer source and batch sizes, and design a
single end-to-end journey using representative data. Define media coverage, operator
handoff cases and cancellation/resume behavior before selecting an active delivery
slice. This backlog item does not by itself become a production-cutover blocker or
promise arbitrary-source self-service migration.

**References:** [Party workflow](../flows/party-master-portability.md),
[loan setup preparation](../flows/loans-import-preparation.md),
[complete-history import](../flows/loans-history-import.md),
[prepared legacy openings](../flows/legacy-opening-import.md),
[portability follow-up](loans-portability-audit-followup.md).

## FW-001: Optional owner-configurable license scope

**Captured / last reviewed:** 2026-09-09. **Decision owner:** project owner.
**Priority/date:** unscheduled. **Implementation approval:** not granted.

**Problem and possible benefit.** A business with multiple licenses may want some
staff to work with only part of its loan portfolio while sharing borrower profiles.
This should be an optional business choice, not a restriction imposed on every owner.

**Where we left it.** Workspace remains the SaaS tenant, with PostgreSQL forced RLS,
membership and action permissions. Loan access is currently organization-wide subject
to those permissions. The role, private-media application and onboarding improvements
are published in checkpoint `4d15477`; they did not implement license scoping.
Production media verification remains a separate acceptance gate.

**Preserve these decisions.**

- Keep organizations/Workspaces as tenants and licenses inside them.
- Any license scope must be optional and configurable by the owner, with an
  organization-wide mode retained.
- Borrower profiles remain shared across the organization subject to view permissions.
- “All loans under assigned licenses” was one proposed mode, not an accepted universal
  rule. Do not infer creator-only or personally assigned loan access.
- License and branch are not automatically the same concept.
- A fresh design review and explicit owner approval are required before implementation.

**Open decisions for the next discussion.** Choose the supported scope modes; define
unassigned staff, new/expired licenses, owner access, and switching restrictions on
or off. Decide what financial information a shared borrower profile exposes. Review
existing-member migration, audit, in-flight work and background jobs. Determine whether
intra-Workspace database enforcement is needed in addition to application checks.

**First step when resumed.** Read the linked ADR and SCP review criteria, compare them
with the current implementation, and prepare concrete owner/staff examples for review.
Record the owner's selected behavior and explicit implementation approval. Only then
create an active delivery plan linked back to FW-001; do not start with schema changes.

**Acceptance outline if approved.** Test both unrestricted and selected scope modes;
enforce the approved behavior on direct URLs, services and jobs, as well as borrower
financial tabs, searches, reports, exports, photos/PDFs, collateral, releases and
notifications. Cover cross-license transfers, splits and renewals, membership/scope
revocation and configuration changes without rewriting historical loan ownership.

**References:** [tenant/access ADR](../adr/2026-09-09-organization-tenant-and-license-access.md),
[SCP-01/SCP-02 delivery register and review criteria](saas-access-media-and-onboarding.md#scp-optional-scope-last-and-subject-to-explicit-owner-approval),
[action-permission review](../implementation/action-permission-review.md).

## FW-002: Razorpay setup and provider test-mode acceptance

**Current review, 25 October:** JSK's first live payment/invoice/access/receipt
is accepted and public monthly billing/routine receipts are activated. Merchant
setup and first capture are not outstanding. Actual renewal/failure/settlement
and shorter held-period acceptance remain under FW-019. Generic checkout stays
off, and annual prepaid stays JSK-only; see the
[current pilot](monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october).

**Historical review, 24 October:** merchant approval and actual Test Mode capture,
replay/recovery, refund and one test-paid-receipt exercises have already proceeded.
Production gates expose JSK's named monthly/annual-prepaid pilot, while generic
checkout is off; production invoice/payment counts are zero in this review.
The remaining boundary is first real customer payment/invoice/access/receipt and
the separately unresolved renewal/failure scenarios, not initial merchant setup.
Follow [FW-019](#fw-019-workspace-subscription-monetization-and-razorpay-automatic-renewal)
and the [current pilot checklist](monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october).
The 26 September preparation/unsent-provider statements below are historical.

**Captured:** 2026-09-09. **Last reviewed:** 2026-10-24. **Decision owner:** project owner.
**State:** Active preparation under selected FW-019.
**Historical merchant-preparation checkpoint:** owner reports software/SaaS reclassification, application
submission and completed KYC, followed by account approval and Live/Test activation
on September 27. Saved encrypted test keys now verify all three API endpoints.
An isolated rehearsal runtime and provider workflow acceptance remain open.
See the [active rollout](subscription-monetization-rollout.md#test-mode-preparation).

**Earlier shelving reason:** provider setup had not started, and the owner selected
other project improvements. That earlier constraint is superseded for FW-019;
no live charges or production checkout activation are authorized by this checkpoint.

**Earlier implementation checkpoint (26 September; superseded).** Workspace-bound checkout, paid-period expiry, verified known-
payment recovery, processed refund evidence and final owner review decisions are
implemented locally with mocked provider/mail tests. Development migrations through
subscriptions.0009 are applied. These changes remain uncommitted as of this entry.
No real Razorpay payment/refund or provider test-mode rehearsal has been performed.
The implementation is not accepted for real paid onboarding yet.

**What the postponed step means.** Establish the owner's Razorpay test environment,
configure test credentials and a webhook secret privately, provide an HTTPS callback,
and exercise checkout plus actual provider event delivery in test mode. Verify
captured payments, failed/abandoned attempts, repeated/delayed callbacks, partial/full
processed refunds, recovery and reviewed resolutions against the local records.
Mocked automated tests remain available without Razorpay setup.

**Preserve these constraints.** Workspace ownership/context, frozen order/amount/
currency/plan evidence, RLS, immutable financial evidence and idempotent handling
must remain intact. No live charges/refunds are authorized by this entry. Unknown
orphan/legacy contracts cannot be reconstructed by guessing; refund issuance,
chargebacks and proration remain outside current implementation.

**First step when resumed.** Read current billing flow/status, confirm the owner is
ready with a test environment, inventory the intended runtime and HTTPS callback,
and prepare a concrete test-mode acceptance checklist. Recheck provider documentation
at that time. Keep secrets out of Git, logs and documentation. Record the observed
outcomes and unresolved issues before declaring paid onboarding ready.

**References:** [checkout/recovery/review flow](../flows/subscription-checkout.md),
[billing decision](../adr/2026-09-09-workspace-checkout-evidence.md),
[hardening delivery plan](project-hardening.md), [current status](../STATUS.md).

## Maintaining and resuming entries

Assign a stable `FW-NNN` ID and add a register row when shelving an idea. Record the
reason, last known state, open decisions, references and first useful next step.
Use the states **Shelved**, **Ready for review**, **Active**, **Completed** or **Dropped**;
record approval separately so “Ready for review” never implies permission to implement.

When an idea is selected, update its state and link the active plan. When delivered
or dropped, retain the entry with its outcome and commit/decision link. Do not renumber
or delete entries merely to keep this list short. Update the last-reviewed date when
the decision or restart point changes. “Proceed” on another task does not reactivate
a shelved idea.

### Copyable entry template

```markdown
## FW-NNN: Idea title

- State: Shelved
- Captured / last reviewed: YYYY-MM-DD
- Decision owner:
- Priority/date: Unscheduled
- Implementation approval: Not requested / required / approved with reference
- Problem and benefit:
- Why shelved / resume trigger:
- Where it stopped (existing behavior, completed work, remaining work):
- Decisions and constraints to preserve:
- Open questions:
- First step when resumed:
- Acceptance outline:
- References (ADR, plan, files, commit):
- Outcome / active delivery link:
```

## FW-003: Formal lender-specific NPA classification

**Captured:** 2026-09-11. **Priority/date:** unscheduled.
**Implementation approval:** not granted by the monitoring capacity task.

Current Loan health derives per-loan DPD from contractual obligations and labels
Standard, Watch and Substandard using effective monitoring-policy thresholds.
Collateral LTV/shortfall is independent. The default Substandard threshold is
DPD >= 90, which must not be presented as a complete regulatory NPA decision.
The compliance-profile name alone does not implement regulatory rules.

Before implementation, identify the intended lender type and applicable framework,
then review classification boundaries, borrower-wide versus per-loan scope,
upgrade/cure rules, restructuring treatment, doubtful/loss aging and any reporting
or income-recognition obligations. Preserve canonical schedules, repayments and
reversal history. Do not silently change the operational thresholds or restore
retired general-ledger accounting. See [the current explanation](../flows/loan-health-monitoring.md#payment-performance-and-the-npa-distinction).

## FW-004: Launch-scale loan monitoring capacity

### 21 October: delivered slices, remaining capacity gates

Claim/read efficiency and indexed due-work/capped retries are deployed in
`c1ae606e`, with Loans 0099 applied and matching restricted readers. See the
[verified release](../implementation/owner-reports-release-20261021.md).
The following 20/16 October local/deferred descriptions are dated checkpoints,
superseded for these delivered slices only. Do not repeat the due scheduling work.
Next measurement is actual freshness, successful/unknown/failed coverage, retry
backlog and foreground latency. Cross-day component reuse and pool sizing need
their correctness/measurement gates; the large load programme remains paused and
the one-hour target unproven. FW-030 concerns request/report reads, not this worker.

### 20 October: due-work and delayed-retry implementation selected

The owner accepts the next recommendation: indexed due hints on the existing
snapshot, capped failed-assessment retry waits, atomic source-change reset and
bounded reconciliation. Daily currentness, financial calculations and worker
assignments remain unchanged. Verification passes locally across 253 distinct
regression/probe cases and final affected-class reruns; this is local work,
not production deployment or resumption of the large capacity programme. See the
[decision](../adr/2026-10-20-monitoring-due-work-and-retries.md) and
[verification record](../implementation/monitoring-scheduling-20261020.md).
The measured due query uses its index and skips deferred errors; unassessed
discovery and periodic reconciliation still have portfolio costs. Profile those,
foreground latency and real backlog/freshness before selecting further changes.
Cross-day component reuse, worker-pool sizing and the full capacity gate remain
open; FW-004 as a whole is not complete.

### 20 October: bounded claim/read efficiency resumed

The owner asks to make the monitoring worker more efficient. The selected slice
scopes explicit-ID currentness rechecks to those same loan IDs and removes duplicate
loan-header loads from source fingerprints, with unchanged risk arithmetic,
currentness, per-loan claims/commits and source guards. Baselines, acceptance,
rollback and verification are in the
[implementation record](../implementation/monitoring-worker-efficiency-20261020.md).
This supersedes the earlier deferred status for that narrow slice only. Durable
dirty/due scheduling, delayed retries, component reuse and pool sizing remain
separate follow-ups. The large capacity programme remains paused.
The local candidate passes 75 targeted regressions and exact before/after result
comparisons; paired worker measurements save four queries per pass. No deployment
or one-hour capacity claim is part of this delivery.

### Hardening findings and follow-up actions (owner request, 16 October)

The owner asks to retain the remaining worker improvements as future work and
commit the completed changes. The [hardening acceptance record](../implementation/loans-architecture-hardening-20261016.md)
captures delivered read-only `monitoring_status --workspace-id <id>` diagnostics,
active-portfolio readiness and local measurements. Scheduling, calculation reuse
and worker-pool changes are deferred; recording them does not start implementation
or restart the shelved capacity programme.

**What is known.** The bounded local characterization observes a single-item
worker median of 139.593 ms per pass, 126.786 ms claim-to-return, maximum 217.217 ms
and 120 queries per sample over five samples. Synthetic 2,500-row policy
invalidation takes a median 3,888.757 ms; repeated stale-scope invalidation takes
3,912.836 ms median. Full recalculation and broad invalidation therefore remain
specific costs to investigate. These small synthetic observations are not a
production throughput, freshness or servicing-latency guarantee. The unsuccessful
CURRENT-only invalidation trial remains rejected; retain atomic invalidation until
a replacement proves equivalent race safety.

**Visibility limits.** Assignment diagnostics describe the current process's
configured Workspace IDs, not a heartbeat or proof that a deployed worker is
progressing. Oldest pending assessment time is not the exact time it became dirty;
unassessed creation time is a separate measure. Establish those distinctions before
setting alerts or interpreting a backlog. Missing valuation/financial evidence
and an explicit unresolved-activity report are different from a failed calculation.
Under the accepted represented-position treatment, absent or aged optional book
assurance alone does not make an otherwise supported position unusable.

| Order | Follow-up action | Evidence required before proceeding |
|---|---|---|
| 1 | Establish a representative per-Workspace baseline and agree freshness/servicing targets | Record workload/history, oldest pending/due age, successful throughput, pass/claim duration, failures/retries, foreground servicing latency, query counts and database CPU/waits. Separate configuration, liveness, progress and usable coverage. Start with bounded scoped observation; do not silently restart the large load matrix. |
| 2 | Evaluate indexed dirty/due selection and bounded delayed retries | Compare selection cost and backlog progress with the baseline. A failing loan must not monopolize turns; healthy work must not starve. Preserve atomic invalidation, per-loan claims/commits and a reconciliation path for missed work, crashes and restarts. |
| 3 | Evaluate exact source-bound financial/valuation reuse | Prove monetary/risk parity and invalidation across event/correction/custody changes, quote/appraisal expiry, business-day and interest/DPD boundaries, future policy activation and calculation/snapshot versions. Keep conservative full refresh for unsupported profiles. Reusing a value must not renew expired evidence or turn missing support into usable coverage. |
| 4 | Size a small fair shared worker pool only if residual measurements justify it | Show improved freshness without worse foreground latency or excessive database pressure. Preserve explicit assignments, restricted RLS, fair Workspace turns and competing-worker safety within a bounded total resource budget. Extra workers do not remove repeated calculation cost. |
| 5 | Review the candidate against correctness and operational acceptance | Require tenant isolation, late-source races, failed-loan recovery, midnight/evidence deadlines, policy/rate fan-out, alert retention/clearing and financial parity under representative concurrent servicing. Document any changed currentness contract in an ADR and coordinate compatible readers/writers before release. |

**Resume and completion.** Select one bounded change and record its baseline,
target, test workload and rollback approach before implementation. Promote it only
when measured results and correctness checks justify it. The earlier one-hour
capacity target below remains unproven. The full 300,000/1,000,000 programme still
requires representative hardware and the owner's separate explicit resumption.
Existing workers continue using the current scheduling mechanism; the completed
policy/workflow improvements do not depend on these deferred optimizations.


**16 October documented follow-up:** the owner requests the worker lifecycle,
JCL coverage causes and simpler scalable options. The
[worker reference](../architecture/monitoring-worker-lifecycle-and-scaling.md)
separates the deployed loop from proposed fair shared workers, indexed dirty/due
selection, error retry timing and source-bound component reuse. The
[dated JCL review](../implementation/jcl-monitoring-coverage-review-20261016.md)
finds all 2,717 assessments current/financially usable; missing appraisals and book
reviews need separate remediation. This is a pre-amendment observation; the later
calculated-value policy amendment addresses valuation independently of book checks.
No worker change or resumption of the shelved load run occurs in either review.

### Preferred direction (owner-requested future work, 16 October)

Improve selective scheduling and reuse before multiplying full recalculation.
Prefer a small bounded shared worker pool with fair, explicitly assigned Workspace
turns over a permanent worker for every Workspace. Extra workers share database
capacity and do not themselves reduce the work required.

Deliver in this order when the owner selects implementation:

1. Measure oldest pending age, due counts, throughput, turn duration, retry rates,
   foreground servicing latency and database pressure. Separate successful UNKNOWN
   coverage from failed calculations; more refreshes cannot create missing evidence.
2. Introduce indexed per-loan dirty/due scheduling and delayed error retries using
   existing PostgreSQL/Django patterns. Preserve atomic source invalidation,
   per-loan commits and safe reconciliation for missed scheduling work.
3. Reuse source-bound financial/valuation components when their exact inputs remain
   valid. Reevaluate time-sensitive results at actual boundaries: interest/due dates,
   maturity/DPD changes, quote/appraisal expiry, book-review currency, policy changes
   and calculation versions. Keep conservative daily full refresh for unsupported
   profiles; do not merely remove the current-day guard or relabel stale snapshots.
4. Add a small measured pool only where throughput/latency warrants it. Preserve
   fair Workspace turns, explicit authorization, restricted RLS, compatible readers,
   source-change race guards and a bounded total resource budget.
5. Require monetary/risk parity, clock/boundary and concurrent-source tests, alert
   correctness and representative foreground-load measurements before changing
   currentness semantics or claiming a capacity target. Record the new currentness
   contract in an ADR and coordinate all readers/writers in the release.

Current daily expiry still makes all continuing active loans due on a new day;
within a day the worker selects outdated results. The proposal is to avoid repeated
expensive work safely, not to stop checking date-dependent facts. No Celery/Redis
rewrite or new process per Workspace is implied. Worker code/settings and production
behaviour remain unchanged. The earlier long-running capacity programme stays
shelved; documenting this direction does not restart it. See the
[detailed design boundaries](../architecture/monitoring-worker-lifecycle-and-scaling.md#proposed-simpler-scaling-direction-not-implemented).


**Shelved / last reviewed:** 2026-09-12. **Decision owner:** project owner.
**Capacity-test resume trigger:** better representative hardware is available and
the owner explicitly resumes capacity testing. Bounded improvements may be selected
separately; do not automatically restart long local runs.

**Target.** At least 100 organizations with 3,000-10,000 active loans each and
30-100 loans processed per organization/day. All affected active loans should
receive a current health assessment within one hour after a metal-price change,
while ordinary servicing remains usable. This target remains unproven; shelving
the test does not establish production capacity or waive launch acceptance.

**Where it stopped.** The valid 100 x 3,000 run assessed 121,869/300,000 loans by
3,589.09 seconds and failed the target, with zero reported errors and passing
sampled correctness checks. The million-active/200,000-closed fixture was prepared.
One upper-size attempt was invalidated by a 706-second measurement gap. The next
retry was stopped at the owner's request because it was too slow on this machine;
its last observation was 19,185/1,000,000 at 940.65 seconds, with no reported errors.
That partial retry is not an acceptance result and had no final monetary-validation
pass. Test clients are stopped and the temporary role is removed. The disposable
`test_rokkad_monitoring_load` database is retained locally (about 27.5 GB before the
latest wave); no normal development or production worker was started.

**Pickup notes.** Preserve the existing RLS, closed-loan exclusion, per-loan commits,
source-change guards and repayment/reversal rules. The
[capacity report](../implementation/monitoring-capacity-test.md) records workload,
environment, exact results, limitations and commands. Resume on documented hardware
with an uninterrupted test window; revalidate fixtures and runtime-role restrictions.
The full 300,000/1,000,000 matrix and realistic foreground traffic still need to pass.
Overlapping price changes, recovery/restarts and concurrent origination/releases
remain additional acceptance dimensions. Hardware alone is not an established fix:
measured candidates include the per-loan pending lookup and repeated financial
history reads. Assess those separately when capacity work resumes.

The separate 16 October LS-06 bounded characterization uses at most 2,500 synthetic
projection rows and five single-loan worker samples; it does not resume this
programme or establish capacity. Repeated stale-scope writes remain a measured
cost. A separate-lock/CURRENT-only trial shows no useful improvement at that size
and is removed. The reproduced policy/assessment deadlock receives a narrow
Workspace lock-mode correction; worker claims and atomic invalidation remain.
See the [LS-06 record](../implementation/loan-boundary-ls06-20261016.md).

## FW-005: Historical market-valued loan entry

**21 October review:** unified ordinary/earlier-completed preparation is deployed
in `c1ae606e`; source and payout timing do not create a second loan lifecycle.
This closes the supported manual paper-entry UX work, while historical missing
policy/quote evidence, unsupported rules and broader import profiles below remain
separate. See the [recording boundary](../flows/unified-loan-recording.md) and
[release evidence](../implementation/owner-reports-release-20261021.md).

**Captured:** 2026-09-12. **Updated:** 2026-09-26.

The owner approved native earlier-payout/correction recording and explicit daily
unchanged-price confirmations. Implemented scope is documented in the
[decision](../adr/2026-09-26-earlier-payout-and-daily-price-confirmation.md) and
[staff flow](../flows/earlier-payout-and-daily-prices.md); deployment evidence is
in Status. This preserves an actual previous-day payout date instead of moving it
to pass the ordinary current-day gate.

Remaining work is unscheduled: guided historical admission when contemporaneous
policy/quote evidence is missing, authorized external evidence review, and any
configurable multi-day quote-age allowance. These need explicit business rules;
the current implementation provides no generic bypass or silent price carryover.
Coordinate broader historical/Excel onboarding with FW-007. Active/closed history
must remain immutable and corrections must not duplicate cash or principal.


## FW-006: Party bundle history progress filter

**Captured / last reviewed:** 2026-09-12. **Decision owner:** project owner.
**State:** Shelved at owner request. **Priority/date:** unscheduled.

**Problem and possible benefit.** Filter saved Party ZIP bundle attempts by progress
so operators can find unfinished work without paging through completed attempts.
This is optional usability, not a prerequisite for Party MVP or Loans portability.

**Where it stopped.** Saved history, stable review URLs, pagination, live progress,
combined commit and cancellation are implemented. No filter has been added.
Individual CSV/XLSX/JSONL imports remain separate from bundle history.

**When resumed.** Reuse existing batch-derived progress with Workspace-scoped
queries and pagination. Preserve current permissions, immutable group membership
and completed evidence. No new stored status or background worker is required
merely to filter the list. Select the work explicitly before implementation.

**References:** [Party portability scope](data-portability.md#mvp-scope-closeout-2026-09-12),
[operator guide](../flows/party-master-portability.md).

## FW-023: Database backup capacity after closed-position conversion

### Planned maintenance: 26 October

The owner requests keeping disk maintenance as future work: review what occupies
the production disk, then choose safe cleanup or additional capacity while
preserving required backups. The latest verified release check on 26 October at
13:19 IST reports **6.15 GiB free**, below the existing **8 GiB warning** and above
the **5 GiB stop**; backup and recovery acceptance pass. See the
[deployment record](../implementation/whatsapp-owner-release-deployment-20261026.md).

Begin with a fresh read-only usage inventory and growth/headroom assessment.
Present concrete cleanup candidates and expected reclaimed space, or the capacity
and cost needed for expansion, before selecting remediation. Preserve required
local/off-server backups, accepted retention, staging reserves, current/rollback
runtime artifacts and recovery evidence. The completed 24 October cleanup below
is historical; this entry does not schedule maintenance or authorize deletion,
retention changes or a capacity purchase.

### Current review: 24 October

The selected headroom-remediation slice is complete. After the folder explanation,
the owner explicitly approves removing only the two redundant unpacked rehearsal
copies. Fresh complete file/archive/use checks pass, as does a repeated full-byte
readback of all five R2 recovery objects. Cleanup removes 117,830 already archived
files and their two directories, reclaiming about **2.09 GiB**. Retain all five
recovery objects on the server and in R2, all parent-level audit/evidence, other
release folders and current/rollback/pending artifacts. Independent acceptance at
15:08 IST verifies target absence, preserved hashes/identities, unchanged readers
and timers, HTTPS success and backup health **OK**, with **9.58 GiB free**.
See the [approved scope and result](../implementation/redundant-recovery-copies-review-20261024.md).

The earlier 7.54/7.53 GiB warning/proposal is superseded. Existing retention,
including 38 protected uncovered points, thresholds and publication reserve are
unchanged. Fresh cutover backup/capacity checks remain required for a separately
approved release. Broader growth and optional scheduling/alert routes remain
future work; do not repeat this completed cleanup or select generic pruning from
nominal image sizes. The [initial diagnostic](../implementation/backup-mail-operations-review-20261024.md)
retains the bounded inventory, shared-layer and conservative-reference limitations.

### 21 October: recovered incident and completed health-check slice

The pre-handover-correction backup stopped at its existing 5 GiB free-space guard.
Owner-approved removal of 15 individually checked obsolete September Docker
images restored about 4.5 GiB, from 5,257,535,488 to 10,049,171,456 free bytes at
that checkpoint. Current/rollback images, encrypted recovery archives, customer
files, databases and backup policy were retained. Actual pre/post encrypted
publication/recovery/retention checks then passed. See the
[correction/recovery record](../implementation/closing-picker-handover-20261021.md).

The current future-work review selects a small read-only operator health check:
use existing 8 GiB warning / 5 GiB stop and publication-staging reserves, 120-minute
freshness, failed job state and exact runtime recovery acceptance. Verify it with
fictional metadata and one read-only production observation. Do not read dumps,
upload/download backup bytes, change expiry, install a schedule or send alerts.
All 17 new tests pass; the full Linux backup suite passes 44 of 45 cases with one
existing age-tool dependency skip. The exact script returns OK in a one-off
read-only production observation at 22:43 IST, with about 9.72 GiB free. This
completes the selected local diagnostic; installation/scheduling/alert routing
remain separate. See [implementation and acceptance](../implementation/backup-health-20261021.md).
This slice does not complete ongoing storage growth, protected old-point coverage
or future individually reviewed artifact retention.

### Historical capacity and recovery evidence (10 October)

The 10 October production conversion and post-conversion backup pass. At that checkpoint,
free disk is 7.58 GiB, above the 5 GiB backup cutoff, and bounded retention applies.
The archive grows to 164,370,606 bytes (about 157 MiB). Current 34 completed copies
occupy 2.8 GiB. A conservative full set of 53 copies under the approved
24-hourly/30-UTC-daily policy would occupy 8.11 GiB at this size, leaving about
2.27 GiB free if other usage stays fixed. At least 2.73 GiB additional capacity
is needed merely to retain the 5 GiB cutoff; allow further headroom for growth.
These are measured-size projections, not guaranteed future sizes or dates.

The later read-only review recommends scoped unused-image cleanup before assuming
expansion is necessary, followed by verified off-server backup retention. Arrange
additional capacity if safe cleanup cannot sustain the cutoff and growth headroom.
Do not delete live data/media, discard release checkpoints, change retention or
remove rehearsal databases without a separate reviewed scope. The current
rollout is complete; this ongoing operational follow-up remains open. See the
[release record](../implementation/loan-position-import-release-20261010.md).


**Read-only size follow-up, 10 October:** production is about 1.23 GiB on disk;
157 MiB is a compressed full database backup, with R2 images excluded. The closed
conversion embeds about 293 MiB of retained source JSON twice more in origin and
opening snapshots (about 585 MiB additional uncompressed text). Review compact
future source references with tested versioned export/restore, without rewriting
existing immutable payloads. Review separately protected off-server database
backup retention plus recent local recovery copies and other disk usage before
assuming expansion is the only remedy. Preserve the existing approved retention
until an alternative is explicitly selected and verified. See the detailed
[size inspection](../implementation/loan-position-import-release-20261010.md#read-only-backup-size-follow-up).


**Review and ordered recommendations complete, 10 October:** containerd image/build
storage occupies about 39.49 GiB, compared with production data 1.23 GiB and
operational backups 2.80 GiB. Expanded metadata/container/script/config checks
protect 89 images; 25 application-image candidates have 3.14 GiB image-unique data,
with build-cache references affecting actual recovery. No deletion is performed.
Follow [BS-01 to BS-05](backup-storage-and-evidence-efficiency.md): scoped cleanup,
encrypted private R2 database backups, actual isolated restore and selected local
retention, then compact future admissions. Existing posted snapshots remain
intact. Six local hourly copies are a proposal, not an activated policy. See the
[measured review](../implementation/backup-storage-review-20261010.md).


**BS-02 executed, 10 October:** BS-02 removes all 25 rechecked unused application images without force or
refusals, preserves all 89 protected images and existing containers, and recovers
2.553 GiB net. Available disk is 10.127 GiB. HTTPS, the live image, six
timers and the latest backup checksum/catalogue pass; local retention, database,
volumes, media and checkpoints remain intact. No build-cache cleanup is performed.
At the current dump size, a conservative full 53-copy retention set projects
4.817 GiB free, still 0.183 GiB below the 5 GiB cutoff before further
growth. Capacity follow-up remains open. BS-03/04 off-server encrypted recovery
and verified restore remain next; six local copies are not activated.

See the [execution record](../implementation/backup-image-cleanup-20261010.md).

**BS-03 publication / BS-04 technical recovery pass, 10 October:** private R2
database and compatible release-image artifacts are actually uploaded, downloaded,
decrypted and restored/loaded. All 879,350 rows across 202 tables match the snapshot;
restricted startup/native/RLS readers and all closed/held cohorts pass. The exact
generated test database/files are removed; free space is 9.375 GiB. Owner key copies
are initially selected with custody pending; the owner subsequently confirms both
saved and checked. Ordered hourly R2 publication/verification and remote 24-hourly/
30-UTC-daily retention are now active. Local selection keeps six recent copies plus
all older copies without retained remote coverage. The full cycle passes with three
remote points and all 35 local copies retained (32 uncovered), zero expiry and
9.141 GiB free. 28 operator tests pass. Monitor capacity/failures, protect the old
points and repeat compatible image/key acceptance after changes. See the
[recovery record](../implementation/encrypted-backup-recovery-20261010.md).

## Review history: 21 to 23 October 2026

This is a historical checkpoint. The 24 October review and register above own
current delivery and remaining work; earlier draft/local/runtime statements below
are not current release instructions.

**Recorded follow-up, 23 October:** the receive-only WhatsApp release is deployed.
The separately approved 22 October JCL pilot consumed its one attempt and failed
with Meta error 131042; delivery acceptance remains open and sending stays off.
Resolve provider eligibility before a newly dated fresh-source pilot. See the
[actual pilot record](../implementation/whatsapp-jcl-live-pilot-20261022.md).
Loan-list Active default/performance is also deployed at `5ec176e2` (main
`02bd0056`). Lifecycle recovery/application density is integrated in draft PR 16;
latest-head full CI and production release acceptance remain its release gates. The earlier dated
review below is historical, not a request to repeat completed releases or drills.

**Deployment update, 22 October:** current runtime is `cdd39842`, including the
merged dashboard/read-performance and printing work. See the
[release acceptance](../implementation/dashboard-release-20261021.md). The earlier
review and source checkpoints below retain their original dates.

This review reconciles maintained main, production and separate local/PR work.
Dated checkpoints below remain evidence, rather than instructions to redo work.
An implemented slice does not complete its wider capacity or provider acceptance.
The earlier closing-release update records printing PR #5 merged into main, while its
runtime remains outside the bounded closing promotion. The bounded closing/health
promotion is now complete at `08f558b5`; see the
[22 October release record](../implementation/closing-release-20261022.md).

| Work | Verified delivery state | Next boundary |
| --- | --- | --- |
| Ordinary origination, closing, monitoring scheduling and owner reports | Current production `cdd39842`; maintained/default `main` includes closing, printing and dashboard PR #8 | Further features follow their own acceptance; the main transition is complete |
| Closing picker and confirmed completed-settlement default | Deployed at `08f558b5`; PR #9 merged; exact-source CI and desktop/mobile acceptance pass | Complete; general Loans-list search is unchanged |
| Historical handovers and immediate backup recovery | 665 confirmations / 667 items corrected in production; 833 original closed releases have no remaining held items; verified pre/post backups | Correction is complete; ongoing backup headroom remains FW-023 |
| Task dashboards and measured financial reads | [PR #8](https://github.com/rajeshr188/rokkad/pull/8) merged; source `cdd39842` deployed on 22 October | First slice released; residual request/concurrency, queue paging and projection decisions remain FW-030 |
| Guided ticket printing and starter library | [PR #5](https://github.com/rajeshr188/rokkad/pull/5) merged; included in the verified `cdd39842` production image | Existing assignments preserved; physical copy placement/stationery alignment acceptance remains separate |
| WhatsApp privacy/recovery and pilot controls | Receive-only release deployed; real sequence-1 journal/independent receipt accepted; one approved JCL attempt failed with Meta 131042 | Provider eligibility and actual delivery/read/STOP acceptance remain open; sending stays off and the consumed attempt is not reset |

**Selected and completed task:** FW-023's small read-only backup health check, following the
owner's request to review this register and complete a useful task. It reports
the existing low-space and freshness/recovery gates; it does not change retention,
delete artifacts, install a schedule or send alerts. All 17 new tests and the
read-only production observation pass. The manual command is installed and returns OK
after the 22 October release/post-backup; this completes the diagnostic slice,
not ongoing storage/capacity acceptance. See its
[implementation record](../implementation/backup-health-20261021.md).
FW-025, broader workflow adoption, Khata enhancements, regulatory/identity
work and the large monitoring load programme remain deferred as previously agreed.

**Operational follow-up found during release:** the platform-mail watchdog has a
pre-existing `unacknowledged_worker_failure` latch (19:01 UTC, before the closing
switch). Review the original failure evidence and current worker recovery before
acknowledging it. The alert, external heartbeat gating and sending configuration
are preserved; no test messages are sent. See the
[release observation](../implementation/closing-release-20261022.md).
