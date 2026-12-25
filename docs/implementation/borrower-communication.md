---
status: active
owner: project
updated: 2026-12-25
tags: [party, loans, communication]
---

# Borrower communication and follow-ups

The workspace owner can open Contact from either directory or either detail page.
The loan list uses Actions. Contact works with the borrower across loans. A
loan entry point preselects its active loan. The borrower detail page keeps
the complete owner-only timeline under Communication history.

## Routine communication

Use Call borrower to open the dialler. Record conversation captures a past
phone call or visit. A missed call counts as an attempt, not a conversation.
A dated follow-up replaces the preceding date. Saving an outcome without a
date leaves the existing follow-up alone. Manage follow-up completes or moves
it. Dates use the workspace application calendar. Follow-up due includes today
and earlier. The 30-day quiet filter includes people never reached.

WhatsApp hands a draft to the owner's device using
[Click to Chat](https://faq.whatsapp.com/5913398998672934).
The owner records separate explicit routine-update permission on the saved
contact and confirms the recipient each time. This is an attestation, not
provider verification. Changing a number invalidates the choice. An inbound
STOP or recorded withdrawal blocks that number until fresh consent. Record
opt-outs received outside Rokkad manually. Document consent remains separate.

The three fixed English and Tamil drafts cover a consolidated account update,
a confirmed future due date and requested active-loan information. The last
requires confirming the request and excludes shared numbers. No free text,
rates, interest, risk, statutory wording or full references enter drafts.
WhatsApp receives the selected number and draft in a URL which can remain in
device history. Use a controlled business device. The owner can edit externally.
Use only for permitted servicing under the
[WhatsApp Business Messaging Policy](https://business.whatsapp.com/policy/).
Debt collection, recovery demands and auction service are outside this feature.
This scope assessment is not provider approval.

The handover remains unconfirmed until the owner records the outcome. Return
to Contact if the app switch interrupts the session. Never infer delivery,
read status or statutory service. No queue or Cloud API sender is involved.
Recent contacts are shown with dates. The owner must acknowledge attempts in
the last 24 hours and shared numbers. A pending handover prevents another
start for that borrower or number. Only activities recorded here are covered.

## Engineering and verification

Party owns one append-only Workspace table. It stores actor, borrower, optional
loan, contact revision, keyed number digest, action, template metadata and
optional private note or follow-up date. Permission events are purpose-specific.
The signed preview expires in 15 minutes. The server rechecks the state under
borrower and phone locks, including shared-number activity. A unique request
key and one resolution per pending event prevent replay. Retained history blocks
contact deletion and schema reversal. Do not put sensitive identifiers in notes.
Apply party 0009 through owner migration settings after checking prerequisites
and restricted runtime grants. No backfill or worker change is needed.

Product Design index and audit guidance informed a Chromium comparison using
local synthetic Django responses at 1280 and 390 pixels. Before, the borrower
directory offered Edit and the loan card already had a crowded action area.
A new navigation screen and a row of channel buttons were rejected to keep
financial sorting in view. The shared dialog keeps the draft visible. Review
moved the history below the identity, grouped the loan action with borrower
details and removed single-option selectors. The final mobile preview and
outcome forms fit without horizontal overflow. HTMX mode changes and the
handover trigger were exercised with external navigation intercepted.
Local comparison evidence is in the ignored .tmp/ownerreview/contact-review.html
alongside its PNGs. It is not part of the release.

## Account update refinement

The default preview includes all active loans even from an individual loan.
For one loan it uses a masked reference and its date or past-due status.
For several loans it counts past due, due today through 30 days ahead, and
later maturities. It omits empty categories and shows the nearest future or
current due date. Missing or inconsistent positions suppress the customer
breakdown. The owner sees the incomplete data warning. Overdue sorting puts
incomplete records after complete ones. Has overdue loans includes borrowers
with at least one confirmed overdue loan. Report and dialog use the same
dated portfolio positions. No follow-up or notice is created automatically.

The Product Design audit compared 390 and 1280 pixel Chromium captures.
Visible message and language selectors competed with the draft. More options
now holds individual message purposes, loan and phone selection. English
and Tamil are a single toggle. The live practice check exposed a hidden
preview when a number was missing. Owners can now review the draft and add
a saved number before handover. Yes, sent and Not sent each take one click.
Later leaves the attempt unresolved. Follow-up shortcuts use one, three or
seven calendar days from today. Local comparisons and live fictional examples
are in the ignored .tmp/ownerreview/account-update-review.html.

## Owner acceptance before release

- [ ] Use synthetic loans and a consenting test number on a controlled device.
- [ ] Check English and Tamil previews, correct business identity, masked
      references, future date and requested remaining principal.
- [ ] Verify the installed WhatsApp account and recipient. Cancel once, return,
      record Not sent, then retry and confirm a controlled send.
- [ ] Check the dialler, Later, a missed call, a visit and a scheduled callback.
- [ ] Check the recent contact warning from another tab and a different loan.
- [ ] Complete and reschedule follow-ups. Combine filters with LTV sorting.
- [ ] Check permission withdrawal and number changes. Confirm a staff login
      cannot see the history. Confirm statutory evidence remains unchanged.
