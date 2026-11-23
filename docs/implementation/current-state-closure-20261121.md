---
status: implemented
owner: project
updated: 2026-11-21
tags: [loans, closure, collateral, documents, current-state]
related: [current-state-origination-20261121.md, ../plans/current-state-lending-transition-20261121.md]
---

# Current-state closure and release

The internal current-state writer now closes a fully paid loan and returns all of
its collateral in one transaction. It locks the loan, accepted balance and items;
requires the expected balance revision, an exact zero total and every item in vault;
allocates the normal release number; records the release document and items; moves
custody to the customer; closes the loan; advances the balance revision; and writes
one compact closure audit.

The release document remains an immutable numbered business document, but its loan
event is optional for this path. The release memo projection and verification
fingerprint use the current release row and item identities when no lifecycle event
exists. Existing event-backed releases remain unchanged.

The service accepts an explicit request key and safely returns the same release on
retry. Nonzero debt, stale revisions, unavailable collateral, invalid dates or
missing permission fail atomically before closure. Focused tests cover full payment,
custody, idempotency, document projection and unpaid rejection. No route invokes
the service yet.
