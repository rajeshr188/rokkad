---
status: historical-candidate-rebuild-required
owner: project
updated: 2026-10-20
tags: [whatsapp, enrollment, release]
---

# WhatsApp pairing refresh correction: 17 October 2026

## 20 October review: historical artifact

The candidate below was prepared against the 17 October `b0d57294` production
baseline. The later counter-workflow release is `17df4ee2`, and maintained main
also contains the subsequent verified CI improvements. This old derived image
and its staged reader/configuration inputs are not a current release or rollback
candidate: promoting them would omit later application changes. Preserve their
evidence, but rebuild the integrated source and revalidate the actual baseline,
readers and protected inputs before any separately selected release. The owner
previously chose to leave the image staged. This review/commit request does not
promote it, activate sending, restart services or refresh Meta/production evidence.
See the [local review](remaining-local-review-20261020.md).

The remaining sections retain the original dated preparation evidence.

Refreshing an enrollment POST previously requested another code and reset an
already paired account to pending. Enrollment now carries the form's contact
revision. The existing serialized account/contact transaction rejects a stale
revision before changing the phone, challenge, verified state or consent. New
GET links check connection status without replaying enrollment. An intentional
number replacement still starts from a fresh form and requires fresh pairing.

## Candidate and scope

Exact source commit: `fa91a47191b74b013bc3780ef5486594303bdece`, on the isolated
local branch `work/whatsapp-pairing-refresh-20261017`. Main and unrelated dirty
work are preserved. The branch is not pushed or merged; no new GitHub CI run is
claimed. Five files change: enrollment form, service, view, preferences template
and enrollment/security tests. Python formatting accounts for much of the diff.
There are no model, migration, lending-record, credential or activation changes.

Built image: `rokkad:wa-pairing-refresh-20261017-fa91a47191b7`, ID
`sha256:64036a39e445c89d28f4f11860cedb6735b0115bae116dd84e7e6ff3bfb603c3`.
It derives from the verified deployed original-rate image
`sha256:00d351bd154c1f68d27d6c5d72302a6b2beb4352e830d8708979d7c62053de98`,
replacing only the five source files. Dependencies are inherited; no package
installation or network access occurs during build. The six-file build archive
(five source files and Dockerfile) has SHA-256
`8cf7275d9864af4f226662cacb689216a353836ca113d70bd49fe28c35a13e21`.

## Verification

- All 37 enrollment/security tests passed in the earlier isolated local database
  run; the disposable database was destroyed. Four new regressions cover missing
  revision, pending-code preservation after the reissue interval, verified pairing/
  consent preservation, and stale versus intentional phone replacement. Packaging
  verifies the committed files match that tested snapshot, accounting for Git
  line endings. The same suite is not redundantly rerun.
- Ruff and changed-file Black pass on the isolated committed worktree. Application
  boundaries pass for 1,262 tracked Python files.
- Both running readers match all 1,947 exact baseline runtime files. The candidate
  matches the expected 1,947-file manifest, including precisely five replacements.
  An initial verifier incorrectly normalized recorded CRLF baseline bytes; exact
  byte comparison was corrected and passed before building. `pip check` passes.
- A temporary candidate container uses the existing restricted runtime role and
  explicit read-only production transaction. Its migration plan is empty, the
  preferences template compiles and the new hidden revision field is present.
- Baseline/candidate JCL contact, contact-event, preference and consent fingerprints
  match. Revision 4 remains verified with the current sender fingerprint and
  setup-only consent; setup requests, deliveries and attempts remain absent.
- Inbound stays enabled, intents/dispatch disabled and outbound token absent.
  Protected configuration and running images are unchanged. The temporary private
  runtime-input file is removed after candidate acceptance.

## Promotion and rollback review

Image-only compose changes for web/monitoring and matching configuration for four
scheduled application readers are staged in the protected release directory.
Compose configuration validates. Static volume, environment, credentials, resources
and commands are preserved. Before-input copies and protected-file hashes are
retained; nothing is installed and no production service has been restarted.
The prior image remains available for rollback.

Promotion will briefly restart web/monitoring and align scheduled readers, with
zero migrations. Verify public HTTPS, restricted role, source parity, safe GET
status links, receive-only settings and JCL pairing/consent after the switch.
Rollback restores the prior image/configuration and removes only this release's
new scheduled-reader overrides. Never reverse schema, re-enroll the owner or
restore older customer data as a code rollback.

This is a prepared candidate, not a deployed release. Private manifests,
qualification, staged inputs and rollback copies are retained under the dated
whatsapp-pairing-refresh-release-20261017 task directories. After reviewing the
production-switch question, the owner explicitly chooses to keep the candidate
staged for now. Do not promote it or restart services without a new instruction;
revalidate the running baseline and protected inputs before any later promotion.
Meta's setup template
remains PENDING at 07:53 UTC on 17 October. This does not enable sending, change
Meta access, adopt retention terms or complete the JCL outbound pilot. See the
[sender checkpoint](../plans/platform-whatsapp-sender-setup-20261014.md) and
[setup reference](whatsapp-setup-reference.md) for remaining pilot gates.
