---
status: active
owner: project
updated: 2026-10-26
tags: [domain, notifications]
---

# Notifications

Notify v2 is the supported borrower-notification delivery app. Loans owns notice intent and the financial
facts behind it; delivery attempts and provider outcomes do not determine loan
state. Customer notice creation/retry and internal scheduled delivery have separate
authorization boundaries. Keep batching, retries and delivery evidence testable.

The loan detail, portfolio, notice register and risk-alert notice route
use the same loan-level delivery rule as the notice endpoint. Accepted
current loans have retired digital borrower notices even when the issuance
switch is off. Eligible retained loans still offer the notice action.

A borrower correction binds later loan notices to the current Party and the
immutable correction identity. Previously queued notices cannot inherit that
identity, even when both Parties share an email/phone address; the corrected Party
needs independent consent and current financial/risk readiness. A native risk event
can retain its former notice and receive one reviewed notice for the corrected
identity. The database still rejects duplicate intents for that identity. Delivery
evidence and original notice payloads stay available. See the
[origination release](../implementation/origination-production-release-20261015.md).

The operator opens Notifications, filters batches by name/event or status and
reviews a batch's recipients, documents and attempts. Sending eligible digital jobs
is an explicit edit-authorized POST; already sent/cancelled jobs are skipped.
Printing/posting buttons record handling and do not themselves print or send.
Batch status and a job's Sent status do not prove receipt. Connection checks and
stored credentials likewise do not replace provider delivery acceptance. Advanced
template/policy administration stays behind its existing staff/domain requirements.

Read [action permissions](../implementation/action-permission-review.md),
[Workspace operator commands](../implementation/loans-operator-commands.md), and
[private media](../implementation/private-media-access.md) before changing delivery,
exports or attachments. Provider acceptance must not be inferred from mocked tests.

Legacy Notify is retired. Prior redesign notes and integration investigations remain
in the [historical snapshot](../archive/context/2026-09-09/domain/notifications.md)
and [notification archive](../archive/notifications/).

Platform invitations and paid subscription receipts use the separate control-plane
[platform mail queue](../implementation/platform-mail.md). Its source transaction
records intent; delivery never determines membership acceptance or payment truth.
Shared Django account-security mail is a separate, still-captured path. Keep these
purposes distinct from Workspace-owned borrower notices.

## Workspace customer WhatsApp workflows

The 27 October [implementation](../implementation/workspace-whatsapp-acceptance-20261027.md)
keeps each business sender separate from Rokkad's owner sender. It stages a
customer-initiated WhatsApp contact challenge and an independent, append-only
requested-document choice. A contact's phone/type/Party revision is part of both;
shared numbers do not share proof. Authenticated STOP withdraws choices for matching
contacts in that business, even while new checks are disabled. A later phone check
cannot restore consent. Challenges require separately activated Workspace scope and
delivered business-connection evidence. Customer dispatch remains closed: template
approval, proof and choice do not establish permitted use or activate sending. No
loan state, accounting fact, SMS provider or platform-owner category is changed.

## Platform owner WhatsApp

Subscription delivery is now deployed at source `25709faf`, with exact
trial-start, recorded-payment and current-trial-ending utility templates approved.
Setup and subscriptions may share one exact dated reservation policy, with each
worker selecting only its own source types. They share total daily/contact/spend
capacity, never independent worker budgets or privately overridden fingerprints.
Each Workspace still needs its current owner's subscription-specific consent
before the genuine source; setting flags, old invoices or pairing cannot supply
that consent or replay captures. The [accepted release](../implementation/whatsapp-subscription-release-deployment-20261026.md)
admits the separately approved dated setup/subscription scope. JCL saves genuine
subscription consent afterward; other Workspace choices are not changed. Service notices and Workspace customer
traffic remain separate; neither uses subscription approval as permission.

Current checkpoint (26 October): the owner confirms fresh JCL setup Delivery 3
under revision-9 setup-only consent. The dated sender makes one accepted attempt;
authenticated delivery/read and the owner's phone receipt are accepted. Today's
allowance is consumed; subscription/service remain off. The 25 October setup-link
and STOP acceptance and independent privacy custody at sequence 4 remain valid.
See the [current delivery record](../implementation/whatsapp-setup-activation-20261026.md).

