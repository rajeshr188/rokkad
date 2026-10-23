---
status: operator-custody-accepted-pilot-failed-meta-billing
owner: project
updated: 2026-10-22
tags: [whatsapp, jcl, pilot, operations]
related:
  - whatsapp-receive-only-release-20261022.md
  - ../plans/platform-whatsapp-jcl-pilot-controls-20261020.md
  - platform-whatsapp-privacy-recovery-20261020.md
---

# JCL first real setup message

The owner asks what pairing means, then directs proceeding with the next practical
milestone: one setup-help message to the paired JCL owner. This authorizes
preparing/executing that bounded pilot once its remaining operational gates pass;
it does not reopen broad sending, borrower messaging or historical replay.
The separate production privacy credential/key installation and operational
adoption are explicitly approved next by the owner. Installation and the one
real attempt are complete; delivery fails at Meta's billing/eligibility check.

## Actual outcome: operator setup complete; delivery failed

The owner answers **Approve operator setup and procedure** to the exact scope.
The accepted key and dedicated bucket credential are installed in the approved
root-only locations. The reviewed provisioning script creates only the restricted
privacy role; its login flags, no memberships and non-ownership are verified.
The temporary database-owner connection is removed. Permanent runtime credentials,
application readers and source image remain unchanged.

Two operator-only corrections are necessary. Dropping every Linux capability
initially prevents root from reading the application-owned source; that process
fails before SQL. The replacement short-lived root container adds only
DAC_OVERRIDE, retaining read-only application/mounts and no-new-privileges.
The production settings intentionally pin DB_RUNTIME_* and the web role, so
the maintenance environment uses the existing base settings and its explicit
restricted DB_USER instead. No production settings file changes. The JCL owner
account is not a platform operator; initialization/export use the existing active
platform operator ID 9, with no account creation or elevation. JCL owner ID 1
remains the recipient/source actor. Earlier failed helpers are evidence, not
restart instructions; they refuse existing custody and must not be rerun blindly.

At 15:00 IST the actual seeded production journal is initialized, current JCL
consent evidence is exported, and sequence 1 is published/read back from private
R2. The authenticated receipt is uploaded to the existing owner-only Recovery
Drive folder. Metadata confirms only the owner's permission. Its independently
downloaded 728 bytes match SHA-256
`efc13c142c5e59ea68d9a549bc730328c634e916519ad4ce9f160572223f3bc6`
and authenticate with the accepted key. The protected LocalAppData latest-receipt
register and server custody acknowledgement record that acceptance. This adopts
the attended pilot procedure below, not a public deletion promise or automated
publication monitor. No real removal case or privacy action is performed.

The one authorized native setup request creates Delivery 1 for JCL at revision 4.
At **15:04 IST**, Meta returns HTTP 200 and a real provider message ID. Exactly one
attempt/reservation is committed, with INR 2.497100 reserved under the INR 10 cap.
The authenticated callback at **15:04:21 IST** reports **failed**, error **131042**,
and correlates to that exact attempt. Native reconciliation and the owner history
show **Delivery failed**. No delivered/read or billable-cost receipt is observed;
the application reservation is not a provider invoice charge.

Meta's [official error reference](https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes)
describes 131042 as a payment-method/billing error. After failure, the exact billing
account still shows INR 999.99 available and the funded INR 1,000 payment. Its
messaging-account summary shows INR, Asia/Calcutta, Approved, and **No payment
method found**. These observations identify the billing/eligibility investigation,
not a proven explanation for why funded prepaid credit failed eligibility.
No card/funds/tax setting is changed; the owner's declared unregistered GST status
and blank optional fields are preserved. Do not claim GST caused the failure.

A documented read-only sender health GET at 15:07 IST reports overall LIMITED:
WABA and app AVAILABLE, phone LIMITED with display-name approval pending, and
business LIMITED with verification error 141010. SIP calling errors are unrelated
to this text-message pilot; do not configure calling. This health result does not
establish that verification/display-name status caused 131042 or that messaging
will succeed after payment changes. At this checkpoint no support message/case
has been submitted; the later support continuation is recorded below.

