---
status: active
owner: project
updated: 2026-10-26
tags: [party, identity, surepass, consent, production]
related: [surepass-identity-sandbox.md, ../adr/2026-10-25-kyc-interrupted-call-boundary.md]
---

# Surepass production readiness

## Approved counterproposal sent 26 October, 15:30 IST

Sent from admin@rokkad.com to gaurav.kalra@surepass.io, cc techsupport@surepass.io,
after explicit owner approval. Gmail displayed Message sent and the completed
reply in the [existing thread](https://mail.google.com/mail/u/3/#search/from%3A(surepass.io)+after%3A2026%2F10%2F25/KtbxLxgVXBkfXNjGmwLWvWLKDNhGnqdpsV).

Proposed INR 3 per completed address retrieval covering all required calls and an
INR 5,000 pilot wallet. Requested wallet validity/refunds, taxes and setup/per-lender
charges; exact treatment of failures, abandoned initialization, HTTP 422 and repeat
downloads; a short technical discussion with onboarding/recovery/retention documents
in advance. Replies requested at support@rokkad.com. The message expressly says
these are negotiating targets, not acceptance, purchase order, wallet recharge or
production contract. No meeting time or payment is committed. Await provider reply;
the earlier no-counteroffer review checkpoint below is dated history.

## Provider reply received 26 October, 13:19 IST

Read Gaurav Kalra's reply from gaurav.kalra@surepass.io to admin@rokkad.com,
cc techsupport@surepass.io. Gmail shows mailed-by and signed-by surepass.io.
Tushar forwarded the questions to Gaurav at 10:27. See the
[email thread](https://mail.google.com/mail/u/3/#search/from%3A(surepass.io)+after%3A2026%2F10%2F25/KtbxLxgVXBkfXNjGmwLWvWLKDNhGnqdpsV).

- Gaurav states DigiLocker API charges apply only to successful responses, but
  specific API pricing remains to be clarified. This is not confirmation of one
  charge per completed retrieval. Initialize/Status/Download allocation, repeat
  charges and the earlier proposal's HTTP 422 charging need an explicit answer.
- Production onboarding depends on the business model, end-user journey and
  platform terms; he offers to discuss the flow. No lender/platform eligibility
  approval or onboarding checklist is supplied yet.
- He offers to review transaction status checks/request identifiers. No supported
  idempotency or lost-response recovery contract is supplied.
- Response fields, expiry retrieval and revocation still need flow-specific
  confirmation. Processing/security/retention documents will require coordination
  with their team; none are supplied in this reply.
- He invites our expected price and proposed wallet amount. No reduced minimum,
  final price, wallet validity/refund terms or production activation is agreed.

Next commercial discussion should quote one completed address-retrieval journey
and explicitly separate successful individual API calls from successful customer
completion. Our accepted workspace charging policy remains unchanged. This review
sent no reply, made no commercial commitment and enabled no production usage.
Earlier awaiting-response notes below are dated history, superseded by this entry.

Workspace charging policy is now accepted: charge once for completed retrieval,
independent of saving; Rokkad absorbs failures. The
[usage delivery plan](workspace-identity-usage.md) separates uncharged observations,
durable operations, capped pilot charging and prepaid self-service. No price or
production billing has been enabled. Delivery acknowledgement remains a distinct
prerequisite; provider success alone does not prove the user received the result.

## Accepted local capability

The owner confirms attended DigiLocker retrieval and explicit address save work,
including preservation of HOME/default. Storage preference is accepted address
plus minimal consent/source/audit records; no Aadhaar image, XML or full number.
The test remains separate from production customer collection and makes no claim
of complete KYC, presenter matching, phone possession or current residence.

## Provider response checked on 25 October

Tushar Arora, Surepass technical support, replied on 24 October at 17:12 IST to
the 16:15 enquiry (ticket 16971). The reply is in the Rokkad admin mailbox:
[integration clarification](https://mail.google.com/mail/u/3/#search/from%3A(surepass.io)+after%3A2026%2F10%2F23/QgrcJHsBqKxPQDWZrNscztnCFPfxhlwRpJb).
The connected Gmail app points to a personal mailbox, so the Rokkad browser mailbox
was used for this check; old personal-mailbox proposals are not current terms.

| Question | Confirmed by this reply | Still unresolved |
| --- | --- | --- |
| Required calls | Initialize and Download Aadhaar using its client_id | Exact endpoint charging and production scopes |
| Additional calls | Status and List Documents are optional to the provider flow | Whether Status is chargeable; whether Download alone has equally strong completion/reference checks |
| Our data handling | Storage, retention and deletion at our end are our responsibility | Applicable lender policy, periods and deletion/backups contract |
| Provider-held data | No explicit answer | Provider logs, payload retention, subprocessors, location and deletion |
| Production eligibility | No explicit answer | Rokkad platform arrangement and each actual lender's onboarding |
| Retries and interruption | No explicit answer | Idempotency, reconciliation, repeated download billing, cancellation |

Keep the current Status guard until removing it is justified by the actual
Download contract and billing decision. Optional does not mean unsafe, forbidden
or free. Support marking a ticket resolved is not acceptance of unanswered terms.
Do not describe the commercial proposal's per-request price as a guaranteed
per-completed-customer cost.

## Customer consent and retention requirements

These are product requirements and draft copy, not a legal conclusion or an
approved retention schedule. Do not activate production until the lender's policy
and provider agreement have been reviewed against its applicable obligations.

1. Display the actual lender name, Rokkad's software role and Surepass as the
   retrieval provider before opening DigiLocker. Confirm the lender's full legal
   entity/type rather than inferring it from a trade name. First pilot: J Champalal
   Pawn Brokers; replies/contact support@rokkad.com.
2. Offer an alternative staff document-review path; absence or refusal of DigiLocker
   is not an automatic loan refusal. No automatic eligibility decision follows.
3. The customer personally accepts collection consent and completes government
   sign-in/consent. A staff checkbox must not impersonate customer consent. Record
   version, purpose, lender/Workspace, Party, time, initiating staff actor, and the
   customer action/session binding. A callback URL alone is not proof of identity.
4. Display only the allowlisted name/address transiently for review. Discard other
   received fields, including full/masked identifiers, photo, DOB, phone metadata
   and XML URL. Do not persist the provider response or put identity in telemetry.
5. Separately obtain consent to retaining the reviewed address and minimal evidence.
   Staff accepts the address explicitly; edited fields are recorded as reviewed
   input. Never equate a name comparison with presenter identity verification.
6. Save a new non-default KYC address. HOME/current residence, primary phone, names,
   old addresses and immutable loan documents are separate. No verified badge is
   asserted by this initial workflow. Accepted field revisions and later edits
   must remain distinguishable through the audit/evidence design.
7. Withdrawal before acceptance prevents new requests and saves. If an already
   dispatched request completes after withdrawal, discard identity output and
   retain only its minimal attempt outcome. A local stop is not remote revocation.
8. After acceptance, provide a request path for correction/deletion/withdrawal;
   evaluate applicable record-retention and immutable loan evidence separately.
   Do not promise deleting an address erases prior tickets, audit or backups.
9. Set reviewed retention periods for accepted addresses, consent/evidence,
   unsuccessful-session metadata and backups before production. Do not invent a
   universal period for every lender. Include deletion jobs, holds, access auditing
   and restoration rules so deleted data does not silently reappear after restore.

Suggested collection copy, pending the lender's policy:

> I choose to share my DigiLocker Aadhaar name and document address with
> [lender legal name] through Rokkad and Surepass for document-address review.
> I will complete DigiLocker sign-in and sharing consent myself. Rokkad will not
> retain my Aadhaar image, XML or full number through this flow. Saving the reviewed
> address is a separate choice. I can use the alternative document-review process.

Suggested acceptance copy, only after the retention notice is finalized:

> I agree that [lender legal name] may retain this reviewed document address and
> the stated consent/source record for the purpose and period explained in its
> retention notice. This document address may differ from my current residence.
> I can request correction or withdrawal through [contact], subject to the
> explained record-retention requirements.

The current self-test checkbox is not this customer-facing production consent.

## Interrupted-call implementation contract

The current web request is enclosed in a Workspace transaction. A provider can
succeed before that transaction rolls back. Keeping an uncertain row inside that
same transaction does not solve process crashes or commit failure.

Use the proposed [dispatch boundary](../adr/2026-10-25-kyc-interrupted-call-boundary.md):
commit a per-operation intent/claim before network transmission, perform one
bounded call outside database transactions, then commit outcome under fresh
Workspace context. Unknown outcomes never become retryable merely through expiry,
lease takeover, browser refresh or cancellation. Reconcile against provider evidence.
Without a provider idempotency contract, do not promise exactly-once billing.

No pending identity needs durable storage for this design: a synchronous response
can carry the transient review after outcome commit. If its delivery is lost, do
not automatically download again. Customer-approved fresh collection requires an
explicit reconciled decision and may have another cost. A queued/background design
that stores temporary identity payloads would need an additional storage decision.

The sandbox now blocks recorded uncertain sessions indefinitely and permits local
cancellation; these controls are implemented. Durable dispatch, a reconciler and
the production orchestration boundary are designed here, not yet implemented.

## Follow-up sent (25 October, 12:48 IST)

Explicitly approved by the owner and sent from admin@rokkad.com. Verified in
[Gmail Sent](https://mail.google.com/mail/u/3/#sent/KtbxLxgVXBkfXNjGmwLWvWLKDNhGnqdpsV),
including To/Cc and exact body below. Requested replies to support@rokkad.com;
answers pending. Sent status does not establish delivery or reading. No wallet
recharge or production contract was accepted.

To: techsupport@surepass.io
Cc: gaurav.kalra@surepass.io
Subject: Re: Rokkad DigiLocker sandbox: production pilot and remaining contract questions

Hello Tushar and Gaurav,

Thank you for clarifying ticket 16971. We have now completed an attended test with
the account holder's own DigiLocker account, retrieved the address and tested
explicit review/save as a separate document address. We understand Initialize and
Download Aadhaar are required, while Status and List Documents are optional.

Rokkad is software operated by Rajesh Rathod for businesses onboarding their own
customers. Our first proposed lender pilot is J Champalal Pawn Brokers. We plan
to retain only the explicitly accepted address and minimal consent/source/audit
records, without storing Aadhaar image, XML or full number. Please confirm:

1. Is this platform/lender arrangement supported in production, and what contracts,
   eligibility checks and onboarding documents are required for Rokkad and each
   lender? How is the requesting lender identified on the consent screen?
2. Which calls are charged: Initialize, Status, Download Aadhaar, repeats, failed
   or abandoned flows and HTTP 422 responses? Please give the total charge for one
   successful completion and clarify whether repeated downloads are charged again.
3. What idempotency key or reconciliation mechanism is supported if a request
   times out after being processed? How can we find an initialization whose response
   was lost, or determine whether a download succeeded, without blindly repeating it?
4. Can we request only the necessary name/address fields? Is there a supported
   cancellation/revocation endpoint, and what remains retrievable after expiry?
5. Separately from our own retention duties, what data does Surepass retain in
   payloads/logs, for how long, where and with which subprocessors? Please share
   the applicable processing/security terms and deletion procedure.
6. Could you offer a smaller pilot wallet than the INR 50,000 proposal minimum,
   with wallet validity/refund terms, taxes, setup/per-lender charges and the exact
   production activation steps?

Please reply to support@rokkad.com. This is a clarification request, not acceptance
of a wallet recharge or production contract.

Regards,
Rajesh Rathod
Rokkad

## Completion evidence required before the JCL production pilot

- Written provider/lender and commercial answers, approved production credentials
  and minimal field scope; no wallet purchase assumed.
- Final lender consent, purpose, retention and correction/withdrawal notices.
- Durable restricted-role reservation/claim/outcome code with forced RLS and
  same-parent constraints for any new tables.
- Crash tests before send, after send and before outcome commit; racing requests,
  duplicate callbacks, revocation during a call and independent retry attempts.
- Explicit reconciliation outcomes; no generic retry/reset button for uncertainty.
- Fictional-data and restricted-role tests first; only then an explicitly approved
  bounded JCL pilot, without reusing the self-test as production evidence.
