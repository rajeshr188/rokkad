---
status: completed
owner: project
updated: 2026-10-27
tags: [whatsapp, service, release, readiness]
related: [whatsapp-service-template-submission-20261027.md, ../plans/whatsapp-service-notices-20261026.md]
---

# Reviewed service sender: code-only release preparation

The owner-approved [code-only deployment](whatsapp-service-release-deployment-20261027.md) is complete. Preparation descriptions below retain their dated checkpoint; no service activation is included.


The service template is approved and the independent sender passes GET-only
acceptance in the actual hardened systemd sandbox. This prepares a code-only
release of PR 29. It does not activate service messages or extend the existing
owner setup/subscription rollout.

## Accepted source and provider

| Item | Verified result |
| --- | --- |
| Application source | `15ee6874ecb0a098ffa9c2067a639b15abdfe674`; subsequent `20f64a45` changes documentation only and passes every hosted gate in CI 40405916679. |
| Exact host image | `sha256:f3889dc1714fe5b416a649ae2d1c20ca6c4975837a8e02a13480b98fa47f5767`. |
| Packaged source | All 2,209 file hashes match; no dependency, static or migration change. |
| Tests/startup | 22 wrapper cases pass on Windows, isolated Linux and host; nine command/RLS cases pass within the complete green hosted source. Restricted-role read-only startup loads the service command and finds no pending migrations. |
| Service template | `rokkad_service_update_v1`, ID `1588586743041966`, English `en`, UTILITY, exact four-variable BODY. Meta UI shows Active - Quality pending; authenticated API checks require and verify APPROVED. |
| Actual sender sandbox | Service, subscription and setup children all pass GET-only readiness using the existing limited systemd credential, read-only restricted-role connections and read-only/capability-dropped candidate containers. |
| Exact image recovery | All 30 OCI blobs/layer hashes verify, the exact image is recovered, and ciphertext is uploaded/downloaded/verified in the existing off-server store. No private key reaches the server. |
| Prepared input recovery | 101 current/candidate members are encrypted, uploaded, downloaded, decrypted with the established key and matched by hash. No new key/custody task. |

Exact service body:

> Jai Mataji Sa.Rokkad service notice: {{1}}. Impact period: {{2}} to {{3}}. Help: {{4}}. For assistance, email support@rokkad.com. Reply STOP to stop Rokkad WhatsApp messages.

The readiness check uses a clearly named prospective check-only policy containing
service alongside setup/subscriptions, with the same cohort, dates and aggregate
ceilings. That policy and service template mapping exist only in temporary check
inputs, not in live readers or ordinary sender bindings. No management dispatch
command is called and no source, attempt or reservation is created. Actual provider
approval is not recipient consent or a service activation decision.

The temporary helper initially hit ProtectHome when placed under `/home`; it uses
the established `/opt` and `/etc` pattern while keeping protection enabled. Raw
setup-child extraction also omitted the host's datetime import; the check harness
restores it. All three checks subsequently pass. No live application fix or
relaxed validation is needed.

## Concrete code-only switch

If approved, merge the reviewed candidate and briefly restart the three readers
on this exact host image. Align the three scheduled mail senders and health
reader, and rebind the existing setup/subscription sender image references.
Install the reviewed service helper/check-only unit without a sending binding,
timer or enabled service sender.

The live `owner-updates-20261027-v1` policy, four existing template mappings,
27-29 October 09:00-18:00 IST window, three total first attempts/day, two/contact
and INR 10/day reservation ceiling remain byte/semantically unchanged. Preserve
owner pairing, category choices and all delivery/reservation history. Web retains
dispatch=false and no outbound token. No migration, backfill, manufactured source,
test, service/customer activation or SMS installation is included.

The exact prior image `91a553785949` and current compose, setup sender,
subscription binding/wrapper, scheduled reader/health inputs are retained for
rollback. Private candidate/rollback inputs are under:

`/home/rokkad/deploy/cutover-20260924/whatsapp-service-20261027-15ee6874ecb0`.

Before switching, compare protected live hashes and current source/owner/pairing
state again, confirm backup health, pause only the affected schedules and record
canonical paused parity. After switching, verify all reader hashes, read-only
financial/application samples, both ordinary senders in check mode and late
receipt processing before restoring only approved schedules. Existing low-disk
backup warning remains; staging has more than 6 GiB free.

## Separate service activation

No real incident/maintenance notice is selected. Current service category choices
remain false. A future first service activation needs genuine category consent
before a real reviewed source, named dated scope and coordinated aggregate
policy/binding updates across every overlapping sender. Never change/reset a
consumed daily fingerprint, promote old capture history or retry an unknown
attempt. An arbitrary test is not needed to manufacture a service event.

After this code release, Workspace-owned sender onboarding/customer channel
acceptance follows; it cannot inherit the Rokkad sender or owner consent. SMS
remains FW-034. Do not restart business registration or recovery-key custody.

Local evidence is `.tmp/whatsapp-service-20261027/`: `host-staged.json`,
`service-readiness.json`, `code-release-prepared.json`,
`prepared-inputs-verified.json`, `recovery-f3889dc1714f.json`,
`remote-image-verified.json` and `meta-template-active.png`.
