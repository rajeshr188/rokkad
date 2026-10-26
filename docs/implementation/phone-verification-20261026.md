---
status: local-candidate
owner: project
updated: 2026-10-26
tags: [phone, verification, sms, whatsapp, onboarding]
---

# Phone verification implementation and release preparation

[Draft PR 28](https://github.com/rajeshr188/rokkad/pull/28) publishes tested source
`88cd64a5` from `.worktrees/phone-onboarding-20261026`. Main's application baseline
is preserved; use that candidate worktree/branch for further implementation.
Hosted full CI is running at the publication checkpoint; production is unchanged.

The owner accepts implementation on 26 October. This candidate collects business
numbers without blocking ordinary setup, separates account/Party proof and records
customer messaging choices independently. No production change or live SMS occurs.

## Source and evidence

Company stores business contact/proposed sender plus a database-maintained number
revision. Both creation forms and the existing profile form normalize new input.
The business setup, notification settings and connection pages display pending or
verified state. The existing encrypted integration adds a configuration revision
and exact Meta phone readback evidence; credential/identity/enabled-state changes
invalidate that evidence. The check reads only `id`, `display_phone_number` and
`code_verification_status`; it does not claim business/WABA ownership review,
registration, template approval or actual delivery acceptance.

AccountPhoneChallenge is global, self-only and unrelated to Workspace roles.
PartyPhoneChallenge and PartyContactConsent are directly Workspace-owned, have
forced RLS/registry coverage and same-Workspace/contact/revision insertion guards.
Database triggers preserve source evidence, bound guesses and prevent claim reset.
Successful proof does not set Party KYC or the legacy `is_verified` boolean.
Changes to the phone/subject increment a database revision even through bulk SQL,
so changing back cannot revive old proof or consent. Party merge retains historical
source evidence while its moved contact needs fresh checks.

Numeric SMS codes are derived from a random challenge UUID and a separately salted
server HMAC; only keyed comparison evidence is stored. The worker derives the code
in memory. No plaintext code, provider response body or authentication key is saved
in attempts/logs. Six-digit input is hidden from Django POST error reports. A server
secret rotation safely invalidates pending codes; it does not create new proofs.

Customer WhatsApp callbacks reuse existing HMAC and explicit phone-ID checks, then
consume only the new opaque command or STOP. No borrower text/message bodies are
retained by the new handler. Proof binds both sender configuration and business
number revisions. STOP has deduplicated append-only withdrawal evidence; later
verification cannot clear it. Ordinary callback receipts remain independent.

The current customer sender gate defaults off. Even if separately enabled, it
requires the current Workspace sender, explicitly selected Party contact, exact
recipient number, WhatsApp control proof and separate requested-document consent.
Legacy recipient consent flags or matching numbers alone cannot satisfy it. Old
loan notices are not promoted into this new narrow purpose.

## SMS provider candidate and registration

**Owner decision, 26 October:** MSG91 is now selected for the first pilot. The
[provider onboarding plan](../plans/msg91-phone-verification-pilot.md) records the
signup handoff, price observations and remaining approval/registration steps.
The original technical-candidate assessment below remains its implementation basis.

Prepare **MSG91 SMS Flow** as a concrete technical candidate. It supports one
server-side POST with template variables, allowing Rokkad's challenge to remain
bound to its actual account/contact rather than trusting a number-only provider
verification result. This is not a purchase, an account signup, a price agreement
or a live provider endorsement based on tested delivery.
[Official Flow request](https://docs.msg91.com/sms/send-sms).

Before activating an Indian pilot, finish the applicable Principal Entity,
sender/header and content-template registration, plus the required provider chain
mapping. Confirm the intended account/customer confirmation service and template
with the provider. TRAI's sender guidance includes OTP in the registration
requirements. No exemption is inferred from Rokkad's Udyam certificate or Meta
verification. [TRAI sender guidance](https://www.trai.gov.in/advice-to-senders),
[MSG91 DLT guidance](https://msg91.com/help/dlt-registration-in-india/dlt-faqs).

Proposed SMS copy for provider/template review:

> Your Rokkad phone confirmation code is {OTP}. It expires in 5 minutes. Enter it
> only in the Rokkad phone check you requested.

Configure the Flow variable as `OTP`. Never place the code, key or number in URL
query parameters. Provider HTTP acceptance means queued, not delivered/verified.
There is no SMS fallback to WhatsApp or general Notify SMS activation.

## Disabled settings and worker

All new activation flags default false. Tests explicitly clear inherited SMS keys.

| Setting | Meaning |
| --- | --- |
| `PHONE_SMS_ENABLED` | Explicit SMS activation after separate pilot acceptance |
| `PHONE_SMS_REGISTRATION_REFERENCE` | Non-secret accepted registration/template review reference |
| `PHONE_SMS_MSG91_AUTH_KEY` | Protected server credential, never Git/browser/chat |
| `PHONE_SMS_MSG91_TEMPLATE_ID` | Configured Flow template with the OTP variable |
| `PHONE_SMS_WORKER_DAILY_LIMIT` | Maximum claims/day **per Workspace**, plus a separate global account partition; zero stops delivery |
| `WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED` | Customer-initiated challenge acceptance, separate from existing owner pairing |
| `WORKSPACE_WHATSAPP_CUSTOMER_MESSAGING_ENABLED` | Separate customer transport acceptance; remains off |

No scheduler is installed. An authorised active platform operator may run the
bounded native command with exactly one explicit scope:

```text
python manage.py process_phone_sms --operator-id <operator> --account-id <account> --limit 1
python manage.py process_phone_sms --operator-id <operator> --workspace-id <workspace> --limit 1
```

Web/worker runtime uses the restricted role. Each challenge's claim commits before
network IO; scopes are serialized for their daily cap. One claim makes at most one
provider call. Interruption/timeout leaves claimed/unknown, which cannot requeue or
retry. A new requested challenge uses its own cooldown/limits and invalidates older
pending checks. Phone changes during an in-flight call can still allow the already
claimed SMS to arrive at the old number, but that code cannot verify the new number.
No unlimited or automatic resends are implemented.

The cap is a reservation count, not a money budget or invoice. A separately dated
pilot must specify cohort, worker invocation, price/budget, time window, support
and acceptance before any settings are enabled. Existing owner-message INR 10
controls do not authorise this new SMS service.

## Verification and release boundary

The final combined run passes **246 tests** across account/profile security,
onboarding journeys/creation/access, Orgs, Notify, phone flows and registry checks.
It includes restricted-role forced RLS/parent guards, SMS committed claim/no-retry
and scope caps, number changes/replay, separate consent, authenticated WhatsApp
challenge/STOP, ordinary pending creation and retained-evidence downgrade guards.
Provider calls use fictional mocks; no real SMS or customer WhatsApp is sent.
`makemigrations --check --dry-run` reports no drift; Ruff, changed-file Black,
import-boundary and current documentation checks pass (3,266 links / 879 files).

Eight additive migrations (schema plus guards across Accounts, Orgs, Party and
Notify v2) are required. No current schema or production data has been migrated.
Run owner-only migrations after actual table-owner/runtime-grant checks and an
isolated current-backup migration rehearsal. New sensitive phone evidence is not
a generic Workspace export or verification flag to copy during import/restore.
Retain proof/consent until an explicit compatible privacy/erasure process is
implemented; no fixed deletion promise is introduced by these guards.

Next release sequence: finish local regressions, review the source/diff, prepare
the exact image/recovery/migration candidate and deploy with all new live flags
off. Preserve the separately approved existing setup sender image bindings,
dates/cohort/caps. Provider registration and Workspace-specific Meta acceptance
can then support a new bounded live verification pilot. Customer dispatch still
requires permitted-use review and durable dispatch/reconciliation acceptance;
this code is not a blanket approval for borrower messages.

See [the user flow](../flows/phone-verification-and-workspace-whatsapp.md),
[decision](../adr/2026-10-26-phone-control-and-messaging-consent.md) and
[original investigation](../plans/phone-number-verification-20261026.md).
