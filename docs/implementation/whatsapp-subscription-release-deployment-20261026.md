---
status: deployed
owner: project
updated: 2026-10-26
tags: [whatsapp, subscription, rollout, deployment]
related: [whatsapp-subscription-release-preparation-20261026.md, ../plans/whatsapp-workflow-completion-20261026.md]
---

# Owner setup and subscription rollout deployed

The owner explicitly chooses **Deploy and activate bounded rollout** after reviewing
the exact candidate, dates, cohort and shared ceilings. PR 27 merges as
`4b9f2ef5ce35a9ca98575c4354b9d4ddff3dd494` after all eleven required checks pass
in [CI 40341965088](https://github.com/rajeshr188/rokkad/actions/runs/40341965088).
Its runtime source exactly matches reviewed `25709faf3043bdc29bf032ab6eca00b10005772d`.
The primary local checkout is fast-forwarded to the merge after byte-preserving
all eight existing modified documentation files and untracked documents. Only
subsequent scoped documentation updates change those saved working copies.

## Installed result

| Item | Accepted result |
| --- | --- |
| Actual image | `sha256:91a553785949dcb25beb52323aae380e9a57a23864a9ed1a7f4b7f947906038c` on web, monitoring and reports. |
| Public availability | HTTPS 200; public maintenance ends 26 October **20:57:50 IST** after 313.562 seconds (about 5 minutes 14 seconds). |
| Complete release acceptance | **21:02:47 IST**, after actual configuration recovery and post-backup verification. |
| Source/schema | All 2,205 packaged files verify on every reader; zero pending/applied migrations, unchanged dependency/static base, unchanged resource limits and restricted runtime role. |
| Data and pages | All 89 canonical table comparisons equal during paused cutover; 15 financial samples, 30 loan screens, ten billing screens and six collection comparisons pass read-only. |
| Scheduled readers | Three mail-worker commands plus health align to the exact image. Existing scoped receipt workers remain active and successful. |
| Installed sender checks | Both actual setup and subscription paths pass in their systemd hardening with `--check`; provider requests are GET-only. |
| Recovery | Exact image/layer recovery and off-server byte verification pass. All 94 actual installed configuration members decrypt and match using the established key. No new custody task or private key on the server. |
| Backups | Full pre/post operational backups and remote-download/retention checks pass. Health retains only the pre-existing low-disk warning, about 6.14 GiB free. |
| Credentials and other flags | Web has no outbound token and dispatch remains false; separate systemd credential supplies the sender. Identity/SMS/service/customer activation stays off. |

No customer database is restored or reversed. No trial, payment, mandate, test
request or outgoing message is created by deployment. The previous compatible
image/configuration remain available; retained rows/reservations are never reset.
The provider review JSON describes its dated approval checkpoint; it is not a
live activation flag. Current runtime status is this deployment record plus the
installed policy/bindings.

## Approved live controls

Policy `owner-updates-20261027-v1` is installed in web/readers and both sender
bindings. It admits setup, trial started, recorded Rokkad subscription payment
and current-trial ending for exactly:

- JCL: Workspace 1, canonical owner 1.
- JSK: Workspace 2, canonical owner 1.
- Lakshmi Pawn Broker: Workspace 3, canonical owner 4.

The window is **27-29 October 2026, 09:00-18:00 IST** each day. Both timers are
enabled and their next run is **27 October 09:00 IST** (03:30 UTC). The subscription
timer has an explicit dated override; no persistent catch-up or automatic extension
is added. The two workers share **three total first attempts/day, two/contact and
INR 10/day reserved**. These are aggregate ceilings, not per-worker allowances or
a promise of actual provider billing. Existing 26 October consumption is unchanged.

Setup still requires a fresh owner-reviewed request and preserves one source per
Workspace/contact/enrollment revision. Subscription requires genuine category
consent before a new eligible trial/payment source or current-trial reminder.
Historical/capture sources never backfill or promote; a continuity extension is
not a trial. Failed/accepted/uncertain attempts retain their evidence/reservation;
no automatic retry is introduced. STOP and late receipt processing retain their
existing independent contracts.

## JCL owner choice verified after release

The owner reports saving the JCL subscription choice. Restricted read-only server
verification at **21:04:11 IST** confirms:

| Workspace | Pairing / choices | Delivery evidence |
| --- | --- | --- |
| JCL | Verified revision 9, current sender binding; setup **true**, subscription **true**, service **false**. | The same three historical deliveries/attempts; Delivery 3 remains Read. Saving the choice creates no message. |
| JSK | Shared owner's pairing current; all category choices false. | No delivery/attempt. |
| Lakshmi | Owner unpaired; all choices false. | No delivery/attempt. |

Owner consent is saved through the authenticated product form, independently of
deployment permission. Do not switch other Workspaces' choices on their behalf,
repeat pairing, manufacture a billing fact or send another JCL setup test. Native
new eligible sources during the approved window can now use the subscription
worker. No future budget row exists at final verification.

## Remaining WhatsApp work

The first-attempt service-notice operator command is separately implemented in
[draft PR 29](https://github.com/rajeshr188/rokkad/pull/29), source `5eda2cf4`.
Nine focused real-role/RLS tests and quality checks pass. Its exact four-variable
utility draft remains unsubmitted/unapproved; no service timer/category is enabled.
Complete [service acceptance](../plans/whatsapp-service-notices-20261026.md), then
[Workspace sender/customer onboarding](../plans/workspace-whatsapp-cloud-integration-acceptance.md).
Each Workspace uses its own business sender; the Rokkad platform number is not a
customer-message fallback. SMS/MSG91 stays deferred as FW-034.

Private execution/recovery receipts are retained under
`.tmp/whatsapp-subscription-release-20261026/` locally and the matching
`whatsapp-subscription-20261026-25709faf3043` host directory. Secrets remain outside
Git and are not included in this public implementation record.
