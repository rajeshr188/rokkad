---
status: active
owner: project
updated: 2026-10-25
tags: [domain, party]
---

# Party

Sandbox retrievals now create one immutable uncharged observation per session,
containing only Workspace/session references, retrieval time and policy version.
The tester sees their ten latest retrievals for that Party. Saving or declining
does not add a unit; cancellation cannot erase a completed observation. These
are server-side observations, not browser-delivery evidence or invoice authority;
the current outer transaction can still roll them back. See the
[workspace charging decision](../adr/2026-10-25-workspace-identity-usage-charging.md).

An explicit local stop now prevents further self-test retrieval and address save,
without claiming cancellation/deletion at Surepass or DigiLocker. It preserves a
minimal actor/state audit and does not delete already accepted addresses. Recorded
uncertain provider outcomes block new tests even after expiry or local stopping;
they require reconciliation rather than a generic retry. The separate remote-call
commit/crash gap remains open; see [readiness](../plans/surepass-production-readiness.md).

The isolated DigiLocker self-test now offers a separately consented review/save
step. It adds a new unverified, non-default KYC address through the existing Party
address model, without altering HOME/name/phone/defaults. Expiring signed proposals
bind to the original Workspace, Party, actor and session; a locked one-time save
records minimal consent/source audit metadata without identity text. Edits are
reviewed input, not provider-verified facts. Address deletion preserves audit and
existing backups. See the [review/save boundary](../adr/2026-10-25-sandbox-reviewed-address-save.md).

An optional, disabled-by-default DigiLocker sandbox screen sits under Documents /
KYC for explicitly allowed test Workspaces and testers. The account holder must
consent to an attended self-test using their own DigiLocker account. It shows a transient
credential name/address after server validation; preview alone does not save identity fields,
mark verification, establish current HOME residence or phone possession, or gate
loans. Session metadata stays with its original Party on merge and archived Parties
cannot use it. See the [sandbox decision](../adr/2026-10-24-surepass-sandbox-party-preview.md).

The Loans tab now breaks total outstanding into principal, pending interest and
fees across every displayed loan kind, independently of pagination. Active
ordinary loans use the existing collection position, including eligible unposted
interest; Khata retains accrued unpaid interest including amounts not yet due.
Unavailable financial evidence prevents a misleading partial total. The **Export
active loans (Excel)** shortcut uses the same filtered ordinary-loan directory
export as the Loans list, with `report.export` permission. Khata exports remain
in the Khata register. See the [reporting decision](../adr/2026-10-15-filtered-loan-excel-summary.md).

The active and closed loan rows include a compact recorded-collateral preview,
shared with the ordinary Loans directory. It shows up to two descriptions with
recorded quantities, metal, net grams and current custody, then the number of
remaining item entries. It does not infer piece counts or multiply row weights
by quantity. Draft/approval rows do not assert physical custody. Unknown quantities
stay explicit; Khata return labels use its own actual return/handover operations.
Item details load for displayed rows only, without changing complete balance totals.

Party is the canonical borrower/counterparty identity inside a Workspace, implemented
at `apps/tenant_apps/party`. Loans refers to Party; no Contact backfill or DEA account
mapping is part of the supported product. The old migration-era description is
[preserved here](../archive/context/2026-09-09/domain/party.md).

Party owns profiles, roles/relationships and private identity/KYC media. Reads and
writes require explicit Workspace context plus the existing action permissions.
Historical `contact.*` permission aliases still participate in Party authorization;
do not remove them as unused imports. Shared borrower identity does not grant
permission to perform loan lifecycle actions.

The detail page's Loans tab has separate 20-row pages for active and closed loans,
with Previous/Next, elided page numbers and visible ranges/counts. One loan-date
sort control applies to both lists: newest first by default or oldest first, with
the loan primary key breaking date ties. Switching sort resets both pages; page
navigation preserves the other list's page and selected sort. Invalid sort values
fall back to newest; Django's paginator handles malformed/out-of-range pages.
Summary totals and collateral counts cover all loans, independently of the displayed
pages. Existing state grouping and canonical balance calculations are unchanged.
Other selector callers, including the borrower portal, retain their display limit.

