---
status: planning-approved-not-activated
owner: project
updated: 2026-10-21
tags: [whatsapp, pilot, pricing, retention]
related:
  - platform-whatsapp-sender-setup-20261014.md
  - ../implementation/whatsapp-setup-reference.md
  - ../implementation/platform-whatsapp-pilot-pw05.md
---

# JCL setup pilot: pricing, spending and retention proposal

This proposal covers one owner-requested Rokkad setup-guidance message to the
canonical deployed JCL owner. The owner requested preparation of these controls.
It does not approve a spending commitment, adopt a privacy policy, lift the
deployment hold, install credentials/configuration or authorize a send.
The approved template is rokkad_setup_help, en, UTILITY, with Workspace name and
authenticated setup URL as the two body parameters. Its approved state was read
from Meta on 20 October. Other purposes and Workspace customer traffic are excluded.

## Owner decisions: 20 October

The owner approved the planning limits: one attempt on one chosen calendar day,
09:00–18:00 IST, with an INR 10.00 application fee-reservation budget. No pilot
date is chosen. Deployment and sending remain on hold.

The owner also agreed with the draft retention direction: 30-day routine
diagnostic logs, a 12-month review target for messaging evidence, minimal STOP
records while needed and explicit backup exceptions. This is agreement on design
direction; fixed deletion promises and policy adoption still require a verified
erasure process. Neither decision authorizes activation, charges or deletion.

## Verified pricing

