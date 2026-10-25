---
status: active
owner: project
updated: 2026-10-24
tags: [billing, razorpay, rehearsal, operations]
related: [../plans/subscription-monetization-rollout.md, ../flows/subscription-checkout.md]
---

# Isolated Razorpay billing rehearsal

This Windows-only rehearsal exercises Orders checkout and the implemented
recurring flow in fictional Workspaces. It does not activate production billing.

## Current compatibility and held-access check (24 October)

The preserved database remains `rokkad_baseline_rehearsal_billing_20260927`.
A restricted-role, repeatable-read/read-only schema review at **16:33 IST** finds
**102 pending migrations** against today's worktree. No Subscriptions or platform
mail model columns are missing. Newer account `UserProfile.ui_density`, WhatsApp,
Loans and other application schema are absent; the uncommitted Party sandbox table
is also absent. The September statement of zero pending migrations below is historical.
Do not launch today's whole web app against this database or apply all current
migrations merely to clear its warning. A fresh browser attempt should use a
separately prepared current-schema fictional database and reviewed source snapshot,
preserving these original paid fixtures and their real provider identities.

The command path is independently verified with current code: at **16:34 IST**,
real provider invoice/payment/agreement/plan GETs validate both original held
cycles (3 and 5), and `apply_held_period` rejects each with the exact not-yet-started
error. Neither the clock nor stored/provider dates were changed. Each call ran in
a transaction that unconditionally rolled back, with before/after fingerprints
equal for Invoice, Payment, RecurringCycle, Subscription, SubscriptionEntitlement,
RecurringAccessResolution, SubscriptionEvent, RecurringAgreementEvent and Delivery.
There are still ten invoices/payments/deliveries, eight cycles and no resolutions.
This proves early rejection only, not due-period application or a shorter test.

Both held periods start **28 October 2026 at 00:00 IST** and end **28 November at
00:00 IST**. Their existing subscription ends match the held starts. Fresh
provider GETs also confirm the 30 September scheduled attempt is Expired/zero paid,
the earlier failure simulation remains Captured and the annual recurring final
payment/invoice remain Created/Issued. Do not reuse the expired attempt or
reinterpret the captured payment as failure acceptance.

