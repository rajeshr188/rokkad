---
status: accepted
owner: project
updated: 2026-11-14
tags: [architecture, simplification, portability, security]
related: [../architecture/data-portability-redundancy-audit-20261107.md]
---

# Retire generic model import/export in favor of supported workflows

## Context

Generic Data tools dynamically enumerates business models, discovers or generates
ModelResources and immediately imports/exports their fields. This duplicates the
reviewed customer/loan workflows and has a separate role-name-based export gate.
The generic export fallback lacks a deliberate field allowlist for every model.
The earlier audit establishes a source-level concern, not an observed disclosure.

The owner confirms no known operator use of generic Data tools and selects the
supported workflows. This is owner-reported usage, not production traffic evidence.
The goal includes removing unnecessary engineering layers as well as simplifying
screens. Historical formats, financial commands and recovery remain supported.

## Decision

1. Remove generic model discovery, generated resources, direct model import/export,
   model-field introspection and their forms/templates. Remove the generic settings
   link; point customer import directly at the existing reviewed upload workflow.
2. Preserve old named/slug/domain routes as retirement notices, returning HTTP 410.
   GET/HEAD explains the supported customer/loan destinations. Unsafe methods never
   inspect application POST/FILES/body, parse a source, create a resource, download
   model data or redirect/replay the submission. Ordinary CSRF middleware remains;
   rejection before application parsing is not a claim that middleware never reads
   a request body.
3. Guidance requires authentication, matching explicit Workspace/RLS context and
   canonical `data.view` permission. Supported destinations independently retain
   their existing grants, subscription/lifecycle checks, review and confirmation.
   No new generic permission framework or alternate importer is introduced.
4. Preserve Party list CSV/XLSX exports, PartyResource, django-import-export/tablib,
   reviewed Party/Loans transfer/import/export/recovery and every published profile.
   The middleware export-recovery prefix also covers supported loan recovery URLs;
   it is not removed merely because the generic export handler is retired.
5. Retain data, migrations, grants and historical evidence. This change removes
   an application mechanism; it does not delete customer or inventory rows.

## Acceptance and consequences

Exercise every legacy alias, malformed/forged submissions, unchanged existing
rows, unread application payloads, CSRF, missing/conflicting Workspace context,
nonmember/revoked grants, supported Party exports and reviewed import/recovery.
Keep exact-revision hosted checks for the final reviewed batch; local iterations
do not each need a new push. Read Status for actual integration/deployment state.

One dynamic pipeline and its duplicate authorization/resource-selection logic are
removed. Thin URL adapters remain for safe old-bookmark handling. The code reduction
is not a measured claim about server RSS, disk capacity or billing savings. A future
unmet import/export task requires a specific supported workflow and deliberate
field contract, rather than restoring arbitrary model access.
