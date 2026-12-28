---
status: accepted-local
owner: project
updated: 2026-12-28
tags: [loans, servicing, migration]
---

# Saved repayment terms and legacy schedules

Extend the [current agreement decision](2026-12-21-current-pawn-saved-terms.md).
Current issuance and renewal use Lending rules. Workspace creation never
seeds products. Explicit catalogue IDs cannot set current lending terms.
Legacy entry can enable flexible repayment in Lending rules. It needs
no general catalogue editor, version authoring or operator seed command.

Older loans retain their six agreed schedule inputs on the loan. These cover
repayment structure, amortisation, payment frequency, extra payments,
operational grace and calculation version. The database freezes them on
admission. Only an eligible unnumbered draft can change its binding.
Openings retain any independently accepted grace. Unknown agreements stay
unknown. Reprints use the existing document and evidence.

Keep original schedule identities for older packages, source mappings,
documents and unconverted entry. Collapse the two catalogue tables into
one Workspace-owned record per historical schedule. Keep source labels,
dates, identifiers and eligibility. Do not recreate active products when
admitting an opening. Published package labels remain wire-format keys.

## Recovery and rollout

The package reader accepts the original setup profiles 1 to 5 and earlier
signed Cloud copies with separate headers and versions. It reconstructs the
saved schedule only from the linked version. Missing, mixed or unreferenced
source records stop restore. The copy writer uses the consolidated schema.
Older native recovery ZIPs require the matching application and database
schema. Restore them there before running the migrations.

Pause writers, including imports and queued copy jobs. Run ordinary owner
migrations 0143 and 0144 with unfiltered reads. The first records agreement
inputs. The second checks the inputs and source metadata before removing
the old table and is forward only. Both old table names disappear. Rebuild
the application and worker together. Keep forced RLS and the restricted role
for all runtime traffic.

Rehearse the upgrade on a populated copy before release. Compare all saved
agreements, balances, repayment allocations, opening evidence, printed
documents and restore manifests. A missing or cross-Workspace source must
stop migration. Keep the original database and matching media checkpoint.
Use a compatible forward recovery after new writes.