No test server/tunnel was started and no migration, authorization, charge, email
or production setting change occurred. A future due application must refetch
provider facts, current subscription revision and eligibility at execution time;
this checkpoint is not future authority. The shorter rehearsal still requires
working provider authorization, real pre-start capture, early hold/replay checks,
then real-time due application/idempotence and separate failure/recovery evidence.
See [the current pilot checklist](../plans/monthly-billing-pilot.md#current-checkpoint-public-monthly-billing-active-25-october).

Ignored evidence: `outputs/billing-schema-review-20261024.json`,
`outputs/billing-held-inventory-20261024.json` and
`outputs/billing-early-hold-check-20261024.json`. The startup instructions below
describe the original environment, not a currently running process or a verified
compatible browser environment today. Test tax remains illustrative; the separate
live pilot has confirmed unregistered seller treatment and zero customer GST.

### Fresh shorter-test environment prepared (24 October)

**Owner-requested retry (17:40 IST):** the owner says retry instead of sending the
prepared support follow-up. GET at 17:39:36 confirms no capture. One more Dashboard
Charge as success is submitted; it reports the same failed/scheduled-retry message.
GET at 17:40:09 reveals this advances the simulated cycle instead of retrying the
same invoice. New invoice `inv_TrjxnMEZy9wDJZ`, order `order_TrjxnYVyqnfFI0`,
payment `pay_TrjxoldYwvrbLX` remain Issued/Created for INR 176882 paise, zero paid.
Its period is `1795458600` to `1798050600` (24 November to 24 December midnight
IST). The first invoice/payment remain unpaid and unchanged. Agreement stays
Active, paid_count 0, auth_attempts 2, remaining_count 1. No third simulation is
submitted. The actual second unpaid invoice is rejected at 17:40:38 with no
financial/access/receipt mutation; ignored `unpaid-retry-guard-acceptance.json`
records the nine equal fingerprints and zero counts. Screenshot:
`outputs/billing-short-retry-result-20261024.jpg`. The support draft remains
unsent; the owner has not authorized it. Neither attempt proves captured renewal,
terminal payment failure/recovery or shorter held-access acceptance.

**Single simulated charge result (17:38 IST):** the owner authorizes continuing
with the retained admin email. One Charge as success click is submitted at about
17:37 IST. Dashboard reports **Charge attempt failed. A retry is scheduled.**
GETs at 17:37:01 and 17:38:08 retain:

- Agreement `sub_TrjJAXOVTf9q2G`: Active, paid_count 0, auth_attempts 1.
- Invoice `inv_TrjuV2jYJ3tyQ1`: Issued, amount 176882 paise, amount_paid 0.
- Order `order_TrjuVBqBJ73D5d`; payment `pay_TrjuWrbePuKZWm`: Created,
  amount 176882 paise, refunded 0, card method, no populated error fields.
- Exact invoice period: start `1792843295`, end `1795458600`; no paid_at.
- Customer notifications remain false; no second simulated charge is submitted.

The start had passed during the clarification wait. The agent should have checked
the clock before submitting, and this due-period attempt cannot establish an early
financial hold. Preserve the real dates and existing provider identity. Do not
re-time it, insert synthetic paid facts, or treat Active as payment evidence.
At 17:37:48, the existing reconciliation service rejects the actual unpaid invoice
with its exact not-paid error. The provider Active status is recorded separately;
all local financial/access/subscription/receipt models remain empty. Nine model
fingerprints around the rejected reconciliation are unchanged and the probe always
rolls back. Evidence: ignored `unpaid-guard-acceptance.json` and `observations.jsonl`
under `.tmp/billing-short-20261024/`. This proves unpaid-access protection, not
capture, genuine failure/recovery lifecycle, or shorter held-access acceptance.

#### Prepared support follow-up — not sent

Destination: existing Razorpay technical ticket 21146138, referencing 21146171.
No message is sent without explicit owner authorization.

> Following your 2 October guidance, a fresh scheduled subscription successfully
> authenticated using your documented domestic Visa test card and hosted demo-bank
> Success flow. One Dashboard Charge as success then displayed “Charge attempt
> failed. A retry is scheduled.” At 24 October 2026 17:38:08 IST, subscription
> sub_TrjJAXOVTf9q2G is Active with paid_count 0; invoice inv_TrjuV2jYJ3tyQ1 is
> Issued with INR 0 paid; order order_TrjuVBqBJ73D5d has payment pay_TrjuWrbePuKZWm
> in Created for INR 1,768.82, with no populated error fields. The frozen start was
> 17:31:35 IST; the first simulated charge was around 17:37 IST. One separately
> authorized Charge as success retry at 17:40 IST produced the same failure message
> and advanced to the next period, creating invoice inv_TrjxnMEZy9wDJZ and payment
> pay_TrjxoldYwvrbLX, also Issued/Created and zero paid. Agreement paid_count is zero,
> auth_attempts two, remaining_count one. No third simulation is submitted.
> Please investigate these exact payments and confirm whether either
> should still settle, whether the displayed scheduled retry runs in Test Mode,
> and the supported way to obtain a captured scheduled-cycle invoice in Test Mode.
> We also need to test a captured payment before a future period starts: does the
> current Test Mode simulator support this, preserving the scheduled billing_start?
> If not, please confirm that limitation explicitly. We are not asking you to
> initiate any live payment. These are Test Mode IDs only; no real card, API key,
> PAN or customer contact data is included.

**Authentication result (17:15 IST):** following the owner's demo-bank Success
click, real API GET at 17:13:28 reports Authenticated for `sub_TrjJAXOVTf9q2G`,
zero paid cycles and no invoices. The hosted page loosely calls the subscription
active, but provider API and Dashboard agree Authenticated; use those actual
states. At 17:15:06, the existing owner reconciliation service records authentication
in the fresh restricted database. Invoice, Payment, RecurringCycle,
RecurringAccessResolution, Subscription and Delivery counts all remain zero.
Authorization alone does not grant access. Evidence is in ignored
`.tmp/billing-short-20261024/authentication-acceptance.json`.

Dashboard Charge this now opens the explicit test success/failure dialog. It is
not yet submitted. Both UI and GET show the provider retained admin@rokkad.com,
despite the fictional email filled in the initial checkout. The reopened flow
preserved the fictional phone but did not preserve the fictional email. Actual
customer_notify is false. The discrepancy is disclosed and owner approval to
continue this one simulation with the retained email is requested; no email send
or live payment is included. Do not claim all persisted contacts are fictional.

**Attended continuation:** the owner corrects the wrong-account login. The new
merchant `acc_TghSKSMs2sGxxV` has approved rokkad.com and, in Test Mode, loads
the existing expired subscription and exact test plan. The pinned application
creates one agreement `sub_TrjJAXOVTf9q2G`, local ID 1, request UUID
`b7096ca3-eaf9-42f5-a10c-3711dc954f99`, at 17:01:35 IST. Frozen start is Unix
`1792843295` (**24 October 17:31:35 IST**); total count is three, but approval
permits only one simulated cycle. The attempt is persisted before the provider
POST; it must not be re-created or re-timed. Hosted link is taken from the actual
dashboard, shows Rokkad/Test Mode/INR 5, and uses the official fictional card ending
4366 plus fictional contact details. Two placeholder phone formats are rejected
before the valid-format fictional contact is accepted. The owner specifically
approves the offered Skip OTP step after automatic review initially rejects it.
At 17:03:43 IST, provider GET still shows Created, zero authorization attempts,
zero paid cycles and no invoices. Actual authorization/capture/hold acceptance
remain pending. No tunnel, callback setup or email is initiated for this attempt.

The approved Skip OTP action proceeds to the test card's bank verification. The
offered Pay on bank's page opens the actual Razorpay mock bank with Success/Failure
controls. Thus this hosted attempt gets beyond the earlier blank bank page. Two
documented browser input methods time out on Success, and screenshot capture of
that popup also times out. Checkout displays Processing; GET at 17:04:41 IST still
shows Created/zero paid/zero auth attempts/no invoices. The popup retains its two
buttons, so completion is uncertain, not failed or captured. The owner is asked
to click Success once on the existing demo popup. Do not create another agreement,
resubmit card details or call this actual authorization acceptance yet.

At 17:09 IST the owner asks for help locating the bank tab. Browser inventory
initially confirms it, then it disappears during the handoff. The parent checkout
explicitly reports **Payment could not be completed / payment cancelled**, with
Try again available. The supported window-focus action is used; active-tab update
is unsupported and is not bypassed. No new bank page is fabricated from its URL.
GET at 17:09:12 IST confirms Created, zero paid/auth attempts and no invoices for
the existing agreement. No retry, new agreement or schedule change is performed.

At 17:11 IST, after the owner finds the parent tab, its actual UI has reopened the
payment-options form for the same agreement. Fresh GET again confirms zero paid
and authorization counts/no invoices. The same approved fictional authorization
is continued with the official test card and the already approved Skip OTP option;
no new agreement or changed start is submitted. Pay on bank's page opens a fresh
demo tab with visible Success/Failure controls. The owner receives exact Chrome
tab-search instructions and is asked to click Success once, keeping both tabs
open. This is a continuation after a cancelled checkout, not confirmed payment.

A separate empty database, `rokkad_baseline_rehearsal_billing_short_20261024`, now
has all migrations for committed source `9917fc03`. Source lives in the ignored
`.tmp/billing-short-20261024/source/` snapshot; all **2,172** selected application
and runtime-contract files match the exact Git-export archive bytes. Current
uncommitted Surepass and unrelated work is excluded. No `.env`, old database rows
or borrower data were copied. Existing local credentials are read into process
memory; runtime settings retain Test Mode, loopback and restricted-role guards.

The first migration attempt stopped during startup checks because runtime contract
JSON files were omitted from the source export, before creating any application
tables. Those files were added from the same commit. A database existence/empty-table
check preceded resuming that same database; it was not recreated. Owner-only
`django_project.settings.migration` then completed. The restricted runtime has zero
pending migrations; its ordinary owner billing dashboard renders HTTP 200.

Prepared local fixture: Workspace **1**, `short-monthly-20261024`, named **Rokkad
Short Monthly 24 October TEST ONLY**, non-admin owner **1** with an unusable password,
local Plan **1** / Test binding **1**. The existing provider monthly test plan was
verified by GET and bound at **INR 1,768.82**, retaining illustrative 18% test tax
on INR 1,499 and six-member terms. The passwordless fixture catalog operator was
disabled and its superuser flag removed immediately after binding. There is no new
provider plan, agreement, invoice, payment, mail delivery or granted paid access.
No server or tunnel is running for this fixture; authorization remains off.

The owner approved extending **read-only Chrome** scope on 24 October for one
fictional scheduled INR 5 authorization and one simulated INR 1,768.82 monthly
cycle using the official test card and fictional contacts. Independent read-only
acceptance at 16:47 IST passes: 159 forced-RLS tables, zero pending migrations,
zero financial/access/mail rows, disabled/demoted catalog operator, ordinary
passwordless owner, and the canonical string-valued six-member entitlement.
After sign-in, the owner identifies HANUMANRAM RAJESH RATHOD as Rokkad. The selected
merchant `acc_NPMkbz9zGyASJP` is visibly in Test Mode, but its Home page says account
activation was rejected and Subscriptions shows first-time setup. A direct detail
lookup of `sub_TiA179M8LEPooF` reports failure to load. At 16:56 IST, independent
saved-Test-key GETs successfully retrieve that same expired/zero-paid subscription
and `plan_Th9xnaQk8KlNkN`, named **Rokkad Workspace Monthly TEST ONLY**, monthly,
INR 176882 paise. This is evidence of a likely browser/API merchant mismatch;
it does not prove production activation was revoked. The owner is asked to open
the account containing the existing plan. No credentials, account activation,
catalog or provider subscription are changed. Evidence is retained in ignored
`outputs/billing-merchant-resources-20261024.json`.

The creation helper is prepared and syntax-checked, not executed. Keep the
schedule unfrozen until the attended attempt is ready. Preserve a
single durable request UUID before provider creation; uncertain results reconcile
that attempt rather than repost. The documented dashboard hosted authorization is
a candidate alternative to the earlier blank embedded bank page, not a proven fix.
Mail/WhatsApp remain off and no live keys or real payment method are involved.

Local readiness is **not** provider acceptance. Still required: actual Test Mode
authorization, exact pre-start captured invoice period and future hold, real-time
due application with exact access/entitlements and idempotence, plus the separately
documented failure/recovery limitation or authorized alternative. Do not import the
old paid cycles into this new database or apply them twice.

Evidence is local/ignored under `.tmp/billing-short-20261024/`: source manifest and
archives, both migration logs, database-ready and fixture-ready reports. Setup
helpers are `outputs/prepare-billing-{source,database,fixture}-20261024.py` and
`outputs/verify-billing-source-20261024.py`. These are bounded operator artifacts,
not new application modules or a deployment.

## Environment and boundaries

- Dedicated local database: `rokkad_baseline_rehearsal_billing_20260927`.
  Created empty; no customer or borrower data was copied. All migrations through
  Subscriptions 0012 were initially applied using the owner-only migration settings;
  the recurring increments subsequently applied 0013-0016 in this same database.
- Web and callback settings: `django_project.settings.billing_rehearsal`.
  Restricted runtime grants reuse the existing non-superuser, non-BYPASSRLS role.
  Startup checks passed with no pending migrations. Expected deployment warnings
  concern loopback HTTP/cookies, disabled email and the unused debug toolbar.
- Web: `http://127.0.0.1:8083`. Only the fictional ordinary owner can purchase for
  the `billing_rehearsal` Workspace. The unpublished test plan explicitly sets
  INR 1,499/month, INR 14,990/year and six total members. The existing 18% test tax
  yields INR 1,768.82 or INR 17,688.20; production tax treatment remains undecided.
- Settings reject any database outside `rokkad_baseline_rehearsal_billing_*`,
  a non-loopback database host, or non-Test Mode Razorpay keys. DEBUG and trial
  start are off. Separate cookie names and a local signing key isolate sessions.
  The banner explicitly identifies fictional data and simulated payments.
- Email dispatch is off, SES credentials are blank, Django email is in memory,
  and file storage is local. Paid-receipt intent may be queued in this database;
  it must not be dispatched to fictional recipients.

## Private credentials

`scripts/billing_rehearsal_credentials.py` decrypts current-user Windows DPAPI
files only in process memory. The keys are in
`%LOCALAPPDATA%\Rokkad\private\razorpay-test.dpapi`; a separate
`billing-rehearsal.dpapi` contains the Django and webhook signing secrets.
No credential values belong in repository files, logs, screenshots or chat.
DPAPI requires the original Windows user token; the sandbox token could not
decrypt the file, while execution under the owner account succeeded.

A temporary private `billing-webhook-secret.txt` in that same directory is the
owner's manual dashboard-entry handoff. The plaintext handoff was removed after the
owner configured the webhook; the encrypted original is retained. Browser credential-entry
rules require the owner to enter and submit the webhook secret.

## Public callback

`scripts/billing_rehearsal_webhook.py` serves port 8893 on loopback. Its WSGI
wrapper forwards only signed POSTs to `/subscriptions/webhook/razorpay/`, with
an exact path, no query, bounded Content-Length/body and constant-time HMAC.
Cookies, authorization and forwarded hosts are discarded; the Django handler
also verifies the raw-body signature and records/reconciles event identities.
The wrapper never exposes login, checkout, admin, static files or other URLs.

The owner explicitly approved a temporary Cloudflare tunnel carrying simulated
payment IDs, amounts and fictional contact details. The first automatic review
rejected this transmission without destination-specific approval; the owner
then supplied that approval. The installed official `cloudflared` executable
connects only to `http://127.0.0.1:8893`, with no autoupdate. Never tunnel port 8083.
The temporary URL is in ignored `outputs/billing-rehearsal-tunnel.err.log`.
It is session-specific, not a stable callback for deployment.

In Razorpay **Test Mode**, configure that HTTPS origin plus the exact callback
path, the separate signing secret, and these implemented events only:
`payment.captured`, `payment.authorized`, `payment.failed`, `refund.processed`,
and the now-implemented recurring lifecycle events: `subscription.authenticated`,
`subscription.paused`, `subscription.resumed`, `subscription.activated`,
`subscription.pending`, `subscription.halted`, `subscription.charged`,
`subscription.cancelled`, `subscription.completed`, `subscription.updated`.
The September 28 recurring rehearsal configured all fourteen Test Mode events.
Disable this temporary dashboard webhook before stopping the tunnel after acceptance.

## Start and verify

Set `ROKKAD_REHEARSAL_DB_NAME` explicitly and
`DJANGO_SETTINGS_MODULE=django_project.settings.billing_rehearsal` in a process
running as the Windows user who saved the DPAPI files. Run
`python scripts/start_web.py` for runtime/schema checks, then:

```powershell
python manage.py runserver 127.0.0.1:8083 --noreload --insecure --settings django_project.settings.billing_rehearsal
python scripts/billing_rehearsal_webhook.py
```

Use the project's `.venv314\Scripts\python.exe`. Each server needs a separate
process. `--insecure` is Django's static-file switch for this loopback-only server
with DEBUG off, not a relaxation of provider TLS checks. Start helpers hidden
when automated. Current process IDs are in ignored
`outputs/billing-rehearsal-processes.json`; verify command lines before stopping
them. Never stop unrelated Rokkad rehearsals.

## Evidence and remaining acceptance

Transport-only synthetic checks passed through HTTPS: unrelated path 404,
unsigned callback 400, signed `payment.authorized` event 200 and its replay 200.
This synthetic event is explicitly identified as
`rehearsal-synthetic-transport-20260927`; it grants no access and is not evidence
of an actual provider payment or provider-generated webhook.

Focused helper and rehearsal-settings tests passed, covering live-key,
database/host isolation, callback routing/signatures, header stripping, disabled
delivery and the opt-in billing banner. Checkout browser login succeeds with the
fictional ordinary owner and shows the agreed monthly/annual base prices.

Provider-generated acceptance now passed using Test Mode wallet payments:

| Check | Observed result |
| --- | --- |
| Failed international card attempt | Processed failure webhook; zero paid records, terms or receipts before success |
| Monthly capture | INR 1,768.82; one paid invoice/payment/monthly term and one queued receipt |
| Duplicate capture and new event ID | No additional payment, term or receipt; end date unchanged |
| Conflicting reused event ID | HTTP 400; original record unchanged |
| Annual capture | INR 17,688.20; second term starts at monthly end and adds twelve months |
| Browser confirmation outage | Webhook committed annual capture; actual provider reconciliation succeeded without duplicate extension |
| Partial/full refund of older monthly purchase | INR 100 + INR 1,668.82; two verified processed refunds, unchanged newer annual access |
| Refund replay under new event IDs | No duplicate refund rows or increased refund total |
| Final database | Two paid invoices and two payment records (monthly payment refunded), two queued receipts, six-member limit, active through 2027-10-27, zero failed webhook rows |

The initial generic Visa card was rejected as international. Netbanking and other
card authentication attempts remained incomplete; do not infer those methods are
accepted from wallet success. The successful wallet flow used only a fictional
contact and a simulated OTP. No bank/customer credentials or real money were used.

Browser inspection exposed stale invoice template fields. Dashboard/detail now
use `status`/`paid_at`; annual details use the frozen checkout cycle and do not
invent an invoice period. After a provider callback, the checkout button now
retries only confirmation with the same IDs/signature and disables cycle changes.
Two Node tests (`node --test scripts/test_checkout_confirmation.js`) exercise
provider-error and network-error recovery against the actual checkout script.
Real local invoice rendering verified paid state, annual description and date.

Sanitized evidence is in ignored `outputs/billing-rehearsal-*-evidence.json`.
Provider IDs remain in isolated records/local evidence, not published docs.
Actual receipt delivery, card/netbanking acceptance, rollback/missing-event
scenarios beyond this observed confirmation failure, final refund review, live
configuration and automatic recurring lifecycle acceptance remain outstanding.
Live checkout, live keys, production plans and general email dispatch remain off.

Cleanup completed September 27: the temporary webhook visibly shows Disabled in
Razorpay Test Mode. Its Cloudflare tunnel and local callback processes are stopped;
port 8893 is no longer listening. The isolated database and local web server on
port 8083 remain available for review. The temporary plaintext signing-secret
handoff file was removed; the encrypted private credentials remain available.
Any further provider acceptance needs a fresh temporary tunnel and webhook setup.

The subsequent [recurring foundation](recurring-agreements.md) applied migrations
0013/0014, then paid-cycle migrations 0015/0016, to this same isolated database
and restarted the local review server. Existing
Orders payment/refund/receipt evidence was retained. Do not reuse this fixture's
future paid term for an immediate recurring agreement without transition review.

## Recurring provider continuation (2026-09-28)

A fresh fictional `recurring_rehearsal` Workspace completed actual recurring
initial authorization/capture, signed webhooks, replay, owner invoice recovery and
cancellation. One paid monthly cycle covers 28 September 00:01:43 IST through
28 October 00:00 IST, with six members. Cancellation preserves that paid term and
the held agreement reservation. The catalog fixture operator has an unusable
password and is now inactive; the ordinary owner was not promoted.

The accelerated failure control issued a future invoice but left its payment
attempt Created. No completed failure or successful subsequent collection was
observed; full renewal acceptance remains open. See the
[recurring evidence and remaining work](recurring-agreements.md#actual-provider-rehearsal-2026-09-28).

Cleanup repeated September 28: the fourteen-event Test webhook is Disabled,
tunnel/callback stopped, recurring authorization flag false. The review web server
remains on 8083. Final isolated totals are three invoices/payments/queued receipts,
one recurring cycle, zero failed webhook rows. Email delivery remains disabled.
Provider plan and cancelled subscription evidence are retained; no live or
production resources were changed. Any renewed provider test requires a fresh
temporary callback setup; this cancelled agreement cannot authorize another cycle.

The subsequent `renewal_followup` diagnostic used a fresh agreement and kept the
webhook disabled. Actual initial capture was recovered through the owner page;
one more invoice/payment/receipt and recurring cycle were recorded. The single
accelerated success attempt captured after about six minutes, but its future paid
period was rejected by the app's started-period guard. Local authorization is
disabled again; the provider agreement was cancelled only after capture settled.
See the
[diagnostic continuation](recurring-agreements.md#renewal-diagnostic-continuation-2026-09-28).
That checkpoint had four invoices/payments/queued receipts and two recurring cycles;
no emails were dispatched. Do not confuse the local feature flag with provider
mandate cancellation.

The reviewed future-payment increment subsequently recovered that captured renewal
once as financial evidence with access held for review. Its exact 28 October to
28 November period is retained. Repeated owner recovery creates no duplicates,
and independent restricted-role comparison confirms every existing Subscription
field and entitlement row is unchanged. Current totals are five invoices/payments/
queued receipts and three recurring cycles. Receipt HTML and owner hold wording
were checked; email remains disabled. Both test mandates remain cancelled, and
new authorization/webhook/tunnel remain off. Applying held access requires the
explicit reviewed command; replay or reaching the start date cannot activate it. See
[current acceptance](recurring-agreements.md#future-period-financial-recording-2026-09-28).

The subsequent held-access workflow applied migration 0017 only to this isolated
database and restarted the local review server with authorization disabled. Actual
provider-backed application refused the October 28 start while still in the future;
all subscription/entitlement rows and financial/audit/receipt counts were unchanged.
There are zero access resolutions. The successful due branch is covered by isolated
tests, not by altering this rehearsal's clock or saved dates. See the
[command and acceptance limits](recurring-agreements.md#applying-a-held-period).

A third fresh `failure_recovery` fixture subsequently tested the Dashboard's
**Charge as failure** control once. It unexpectedly settled as Captured with the
agreement still Active, so actual failure/Pending/Halted recovery remains open.
Unpaid recovery granted nothing; the eventual future capture was recorded once
with access held and no change to the initial term/entitlements. Cancellation and
independent provider verification followed settlement. Current totals are seven
invoices/payments/queued receipts, five cycles and zero access resolutions. All
three test mandates are cancelled and authorization/mail/webhook/tunnel remain off.
See the [latest evidence and diagnostic draft](recurring-agreements.md#failure-simulation-continuation-2026-09-28).

Annual continuation subsequently passed actual initial capture, paid-invoice
recovery/replay and cancellation in a fourth fictional Workspace. It exposed and
fixed the annual midnight-IST invoice boundary; exact provider dates are retained.
Current totals are eight invoices/payments/queued receipts, six cycles and zero
access resolutions. All four mandates are cancelled, the catalog actor is disabled,
and authorization/mail/callbacks remain off. Annual renewal/completion remains open.
See [annual acceptance](recurring-agreements.md#annual-provider-acceptance-2026-09-28).

A fifth annual fixture subsequently captured/recovered its initial year. Its single
final accelerated renewal remains Created/Issued at 01:34:08 IST on September 28.
The fifth agreement stays Active pending reconciliation; the four earlier mandates
remain cancelled. Authorization/mail/callbacks/catalog actor are off. No early
cancellation or repeat charge was made. Nine invoices/payments/queued receipts,
seven cycles and zero resolutions are saved; unpaid recovery preserved all access.
See [exact identities and resume instructions](recurring-agreements.md#annual-final-charge-attempt-and-production-critical-path-2026-09-28).

On September 28 the earlier annual fixture was fully refunded and explicitly
ended through owner access review; invoice/cycle history and original dates remain
intact. One BillingResolution now exists. Both Razorpay diagnostic reports are
submitted (21146138 / 21146171). A sixth scheduled-start fixture has an unresolved
INR 5 authorization token and no paid invoice/access. The older annual final charge
also remains pending. New authorizations/mail/callbacks are off. Follow the
[current checkpoint](recurring-agreements.md#scheduled-start-support-and-refund-continuation-2026-09-28)
before resuming; old initial-state assertions no longer describe the refunded fixture.

The later release checkpoint closed only the fully refunded annual agreement 4
with event 64. Its Workspace remains read-only; original dates/financial history
and all counts are preserved. The other five reservations remain held. No new
replacement mandate was created. Follow the
[release checkpoint](recurring-agreements.md#refunded-agreement-release-and-replacement-2026-09-28)
and `outputs/accept_annual_refund_release.py`; older refund checkers asserting
`closed_at is None` are now superseded. Both pending payment attempts remain Created
after the scheduled start; authorization/mail/callbacks remain off.

References checked September 27:
[Razorpay test card/OTP guidance](https://github.com/razorpay/markdown-docs/blob/master/payments/payments/test-card-details.md),
[idempotent normal refunds](https://razorpay.com/docs/api/refunds/normal-refunds-idempotent).
Refund requests used separate stable idempotency keys and exact known test-payment
identities; no retry with an unknown outcome or manually fabricated paid state.
