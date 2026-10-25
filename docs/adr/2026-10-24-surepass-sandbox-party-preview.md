---
status: accepted
owner: project
updated: 2026-10-25
tags: [party, identity, sandbox]
---

# Surepass sandbox preview inside Party

The [interruption boundary proposal](2026-10-25-kyc-interrupted-call-boundary.md)
records the later implemented local-stop and persistent-uncertainty guards.
It supersedes expiry-based retry permission below; durable dispatch itself remains
proposed and the remote/local crash gap remains open.

The later [review/save amendment](2026-10-25-sandbox-reviewed-address-save.md)
permits an explicitly retained test address after a separate consent; automatic
preview-only behavior and all production restrictions remain unchanged.

## 25 October amendment: consented account-holder self-test

The owner reports that Surepass mobile prefill returned their real details and
explicitly authorizes proceeding with their own attended DigiLocker test. This
supersedes the fictional-fixture prerequisite below. The mobile-prefill report is
not evidence that DigiLocker retrieval has completed.

Replace fixture confirmation with explicit self-test enablement and a tester-ID
allowlist in addition to the test-Workspace allowlist. Require DEBUG=False so a
technical error page cannot disclose local response variables. The account holder
must submit the current self-test consent checkbox; the old fictional-data checkbox
cannot authorize this flow. Store its version with the existing actor and creation
time. Legacy sessions with no current consent version cannot retrieve documents.
This is a narrow integration-test acknowledgment, not production customer consent
management. The participant personally handles government sign-in and sharing
consent. No PIN, OTP or full Aadhaar is entered into Rokkad.

The preview still discards returned identity fields after rendering, without
saving them in Party, logs, fixtures or screenshots. Consent text explains that
Surepass can return additional fields and that Rokkad's discard behavior does not
delete provider-held records. Use a dedicated local rehearsal database, runtime
restricted role and loopback server. The attended launcher asks for a local login
password and hidden sandbox bearer; the bearer stays in process memory and is not
written to the checkout. Production remains disabled.

## Original 24 October decision (amended above)

The owner approves continuing DigiLocker-only integration with optional staff
guidance. Begin with a connected fictional-data preview under Documents / KYC.
This increment is not production KYC, consent evidence or a residence check.

Use the existing Party edit permission, explicit Workspace context and commercial
write policy. A directly Workspace-owned `PartySandboxKYCSession` binds the
initiating actor, Party, provider reference, expiry and progress. Forced RLS and a
same-Workspace parent trigger cover bulk writes. Sessions remain attached to their
original Party when customers merge; archived source Parties cannot start/check
sessions. Deleting a Party cascades its sandbox session metadata. No identity
evidence is transferred or destroyed by these rules because this table holds none.

Require an explicit enable flag, test-Workspace allowlist, fixture-confirmation flag
and server-only sandbox credential. The UI also requires the operator to acknowledge
fictional test data. This acknowledgment is not customer consent. All defaults are
off; automated tests clear inherited credentials and mock the provider. Do not set
fixture confirmation until Surepass supplies an approved fictional journey. Its
current hosted sandbox link reaches real government sign-in.

Initialize without name/phone/email prefill or notifications. Display the validated
hosted link once, without storing its token/URL. Use an explicit POST to check
server status; only completed plus Aadhaar-linked permits retrieval. Bind the
download's returned client ID to the stored reference. No browser callback,
unsigned webhook or caller-supplied provider ID can assert success.

Allowlist a transient name/address preview; discard the other returned fields.
Never fetch `xml_url`, retain provider bodies, save images/identifiers, update
PartyAddress/HOME/defaults or set verification flags. Render with escaping,
no-store and same-origin referrer policy. The external hosted link retains
`rel="noopener noreferrer"`. The initial no-referrer response policy was corrected
on 25 October because native browser form POSTs sent `Origin: null`, failing CSRF.
CSRF protection remains enabled; null origins are not trusted.
A preview is displayed once and is not retained; a
later refresh cannot retrieve it again through the completed session. No loan
decision, snapshot or ticket changes.

Lock Party/session rows to serialize ordinary duplicate submissions. Known
ambiguous failures persist `uncertain` and block retries until expiry; there are
no automatic retries or polling. Requests hold the existing Workspace transaction
and row lock during bounded network calls. This is a deliberately attended sandbox
tradeoff, not a production worker/idempotency design. A process crash or outer
transaction rollback after remote success can lose local progress; exactly-once
provider billing is not guaranteed. Production requires durable dispatch/reservation
and reconciliation plus the provider's retry/idempotency contract.

Production evidence storage, field revision binding, review acceptance, consent
withdrawal/retention and lender/platform eligibility require a subsequent decision
and tests. See the [integration record](../plans/surepass-identity-sandbox.md).
