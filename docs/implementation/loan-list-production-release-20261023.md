---
status: deployed
owner: project
updated: 2026-10-23
tags: [loans, directory, performance, release]
related:
  - loan-list-performance-review-20261023.md
  - loan-list-performance-improvements-20261023.md
---

# Loan-list production improvements, 23 October

The owner authorizes Active as the default, followed by optimized historical
matching, blocking-only setup readiness and batched balance evidence. The release
uses separate reviewed checkpoints and immutable images. No migration is needed.

## Active default

[PR 13](https://github.com/rajeshr188/rokkad/pull/13) merged at `fcc14572`, whose
tree equals reviewed source `9e347c130476625706e20191552db69a6320c681`.
All eleven selected checks pass in
[CI 39881091104](https://github.com/rajeshr188/rokkad/actions/runs/39881091104).

Production switched at **07:04 IST** to
`rokkad:loan-list-default-20261023-9e347c130476`, image ID
`sha256:d1a6f8a9369a5014b6917f248218747c5860caff2dffe0322aa98059c8f83c9f`.
The coordinated write pause lasted 428 seconds. Web, monitoring, reports and four
scheduled readers use the same reviewed image; six timers are active afterward.
All 2,068 packaged source files match in each long-running reader.

Default Active and explicit All statuses pass restricted read-only checks for
all three Workspaces. Thirty screen checks, public HTTPS, hashed static files,
startup checks and configuration preservation pass. Canonical business-table
fingerprints and 15 financial/policy/access samples remain equal across the pause.
Trial extensions remain preserved. The predecessor image is retained.

Independent encrypted application-image recovery and pre/post-release backups
pass, including remote download verification and retention checks. Final acceptance
completed at **07:10 IST**.
Evidence: `.tmp/loan-list-default-release-20261023/` locally and the matching
production release folder. No customer database was restored.

## Three performance follow-ups

[PR 14](https://github.com/rajeshr188/rokkad/pull/14), head `5ec176e2`, merged at
`02bd005690afbe0c236b3994ce6be4dad68402d8`; its tree equals the tested source.
All eleven required checks pass in
[CI 39883785846](https://github.com/rajeshr188/rokkad/actions/runs/39883785846).
Production switched at **07:28 IST** to
`rokkad:loan-list-performance-20261023-5ec176e2b64e`, image ID
`sha256:fe27a69ed8adbbb9dafb01fe22e8b66992f7ff2fc44ed95ab21523f7039cfccc`.
The write pause lasted 459 seconds. All three readers match 2,070 packaged source
files; four scheduled readers are aligned and six timers resume. Business-table
fingerprints, 131 displayed balances and 15 financial/policy/access samples stay
equal across the pause. Independent encrypted image recovery and pre-backup pass.
Post-release source/startup, thirty screen, static and Active/All-status checks
pass. The post-release backup passes remote-download and retention verification;
final acceptance is recorded in the adjacent deployment JSON.

The status-stream SSH connection reset after server acceptance. A fresh read of
the server's accepted phase, running readers and deployment/parity records
confirms completion; the switch is not repeated.

Local directory/export checks (33) and the final
financial/readiness suite (99) pass. See the linked implementation note for
first-page same-snapshot measurements and the preserved financial contracts.

An additional restricted, read-only comparison on the oldest Active page retains
all displayed financial facts for 56 older loans:

| Workspace | Rows | Original queries | Candidate queries | Original view | Candidate view |
|---|---:|---:|---:|---:|---:|
| JCL | 16 | 428 | 197 | 1,807 ms | 716 ms |
| JSK | 24 | 576 | 261 | 1,357 ms | 782 ms |
| Lakshmi | 16 | 396 | 194 | 877 ms | 548 ms |

Older opening records retain schedule and reconciliation reads, so their query
counts are higher than recent native loans. These timings measure isolated view
rendering, excluding middleware, network and assets, and are not latency
percentiles. Evidence:
`.tmp/loan-list-performance-20261023/candidate-last-page-comparison.json`.

Final nonsecret evidence: [deployment acceptance](loan-list-production-release-20261023.deployment.json).
