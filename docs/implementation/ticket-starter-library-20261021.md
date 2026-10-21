---
status: active
owner: project
updated: 2026-10-21
tags: [loans, printing, onboarding, examples]
related: [../flows/document-printing-workflows.md, loan-ticket-setup-20261020.md, ../adr/2026-10-20-ticket-setup-samples-and-paper-presets.md]
---

# Reusable loan-ticket workflow examples

The owner approves the next printing recommendation: let a new Workspace start
from a complete neutral example through the existing workflow-pack capabilities.
Work stays in `.worktrees/ticket-printing-pr-20261021`, alongside the uncommitted
revision-management and two-ready-made follow-ups. This does not claim those local
changes have remote CI or production acceptance.

## Result

Documents & printing and both custom setup paths expose a shared example library.
It offers a blank-paper JCL-style form (`plain_form_v1`) and preprinted JSK-style
stationery (`stationery_v1`). Their A5 geometry, generic per-copy PDF artwork and
registered fields are authored in source. No client template, branding, production
data, real source projection, lending action or issue is used to create them.

The examples implement the documented packaging patterns: plain actual-size A4
side-by-side and preprinted actual-size A5 sequential, both front-only/simplex.
The JSK-style Duplicate has the registered loan summary. Both retain dynamic
business/licence details, editable signing frames, photos/QR and all canonical
internal source/rate evidence. Their deliberate visible-rate omission is explained.
Photo/evidence validation is retained; users can review their needed frames in the
existing editor. No physical stationery declarations are preconfirmed.

Setup administrators can preview every fictional case before saving anything,
compare guides with actual print output, open blank per-copy A5 forms for a
stationery rehearsal, download a complete ZIP, or explicitly make an editable copy.
Creation calls the existing workflow importer: two inactive drafts, separate names
on repeats, destination-owned assets, existing audits and no active assignments.
The imported paper is selected on the existing paired review. That page now links
directly to the visual editor and asset management in separate tabs, preserving
the selected pair while editing. Save and reload before activation; stale hashes
remain rejected by the existing action.

The library's ZIPs use the existing layout v1/workflow v1 formats. Only envelope
construction is extracted for reuse by normal export and first-party generation;
validation and import are unchanged. There is no model, migration, new renderer,
parallel designer or second importer. Recipe keys carry versions; published
Workspace definitions, assignments and saved issued PDFs retain normal immutability.

## Verification and limits

All seven sample cases render in Design and Print mode for both examples with
zero database queries. Native asset validation and pack reading accept both
examples; artwork is generic and contains no customer/business export. Focused
tests cover draft-only copying, name collisions, existing assignment preservation,
stock/scale/copy behavior, ordinary ZIP import and paired activation, setup/CSRF
boundaries, source-selector rejection and cross-Workspace asset rejection.

The local browser review uses the existing fictional database and restricted
runtime role on loopback port 8134. It does not change existing review ports or
production. Physical printer feed/alignment acceptance remains separate. Further
recommendations (in-app cropping/page mapping, consolidated readiness reports,
searchable real previews and non-ticket onboarding) remain later work.

The final focused acceptance passes 250 printing/setup/concurrency tests in
55.691 seconds and all nine Khata document-navigation cases in 5.328 seconds.
There are nine new library-specific tests. Serial Black covers all 21 changed/new
Python files; Ruff, pinned dependencies, tracked/new-file app boundaries, current
documentation links, preserved-reference/archive/hygiene checks and 16 CI guard
tests pass. The gallery is verified in the browser using GET only. Native PDFs
are inspected for standard, dense, Tamil and large-amount examples, including
preprinted guide omission and Duplicate summary differences. No browser upload,
physical printing, production change, commit, push or deployment is performed.
