---
status: accepted
owner: project
updated: 2026-10-20
tags: [loans, origination, preparation, source-evidence]
related: [2026-10-05-unified-loan-admission-and-continuation.md, 2026-10-14-origination-consolidation.md, 2026-10-17-loan-number-at-approval.md]
---

# One loan preparation with an explicit payout boundary

The owner requested removal of unnecessary paper/direct distinctions. A loan
recorded after payout is an ordinary PawnLoan with evidence of an earlier action.
Its entry channel does not establish a different subsequent lifecycle.

New loan describes the factual choice as **Payout not yet made** or **Payout
already completed**. Both routine entry paths can save an ordinary unnumbered
DRAFT, resume through Edit draft and review before confirmation. Use the existing
editor, models and admission services; add no loan type, state, workflow engine
or separate preparation table.

Completed-payout preparations retain unconfirmed actual agreement/history input
in one versioned `PawnLoan.recording_preparation` JSON object. Ordinary collateral
rows and photographs belong to that same draft. This object is preparation input,
never a frozen contract, balance, approval or replacement financial ledger. Saving
does not claim an original number, capture a prospective policy, post money or
create risk evidence. Revisions prevent stale edits; submission identity prevents
duplicate new drafts. Photographs use the existing transactional draft writer.

Review first saves, then redirects to the stable draft URL. A GET may calculate
a rollback-only review of those saved facts. Financial confirmation requires a
fresh actor-bound signed review and the existing recorded-payout permissions.
It reuses the same loan/items, claims the actual original number and freezes the
existing recorded contract and financial events atomically. It clears the pending
input only when recorded disbursal evidence exists. No retrospective approval,
historical market quote or second payment is invented. The database prevents a
pending preparation from receiving a prospective approval or permanent number,
activating, or being cleared without that recorded evidence. Downgrade refuses
to discard any saved pending input, including cancelled preparations.

Before confirmation, correct borrower, actual date, original number, principal
and collateral in Edit draft. Changes must be saved before review. After posting,
use the existing supported correction services and immutable evidence boundaries.
Existing numbered/approved drafts keep their retained-approval recovery path;
opening imports keep their cutover and incomplete-history disclosures. Do not
convert existing loans, alter published calculation profiles, or broaden contract
support by removing evidence checks.

Servicing forms choose an explicit action purpose independently of New loan
preferences. Repayment starts with a current receipt, with an explicit choice for
a payment already received. Closing and renewal retain their existing explicit
choices. Contract/date/recognition capability checks remain: supported current
release does not establish safe historical receipt, renewal or correction replay
for every old contract. All present paper agreements use full-month interest;
this change does not invent started-week historical agreement support.

Existing DIRECT/PAPER preference values, URLs, signed legacy requests and portable
financial profiles retain their meanings. Empty preparation metadata is omitted
from existing review fingerprints. Exact native recovery includes the new field
and guards under its existing same-schema requirement; older archives still need
their matching application/schema rather than an implicit rewrite. Deployment
requires the additive owner-only migration before starting the new reader.

Monitoring continues to consume the same posted contract, events, positions,
valuations and effective policies. Draft preparation contributes no new financial
facts. No workspace policy, customer balance, role grant or production migration
is authorized by this implementation.
