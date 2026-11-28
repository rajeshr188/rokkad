---
status: active
owner: project
updated: 2026-11-29
tags: [loans, corrections, custody]
---

# Correct a current-state release entered by mistake

Use the release's existing unique reversal record. A current-state release
has no legacy loan event. Its reversal may likewise omit the event, with a
database guard binding it to the same Workspace and a full current-state
release. The existing legacy reversal and correction keep their event links.

The owner confirms that no payment was received at this release and that
each pledged item stayed in custody. On confirmation, the command locks the
loan, balance and items. It checks the reviewed revisions, latest release,
matching custody and exact settlement payment. The same confirmed request
can be retried. A new closure can issue a new release number after correction.
Individual handovers use the reviewed balance revision to identify a retry.
Earlier unreversed handovers still recognize a repeat of their reviewed
date and revision. A corrected handover requires a fresh review.

Restore accepted principal, interest and fees from the matched settlement.
Current releases preserve the previous balance date and interest position.
Older records require an interest review whenever the previous position is
unavailable. Retain earlier receipts. Only the receipt created by the false
release is marked void. Restore accepted custody without inferring a storage
location. Record the effects and the reason in loan history.

Cash reports distinguish this attested false receipt from an ordinary void
with unconfirmed cash. Current pledge records suppress the asserted handover
and show the correction. Existing issued document bytes remain in document
history and new release memo copies carry the reversed status.

A genuine receipt, physical return, connected auction or later custody
activity calls for separate reconciliation. Correct one release at a time.
The original batch and its other releases remain available for reconciliation.
