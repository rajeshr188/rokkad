---
status: active
owner: project
updated: 2026-12-22
tags: [pawn, portability, android]
---

# Phase 1 business exchange and Android handover

Use [Business Data](../adr/2026-12-21-business-data-ownership.md) for the owner journey.
Excel supports typed business rows. A signed Cloud copy restores into an empty
workspace belonging to the owner. The offline exchange below helps another
application read either source. It has no write authority. Keep the original
copy and attachments, even when a receiving application cannot use every field.

## Offline extraction

Use private storage outside source control. The inputs and output here are
sensitive. Do not use public CI artifacts for transfers. From
`apps/tenant_apps/data_portability` use the following commands.

```text
python read_business_copy.py /private/owner.rokkad /private/owner.zip
python business_facts.py /private/owner.zip /private/cloud.jsonl --installation UUID
python business_facts.py /private/completed-preview /private/legacy.jsonl
```

Use a stable, non-nil installation UUID for the source Cloud installation.
The first command prompts for the password. The second reads the unlocked
v6 ZIP directly without unpacking media paths. It does not certify Cloud
provenance. For the third use the selected business schema output of
`manage.py preview_legacy_dump`. That reader extracts the reviewed PostgreSQL
custom dump shape without executing dump SQL. Reuse its original namespace.
Only use a completed preview with its source evidence, issues and corrections.
No Android database, SQL upload endpoint or automatic import of unsigned facts
is required. Remove private plaintext working files after verified transfer.

## rokkad-pawn-facts/1

Each UTF-8 JSON line represents one source record. The exact field names are
in the [offline projection](../../apps/tenant_apps/data_portability/business_facts.py).
A consumer should follow these rules.

1. Scope every key to the source namespace and table. Preserve IDs as strings.
   Join a loan to its register and customer, the register to its licence and
   the article, payment, balance and release to their loan. Reject missing or
   ambiguous joins. A repeated source key needs comparison with the previous
   source evidence before any update. Never merge by printed number alone.
2. Use `kind` and `facts` for shared data. Retain `table`, `evidence` and any
   `review` unchanged, including unknown kinds. The original source ticket is
   text, including leading zeros. Preserve Cloud chronology and exceptions,
   actual renewal links, correction evidence and issued documents.
3. Parse amounts and rates as exact decimal strings. Convert INR to paise only
   when exactly representable. Use grams and percent where explicitly mapped.
   Preserve ISO business dates and original timestamps with offsets. Resolve
   legacy timestamps under the confirmed business timezone. An absent value
   stays unknown. Legacy weight alone does not establish separate net and
   gross values. Do not infer a monthly contractual rate from an interest amount.
4. Only a confirmed CURRENT_STATE balance describes accepted current debt.
   Keep void status, allocation and interest position. Never synthesize a
   balance from incomplete payment history, a release from zero debt, or
   physical custody from the absence of a release. Legacy evidence stays in
   review until the owner verifies material gaps.
5. Packet number is scoped to a loan. A sealed observation describes presence
   only. Preserve article evidence, location hierarchy, movements and count
   history. Keep the ZIP alongside the projection. Verify media member size
   and SHA-256 against its reference before use. Never request media from a
   path or URL supplied in an untrusted legacy row.
6. Stage before applying. Reconcile counts, money, identifiers and missing
   evidence under the destination workspace's own authorization. The full
   Cloud restore remains the only reader for a signed Cloud copy. Treat
   infrastructure recovery separately.

The [shared fictional test](../../apps/tenant_apps/data_portability/tests/test_owner_copy.py)
compares a 500 INR loan, 100 INR principal payment and one chain. The Cloud
balance is 400 INR. The legacy fixture supplies no verified balance, purity,
or custody. Its consumer must keep those unknown. The original Cloud attachment
must still open after restore. Android should verify this fixture before
claiming interoperability. Native Android execution and bidirectional
feature parity are outside this Cloud checkpoint.
