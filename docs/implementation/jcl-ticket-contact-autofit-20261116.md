---
status: verified
owner: loans
updated: 2026-11-16
tags: [tickets, pdf, production, defect]
related: [../adr/2026-10-01-ticket-frame-autofit.md]
---

# JCL C08099 contact-frame repair

**Current integration update:** the permanent fix and tests are retained in the
[production-loan restoration](production-loan-restoration-20261116.md). The pending
application release and its earlier approval are held; the dated acceptance and
separate-ref details below describe the original repair checkpoint.

## Cause and immediate production repair

The owner reports a production ticket error for JCL C08099. Restricted-runtime,
read-only diagnosis reproduces it on application source `22bf77a2` and published
layout revision ID 6/version 5. No official issue exists for this loan at diagnosis.
The contact frame is 60 x 30 mm at (40, 50), with 6 pt padding and a 12 pt starting
font. Its complete four-line, 101-character value fits at 10 pt. At 6 pt,
ReportLab's wrapped line measures 158.424 pt against 158.079 pt available. The
fitter incorrectly assumes minimum-size failure proves every size fails.

The immediate repair uses the existing authorized layout service, under the JCL
owner, to clone, update, publish and assign a new Workspace-level revision:

- Old revision ID 6/version 5 and assignment 6 remain retained.
- New revision ID 8/version 6, assignment 7, hash
  `0b67918a144797830bda7cb0f5144bf704f4fb5a12568dc9b71e096e76b38c6a`.
- Only `borrower.contact_block.font_size_pt` changes from 12 to 10.
  Frame geometry, padding, other typography, assets and paper profile are unchanged.
- Ordinary service audit records the clone/update/publication/assignment.

The exact real ticket renders in memory on the current production renderer before
publication and again through the new assigned revision. Normalized extraction
verifies complete contact text twice, once for each copy, on one A4 landscape
page. No official document is issued, no actual customer PDF is retained/exported,
and all pre-existing issue hashes/source fingerprints and this loan's agreement
fingerprints remain identical. A fresh read-only transaction confirms the saved
assignment and all scalar blocks fit. A fictional preview is visually checked:
complete contact, clear number/date/QR and preserved form alignment on both copies.

Rollback, if necessary: use `LoanDocumentLayoutService.assign` to reassign retained
published revision ID 6 at JCL Workspace scope, through the normal authorized and
audited service. This restores the previous typography and also its reported bug;
do not edit a published revision or overwrite issued PDFs.

## Permanent renderer correction, local only

`_fit_overlay_flowable` now measures descending tenth-point candidates after the
original configured size fails. It selects the largest fitting size at or above
6 pt without assuming width/height measurements are monotonic. Both scalar and
table frames retain complete-text checks, padding and width enforcement. Oversized
content still raises; older schemas and explicit WRAP/ERROR behavior remain.
Renderer evidence advances from `layout-reportlab-profile-v4-fit2` to `...-fit3`;
stored issued bytes remain the reprint source.

A one-off read-only server process tests the exact local function against C08099
with the original 12 pt revision: it selects 10.3 pt, within the original frame.
This changes no serving process, source file or runtime image. Fictional regression
coverage includes actual ReportLab non-monotonic wrapping, largest valid tenth,
complete extracted text/bounds, tables, explicit spacing and genuine overflow.
All 103 selected document/overlay/profile/setup tests pass locally without a DB.
Pinned Black reformats the three touched Python files; AST review limits runtime
changes to the fitting function and renderer evidence version.

The production application image remains `e4b32e6f2ee0` / source `22bf77a2`.
The permanent correction is a local Git checkpoint on
`fix/jcl-ticket-contact-frame-20261116`, without push, hosted CI, merge or code
deployment. Retain lifecycle follow-up `42922063` and release records `da54f471`
on their existing branches. Tonight's separately accepted `d1349fc8` artifact
and approval remain unchanged; the new template works on the current renderer.
Next Git step: review and publish the code correction as a selected batch with
required exact-revision checks. No server rebuild or migration is required for
the immediate template repair.
