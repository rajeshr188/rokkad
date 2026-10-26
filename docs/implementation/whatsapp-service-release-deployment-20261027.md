---
status: deployed-code-only
owner: project
updated: 2026-10-27
tags: [whatsapp, service, deployment, acceptance]
related: [whatsapp-service-release-preparation-20261027.md, ../plans/whatsapp-workflow-completion-20261026.md]
---

# Reviewed service sender deployed; service sending remains disabled

The owner explicitly approves the code-only release in
`call_e3a40958ca284bc98e3f28231a5c1473`. PR 29 merges as
`c2f193dd93407e519e3c8128ddba781de59bd3a9` after all eleven exact-head gates pass
in CI 40416075683. Production runs application source `15ee6874ecb0a098ffa9c2067a639b15abdfe674`
on exact host image `sha256:f3889dc1714fe5b416a649ae2d1c20ca6c4975837a8e02a13480b98fa47f5767`. Final acceptance ends at 27 October 2026, 05:12:34 IST.

The exact reviewed first-attempt command and separate credential-fed service
helper are installed. The service check-only unit is static/inactive, there is
no service sending binding/timer, and live policy excludes service. Template
`rokkad_service_update_v1` / `1588586743041966` is approved, but approval is not
recipient consent or permission to send a notice.

## Verification

| Check | Actual result |
| --- | --- |
| Source/readers | 2209 hashes match each of web, monitoring and reports; four scheduled mail readers align. |
| Startup/schema | Restricted runtime role, no pending migrations; no migration applied. Dependencies/static unchanged. |
| Data | 89 paused canonical tables match; 15 financial samples match. No database restore or reversal. |
| Pages | 30 loan screens, 10 billing screens and six collection comparisons pass read-only. |
| Senders | Both actual installed owner senders pass check-only validation. Earlier staged service/setup/subscription children pass hardened GET-only readiness. |
| Recovery | Exact image recovered with 30 OCI blobs verified; ciphertext uploaded/downloaded/verified. All 99 actual configuration members decrypt and match with the established key. |
| Backups | Pre/post backup, remote download and retention checks pass. Only the existing low-disk warning remains. |
| Public site | HTTP 200 after cutover; accepted cutover duration 328.833 seconds. |

## Preserved behavior

The exact `owner-updates-20261027-v1` policy and four template mappings remain
unchanged: 27-29 October, 09:00-18:00 IST, three total first attempts/day,
two/contact and INR 10/day reserved across setup/subscription senders.
JCL remains paired at revision 9 with setup/subscription true and service false;
the prior setup delivery remains Read. Other owners' choices are untouched.
Web has no outbound token and dispatch stays false. No new test, source, notice,
backfill, automatic retry, service/customer activation or SMS setup occurs.

## Corrected release probe

The first cutover stops before image switching because a reused read-only probe
still expects JCL subscription consent false. The owner's true opt-in is correct.
The script restores the prior image and public site without a database restore
or schema change. The operator probe is corrected to require setup/subscription
true, service false and current revision. It passes independently while the old
site is open, then the same approved image is deployed successfully. Application
source, authorization and sending scope do not change. First-attempt failure and
rollback evidence remain under `attempt-1-preserved` and local attempt-1 logs.

## Next workflow

Future service activation needs genuine category consent before a real reviewed
notice, plus named dated aggregate policy/binding acceptance across overlapping
senders. Do not manufacture an outage, promote captures or reset daily capacity.
Workspace-owned business sender onboarding/customer channel acceptance follows;
it cannot use the Rokkad platform sender or inherit owner consent. SMS stays FW-034.

Local evidence: `.tmp/whatsapp-service-20261027/deployment-complete.json`,
`live-status.json`, `service-readiness.json`, `probe-correction.json`,
`corrected-readonly-acceptance.json`, `active-configuration-verified.json`
and the retained exact image/configuration recovery receipts.
