---
status: assessed
owner: project
updated: 2026-11-17
tags: [development, worktrees, vscode, production, capacity]
related: [development-baseline-20261114.md, production-capacity-review-20261113.md, integrated-release-deployment-20261117.md, ../plans/active.md]
---

# Local environment and 2 GB capacity review

## Production reader roles

The deployed image runs in three long-lived application containers with different
commands. They are readers of the same application/database boundary, not three
public web replicas:

- `web` accepts the HTTP traffic forwarded by the unchanged TLS proxy. It owns no
  migration authority and has a 768 MiB memory limit.
- `monitoring` repeatedly evaluates configured Workspace loan-risk batches. It
  uses the restricted runtime role, a 512 MiB limit and a 0.35 CPU limit.
- `reports` admits and prepares authorized queued pledge-book reports across
  Workspaces. It uses the restricted runtime role, a 512 MiB limit and a 0.5 CPU
  limit.

All three deliberately select the same verified release image and read-only
static volume. PostgreSQL and the TLS proxy are separate required host services.
Removing a reader would remove a current capability; combining them into the web
process would reintroduce overlapping memory/failure behavior and is not selected.

## Local development state

The root checkout is clean on `work/loan-lifecycle-followup-20261116` at pushed
commit `e7e4deb1`. VS Code visibly selects the same root and branch. The only
other checkout is the retained compatible recovery worktree at `7f0721aa`.
Three old stashes and unique historical branches remain protected; none is an
active checkout or evidence of additional running copies.

Two deliberate local environments are running with zero restarts/OOM kills:

| Purpose | Containers | Port | Current use |
| --- | --- | --- | --- |
| Ordinary synthetic development | `rokkad-dev-web-1`, `rokkad-dev-db-1` | 8000 | General development baseline with isolated DB/media. |
| Owner origination review | `rokkad-origination-review-20261116-web`, `...-db` | 8003 | Fictional review data and the exact application overlay selected for owner review. |

The review environment is still open in VS Code and therefore retains a current
purpose. Do not stop or delete either DB/media set as generic cleanup. Docker's
global inventory reports 231 images, 49.14 GB logical image size, 37.94 GB logical
build cache and broad reclaimable estimates. Those estimates share layers and
resources with recovery and other projects; they are not an exact Rokkad deletion
list. Likewise, ignored `.tmp` and `outputs` contain both reproducible material and
unique private/recovery evidence. Continue exact dated-folder classification; do
not run blanket `git clean` or Docker prune.

## Policy-resolution audit checkpoint

The financial resolver is already singular: `services/economic_policies.py`
implements register, licence and Workspace precedence for effective calculation
rules and monthly interest rates. `resolve_pawn_draft_economics` is the authoritative
ordinary-origination composition of rules, rates, quotes, fees, LTV and calculated
amounts. Monitoring intentionally has a separate resolver because it assesses
current risk and must not reinterpret a frozen loan agreement.

The remaining duplication is caller presentation and error handling. Some setup
and origination callers preserve the resolver's source/date-specific message;
`web/rate_readiness.py` replaces it with a generic reference to "Economic Setup",
while `web/direct_entry_layout.py` silently suppresses the same missing-policy
condition because it only supplies optional layout hints. Paper entry correctly
uses a different fallback contract: it preserves actual historical terms instead
of manufacturing a prospective policy. The next code batch should standardize one
structured readiness result and human vocabulary for prospective callers without
merging monitoring or paper-admission behavior.

## Shared 2 GB / one-vCPU decision

A 30-second read-only sample on the current shared 4 GB/two-vCPU host recorded
CPU busy values of 56.052%, 7.897% and 4.185%, CPU steal of 0%, 0% and 1.046%, and
at least 2,230.8 MiB available memory. Current container use was about 329 MiB web,
148 MiB monitoring, 148 MiB reports, 172 MiB PostgreSQL and 21 MiB proxy. The
four-hour backup service has a retained 513 MiB memory peak. Current readers have
zero restarts and are not OOM-killed.

The host root filesystem is 78.16 GiB with 33.69 GiB available, so about 44.47 GiB
is used. Its 15-minute load average was 0.96 on two vCPUs. Swap is 496 MiB with
about 424 MiB free. A $12 shared plan's 2 GB RAM, one shared vCPU and 50 GB disk
would leave inadequate disk reserve at current usage, cannot accept the currently
allocated 80 GB disk without a cold shrink/rebuild, and would convert the observed
load and backup overlap into material CPU/memory risk.

Do not resize production to $12 now. Treat it as a candidate after: representative
day/closing and backup-cycle measurements; exact server cleanup below a safe
35-38 GiB used target; a production-equivalent restore on a temporary 2 GB node;
and successful web, monitoring, reports, receipts, backup and recovery acceptance.
Prefer a parallel candidate and rollback window over shrinking the only live disk.
No provider, disk, service or data change is made by this review.
