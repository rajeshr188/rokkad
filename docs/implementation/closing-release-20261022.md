---
status: completed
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

## Completed production release: 22 October

The closing picker/default and manual backup-health diagnostic are deployed at
`08f558b5`, image
`sha256:2c4f5837991d1f72f8d2cd5892912b6a6e2227d9a52de72f77a52c3f8d16a425`.
[PR #9](https://github.com/rajeshr188/rokkad/pull/9) integrates the changes into main
while preserving printing PR #5. Printing's physical acceptance and production
promotion, dashboard PR #8 and root WhatsApp work remain separate.

All eleven required jobs pass for the exact deployment revision and the combined
main integration. Exact encrypted application recovery, fictional desktop/mobile
checks, three-Workspace restricted read-only acceptance, protected configuration,
all three application readers/four scheduled readers, public static/HTTPS and
encrypted pre/post backups pass. No migrations, financial corrections or test
settlements are applied. General Loans-list search is unchanged. The health
command is installed for manual use and returns OK after the post-release backup;
no schedule, alert routing or retention change is introduced.

Main merge: `4712d78fd0b84de398fd45f8bff8ffdda231364a`. The deployed bounded source is `08f558b5`;
the merge also contains previously accepted printing source and is deliberately
not the production image identity for this release.

[Exact candidate CI](https://github.com/rajeshr188/rokkad/actions/runs/39653537891)
and [combined integration CI](https://github.com/rajeshr188/rokkad/actions/runs/39654347590)
pass all eleven required jobs. All 17 health regressions, 106 focused closing
regressions and 22 original-document preservation checks also pass. Exact-image
desktop/mobile review has no JavaScript errors and submits review actions only.
The full Loans suites pass 3,045 candidate tests and 3,106 combined integration
tests. The merged main tree exactly matches the tested integration tree.

During the guarded switch, canonical full-row fingerprints, including release,
custody and change-log evidence, are unchanged. Financial/policy/grace samples
match before and after. The write pause is 392.974 seconds;
the predecessor is retained and no database restore occurs. Post-release checks
verify 2,031 runtime files per reader, six timers, four scheduled-reader bindings,
two public hashed picker assets, restricted runtime and unchanged risk V13.

The approved existing pre/post encrypted R2 job passes actual remote-download
verification and retention acceptance. The manual health command's installed
Git-source SHA-256 is `84028b1d620a2d20edbbf1bb8388e88bed007e0141128cd49c88da7f7d4192ad`; the earlier CRLF working-copy hash
in the 21 October diagnostic record represents the same normalized source.
It returns **OK** after the new application's restart and completed backup.
Private proofs remain in the matching ignored local/server release directories.

The first staging attempt stopped before mutation because the backup helper had
not been transported; it was copied before the successful switch. The first
post-check SSH session lost its receipt, while its completed server report
recorded PASS. Fresh acceptance reconfirms the running release; no database
restore, release rollback or business correction occurs.

A separate saved platform-mail watchdog report at 19:01 UTC, before this switch,
has `unacknowledged_worker_failure` and withholds its external heartbeat. Its
alert and configuration are preserved. Review the original worker-failure
evidence before acknowledging that latch; this release does not clear it or send
test messages. This is separate from the backup-health command's OK result.
