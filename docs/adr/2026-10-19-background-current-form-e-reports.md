---
status: accepted
owner: loans
updated: 2026-10-19
tags: [loans, form-e, reporting, workers]
related: [2026-10-19-compact-current-form-e-reports.md]
---

# Prepare large current Form E reports outside web workers

The authorized release gate found a cold 10,000-loan history report exceeded the
production 30-second Gunicorn timeout. Warm concurrent requests succeeded, which
does not establish reliable synchronous capacity. This activates the background
fallback in the [compact-report decision](2026-10-19-compact-current-form-e-reports.md).
Do not increase global web timeouts or change monitoring scheduling to accommodate
PDF rendering.

Keep reports through 1,000 eligible entries immediate. Larger compact reports,
through the existing 10,000-entry bound, use a CSRF-protected export request and a
preparation page followed by a private download. GET never enqueues work. Saved
physical books, original spacious layouts and exact reprints remain unchanged.

Use one Loans-owned `PledgeBookReportJob` table with direct non-null Workspace
ownership, forced RLS, registry coverage and explicit storage-reference coverage.
This is temporary report state, not immutable physical-book issuance, a financial
event, a historical book reconstruction or a general job framework. The original
actor and normalized scope are retained; one pending request per Workspace bounds
rendering demand and a request UUID makes browser retries idempotent.

An independent ordinary Django command processes one report per Workspace each
round under the restricted runtime role. Admission is explicit Workspace IDs or
an explicit operator `--all-workspaces` option, which enumerates only control-plane
Workspace IDs before entering individual RLS contexts. It never borrows monitoring
authority or changes monitoring workers. Export authority is rechecked at
generation and download; downloads also require the original requesting actor.

Use a PostgreSQL session advisory claim across short claim/finalization
transactions and a separate generation transaction. This requires the project's
direct PostgreSQL connection; a transaction-pooling proxy is unsupported for this
worker. Another worker skips a live claim. Process death releases the claim;
its next recovery pass fails and cleans an interrupted request rather than
repeatedly rendering a crashing source. Source changes during generation reject
the report, including a recheck after artifact storage.

Private artifacts use the existing configured application storage and SHA-256
verification. They expire after 24 hours. Cleanup is restricted to the job's exact
Workspace/UUID-derived key, leaves retained request metadata and unrelated media
alone, and gives ready downloads an additional one-hour cleanup grace. The stored
PDF describes records at generation time through its selected activity cutoff;
later business activity does not rewrite it. No permanent book pages are assigned.

Native ordinary-Loans recovery explicitly classifies this request model as
transient, outside its canonical model inventory. It does not port pending export
work or temporary PDFs; permanent books and loan evidence remain included. Unknown
unclassified models still block export. Full database/media backup retains its
separate coverage. Offline native restoration must also pause the report worker;
staff can request fresh working PDFs afterwards.

Deploy the additive table before coordinated web, monitoring and scheduled-reader
promotion, and start the separate bounded report worker with matching code. Test
failure, recovery, idempotency, permission changes, expiry, artifact integrity,
restricted-role DML and real large-report request/status/download behavior before
release. The first release must measure report-worker resource limits rather than
treat the previous synchronous benchmark as background acceptance.
