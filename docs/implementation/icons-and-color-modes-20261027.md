---
status: active
owner: project
updated: 2026-10-27
tags: [ui, accessibility, icons, appearance]
related: [../STATUS.md, browser-layout-verification.md, ../adr/2026-10-23-personal-application-density.md]
---

# Bootstrap Icons and color modes

The application shell now offers Light, Dark and System appearance. The control
is available to visitors and signed-in users, including the customer portal, and
stays reachable while mobile navigation is collapsed. System is the default.
The existing browser `theme` key stores only `light`, `dark` or `auto`; invalid
values fall back to System. It contains no actor or Workspace identifiers and
does not change the account's separate Guided/Compact density preference.

The script runs before styles to resolve the initial theme. System follows OS
changes; an explicit choice overrides them. Same-origin tabs receive preference
updates through native storage events. If storage is denied, switching still
works on the current page. Without JavaScript the switcher stays hidden and the
page remains readable in Light mode. No account API or database migration is
introduced. Django admin retains its native appearance control.

Shared CSS uses semantic `--rk-*` tokens for text, links, surfaces and borders.
Bootstrap's status colors retain their meanings; labels stay visible alongside
icons. Forms, Select2, dropdowns, offcanvas navigation, modals, cards and tables
follow the selected appearance. Native focus outlines remain visible. Print uses
paper colors regardless of screen mode. The subscription invoice preview is an
explicit Light region so the document remains readable inside a Dark shell.
Approved brand artwork and standalone document/PDF/email templates retain their
existing artwork and paper presentation.

Bootstrap Icons 1.13.2 is pinned under
[`static/vendor/bootstrap-icons-1.13.2`](../../static/vendor/bootstrap-icons-1.13.2/).
The CSS, WOFF2/WOFF fonts and MIT license come from the exact npm release through
jsDelivr; the manifest records upstream provenance and SHA-256 digests. Git
attributes preserve those bytes on Windows and Linux. No external icon font
request is needed. The active base no longer loads Font Awesome or the old 1.10
icon stylesheet. Remaining Font Awesome template glyphs were replaced, the
nonexistent `bi-crown` was corrected, and navigation/key actions use decorative
Bootstrap icons with accessible text labels.

For new UI, reuse an existing Bootstrap icon beside the action's text and set
`aria-hidden="true"` on the icon. Give any icon-only button an explicit accessible
name. Use semantic tokens or Bootstrap theme variables for screen surfaces; do
not add fixed white backgrounds or dark text to shared application components.
Keep document previews explicitly scoped when their paper colors are intentional.

## Validation

`node --test scripts/test_color_modes.cjs` passes seven tests for initial system
resolution, persistence, explicit overrides, denied/invalid storage, cross-tab
updates, pages without a control, pinned asset integrity and template icon
coverage. The foundation CI job runs these checks.

Production-style WhiteNoise compressed manifest collection also passes: the
collected icon stylesheet references both fingerprinted local font files.
Django system checks, Ruff/Black, existing Bootstrap fixture integrity and the
current documentation link check pass.

With the normal fictional test environment and `requirements-browser.txt`:

```sh
python manage.py test scripts.check_color_mode_layouts.ColorModeLayouts \
  --settings django_project.settings.test --noinput
```

The database-free offline browser check passes 104 page/theme/viewport
combinations: 13 variants in both modes at 1440, 1024, 390 and 320 pixels. It
renders real public, sign-in, Workspace dashboard, Party, Loans, Rates, Notify,
subscription, invoice, management and portal templates with fictional context,
plus Hindi and a control specimen. It checks icon loading, document overflow,
duplicate IDs, sampled text contrast of at least 4.5:1, manual/System behavior,
keyboard dropdown controls, cross-tab updates, Select2, modals, retained unsaved
input, independent density and print colors. This is presentation acceptance,
not a rerun of financial or permission workflows or a complete accessibility audit.

Ignored evidence is under `outputs/icons-color-mode-20261027/`, including 52
screenshots, rendered HTML and `results.json`. Desktop and mobile screenshots
were visually inspected. This increment is prepared on
`work/icons-color-mode-20261027`; the subsequent [production release](icons-color-mode-release-20261027.md) is accepted.
