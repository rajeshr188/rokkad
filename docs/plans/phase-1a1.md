---
status: active
owner: project
updated: 2026-12-29
tags: [monitoring, reports, backup, acceptance]
---

# Phase 1A.1 implementation and acceptance

This is the single tracker for the [portfolio review decision](../adr/2026-12-29-portfolio-review.md).
Main was verified remotely at 3c403bf8. Draft PR 93 remains at 25873c99.
Its run 52453225286 was skipped. PR 88 at 6e7c4f7c is the latest
[documented deployment](../STATUS.md#phase-1a-production-release---27-december-2026).
No fresh production inspection or deployment is implied.

## M0 and M1 inventory

~~~text
Caddy -> Gunicorn / Django -> Workspace context -> PostgreSQL with forced RLS
    accepted balances + custody + rates + policy -> live screens / exports
    historical inputs + appraisals -> dated readers / compatible assessments
    monitoring -> assessment -> immutable transition -> open staff work
    independent approved notice -> Notify v2 -> provider receipts
    report requests -> restricted report command -> private artifact or result
host timer -> pg_dump -> encryption -> off-site readback -> guarded retention
    separate media, configuration and image custody -> independent restore
~~~

| Requirement | Implementation and decision |
| --- | --- |
| Current position and pricing | current_position, collateral_valuation, monitoring_inputs and risk classify live_risk. rate_impact batches the same maturity, performance, LTV and metal rules for lists, borrower ranks, shock and dashboard_health. Check unknown and excluded loans separately. |
| Operational observations | risk_snapshots owns locked publication, source fingerprints, errors and events. risk_alerts owns source identities, severity and confirmed recovery. risk_signals and source services invalidate inside the source transaction. Retain the row lock fence and stale markers for evidence readers. |
| Compatibility and authority | risk_portfolio and assessment_evidence guard saved reads. monitoring_readiness and monitoring_status explain availability. risk_communication_readiness and risk_borrower_notices require fresh support and separate consent, authorization and review. Old saved evidence cannot authorize a send. |
| Daily compatibility | risk_scheduling repairs due hints and backs off failures by 5, 15 and 60 minutes. Missing records, late invalidations, first publication, manual refresh and older agreements still need safe recovery. No schema retirement. |
| Lightweight work | Dashboard, details, directories and ordinary owner reports remain request reads. Individual tickets, statements, direct CSV/XLSX, print and saved reprints keep their existing access and integrity checks. Large synchronous paths still require size and latency verification. |
| Background generation | prepare_pledge_book_reports runs Form E PDF/Excel, portfolio JSON summaries and Business Data workbook jobs. The first two share session claims. File cleanup differs from clearing a digested result. Workbook imports need fresh locks and exports need consistent snapshots. Keep three existing tables and one command. |
| Backup | run_operational_backup, production_operational_backup, publish_operational_backup, retain_operational_backups and check_backup_health separate capture, publication, expiry and local evidence. Keep the scheduler lock, sequential encrypted upload and full readback, protected generations, two local plus uncovered, three remote plus seven daily. No new WAL service. |

### Historical baseline

The [host study](../implementation/lean-cloud.md) measured 1,967 MiB
total, 825 MiB available on resample and 244 MiB swap used. Cgroup
current/peak MiB were web 306/330, reports 69/170, monitor 150/164,
PostgreSQL 388/470 and Caddy 30/62. Peaks were asynchronous. Database
size was 2,639,797,271 bytes, one active probe, 100 connections allowed.
Summary, workbook and Form E scans were 479,637, 949,555 and 479,671
respectively with empty queues at sampling. They are cumulative counts.
The worker selected 8,990 in 24 hours. Cold monitoring took 25–27 s
on the earlier Linux host. Local Docker Desktop exposes about 7.6 GiB.
It cannot certify a complete 2 GiB or 1 GiB host.

Web, proxy and database must serve interactive requests. A warm monitor
drains daily work in batches of ten with 5 s busy and 300 s idle delays.
The warm report service avoids repeated Django startup and polls at 5–30 s,
one job per family per Workspace per round. Ten minutes is the current late
queue diagnostic. PostgreSQL releases session claims on death, workers
fail interrupted RUNNING jobs and clean results. Workbook transactions
roll back. Health and disk checks run separately. Scheduled storage, mail,
receipts and backup are transient. Keep bounded Docker and journal logs,
review disk, images, media volumes and recovery holds before housekeeping.
