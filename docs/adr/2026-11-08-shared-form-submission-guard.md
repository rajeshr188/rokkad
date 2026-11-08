---
status: accepted
owner: project
updated: 2026-11-08
tags: [forms, javascript, htmx, submission]
related: [2026-09-26-new-loan-submission-identity.md, ../implementation/form-submission-protection-20261029.md]
---

# Shared pending-submission protection

The owner accepts auditing form coverage and adding a small shared submission
guard. Use one vanilla JavaScript controller in the current shared application
layout. This is pending-request feedback and accidental-click prevention, not
an authorization check, durable financial identity or workflow engine.

Ordinary same-window native POST forms acquire the guard after validation and
existing handlers have accepted the submission. Retain the selected submit
button's name/value at its original position before disabling submit controls.
Do not disable data/file inputs or change request, intent, review or CSRF tokens.
Externally associated buttons retain their form association and overrides.
Prevent a repeated submit during capture, before HTMX can queue another request.

For submitted HTMX write forms, acquire the guard at beforeRequest, after entry
serialization, and restore original controls at afterRequest, including failed
responses and network failures. Correlate release with the same XHR. Background
reads, calculations and selection-change previews keep their existing behavior.
Back/Forward pageshow restores native controls and removes temporary fields.
Never infer that a slow request failed, generate a fresh identity or auto-resubmit.

Preserve the dedicated loan-draft controller and its price preflight through an
explicit `data-submit-guard="off"` on that form. Custom fetch handlers that prevent
the submit event retain ownership, including density and checkout. Guided imports
use the shared guard: their retired handler disabled named action buttons before
serialization without retaining the selected prepare/review action.

Explicitly exempt direct attachment forms/buttons and alternate targets, since
a download need not navigate the original page. Mixed forms can exempt just the
download button. GET forms and image submitters are outside this guard. Current
shared-layout inheritance is the coverage boundary; Django admin and old layout
templates are not implicitly covered. Do not claim every endpoint is idempotent.

Existing server submission identities, request-key/fact comparisons, signed
reviews, row locks, lifecycle validation, authorization and RLS remain
authoritative. Genuine additional actions use their existing new-request journey.
No financial writer, model, permission, migration or provider call changes.
