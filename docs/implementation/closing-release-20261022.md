---
status: in-progress
owner: operations
updated: 2026-10-22
tags: [loans, closing, release, backups]
---

# Closing picker and backup health release

The owner authorizes commit, push, CI, main integration and safe production
deployment of closing `1dd4c014` plus the future-work/backup-health checkpoint
`7640915a`. The latter follows the bounded read-only diagnostic acceptance;
it does not authorize an automatic alert/schedule, cleanup or retention change.

## Integration and production scope

Production still runs `c1ae606e`, exact image
`sha256:2cad968d9e38955dc27df71d7b2c7c615a2be79bfa33fb8be295a7f20d0d3e10`.
Main advanced from `5b9d5ac6` to `005cb6e5` through printing PR #5. The printing
merge is retained in integration, but its independent production/physical
acceptance is not implied by this closing release. Dashboard PR #8, root
WhatsApp/privacy work and associated migrations remain outside this scope.

Prepare an exact, bounded candidate from the current production baseline and
the two approved checkpoints. Validate its immutable branch revision directly.
Separately reconcile those commits into maintained main and check the combined
source without promoting the unrelated printing runtime to production. This
keeps the future printing deployment from reverting the closing improvement.

Only seven application files change: closing/paper web forms, the closing search
endpoint, their templates and picker JavaScript. Loan-number-only matching is
limited to the closing picker. General Loans-list search, saved financial rules,
permissions, agreements and RLS remain unchanged. Earlier handover correction is
already complete and must not be rerun during this deployment. No migration,
dependency, financial posting or existing configuration change is planned.

The reviewed host-only health command may be installed beside existing operator
scripts, with exact source/hash verification. It remains a manual read-only tool;
producer/retention scripts, timers, credentials and alert routing stay unchanged.

## Gates and current external blocker

GitHub's main run `39648087123` did not start jobs. Its check annotation reports
failed account payment or a spending-limit block; it is not a source-test failure.
The owner says they will restore Actions availability and requests continued
preparation. New exact-source CI must actually pass before promotion; that answer
alone does not establish that the account is restored.

Actions subsequently starts the candidate's full manual run
[39653537891](https://github.com/rajeshr188/rokkad/actions/runs/39653537891)
at exact source `08f558b5`. Quality/selection pass and domain jobs are in progress.
The health/future-work commit is pushed. Main reconciliation retains all printing
source and both Status histories; only the independent bounded image is a
production candidate. Later results supersede the initial availability hold.

Require exact candidate CI plus main-integration checks, affected closing and
printing regressions, source/static identity, restricted/no-pending-migration
startup, immutable application recovery and reviewed rollback. Verify existing
encrypted backup/recovery gates before and after the switch. Promote all three
readers and compatible scheduled readers together, preserving settings/resource
limits, receive-only WhatsApp, source evidence and backup policy. Use read-only
production acceptance for active-only number search, amount display, selected
completed-settlement defaults and unchanged general Loans-list search. Never
confirm a test settlement or alter a production loan to exercise the form.

All release evidence stays under ignored `.tmp/closing-release-20261022` and the
matching private server directory. Build/recovery preparation must not restart
production or loosen the pending CI gate. Record final source/image, integration,
CI, backup, switch and read-only acceptance results here before claiming release.