The authenticated setup link opens the correct JCL business setup page. Owner
phone receipt/read and a live STOP check are **not accepted**, since delivery
failed. The earlier phone-check question was issued before the failure callback;
the later callback correction supersedes it. No STOP is needed to prove a failed
delivery. At **15:09 IST**, the closing withdrawal export finds zero new decisions;
sequence 1 and independent custody remain current, with remote readback reverified.
All three permanent readers retain their original container IDs/start times and
restricted runtime role. Creation/dispatch stay off and the outbound token absent.

The one-attempt pilot is closed without a retry. Do not reset counters, delete or
promote sources, silently extend the day, or retry an accepted-then-failed attempt.
Resolve Meta billing eligibility before proposing another explicitly dated pilot
and a supported fresh owner-requested source. Delivery acceptance remains unmet.
Evidence: `.tmp/whatsapp-live-pilot-20261022`; protected server evidence under
`/var/lib/rokkad-whatsapp-privacy`. The initial installation/attempt JSON records
are time-specific; the closing readback owns the final failed delivery state.

## Billing investigation after the owner's non-receipt confirmation

The owner confirms that the message was not received, matching the failed
callback. On the next continuation the exact Messaging account's Payment methods
panel is inspected. It has no listed linked method. Add payment method offers
only UPI; Next leads to **Add funds / Choose amount**, not a separate card/linkage
repair. The form is closed without entering an amount, payment information or
submitting a charge. Do not recommend another top-up or claim that adding a card
is an available/necessary fix based on the generic No payment method found label.

The account's Get support entry opens an issue-description form. It explicitly
states that selecting Next Step agrees to Meta's Beta product testing terms,
AI terms and Privacy Policy. Nothing is entered/submitted. The official Direct
Support link resolves to Page not found for this session; no alternate URLs are
guessed. A private reviewable support request is prepared under the protected
LocalAppData custody directory as `meta-billing-support-20261022.txt`. It contains
the exact failed provider ID, relevant Meta account IDs, timestamp, authenticated
error code and funded-account/UI facts; no recipient number, token, password or
recovery key is included. Sending this to Meta and accepting the displayed terms
require separate explicit instruction. The support form is retained for handoff;
private screenshot evidence is under the pilot task folder. No additional
WhatsApp attempt, billing update or permission change occurs.

The owner subsequently answers **Approve request and displayed terms** to sending
the exact request to Meta's AI-assisted Help and accepting its displayed Beta
testing/AI terms and Privacy Policy. This scope excludes payments, account
migration and message retries. The original browser tab is unavailable; the same
exact account is reopened and the unchanged terms verified. The form limits the
description to 1,000 characters, so a 930-character version retains the relevant
account IDs, exact provider ID/time, authenticated 131042 failure and funded-account
facts. It omits the longer health discussion, not a critical failure fact. Next
Step is selected under that explicit approval. The resulting disabled form is a
submission-in-progress observation; a case number or human escalation is not yet
confirmed. Meta then requests additional details and keeps the initial
description disabled. A clarification identifies this as WhatsApp billing,
repeats the existing messaging/payment-account linkage and funded balance,
describes the API-accepted/131042-failed Utility attempt, and adds the read-only
health facts about pending verification. Automatic approval review rejects the
follow-up submission as sensitive account/billing disclosure beyond the exact
approved text. It is not retried or sent through another channel. Specific
supplemental approval is required before submission; no case number, human
escalation or billing correction is confirmed. The filled form is preserved for
handoff, with screenshot `meta-followup-awaiting-approval.jpg` in the private
pilot task folder. Payments, account migration and WhatsApp retries remain held.

The owner subsequently explicitly answers **Approve Meta follow-up** for the
prepared clarification, same destination and unchanged displayed terms. Next
Step succeeds and Meta incorporates the clarification into the initial
description, classifies the issue as **Failed payment**, then asks for an asset.
The listed **Rokkad** Business Manager portfolio matches the approved portfolio
ID and is selected; unrelated ad/personal assets are not selected. This resolves
the earlier follow-up authorization blocker, but classification/asset selection
alone does not establish a case number, human escalation or billing correction.

The resulting **Get help** section offers only **Visit Facebook Help Center**
and a satisfaction survey. No chat/contact/ticket control or case number is
present; scrolling to the end confirms the survey is the final content. No
survey response is submitted and the generic Help Center is not represented as
an escalation. Screenshot `meta-help-final-no-case.jpg` preserves the final
result. The approved clarification has reached the automated Help flow, but no
human support case or payment-eligibility correction is established. No further
account/billing change, payment or WhatsApp attempt occurs.

