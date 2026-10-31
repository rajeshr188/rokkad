---
status: deployed
owner: project
updated: 2026-10-27
tags: [ui, appearance, icons, production, release]
related: [icons-and-color-modes-20261027.md, browser-layout-verification.md]
---

# Icons and color-mode production release

The owner asks to proceed after the proposed PR review, merge and separate
deployment workflow. [PR 34](https://github.com/rajeshr188/rokkad/pull/34) contains
reviewed source `ba2443cbbdcc6e6d10e50f949e6a46e68ed91c51`. Hosted
[CI 40500358326](https://github.com/rajeshr188/rokkad/actions/runs/40500358326)
passes all eleven required checks. PR 34 merges as
`fc02ee779e976efadc142180c93a8d26468c0fa7`; its tree exactly equals the reviewed
source. The accepted release does not
change messaging permissions, provider configuration, billing or business data.

The production image is
`sha256:6e68a524941f90f1400f9aacdefba989bffad0919e18e323524a5e0e504c2418`.
All 2,238 packaged files match the committed source. Dependencies, business Python
and migration files are unchanged from previous production source `4d104935`; both baseline
and candidate have no pending migrations. The new isolated static volume is
`rokkad-icons-color-mode-static-20261027-ba2443cbbdcc`. Collection runs with the
restricted database role and read-only transactions; the previous volume is
retained for rollback.

Local acceptance passes seven preference/asset checks and 104 page/theme/viewport
combinations. Candidate production acceptance passes 30 loan, ten billing and
12 WhatsApp screen checks, six collection comparisons and 15 financial samples
using restricted read-only access. Complete pages include the appearance assets;
dashboard fragments retain their ordinary partial response. Five fingerprinted
UI assets verify byte-for-byte on the public site after cutover.

Independent encrypted exact-image recovery verifies 32 OCI blobs using the
established key. Image publication and remote download verification pass in the
existing private `rokkad-production-backups` bucket, `releases/v1/` prefix.
Encrypted prepared configuration recovery verifies all 108 members. It includes
existing runtime settings/platform sender credential and reviewed release/rollback
inputs, excluding migration-owner credentials, database and media. No private key
reaches the server and no plaintext configuration archive is written.

The accepted cutover retains the existing maintenance response and coordinates
web, monitoring, reports and scheduled readers. Canonical rows in 104 tables and
all 15 financial samples match across
the pause. No migrations are applied. Image/static bindings are aligned, existing
senders pass check-only validation, and the original proxy and schedules resume.
Actual configuration recovery verifies 107 members; pre/post operational backups
pass remote download and retention verification. Maintenance lasts 367.209 seconds.
Rollback uses the immediately preceding
`39b4905fca1b` application image and retained static volume against the unchanged
schema; it never restores a database over business work.

Existing WhatsApp owner policy/choices, JCL receive-only credentials and callback,
disabled customer/test gates and the inactive service sender remain unchanged.
The original dirty checkout and its pending operator records are preserved.
Private preparation and acceptance receipts are under
`.tmp/icons-color-mode-release-20261027/`, with the matching private host folder
`/home/rokkad/deploy/cutover-20260924/icons-color-mode-20261027-ba2443cbbdcc`.

## Final public acceptance

HTTPS returns 200. All three long-running readers match all 2,238 source hashes;
four scheduled mail readers align with the same image. Five fingerprinted public
assets match their recorded bytes. Anonymous browser checks at 1440, 390 and
320 pixels confirm device-default Dark mode, Light/Dark/System switching, OS
changes, persisted manual override, local icon loading and no document overflow.
Screenshots are retained privately. The existing low-disk backup warning remains;
no capacity change or broad cleanup is part of this release.

Acceptance completes at `2026-10-27T12:44:02.835301+00:00`.

## Acceptance receipt

```json
{
  "state": "PASS",
  "completed_at": "2026-10-27T12:44:02.835301+00:00",
  "source_revision": "ba2443cbbdcc6e6d10e50f949e6a46e68ed91c51",
  "main_merge": "fc02ee779e976efadc142180c93a8d26468c0fa7",
  "image_id": "sha256:6e68a524941f90f1400f9aacdefba989bffad0919e18e323524a5e0e504c2418",
  "static_volume": "rokkad-icons-color-mode-static-20261027-ba2443cbbdcc",
  "migrations_applied": [],
  "runtime_files_per_reader": 2238,
  "canonical_tables_unchanged": 104,
  "financial_samples": 15,
  "maintenance_seconds": 367.209,
  "pre_backup_verified": true,
  "post_backup_verified": true,
  "active_configuration_recovery_verified": true,
  "pre_and_post_backups_remotely_verified": true,
  "recipient_choices_changed": false,
  "operator_messages_created": 0,
  "messages_sent": 0,
  "existing_policy_and_mappings_preserved": true,
  "public_https": 200,
  "ci_run": 40500358326,
  "ci_checks_passed": 11,
  "prepared_configuration_members": 108,
  "active_configuration_members": 107,
  "public_assets_verified": 5,
  "public_browser_viewports": [
    1440,
    390,
    320
  ],
  "loan_screens": 30,
  "billing_screens": 10,
  "whatsapp_screens": 12,
  "rollback_image": "sha256:39b4905fca1b781951f04b1870017a040f2bf3fe1f4165cd1d04efe3147f58bf",
  "backup_health": "WARNING",
  "original_checkout_preserved": true
}
```
