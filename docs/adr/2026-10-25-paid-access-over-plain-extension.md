---
status: accepted
owner: project
updated: 2026-10-25
tags: [billing, access, razorpay]
---

# Show active paid access ahead of a plain continuity extension

JSK's first captured monthly payment correctly activated its subscription, but
the older administrator extension continued to display temporary access and its
earlier expiry. The owner requests investigation and completion of billing.

When the latest unexpired decision grants full access without a separate plan or
entitlement snapshot, an effectively active paid subscription takes precedence
for the access reason and expiry. The extension remains an immutable fallback:
if paid access ends before it, the same latest extension still applies until its
original expiry. Older decisions never reappear.

Explicit read-only restrictions, Workspace lifecycle restrictions, and separately
provisioned grants retain their precedence. Trials do not supersede extensions.
No payment, subscription, entitlement, grant or trial date is rewritten by this
read-time policy. This refines the plain-extension decision of 15 October without
changing purchase eligibility, renewal dates, or rollout permissions.