### Developer-support access checkpoint

The owner asks what to do next. The signed-in official Developer Support wizard
is checked through Engineering > Troubleshoot a bug or unexpected error >
WhatsApp Business API. Its result contains documentation links only; answering
No to resolution only records feedback. The separate Bugs > Report a Bug route
denies Platform Bug Reporting Tool access and lists developer registration and
an app Administrator/Developer role on an app more than 24 hours old as its
requirements. It does not identify which requirement failed.

My Apps then redirects to **Developer Platform Blocked User Error / Account
confirmation needed**, explicitly citing unusual developer-account activity.
Confirm Account opens the Facebook Security check: SMS confirmation to the
owner's existing number ending 6981. No login code is requested, read or entered
by the agent, and no security settings/roles are changed. The checkpoint is
preserved for the owner to complete directly in the browser; screenshot
`meta-developer-account-confirmation.jpg` and the earlier bug-tool denial are
saved in the private task evidence. Restore that access, then reassess ticket
availability. This account-access observation may explain the support limitation
but does not establish the billing failure's root cause or authorize a retry.

## Pre-attempt verified inputs

Restricted read-only production check at 14:40 IST confirms active JCL/current
owner, verified pairing revision 4, sender binding unchanged, number ending 6981,
setup-only consent and no suppression. Setup requests/deliveries/attempts remain
zero. Migration 0005 is applied. All readers still use the restricted runtime;
outbound switches are false and the outbound token is absent.

The exact prepared controls and setup mapping pass read-only validation against
deployed code at 14:46 IST; no budget row exists for that day. The actual deployed
backup publisher captures the live web environment plus an explicit three-file
deployment allowlist. The proposed operator directories are outside those inputs;
keeping their secrets out of the web environment is part of installation checks.

Meta's exact template GET at 14:42 IST confirms `rokkad_setup_help`, `en`,
`UTILITY`, `APPROVED`, with the unchanged two-parameter body. Billing readback
shows INR 999.99 available and the prior INR 1,000 funded payment. The optional
GST reminder remains untouched; no new billing setup or tax claim is made.

The current official pricing page and freshly downloaded INR rate card are
checked on 22 October. They still specify the 1 October tariff. Download hash is
`780d621cef69bd23b34bc30614a21587c7c530044dc26ae5455d0703407d012f`.
India utility is INR 0.1150 per delivered message before applicable invoice taxes;
the conservative all-category application reservation is INR 2.4971. These are
list-rate/capacity facts, not a provider invoice or delivery acceptance.

The authenticated browser displays the paired number and JCL setup-only choices.
Prepare setup guidance displays the JCL setup link without confirming a source.
Do not click Confirm while its web process remains capture-only.

## Exact message and pilot

Recipient: current paired JCL canonical owner, ending 6981. Sender: the reviewed
Rokkad sender ending 0839. Template parameters: `JCL` and
`https://rokkad.com/w/jcl/settings/setup/`.

> Hello! You requested setup guidance for JCL in Rokkad. Open your Workspace setup: https://rokkad.com/w/jcl/settings/setup/. For help, email support@rokkad.com. Reply STOP to stop Rokkad WhatsApp messages.

Prepared date: 22 October, 09:00 inclusive to 18:00 exclusive Asia/Kolkata.
Execution must still be in the future relative to the actual command time;
the window never authorizes backdating a source. If approval arrives too late,
do not send or silently extend the date. Platform/contact caps are one attempt
each, purpose setup only, daily application reservation budget INR 10. A rejected,
failed or unknown attempt consumes the allowance; there is no replacement send.
Private prepared controls are in `.tmp/whatsapp-live-pilot-20261022/pilot-controls.json`.

Use a short-lived standalone process from the exact deployed image, existing
restricted runtime DB role and unchanged inbound/sender fingerprint. Pass the
approved template/API version/control/reference inputs only to that process.
Create a fresh reviewed setup request through the existing owner services, then
dispatch only its exact Workspace/delivery IDs through the existing command.
The permanent web/worker flags remain off and their outbound token absent.
No scheduled dispatcher/reminder/service job is installed. Keep real receipts
arriving through the existing authenticated inbound endpoint; correlate through
the existing reconciliation path. Review the actual result and the setup link.
Owner-observed phone receipt/read and a manual STOP check remain explicit
acceptance observations, not facts inferred from template approval.

