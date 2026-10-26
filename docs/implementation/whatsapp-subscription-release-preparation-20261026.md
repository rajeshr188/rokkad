---
status: completed
owner: project
updated: 2026-10-26
tags: [whatsapp, subscription, release, readiness]
related: [../plans/whatsapp-workflow-completion-20261026.md, whatsapp-owner-release-deployment-20261026.md]
---

# Subscription WhatsApp release preparation

The owner requests completing pending WhatsApp workflows while SMS/MSG91 remains
FW-034. This prepares the next no-migration owner-subscription release, preserves
the current setup rollout and introduces no new message or recipient choice.
The candidate is staged and checked. The owner subsequently approves deployment
and bounded activation, and PR 27 merges as `4b9f2ef5` after every hosted gate
passes. The [actual deployment](whatsapp-subscription-release-deployment-20261026.md) is
complete, including both installed sender checks and actual configuration recovery.
Descriptions of unperformed activation below retain the preparation checkpoint.

## Exact candidate and checks

| Item | Verified result |
| --- | --- |
| Source | `25709faf3043bdc29bf032ab6eca00b10005772d`, draft [PR 27](https://github.com/rajeshr188/rokkad/pull/27). |
| Exact host image | `sha256:91a553785949dcb25beb52323aae380e9a57a23864a9ed1a7f4b7f947906038c`. |
| Packaged source | All 2,205 file hashes match the reviewed source. Only five application/script files are added to the 2,200-file live baseline. |
| Dependencies/schema/static | Unchanged requirements/Docker base, zero new or changed migrations, no pending migrations under the actual restricted runtime role, no changed static assets. |
| Worker tests | Ten checks pass on Windows, isolated local Linux and the actual host candidate. The existing complete WhatsApp suite's 270 tests and 20 queue-test rerun remain the application acceptance; the later change is only in wrapper policy admission/tests. |
| Hosted CI | [Run 40341965088](https://github.com/rajeshr188/rokkad/actions/runs/40341965088) follows the exact shared-policy refinement. All eleven required checks pass; the documentation-only job is correctly skipped. |
| Provider | The exact three English BODY-only utility template IDs/bodies are APPROVED; check-only calls verify sender availability and current provider records. |
| Actual sandbox | Ordinary inactive service/timer syntax and the exact future ExecStart script path also verify. Both staged setup and subscription children pass GET-only readiness in a temporary systemd unit with credential isolation, strict filesystem/home protection, bounded read-only containers and read-only DB connections. |
| Recovery | Exact host image recovered and OCI/layer hashes checked (29 blobs), encrypted copy uploaded and downloaded/verified in the existing off-server store. All 94 prepared/current configuration members decrypt and match their hashes using the established key. No new key or custody task. |
| Tariff | The official pricing page identifies the October 2026 schedule; the accepted INR rate-card download remains byte-identical (`780d621cef69...`). The retained download URL is not present literally on the fetched page. This is a dated pinned-card observation, not an unlimited future price guarantee. |

The local image `9ed0ec87c5a4` and actual host image `91a553785949` have different
base image metadata; all 2,205 packaged source hashes match both. Deploy/recover
only the exact host image above. The 11,692-byte reviewed source overlay has hash
`1bf8122e6b6b3e9e4125e03ced4c6dd0bc86e63b08fdf73dadc82eda5fca728c`.

## Shared policy compatibility

Previously the setup sender pinned a setup-only policy and the subscription wrapper
accepted only a subscription-only policy equal to web settings. The wrapper now
accepts setup alongside at least one subscription purpose while pinning the same
complete policy. It still invokes only `process_subscription_whatsapp`, whose
queue excludes setup/service and whose one-attempt guard is unchanged. Its exact
approved mappings contain only subscription templates. Mismatched web/binding
policies still fail closed; no worker secretly overrides the shared budget policy.

A proposed setup sender pins that exact shared policy and still selects only
fresh requested setup deliveries. Proposed mappings retain the existing setup
mapping and add trial/payment/ending. The actual no-send sandbox tests both staged
children with these proposed settings; they do not install ordinary sending units.
The current live policy, timers and saved owner choices remain unchanged.

## Concrete choices ready for review

The staged inputs support two coherent release choices:

| Choice | Result |
| --- | --- |
| Deploy code only | Briefly restart the three application readers, align four scheduled mail readers and rebind the setup sender to the new image. Preserve the installed setup-only 27-29 October policy, mappings and timer. Subscription remains disabled. |
| Deploy and activate bounded subscription rollout | The same compatible code switch plus one shared policy for setup, trial started, recorded Rokkad subscription payment and current-trial ending. Exact scope is below. |

The proposed shared policy is `owner-updates-20261027-v1`:

- 27-29 October 2026, 09:00-18:00 IST; no catch-up or automatic extension.
- Exact canonical bindings: JCL 1/owner 1, JSK 2/owner 1, Lakshmi 3/owner 4.
- Three **total** first attempts/day, two/contact and INR 10/day reserved across
  both setup and subscription workers. These do not become separate worker budgets.
- Fresh genuine sources only. No historical invoices/trials, preview promotion,
  manufactured trial/payment, repeat JCL setup or automatic retry.
- Each Workspace's current owner must explicitly save subscription consent before
  its source. Pairing/setup consent alone is insufficient. All three subscription
  choices are currently false; Lakshmi's owner is unpaired. Do not change them by
  deployment or on another owner's behalf.
- Service announcements and Workspace customer traffic remain excluded. Web keeps
  dispatch disabled and holds no outbound token; the separate sender receives the
  existing limited credential through systemd.

This adds subscription purposes beyond the existing **setup-only** dated approval.
Obtain the concrete release/activation choice after hosted checks pass. No deploy,
ordinary subscription timer, category consent or new message is implied by staging.
No repeated OTP, Meta business registration or recovery-key task is needed.

## Prepared inputs and rollback

Private host directory:
`/home/rokkad/deploy/cutover-20260924/whatsapp-subscription-20261026-25709faf3043`.
Local non-secret evidence is under
`.tmp/whatsapp-subscription-release-20261026/`.

The directory contains current/candidate compose files, current/candidate setup
sender, three mail-reader drop-ins, current/candidate health config, the proposed
combined compose/policy/binding/setup sender, exact templates, inactive subscription
units, source overlay, full source manifest and protected baseline hashes. Receipt
workers continue through the web container name and require no separate token.
The temporary check-only helper/configuration are explicitly named preflight files;
they are not the installed ordinary sender/binding paths.

Deployment must retain current image `7719ee8ea815` and matching compose, sender,
mail/health inputs. Verify every protected live hash and canonical owner/pairing
state again, confirm current backup health, stop only affected timers while switching,
validate source/read-only pages and both sender units in check-only mode, then
restore only the approved timers. Preserve all delivery/reservation history and
use a compatible code/config rollback; no schema reversal is involved.

Final read-only production verification at **20:25 IST** finds all 2,200 baseline
files equal on web/monitoring/reports, zero restarts, HTTPS 200, no pending migrations,
successful receipt workers and the unchanged first setup run at 27 October 09:00.
JCL Delivery 3 remains Read, all attempts/history unchanged, and no future budget
row exists. Backup metadata is fresh with only the pre-existing disk warning;
about 6.14 GiB remains free. Staging makes zero message POSTs and changes no live
service, timer, consent or configuration.
