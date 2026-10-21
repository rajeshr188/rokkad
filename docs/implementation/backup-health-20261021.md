---
status: verified
owner: operations
updated: 2026-10-21
tags: [backups, health, future-work, verification]
---

# Future-work review and read-only backup health

The owner asks to reconcile future work with the current project and select a
useful task to complete. Work is isolated on `work/future-work-review-20261021`,
based on the committed closing changes `1dd4c014`. Root WhatsApp/privacy work,
printing and dashboard/performance candidates remain separate and unchanged.

## Register reconciliation

The live image is `c1ae606e` / image ID
`sha256:2cad968d9e38955dc27df71d7b2c7c615a2be79bfa33fb8be295a7f20d0d3e10`.
Maintained/default `main` is `5b9d5ac6`. GitHub reads confirm dashboard/performance
PR #8 is draft/open at `b3ece110`, printing PR #5 is open at `7fc4da8a`, and neither
is merged. Closing UI is a local commit, while its historical custody correction
has already passed production verification and pre/post backup checks.

The register updates FW-004/005/007/011/013/023/024 and carries forward FW-030 from
the separate performance candidate. FW-029 already correctly records the delivered
large monthly/summary report boundary. It retains the full historical entries,
remaining portable-graph/export bounds, physical/provider gates and the explicit
FW-025/FW-026, Khata, workflow-adoption and large monitoring-test deferrals.
Unreviewed external/provider answers are not inferred. The active sequence is
refreshed; dated measured capacity values are not represented as current readings.

## Selected FW-023 slice

The 21 October backup interruption is a concrete reason to add a small operator
health reader to existing backup scripts. Use `scripts/check_backup_health.py`
on the backup host. It is stdlib-only and has no Django/database/R2 client.
It checks the existing producer's completion/acceptance files, local dump stat and
checksum sidecar, running web image/start and backup service result. It requires
a backup after the current restart, matching the existing publisher. It never reads dump
contents, backup credentials or keys, and does not create a timer, send messages,
publish/expire backups, prune Docker or mutate application data.

| Result | Conditions / response |
| --- | --- |
| OK / exit 0 | Current, internally matching recorded completion/recovery evidence and sufficient headroom |
| WARNING / exit 1 | Below the existing 8 GiB warning; freshly generated local point still publishing within 15 minutes while the job runs and previous coverage is fresh; or evidence changes during observation |
| CRITICAL / exit 2 | At/below 5 GiB, insufficient existing publication staging reserve, failed/unavailable job/runtime, missing/stale/inconsistent evidence or missing current-runtime recovery acceptance |

The publication reserve is the existing `5 GiB + 2 * dump bytes + 128 MiB` rule,
not a new retention or backup authorization. Freshness remains 120 minutes with
the existing five-minute clock-skew tolerance. Missing confirmations are never
coerced from truthy strings. Metadata is size-bounded; non-object JSON, symlinks,
path escapes and changed metadata/dump identity cannot yield OK.

The checker reports safe issue codes, times and free bytes only. It does not echo
metadata, paths, command stderr or exception text. An OK result does not freshly
download remote bytes or prove a restore; the JSON explicitly reports both
`dump_bytes_rehashed` and `remote_bytes_rechecked` as false. The established
publisher/recovery flow retains those responsibilities. There is no automatic
operator notification or installed schedule in this slice.

Representative issue codes are `disk_below_warning_threshold`,
`insufficient_publication_staging_space`, `backup_service_failed_or_unavailable`,
`local_completion_invalid_or_missing`, `remote_completion_stale_or_future`,
`latest_backup_not_remotely_completed`, `backup_predates_current_runtime`,
`current_runtime_recovery_not_accepted`
and `evidence_changed_during_check`. Use the unit journal / existing recovery
workflow for failures; reread after publication races and review capacity before
any separately authorized cleanup.

## Verification

All 17 fictional-file tests pass on Windows and Linux, including exact disk/staging boundaries,
freshness/skew, non-applied publication, runtime/custody acceptance, service
failure, malformed/oversized/symlink evidence, no dump/credential reads, unchanged
files, concurrent changes and safe CLI errors. The Python-quality CI job runs this
suite directly, without a database or external provider. All 45 backup operator
tests run in isolated Linux with networking disabled and a read-only source mount:
44 pass, with only the existing real-age integration skipped because that local
image lacks the age binary. The initial full Windows run exposes two existing
Unix-root/geteuid assumptions; the matching Linux host suite passes those cases.
No existing publisher/retention implementation is changed to accommodate Windows.
All 16 CI-selection/sharding/hygiene guards, maintained-source Ruff, pinned Black,
current links and 22 preserved-document checks pass.

The exact script SHA-256
`ee1e421117403be8ff7d644bfad33be8bfe6395aee0a237494a5c845c8193a9f`
matches a private one-off copy on production. At **21 October, 22:43 IST**
(17:13:45 UTC), it returns **OK / exit 0**, with 10,432,450,560 bytes free
(about 9.72 GiB), a 17:00 UTC local snapshot and 17:01:04 UTC remote-completion
evidence. Runtime recovery acceptance and service state pass. Dump/remote bytes
are not re-read by this observation. Safe aggregate evidence is retained under
ignored `.tmp/future-work-review-20261021/production-health.json`.

The selected diagnostic task is complete locally and has passed one read-only
production observation. It is not installed as a scheduled production service;
automatic alert routing/scheduling, storage-growth review and uncovered old
restore-point decisions remain follow-up work under FW-023. No application
deployment, producer/retention change or production data write occurs.

## Manual installation: 22 October

The approved [closing release](closing-release-20261022.md) installs the exact
Git-source diagnostic beside the existing operator scripts. Its post-release
check returns OK after the encrypted backup completes. It remains manual only;
no timer, alert, retention policy or backup producer changes. The earlier dated
one-off observation and its CRLF hash remain historical evidence.