The deployed pairing improvements and bounded setup queue retain these rules.
Only fresh, unattempted, explicit owner requests inside a named dated rollout
qualify. An under-lock first-attempt guard prevents overlapping runs from retrying
a rejection. No automatic source creation, captured-history promotion or retry is
added. One setup request per paired enrollment revision remains the contract;
reviewing again does not resend it. Source-intake display is separate from sender
credentials, allowing a credential-free web process. Activation remains a separate
dated decision; see the [rollout implementation](../implementation/whatsapp-setup-rollout-20261025.md).
The next isolated increment moves owner review/results into visible feedback and
adds a routine no-send receipt worker with disabled scheduler templates. Receipt
matching uses exact stored attempt/reservation identity in one explicit RLS scope;
STOP or pilot expiry does not discard late evidence. GET remains read-only. See
the [receipt decision](../adr/2026-10-26-platform-whatsapp-routine-receipts.md) and
[implementation record](../implementation/whatsapp-owner-experience-20261026.md).

Historical 22 October checkpoint: the reviewed code/migration and owner pairing
are live. After separate operator-custody/procedure approval, one JCL setup
message receives Meta API acceptance on 22 October, then an authenticated failed
delivery callback with error 131042. One attempt/capacity reservation stays
consumed; no retry or general sending is activated. The independent production
privacy journal/latest receipt is accepted, while real removal cases and fixed
deletion promises remain separate. See the [actual pilot](../implementation/whatsapp-jcl-live-pilot-20261022.md).
The PW phase descriptions below retain implementation history; earlier claims of
no live attempt or missing sender/template configuration describe those dates.

The locally verified PW-01 platform_whatsapp app owns Rokkad-to-owner account
enrollment and opt-out evidence. Per-Workspace Preference and ConsentEvent rows
have direct ownership and forced RLS; current canonical owners alone choose their
categories. Number/pairing revisions and ownership changes invalidate old choices.
A paired WhatsApp account is not legal identity or consent to every category.

The exact default-disabled global inbound endpoint accepts authenticated pairing
and opt-outs, not borrower content. Its readiness/drafts always remain preview
only. PW-02 adds immutable Workspace-owned SetupRequest/Delivery records, exactly
one typed setup/trial/paid source and source-time pairing/consent. Setup uses a
signed reviewed request; native trial/payment commits record eligible previews
beside independent existing email. Replays, email retries and enrollment never
backfill old events. Current source/owner/consent changes block eligibility, and
capture-only records cannot become live through configuration. Outbound delivery has no live
activation. PW-03 implements committed restricted-role attempts and a bounded
Cloud template adapter behind an unconditional gate awaiting PW-04 controls. Minimal
authenticated status receipts remain global until a known scoped attempt proves the
provider ID/sender/recipient match. Immutable receipt links project delivered/read
monotonically and retain failures/conflicts; unknown acceptance cannot auto-resend.
Native source writers still capture only. Platform mail keeps independent SES
evidence and Workspace Notify keeps borrower traffic.
See [PW-03 evidence](../implementation/platform-whatsapp-transport-pw03.md),
[PW-02 evidence](../implementation/platform-whatsapp-source-intents-pw02.md),
[PW-01 evidence](../implementation/platform-whatsapp-enrollment-pw01.md)
and [delivery plan](../plans/platform-owner-whatsapp-phase1-20261014.md).

PW-04 adds one reminder on the three local dates before the accepted trial-expiry
date, with no current access override/conversion/end change, and reviewed service
notices for exact affected Workspaces. Owners with several affected Workspaces
receive one notice, retaining scoped target evidence. Global job checks use
successive explicit Workspace contexts; a message never reopens access. Default-off
intent/dispatch flags, named cohorts, dated tariffs and immutable daily count/spend
reservations protect new sends without promoting captures. Unknown/conflicting
pricing holds sending; callback tariff estimates are not provider invoice charges
or Loans postings. Actual consented acceptance and operational resolution remain
PW-05. See [PW-04](../implementation/platform-whatsapp-controls-pw04.md).

PW-05 adds canonical-owner history and independent invoice message status, plus
bounded platform diagnostics. Reading status cannot send, reconcile callbacks or
change payment/access. Reviewed retry permits only a current owner's definite
retryable rejection; unknown/accepted/captured evidence cannot resend. Operator
reconciliation attaches exact authenticated facts without sending. Unknown pricing
holds remain blocked; no automated correction or billed-cost integration is claimed.
Deployed JCL owner metadata is verified read-only, but sender/template setup,
compatible deployment and real consented acceptance remain pending. The owner
monitors support@rokkad.com; ordinary WhatsApp replies are not forwarded there.
See [PW-05](../implementation/platform-whatsapp-pilot-pw05.md).
