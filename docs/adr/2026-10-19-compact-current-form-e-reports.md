---
status: accepted
owner: loans
updated: 2026-10-19
tags: [loans, form-e, reporting, printing, performance]
related: [2026-09-30-form-e-preserved-print-batches.md, ../implementation/form-e-compact-20261019.md]
---

# Compact current Form E reports coexist with preserved physical books

On 19 October the owner explicitly retained both Form E workflows and authorized
compact on-demand PDF generation and measured query/rendering improvements.
Printing a current register should require only scope/layout selection and PDF
download. The owner chooses printed pages in the PDF viewer. This does not open
a physical book, require individual entry attestations or allocate permanent pages.

The [preserved-book decision](2026-09-30-form-e-preserved-print-batches.md) remains
authoritative for existing physical books, reviews, layouts, saved page ranges,
private artifacts and exact reprints. Its renderer/version and book layout choices
are unchanged. Compact A4/A3 landscape are current-report choices only; they
do not silently repaginate a physical book or mutate a saved artifact.

Compact reports retain every existing column with measured variable row heights.
Remove the handwriting minimum rather than shrinking text to force a row count.
Long rows continue with their pledge reference and column headings, without
clipping. Tamil source text retains shaping. Repeated evidence warnings can be
grouped against exact pledge references, with source-specific references retained.
Screen review remains bounded to 100 entries; compact download supports a bounded
selection of up to 10,000 eligible loans, with no silent truncation. Original
spacious previews and permanent pending queues keep their existing 100-entry bound.

Form E is a loan register, not a collateral-movement ledger. The owner treats an
ordinary recorded full release/closure as the register's release entry; no replay
of storage transfers or physical-verification history is introduced. Keep actual
release/auction dates, partial/reversed meanings and unknown recipients explicit.
A source that expressly says handover is unconfirmed must remain identified as
a financial settlement rather than an invented physical return. Reviewed
collateral transcription corrections still establish the article particulars;
batching their reads must not discard those facts.

Use existing Workspace authorization/RLS and canonical evidence readers. Group
loan/evidence hydration in at most 100-loan chunks, retain indexed origin checks,
and keep the PDF temporary/file-backed rather than issuing a new stored book.
Generation performs no financial, role, policy, custody or print-issuance writes.
Retry when the selected loans, events, change logs or ticket evidence change during
generation. This uses the existing request transaction context, not a new
serializable whole-Workspace historical snapshot or an assertion of complete
legacy coverage.

Measure database, projection and PDF work separately on fictional restricted-role
data. Background generation is conditional on actual runtime/operating limits;
do not introduce a job framework or alter monitoring workers speculatively.
Local benchmark results do not certify production latency, long-history worst
cases, concurrent export capacity or physical/legal form acceptance.
