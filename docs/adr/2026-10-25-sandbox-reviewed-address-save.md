---
status: accepted
owner: project
updated: 2026-10-25
tags: [party, identity, sandbox, consent]
---

# Separately consented address-save rehearsal

After the owner reports successful DigiLocker retrieval and requests proceeding,
extend the existing isolated self-test with optional review and save. This is a
rehearsal of the customer interaction, not production customer verification.
The [initial sandbox decision](2026-10-24-surepass-sandbox-party-preview.md) still
governs provider access and ephemeral preview; only explicit address retention
is amended here.

Use ordinary PartyAddress with type KYC, is_default=False and is_verified=False.
Create a new address; never overwrite HOME, existing KYC, names, phone or defaults.
The existing authenticated actor must separately acknowledge retaining the reviewed
address in the test Workspace. Initial retrieval consent alone authorizes no save.
The self-test actor/Workspace allowlists, DEBUG=False, active Party, commercial
write checks and forced RLS remain required on every save.

Return a short-lived Django-signed proposal in the no-store response, bound to
Workspace, Party, initiating actor and session. It contains address fields only,
not the credential name, image, number or XML. Signing is not encryption: this
proposal is temporary browser-held personal data, like the visible preview; do
not log, screenshot or place it in URLs, cookies or persistent browser storage.
Its maximum lifetime is ten minutes, additionally bounded by session expiry.
Invalid form responses retain it only for correction within that lifetime.

Staff may edit proposed address fields. Overlength fields fail validation, rather
than silently truncating. Country is proposed as IN only for an explicit IN/India
value; missing town/city requires review. The stored address is a reviewed entry,
not asserted to be an exact government record or proof of residence. Government
identity and presenter verification are not inferred.

Save under a Party/session row lock. Only a previewed, unexpired session with the
current retrieval consent can transition to address_saved. Insert the address,
minimal AuditLog entry and state transition in the same database transaction.
No provider call occurs during save. Replays fail even if the address is later
deleted. Audit records retain actor/time, Party/address/session IDs, versioned
storage consent, sandbox provider label, keyed digests of proposed and saved
address fields and an edited flag. No raw address, name, token or provider body
is copied into the audit. Digests describe the accepted revision; they are not
a verified badge or durable copy of the source document.

Ordinary address edit/delete remains available. Audit entries and existing backups
are not erased by address deletion; the checkbox and screen explain this. The
retrieved preview itself remains unsaved unless its address is explicitly accepted.
No new table, RLS rule, retention timer or production provider switch is needed.

Production remains separate: lender/platform eligibility, customer-facing consent
and withdrawal, reviewed retention periods, durable remote-call dispatch and
reconciliation, and commercial endpoint billing remain unresolved. Do not promote
the sandbox session or its audit into production KYC evidence. The intended
production storage approach is accepted address plus minimal evidence, without
raw Aadhaar documents. The owner explicitly approves that preference on 25 October;
production retention periods and provider requirements still need resolution.