Checked 20 October against Meta's
[official pricing documentation](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing)
and [India/INR calculator](https://whatsappbusiness.com/products/platform-pricing/?country=India&currency=Indian%20Rupee%20(INR)&category=Utility).
The developer page states an update date of 30 September and a rate-card effective
date of 1 October 2026. Its linked INR list-rate download independently confirms
the effective date and India row. The public marketing page contains older free
service/utility wording; use the dated developer rate card for this proposal.

| Category | India list fee per delivered message, INR |
| --- | ---: |
| Utility | 0.1150 |
| Marketing | 0.8631 |
| Authentication | 0.1150 |
| Authentication international | 2.4971 |
| Service, when billable | 0.1150 |

These are list fees, without assuming a tax rate, billing adjustment or discount.
The dated developer page explains that service billing has a monthly free tier;
that does not make this initiated utility template free. Budget the utility fee
and let authenticated provider pricing evidence establish the actual observation.
Business Agent, calling and other products are outside this pilot.

Private evidence is under .tmp/whatsapp-pilot-controls-20261020: calculator values,
official page snapshot, screenshots and the downloaded INR list-rate artifact.
Although Meta labels its link CSV, the downloaded bytes are an OOXML workbook;
the original bytes and correctly suffixed copy are retained. SHA-256:
`780d621cef69bd23b34bc30614a21587c7c530044dc26ae5455d0703407d012f`.
The India row agrees with the settled calculator values. Early reads immediately
after changing calculator categories were stale; only settled values and the
downloaded source are retained as authoritative rates.

## Approved pilot planning limits

| Setting | Planning limit or prerequisite |
| --- | --- |
| Cohort | Only deployed JCL and its reverified canonical owner; resolve current IDs privately before activation |
| Purpose | setup only |
| Recipient | The owner's still-paired Indian WhatsApp number with current setup consent; recheck before source creation and dispatch |
| Window | One owner-selected calendar day, 09:00 inclusive to 18:00 exclusive, Asia/Kolkata; do not backdate or choose the day while deployment is on hold |
| Platform attempt cap | 1 reservation/attempt for that entire pilot day |
| Per-phone attempt cap | 1 for that entire pilot day |
| Application fee-reservation budget | INR 10.00 for that day; approved for planning only |
| Template | Only the exact approved setup mapping and revision |
| Operator/support | Rajesh Rathod; monitored support@rokkad.com |
| After acceptance | Disable outbound creation/dispatch again; retain authenticated evidence and owner receipt result before any expansion |

Existing controls reserve the largest category rate, including categories that
this setup pilot will not send. The reservation is therefore INR 2.4971, within
the approved INR 10.00 planning budget. Expected utility list fee for one
delivered template is INR 0.1150. The reservation is a conservative capacity hold,
not an invoice charge or a prediction that authentication pricing applies.

Count caps apply to attempts/reservations, not only delivered messages. A rejected,
failed or unknown attempt does not return its slot. No retry is allowed during
this one-attempt pilot. Unknown acceptance must be investigated against the real
provider ID/evidence; never send a replacement to test whether it went through.
Changing the same day's pilot policy can also trigger an immutable budget-policy
hold; do not edit counters or raise limits to bypass it.

The application budget is not a Meta-account spending limit and does not control
manual sends, another app or final taxes/provider billing. Before activation,
verify the exact account is billed in INR, its payment readiness and any applicable
taxes. Do not add payment details, migrate currency or authorize charges through
this proposal. No exchange-rate conversion is assumed.

The source rate card is effective 1 October. Before release, recheck the current
rate card, retain its bytes and bind tariff validity through only the selected
pilot date. An internal validity end date is not a claimed Meta expiry date. This
draft intentionally does not contain executable activation dates or production
environment values; the future dated cohort/control object must pass pilot().

## Account billing readback: 20 October, 19:16 IST

A read-only check selects the exact privately recorded Rokkad WABA containing
sender ending 0839, then follows its Payment Settings link to the corresponding
billing account. Same-name WhatsApp assets are not interchangeable.

| Surface | Observed state | Consequence |
| --- | --- | --- |
| WABA summary | Account Approved; business verification Unverified; no address, currency or payment method displayed | Approval is not paid-message or business-verification acceptance. Portfolio details do not establish a completed WABA billing profile. |
| Billing account | No payment methods added; no recent spending; balance displayed as $0.00 | Payment readiness is incomplete. The dollar display does not establish USD billing. |
| Business-info form, inspected without saving | India; disabled currency field Indian Rupee; Calcutta, Asia (GMT+05:30); business name/address fields empty | The form presents INR, but the saved summary has no currency value. Verify persisted currency after authorised setup before relying on the INR tariff. |
| Tax-related fields | GST/TAN fields empty; accuracy/tax-sharing certification unchecked | No applicable tax rate, exemption or tax completeness is established. The owner must supply applicable details and review the certification. |

No value is entered or saved, payment method added, certification accepted,
currency changed or charge authorised. The billing page is left open for the
owner. Sanitized account IDs and observations are retained privately under
.tmp/whatsapp-billing-readiness-20261020. Completing billing remains a separate
owner-reviewed step; the INR 10 planning limit and template approval authorize
neither a payment instrument nor a pilot send.

In the next continuation, the owner requests proceeding with setup. The billing
form is populated with the previously supplied Rokkad name and Vellore address,
including Tamil Nadu and PIN 632001. India, INR and Calcutta remain unchanged.
The owner explicitly chooses to leave optional GST/TAN blank. The prepared form
is rechecked; the accuracy/tax-sharing certification is unchecked and Save has
not been clicked. Action-time approval of certification and saving is requested
separately. The visible draft is retained as
private billing-draft.jpg evidence and the tab remains open. No payment method,
charge or production sending is activated by preparing these fields.

### Approved billing profile saved: 20 October, 20:10 IST

The owner explicitly authorises accepting the displayed accuracy/tax-sharing
certification and saving the exact prepared Rokkad profile, with GST/TAN blank.
The former draft tab is no longer available; a fresh view of the same verified
WABA/payment account is opened and the identical details are entered. The
certification and displayed sharing language are unchanged. After Save, the
dialog closes and the account summary confirms Rokkad, the supplied Vellore
address, Indian Rupee INR and no Tax ID. The balance now displays INR 0.00.
This establishes the persisted currency, resolving the earlier blank-summary
uncertainty; it does not establish a tax rate, exemption or business verification.

No payment method is present and there is no recent spending. Payment readiness
remains incomplete; the approval excludes adding a payment instrument, charging,
deployment and outgoing messaging. Private screenshot billing-profile-saved.jpg
and structured readback are retained with the task evidence. A future tariff
recheck still belongs to the eventual owner-selected pilot date.

### Owner-funded account readback: 20 October, 20:35 IST

The owner reports completing payment setup and adding INR 1,000. A read-only
check of the same exact WABA/payment account confirms a manual payment dated
20 October for INR 1,000.00 with status Funded. Available funds display INR 999.99;
the interface says messages use available funds. No cause for the INR 0.01
difference is established by this readback, and no provider acceptance test or
WhatsApp send is performed to investigate it. No saved card details are read.

The profile still shows Rokkad, the saved Vellore address, Indian Rupee INR and
no Tax ID. A Verify your tax info prompt asks for GST registration information.
It remains untouched; actual registration/applicability and any required provider
follow-up need owner review. Do not invent a GST number, dismiss the prompt or
infer tax exemption/compliance. Prepaid funding is verified; this does not establish
template delivery, receipt acceptance or resolution of the tax prompt.

The owner performs the funding outside agent control. The agent adds no payment
instrument or funds and makes no charge. The INR 1,000 provider funding does not
change the approved INR 10 application pilot planning budget, one-attempt cap,
deployment hold or requirement for a separately approved live activation/date.

### Owner GST status and form check: 21 October

The owner explicitly states that Rokkad is not registered for GST. Record this as
the owner's declaration, not an independent statutory-registration assessment.
The previously authorised GST/TAN fields remain blank; business purpose remains
business use. No number, exemption, different purchaser purpose or new tax
certification is invented to remove the reminder.

A fresh read-only inspection of the exact same WABA/payment account still shows
INR 999.99 available and the prior INR 1,000 Funded payment. Verify tax info opens
the saved Business Info form: GST Number and TAN Number are labelled Optional;
its displayed GST explanation concerns claiming input tax credits. There is no
separate unregistered-business option in this form. No field is changed, checkbox
accepted or Save clicked; the dialog is closed without saving and the reminder
is not dismissed. Private evidence is retained under
.tmp/whatsapp-gst-status-20261021.

Meta's [official WhatsApp Business FAQ](https://whatsappbusiness.com/resources/faq/)
states that applicable taxes are included in invoices. The blank optional field
and owner declaration do not establish exemption, a tax rate, legal eligibility
or live-message acceptance. The reminder remains visible, but this inspection
finds no explicit billing error or unregistered-status workflow to complete.
Do not treat its presence alone as proof that messaging is blocked, or funded
status alone as proof that sending will succeed. Actual provider billing/receipt
acceptance remains part of a separately authorised pilot. Local production
recovery/release preparation can continue under the existing deployment hold.

## Agreed retention direction; operational adoption pending

Proposed operator and policy owner: Rajesh Rathod, Rokkad. Requests and support:
support@rokkad.com. The owner agreed with the draft direction above. The periods
below remain operational recommendations, not asserted
statutory retention requirements or an adopted public promise. Review applicable
obligations and actual technical support before adopting/publishing the policy.
Reference candidate: rokkad-platform-whatsapp-pilot-retention-v1; do not put this
string in production merely to satisfy a non-empty configuration gate.

| Data | Proposed period and handling | Current support/gap |
| --- | --- | --- |
| Pairing secret | Never store plaintext. Code use expires after 15 minutes; clear the hash on successful pairing, replacement or lifecycle action. Propose cleanup within 24 hours for expired pending hashes. | Hash storage/expiry and lifecycle clearing exist; expiry alone does not erase the hash and there is no scheduled expiry purge. |
| Active enrolled phone and choices | Keep while this optional communication is active. Owner disconnect immediately clears Contact.phone and invalidates pairing. | Disconnect exists. It does not erase older delivery snapshots, consent events or backups. |
| Minimal consent/contact/source/attempt/receipt/cost evidence | Proposed review/removal target: 12 months after pilot closure or, for continuing consent, final withdrawal/use. Resolve linked evidence and documented holds together. | Evidence is protected/immutable. A narrow authorized erasure/archive contract must be designed and verified before promising this target as an enforced deletion deadline. |
| Routine sanitized diagnostic logs/screenshots | 30 days after pilot closure or issue resolution; retain only necessary evidence longer with a reason and review date. No secrets or raw incoming chat bodies. | No dedicated WhatsApp artifact/log purge is implemented; private operational evidence must be inventoried. |
| STOP suppression marker | Retain minimal phone hash and timestamp while needed to honor opt-out; fresh authenticated pairing clears the marker, but new category choices are still required before sending. | Current suppression flow exists. A plain phone hash is pseudonymous, not guaranteed anonymous; treat it as protected data. |
| Privacy/support case | Proposed review at 12 months after resolution, with documented shorter removal where feasible and longer holds explained. | Support-assisted handling; no new mailbox retention automation is installed. |
| Operational backups | Preserve existing encrypted recovery policy: latest 24 completed remote backups plus daily recovery across 30 UTC days; latest six local snapshots plus uncovered recovery points. | Uncovered local copies and protected release/rehearsal checkpoints can outlast ordinary expiry. No blanket 30-day erasure guarantee is justified. |

The existing [public privacy notice](https://rokkad.com/privacy-policy/) describes
support-assisted requests and retention exceptions without promising automatic
purge. The local policy template names Rajesh Rathod and the support mailbox and
promises a privacy-grievance response within one month, or sooner where applicable.
Do not silently replace that notice or treat a new reference string as adoption.

Proposed support procedure:

1. Receive the request through support, verify the requesting account/authority
   and identify only its applicable platform messaging records. Do not request a
   password, API secret or pairing code.
2. Stop future communication using the supported owner preference/disconnect or
   authenticated opt-out flow as appropriate. Stopping messages is distinct from
   deleting historical evidence.
3. Aim to acknowledge within three working days and assess/respond within the
   existing notice's one-month period. Explain any protected evidence, hold,
   provider copy or backup limitation; do not claim deletion that has not occurred.
4. For data eligible for removal, use a reviewed, scoped erasure mechanism that
   preserves replay protection, financial/source links, tenant isolation and audit.
   Never disable immutability triggers or delete linked rows with arbitrary SQL.
5. Record a minimal protected outcome and recovery instructions. A restored backup
   must reapply opt-out/deletion decisions before messaging resumes. Inventory
   protected/uncovered backup copies and assign owners/review dates; do not prune
   recovery artifacts as part of this proposal.

The scoped erasure mechanism and restore-time replay are implemented and verified
locally, as recorded below. Production key/copy custody, publication operations,
release and policy adoption remain pending. Publishing a fixed purge promise or
setting RETENTION_REFERENCE does not fill those gaps. No production deletion or
retention-policy change occurs. Invoice, loan, borrower and accounting retention
are outside this setup-only proposal.

The subsequent [removal and recovery design](platform-whatsapp-privacy-recovery-20261020.md)
specifies field minimisation, retained replay/capacity evidence, independently
recoverable decisions and restore-time enrollment invalidation. Its
[ADR is accepted for local implementation](../adr/2026-10-20-platform-whatsapp-privacy-recovery.md).
The [implementation record](../implementation/platform-whatsapp-privacy-recovery-20261020.md)
tracks subsequent local verification; the design alone does not establish recovery
acceptance or adopt a production retention policy.

## Release inputs still needed

- An adopted retention/erasure policy with a workable authorized process; review
  and implement the identified gaps without promising nonexistent automation.
- Preserve the declared unregistered status and blank optional GST/TAN fields;
  assess applicable invoice taxes and any actual provider billing restriction,
  then recheck tariffs for the chosen pilot date. The reminder is not dismissed
  or claimed resolved. The approved INR profile and prepaid balance are verified;
  real provider-message acceptance and sending authorization remain separate.
- New instruction lifting the deployment hold, then a fresh current-source image,
  exact-source validation and preserved live pairing/consent/readers. The old
  [17 October image](../implementation/whatsapp-pairing-refresh-release-20261017.md)
  must not be promoted over later releases.
- Separately reviewed credential/mapping/pilot activation, followed by one fresh
  owner-reviewed setup request, one explicit dispatch, real receipt/link/STOP checks
  and closure of the pilot. Existing captures must never be promoted to live sends.

The separately approved Meta billing profile is saved and the owner's subsequent
funding is read back as above. The agent changes no payment method, production
configuration, Meta administrator or public policy, and performs no message,
charge, deployment or deletion.