The customer Overview includes a private photo gallery with one default. Adding a
photo preserves earlier photos and selects the new image; staff can select another
default or remove an image. Removing the default selects the oldest remaining image.
Existing profile images carry over automatically. Issued loan ticket artifacts stay
unchanged. See the [gallery decision](../adr/2026-09-25-party-photo-gallery.md).
Committed photo/document replacement, removal and gallery merges retain stored
bytes for reference-aware cleanup review. These models explicitly opt out of
automatic django-cleanup deletion; switching a default must keep both gallery files.
Removing an attachment does not guarantee an immediate reduction in storage usage.
See the [retention correction](../adr/2026-09-30-retain-detached-party-and-collateral-media.md).

Borrower search shows name, relation, one primary phone and one default address
(HOME preferred, otherwise the first saved default), plus the customer code. Contact
methods and addresses remain multiple with a primary/default per type.

Relationship add/edit uses the same Party search labels and matching fields,
through its own edit-authorized endpoint bound to the source Party and Workspace.
Only the selected Party is rendered initially; results load in bounded pages and
signed URL tokens survive widget-cache loss. Self-reference and foreign-Workspace
selection are excluded in search and submission; duplicate relationships remain
invalid. Existing relationship eligibility across Party statuses is unchanged;
the borrower picker's active-only origination rule is not imposed on relationships.

An explicit authorized repair can fill missing display selections on existing
customers. Preserve every existing default/primary choice. With no address
default, prefer the oldest saved HOME address, then the oldest nonempty saved
address. With no primary telephone contact, prefer the contact matching an
existing master phone, otherwise the oldest nonblank PHONE/MOBILE/WHATSAPP
contact when the master phone is empty. An unrelated saved master phone is not
overwritten. A missing master phone is synchronized from the selected or existing
primary contact so phone search can find it. Existing text, formatting, source
provenance and verification flags remain unchanged; missing facts are not created.

The repair is per-customer atomic, actor-audited and Workspace/permission checked.
This is an explicit data repair, not a new automatic import/default policy. See
the [operator guide](../flows/customer-display-default-repair.md).

Customer status edits and contact/address primary/default changes through the
ordinary Workspace screens record the signed-in actor, object, timestamp and
before/after flags in AuditLog in the same transaction. Demotions and deletions
are included; phone numbers and address text are not duplicated in these entries.
Import admission retains its own batch actor/provenance. This does not reconstruct
actors for earlier unlogged changes or replace current choices with source defaults.

The owner's existing-customer status correction makes customers ACTIVE if any
ordinary loan was created against them, regardless of loan state, or if retained
closed-loan evidence resolves through their exact accepted source alias. Customers
with neither are INACTIVE. This is independent of outstanding debt and credit
holds. It does not financially admit historical evidence or infer identities from
names. See the [scoped status repair](../flows/customer-status-repair.md); it is an
explicit data correction, not an automatic customer creation/servicing policy.

Phone entry uses the existing `django-phonenumber-field` dependency directly,
with India as the default region. The owner chose a compact single field rather
than a country selector. Indian mobiles and landlines with area codes, and
international `+country-code` numbers, are validated server-side. Valid values
display with international spacing in edit forms, the directory, Overview and
phone/mobile/WhatsApp contact rows; saves retain E.164 strings. Email, website
and other contact types retain their own validation and display behavior.

Phone fields remain optional on the customer master. Letters, notes, multiple
numbers separated with a slash and extensions are rejected instead of silently
converted or discarded; contact labels can hold extension notes. Formatting is
applied on rendering/saving, not as-you-type validation or a reachability/ownership
check. The contact editor changes its keyboard, hint and input type when the
contact type changes, while Django remains authoritative without JavaScript.
Invalid legacy strings remain visible unchanged for correction. No bulk cleanup,
model conversion, historical ticket rewrite or global phone setting change is
part of this update. Staged imports reuse the same Party forms and normalization.

On the isolated ticket feature, `document_selectors.document_identity` provides
authorized first-issue display facts to Loans. It requires matching Workspace
context and existing read permission. The primary phone is used; addresses prefer
the default HOME address, then a sole address, otherwise require an explicit
selection scoped to the same Party and Workspace. This does not alter defaults.
Loans stores rendered values, selected identity and any photograph checksum on
its immutable issue; Party edits do not rewrite previously issued tickets.

Borrower photos and documents use authorized application routes. Direct storage
URLs are not a substitute for access checks. See [private media](../implementation/private-media-access.md)
and [action permissions](../implementation/action-permission-review.md).

