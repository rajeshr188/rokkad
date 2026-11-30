---
status: active
owner: project
updated: 2026-10-21
tags: [django, templates, htmx, frontend]
related: [dashboard-task-views-20261021.md, ../adr/2026-10-21-task-focused-workspace-dashboards.md]
---

# Django native partials and HTMX

Rokkad uses Django 6.1.2; native partials need no additional template package.
Existing examples include Loans, Party, Rates and notification-list results,
origination review and accessible form fields. Prefer these established patterns
when refining page-owned fragments. This is an incremental convention, not a
requirement to replace ordinary includes or introduce a component framework.

## Workspace design system

Use the existing light and dark tokens in `static/css/color-modes.css`, the shared
Workspace styles in `static/css/workspace-ui.css` and the Bootstrap button,
form, badge and card classes. Use `components/record_identity.html#heading` for a
record title, status, and an optional linked related record. Keep frequent
actions in the page header and put secondary actions in a native disclosure.
Use `components/forms/accessible.html` for labelled fields and error summaries.

Loans and Borrowers use `components/search_feedback.html#feedback` and
`static/js/search-feedback.js` for loading, result announcements, and recovery.
Use the component's prefix on the results region as `data-search-feedback` and
name that region `<prefix>-results` with a focusable heading
`<prefix>-results-title`. Use the ordinary GET form as the entry point. HTMX
replaces the results region and verifies the response's `X-Rokkad-Fragment`
against its ID. Paging moves focus to the results heading. A view can opt into
the same focus behavior on form submission with `data-focus-on-submit`.

Adopt these components when touching a screen. Keep business actions in their
existing views and services, with native links and forms for normal navigation,
printing, and saved actions. Use an HTMX swap where it reduces interruption and
keep the fallback URL, authorization, validation and focus behavior testable.

## Page-owned fragment boundaries

For a region rendered both with its page and on its own:

```django
{% partialdef results inline %}
<section id="loan-results">...</section>
{% endpartialdef results %}
```

Select `page.html` for normal navigation and `page.html#results` for the permitted
fragment response. Use explicit allowed names rather than accepting a template
path or arbitrary partial name from request input.

The task dashboard defines `queues`, `overview` and `health` without `inline`.
Its full-page fallback calls only the selected partial; deferred loading renders
only a placeholder until the matching section is requested. The named definitions
include the existing substantial section files, keeping those files and shared
Financial health reusable without expanding the dashboard into a giant template.

## Context, permission and navigation contracts

- Build the required context through existing authorized views/selectors. Loading
  a partial does not execute the surrounding page's blocks, loops or context-tag
  assignments. Keep required context explicit; preserve existing shared-component
  context contracts.
- Recheck Workspace, membership and action permissions for every fragment request.
  Template selection does not grant an action or replace command-time checks.
- When one URL chooses full versus fragment output using HTMX headers, preserve
  the existing target, boosted-navigation and history-restore handling, private
  cache policy and appropriate `Vary` headers. A normal bookmark must load a page.
- Explicit section URLs, as used by the dashboard, are separate representation
  choices. Keep their names allowlisted and do not push these fragment-only URLs
  into normal navigation/history. Maintain a full-page link for the same view.
- Preserve fragment identity markers, unexpected-login/billing response handling,
  loading/retry, focus and back-navigation behavior. Keep sensitive history-cache
  exclusions. Native partials do not replace these HTMX response contracts.
- Refresh read-only summaries without swapping unsaved collateral inputs, selected
  photographs or submission identities. Existing JSON widgets can remain JSON.

## Verification and performance

Compare standalone partial output with the existing section output using the same
context. Check full page versus fragment, bad names, missing grants, cross-Workspace
access, history/boosted navigation where applicable, and phone/desktop behavior.
Retain action retries and exactly-once posting tests when forms are involved.

Rendering a named partial instead of an existing fragment include is primarily a
maintenance improvement; it does not remove a database query. For speed, measure
SQL, Python financial/evidence reads and template rendering separately. Then
prepare only the context needed for a requested region while preserving shared
canonical readers and explicit unavailable results. Hidden tabs alone do not defer
their backend work.

The separate `work/read-performance-20261021` candidate already records measured
dashboard/report query improvements. Integrate and verify that work separately
before judging residual bottlenecks. Do not duplicate its changes or claim this
native-partials refinement delivers its timing results. Further loan-detail lazy
loading needs current measurements and a worthwhile section boundary.

The subsequent [combined candidate](dashboard-release-20261021.md) integrates both
checkpoints against current main and records fresh integration checks separately.

References: [Django partials](https://docs.djangoproject.com/en/6.0/ref/templates/language/#template-partials),
[HTMX history](https://htmx.org/docs/#history),
[HTMX caching](https://htmx.org/docs/#caching).