## Adopted attended pilot operating procedure

Reference: `rokkad-platform-whatsapp-jcl-pilot-ops-20261022-v1`.
Responsible operator/custodian: Rajesh Rathod. Support: `support@rokkad.com`,
already selected by the owner. This is an attended one-message pilot, with
support-assisted removal and no automatic purge or public-policy replacement.

1. Honor STOP/preferences/disconnect immediately using the supported services.
   Verify requester authority and exact scope before historical minimisation.
   Aim to acknowledge support within three working days and respond within the
   existing public notice's one-month period, explaining exceptions honestly.
2. Inventory sanitized pilot diagnostics; review eligible routine copies on
   21 November 2026 (30 days after closure on 22 October). Review minimal
   messaging/case evidence on 22 October 2027, or earlier when a verified request
   requires assessment. These are manual review dates, not guaranteed deletion.
   Retain only justified linkage/STOP/capacity evidence with a dated reason.
3. Use the deployed reviewed privacy manifest/prepare/apply workflow, with its
   separate restricted maintenance role. Never use ordinary runtime SQL to erase
   immutable evidence or report partial field removal as full anonymisation.
4. Initialize only the actual seeded production lineage using the already accepted
   32-byte key. Publish encrypted journal/checkpoint to private
   `rokkad-whatsapp-privacy` in R2, verify remote readback and preserve immutable
   object names. Keep each authenticated receipt in the owner-only Rokkad Recovery
   Drive folder and a protected local case-register/latest-receipt record outside
   OneDrive/Git. Download and authenticate the independent receipt before marking
   a publication accepted; a matching older pair cannot establish latest state.
5. Check pending withdrawal exports before and after the attended pilot and while
   observing STOP/status. Export/publish any new withdrawal promptly during the
   attended session. No background publication monitor or unattended sending is
   claimed. A failed publication keeps the case pending and sending off; STOP
   continues to take effect immediately in the live database.
6. A historical-removal case requires an independently acknowledged prepared
   receipt before apply and a completion receipt afterward. No real removal case
   or deletion is authorized by this initial installation.
7. Keep existing database/release backups and their exceptions. Recovery must
   invalidate restored enrollment and replay independently recovered decisions
   before callbacks/sending resume. No new restore drill is required for this
   pilot, and installing custody is not replacement-host bootstrap acceptance.
8. The bucket credential expires 21 November. Review/renew access only through a
   separately authorized action. No automatic renewal, cleanup or schedule is
   installed. Keep the accepted paper/Drive key copies and separate passphrase
   custody intact; do not print or upload a plaintext key.

## Approved separate installation scope

Provision exactly `rokkad_whatsapp_privacy` using the deployed reviewed
`scripts/provision_whatsapp_privacy_role.py`. It is a non-owner LOGIN with
NOSUPERUSER, NOBYPASSRLS, NOCREATEDB, NOCREATEROLE, NOREPLICATION and NOINHERIT;
no memberships or ownership. It has selected read grants, column-limited
contact/delivery transitions and append-only privacy evidence. It is absent from
web/worker environments and cannot change financial/source records. Its password
is newly random and held in an operator-only file; it is never displayed.

The existing database-container schema-owner secret would be used once, solely
to run that reviewed role/grant provisioning, with a temporary private connection
file removed afterward. The earlier migration-only credential approval has ended
and is not authority for this use. No credential rotation, ownership reassignment
or user membership change is part of this scope.

Install the existing accepted journal key and existing bucket-only R2 credential
at `/etc/rokkad-private/whatsapp-privacy`, root-owned 0700 directory/0600 files.
Use `/var/lib/rokkad-whatsapp-privacy` for encrypted journal/checkpoint/receipts.
Both paths are presently absent. Verify ancestors and refuse unexpected existing
files/symlinks. Check the actual backup capture inputs before installing secrets;
these must stay outside ordinary runtime/database backup inputs. Do not reuse
the database backup key/token. Initialize/publish only the real production
lineage, then verify the independent receipt before any pilot activation.

Evidence remains under `.tmp/whatsapp-live-pilot-20261022`. No new code release,
financial mutation, public deletion promise or additional recovery drill is needed.