Borrower autocomplete rebuilds an authorized Workspace queryset using signed tokens,
without Redis widget state. See [cache configuration](../implementation/cache-configuration.md).
License-scoped staff access remains optional and shelved as
[FW-001](../plans/future-work.md#fw-001-optional-owner-configurable-license-scope).

The detail page's Merge tab uses the same type-to-search picker as new-loan
customer selection. Its fixed merge search includes active, inactive and blocked
Parties, excludes the current target and archived duplicates, and returns the
same identifying labels. Results are paginated; the full Workspace directory is
not rendered into the form. The dedicated target-bearing endpoint requires Party
edit permission and a timestamp-signed exact URL token, with ordinary Workspace,
commercial/lifecycle and RLS checks. The submitted source is revalidated against
the same Workspace and eligibility constraints. Confirmation, conflict checks
and the existing merge service remain authoritative.

The current detail-page Party is retained; the selected duplicate is archived.
Merge now transfers every ordinary loan and Khata account's current borrower link
atomically, including drafts and closed loans. Each agreement retains its number,
financial source events, balances, custody and previously issued documents.
Ordinary loans retain immutable borrower-correction evidence; Khata retains an
actor-audited account move. Both original Party records remain traceable. An
admission racing with a merge either commits first and is transferred, or waits
and must select the retained Party. Database guards reject new/changed borrower
links to merged duplicates for both ordinary loans and Khata. An
explicit repair command completes historical incomplete merges using their
exact reciprocal recorded source/target metadata. Bounded servicing exports hold
Party-merged histories until portable remapping is supported; exact recovery
retains the complete evidence. See the
[consolidation decision](../adr/2026-10-16-party-merge-loan-consolidation.md).

Matching names do not automatically merge source customer records. Party import
now supports explicit per-batch decisions to keep reviewed source IDs separate,
with names unchanged, warnings, reasons and audit. Duplicate source IDs and stronger
identity matches remain conflicts; existing source aliases retain their normal
source/local change checks. These decisions cannot be mapping presets or identity
verification claims. See the
[name-review decision](../adr/2026-09-12-reviewed-party-name-collisions.md).


Contact methods and addresses can be ported through the staged profiles documented
in the [operator guide](../flows/party-master-portability.md#contact-methods-and-addresses-2026-09-12).
Party still owns phone/email/website validation, one primary/default per type and
primary contact summary synchronization. Imported verification claims remain
provenance, not local verification. Portable child identities survive native
child deletion as tombstones; imports never resurrect them automatically.

PC-04 also resolves exact earlier borrower references from immutable completed
native Party master rows' `source_refs` when no explicit SourceIdentity exists.
The accepted reference must identify exactly one local Party identity; pending,
foreign and ambiguous claims do not resolve. Explicit source bindings remain
authoritative, and no name match or local verification flag is inferred. This
lets a re-exported closed position find its imported borrower without rewriting
its original evidence. See the [exchange decision](../adr/2026-10-10-bounded-volume-exchange.md).

PC-05's [fresh business package](../implementation/fresh-business-package-pc05.md)
can additionally preserve original customer codes/counter, metadata, profile and
gallery bytes, document bytes and identifier relationships into an empty target.
It uses the same master/child validation and explicit role mappings; ambiguous
identity conflicts remain held. Customer document verification is retained as a
source claim rather than performed afresh. Other Party imports retain their
existing generated-code behavior. No portal or staff access travels with files.


Identifiers without documents also use the
[staged portability flow](../flows/party-master-portability.md#identifiers-without-documents-2026-09-12).
Identifier values retain native trim/uppercase validation and per-Party/type
uniqueness. Expiry is a source date, not an imported verification decision.
Identifier writes do not synchronize Party tax summary fields. No checksum or
identity-proofing policy was added by portability.


Party business roles use the [role portability flow](../flows/party-master-portability.md#party-roles-with-explicit-type-mapping-2026-09-12).
Explicit source-role to active Workspace PartyRoleType mapping is required. Imports
preserve the native one-ACTIVE-role-per-type constraint and allow distinct inactive
or ended histories; they do not create role definitions, memberships or staff grants.


Party relationships use the [two-reference portability flow](../flows/party-master-portability.md#party-relationships-with-both-party-references-2026-09-12).
Links are directional, may be active or inactive, and are unique by from/to/type
regardless of active state. Self-links are prohibited; inverse links are distinct
and are never created automatically. Both endpoints must resolve in the current
Workspace. These links do not replace the master relation label/name. Native
form validation and shared save behavior apply; no Party rules were changed.
