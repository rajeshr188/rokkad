---
status: active
owner: project
updated: 2026-11-08
tags: [forms, javascript, htmx, verification]
related: [../adr/2026-11-08-shared-form-submission-guard.md, ../flows/loan-journey.md]
---

# Shared form submission feedback

The shared layout loads `static/js/form-submit-guard.js` for ordinary native
POST forms and submitted HTMX writes. Native forms lock after browser validation
and accepted submit handlers; the selected action is retained before action
buttons are disabled. HTMX forms lock after serialization and unlock when the
same request completes, including HTTP/network failures. A live status message
and `aria-busy` communicate pending work. Back/Forward restoration clears a
native pending state.

The guard does not change request payloads other than preserving the named
submitter action when disabling native submit controls. It does not generate
submission identities, retry requests, change server behavior, or prove that a
business operation is idempotent. Existing permissions, signed review identity,
server-side replay checks, row locks and domain validation remain authoritative.

## Coverage and exclusions

Coverage follows `templates/layouts/base.html`; Django admin, old layouts and
programmatic `form.submit()` are outside it. Forms can opt out with
`data-submit-guard="off"`. The direct New loan draft form keeps its dedicated
price-preflight and submission controller. Download actions opt out because a
new-tab or file response need not navigate the originating page. Mixed forms
can exempt only their download submit button. Custom handlers that cancel the
native submit event remain responsible for their own request lifecycle.

The obsolete guided-import controller was removed because it disabled action
buttons before browser serialization, potentially losing the selected action.
Those forms now use the shared guard and keep their existing server behavior.

## Verification

`scripts/test_form_submit_guard.cjs` exercises the controller state and action
preservation. `scripts/check_form_submit_guard.py` checks native and HTMX
behavior in Chromium with network requests intercepted, so it performs no loan,
import, export or other business operation. Django template assertions cover
shared-layout inclusion and the explicit controller/download exclusions. CI
selection and results for the current branch are recorded in the PR and updated
here after hosted verification.

This is accidental-repeat protection while requests are pending, not a blanket
duplicate-submission guarantee. A separate browser tab, retry after an unknown
outcome, or server race still depends on the endpoint's existing controls.
