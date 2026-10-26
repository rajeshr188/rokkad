---
status: deferred-owner
owner: project
updated: 2026-10-26
tags: [sms, phone, verification, msg91, pilot]
related:
  - ../implementation/phone-verification-20261026.md
  - ../flows/phone-verification-and-workspace-whatsapp.md
---

# MSG91 phone-verification pilot

**Latest owner direction, 26 October:** defer SMS setup as
[FW-034](future-work.md#fw-034-sms-phone-verification-and-msg91-onboarding) and
complete WhatsApp workflows first. MSG91 remains the selected future provider.
No further signup verification is requested now. Preserve the implementation and
the historical checkpoint below; do not resume account/DLT/funding/key/sending
steps without a new owner instruction.

On 26 October the owner selects **MSG91 for the first phone-verification pilot**.
This selects the provider; account registration, terms, pricing, registration
fees, funding, credentials and actual sending still need their concrete review.
No SMS funds, paid subscription or chargeable verification attempt is approved by
the selection alone. The existing Rokkad Meta Cloud API setup stays independent.

## Current checkpoint

The [signup page](https://msg91.com/signup/) is open in Chrome. The form is prepared
with `admin@rokkad.com`, India and Rokkad's business contact ending **0839**.
This is the provider account contact; it neither changes a Workspace's sender nor
binds the owner's personal number. Email Get OTP is attempted, the page reports
that it cannot connect to reCAPTCHA, and both OTP buttons remain disabled. One
reload/retry produces the same error. No verification success or account creation
is observed. The user is asked to complete email/mobile verification directly and
stop at company details; codes must stay outside chat/logs. The tab is marked for
handoff. Evidence is private local output under `.tmp/msg91-onboarding-20261026/`.

The official signup guide requires email/mobile verification, company details,
goals and the applicable KYC. It says a business without a GST number may proceed
without GST details. Rokkad is the existing sole proprietorship operated by Rajesh
Rathod and is not GST-registered. Use the existing business registration; do not
create another Udyam solely for this step or make a new tax declaration.
[MSG91 signup guide](https://msg91.com/help/how-to-sign-up-on-the-msg91-platform).

## Cost checkpoint, not a quote or purchase

The India-to-India public SMS table read on 26 October lists **5,000 SMS at INR
0.25 each, INR 1,250**, with the page showing 18% GST additional. That indicates
INR 1,475 including that tax for the published pack; it does not establish the
smallest permitted account top-up, trial availability, validity, failed-send
charging, multipart billing or the final checkout amount.
[Official SMS pricing](https://msg91.com/in/pricing/sms).

DLT/entity registration is separate. MSG91's FAQ publishes INR 5,000 plus GST for
entity registration, but the chosen operator's actual current fee/renewal terms
must be checked before applying or paying. This is indicative provider guidance,
not a verified operator checkout quote. Reuse an existing Rokkad PE registration
if one already exists; ask the owner before starting a duplicate registration.
[MSG91 DLT FAQ](https://msg91.com/help/dlt-registration-in-india/dlt-faqs),
[TRAI sender guidance](https://www.trai.gov.in/advice-to-senders).

## Remaining delivery order

1. Complete provider email/mobile verification; verify the account's business
   identity and the exact terms before final account submission. The owner handles
   passwords, verification codes and CAPTCHA directly.
2. Inspect the actual SMS product and pricing in the account. Keep this integration
   on server-generated codes through the prepared Flow adapter, rather than
   silently switching to provider number-only OTP verification or invisible OTP.
3. Establish whether Rokkad already has DLT Principal Entity registration. If not,
   prepare the selected operator's actual sole-proprietor application, fee and
   requested evidence for review. Enter private tax/identity data directly in the
   provider/operator, never in chat or repository fixtures.
4. Obtain the appropriate sender/header, content template and PE–TM chain binding.
   Proposed header **ROKKAD** is six letters; availability/approval is unknown.
   Confirm the correct service category with the operator/provider. Do not label
   this as a banking transactional route or infer lender-message eligibility.
5. Submit the exact short phone-confirmation copy after review, then bind its
   approved Flow template/variable to the prepared adapter. The proposed copy is
   in the [implementation guide](../implementation/phone-verification-20261026.md).
6. Prepare a limited server credential and protected installation after explicit
   access approval. Keep new SMS and customer WhatsApp flags off. Deploy only a
   reviewed compatible source/schema release after its migration/recovery checks.
7. Review one dated, consented personal-number test with explicit count/cost cap
   and support monitoring. Confirm actual delivery, one-time use, expiry, changed
   number rejection and independent consent before increasing the cohort.

No funding, API key, DLT application, template submission, production migration,
deployment or live message has occurred at this checkpoint. WhatsApp customer
channel acceptance and self-service Meta onboarding remain separate work.
