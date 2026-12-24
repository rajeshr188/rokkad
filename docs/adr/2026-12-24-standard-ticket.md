---
status: accepted
owner: project
updated: 2026-12-24
tags: [loans, printing]
---

# Reusable Standard loan ticket stationery

The owner accepted the Standard checklist and architecture on 2026-12-24.
The [offline prototype results](../implementation/standard-ticket-review.md)
at c96cb4c6 showed identical rendered pages when reusing stationery, with
median generation time falling from 810 to 327 ms in the first comparison.

Generate four faces per approved workspace revision. Record the business,
licence, logo, wording, template and font inputs with the face hashes.
Changes create a new immutable revision. At issuance, overlay variable
values using shaped Unicode text, photos and QR codes. Reuse the existing
paper profiles, permissions, audit and issue archive. Reprints retrieve
the saved PDF. Rollback changes only future issues.

Offer Standard by default to new businesses once integration is verified.
Keep custom artwork, precision preprinted stationery and independent labels.
Preserve current JCL and JSK assignments until an owner explicitly switches.
The decision leaves the prototype offline pending implementation and testing.
