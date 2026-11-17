---
status: completed
owner: notify-v2
updated: 2026-11-17
tags: [mvp, notify-v2, notifications, loans, whatsapp, compatibility]
related: [../plans/mvp-consolidation-20261117.md, mvp-capability-inventory-20261117.md, ../flows/loan-risk-notice.md]
---

# Notify v2 MVP responsibility audit

## Demonstrated minimum kernel

Current Loans workflows use Notify v2 as a delivery boundary, not as the owner of
loan decisions. Loans creates a reviewed notice intent and frozen recipient/payload,
then Notify v2 retains the event, template version, scheduled job, rendered digital
artifact, attempt history, provider outcome and idempotent provider identity.
Delivery calls back into Loans readiness immediately before dispatch, so a changed
payment, correction, borrower, assessment or transaction position can block stale
delivery. Delivery success or failure never changes the loan.

The currently demonstrated ordinary channel is email. WhatsApp has a guarded
acceptance-only path and authenticated receipt storage. Its webhook also hands
inbound customer messages to Party phone verification, so the Workspace WhatsApp
integration cannot be treated as isolated notification dead weight.

## Compatibility breadth without a demonstrated current creator

| Surface | Source finding | Safe conclusion now |
|---|---|---|
| Non-loan event domains | Sales, Purchase, Inventory, Accounting, HR and General remain model choices; no non-test runtime creator was found. | Do not create more through routine administration; query production aggregates before altering stored choices. |
| SMS | Included in digital-channel selection, but dispatch deliberately fails because no provider exists. | Unsupported for new MVP delivery; historical jobs must remain readable. |
| Letter, Post and In-App | Persisted channel choices exist, but no current dispatcher was found. | Compatibility only until stored jobs/artifacts/batches are inventoried. |
| Renderer variants | PDF/Text/HTML/Django choices persist, while current message rendering uses the same Django string-template path; digital artifacts choose HTML for email and text otherwise. | Do not expose arbitrary new renderer selection without a demonstrated workflow. |
| Generic policies/templates/recipients | Staff admin links expose unrestricted model creation from Notification settings. Loans itself creates or selects its required Loan-domain rows. | This is the clearest stop-create candidate, subject to owner scope confirmation. |
| Delivery batches | List/detail/send/export/printed/posted readers remain. No non-test current batch creator was found; ordinary Loans jobs are unbatched. | Preserve readers and artifacts; hide routine batch prominence only after production batch/job counts and owner confirmation. |
| Workspace WhatsApp setup | Configuration, controlled acceptance, receipts and webhook code remain; customer outbound messaging is stated closed. Inbound callbacks support Party phone verification. | Preserve callback/evidence compatibility. Decide separately whether Workspace self-service configuration remains an MVP feature. |

Platform-owner WhatsApp is a separate control-plane system and is outside this
audit.

## Smallest proposed Phase 6 change

After production aggregate evidence and owner confirmation:

1. Keep Loans intent creation, frozen recipient/content, templates required by
   Loans, jobs, artifacts, attempts, email delivery and delivery-time readiness.
2. Keep read/export access to all historical jobs, batches, attempts, artifacts and
   WhatsApp receipts.
3. Stop routine creation of generic event domains, unsupported channels and
   arbitrary renderer/policy/template/recipient rows; remove their generic admin
   links from the Workspace page.
4. Keep Workspace WhatsApp callback and retained acceptance evidence, but do not
   reopen customer dispatch. Treat self-service sender setup as a separate owner
   decision because Party verification currently consumes inbound messages.
5. Do not remove model fields, choices, tables or files in this phase.

## Required evidence before code retirement

Use restricted aggregate-only production access to count event types by domain,
policies/templates/jobs by channel, batches by status, artifacts and attempts, and
WhatsApp integrations/runs/results/receipts with last activity. Do not expose
recipient identifiers, addresses, message bodies or provider payloads. A zero or
hidden navigation is not deletion authority; retain readers through a compatibility
interval before any schema decision.

## Aggregate inventory mechanism

`check_notify_v2_inventory --all-workspaces` now implements the preferred Notify
portion of that evidence contract. It refuses non-PostgreSQL or already-atomic
execution, opens one repeatable-read transaction in database read-only mode, enters
each non-public Workspace's forced-RLS context in turn and merges the results before
emitting one report with no Workspace identity. `--workspace-id <id>` remains for
fictional or explicitly approved scoped diagnosis. Its JSON contains only:

- event, policy, template, batch and job groups by stored enum/status;
- recipient, attempt and artifact counts with maximum activity dates;
- WhatsApp integration, acceptance and receipt counts/statuses with maximum dates.

It never selects or emits recipient names, contact details, addresses, message
content, source identifiers, raw payloads, file paths or provider identifiers.
Six tests cover the report allowlist, forbidden-key contract, actual scoped ORM
grouping, cross-Workspace merging and both transaction/RLS command modes. A merged
run against the fictional local review database completed successfully for one
Workspace and returned an empty aggregate report.
That local zero is a command rehearsal only and says nothing about production
usage.

The final fresh-database boundary run passes 21 inventory, forced-RLS isolation,
model Workspace-isolation and access-policy tests. The disposable database was
destroyed after the run.

## Owner decision and production evidence

The owner approved the proposed MVP boundary and an aggregate-only production
inventory on 17 November 2026. The one-shot operator ran through SSH stdin in the
existing production web container; it asserted PostgreSQL `REPEATABLE READ, READ
ONLY` before querying. It checked six non-public Workspaces and emitted only the
merged contract above.

The aggregate contained no batches, policies, artifacts, email jobs or webhook
receipts. It retained one active `GENERAL` event type, one active Django-rendered
WhatsApp template, two recipients, two events, two failed WhatsApp jobs and their
two failed attempts. It also contained one enabled Workspace integration and two
claimed acceptance runs with two `unknown` results. The latest activity was 28
October 2026; callback verification was last recorded on 27 October. These are
historical acceptance-test/evidence records, not demonstrated customer delivery.
No Workspace, recipient, contact, message, source-record, provider or payload
identity was selected or emitted, and the inventory made no production change.

## Implemented MVP boundary

- Generic Notify admin models are inspection-only: GET/read access is retained,
  while add, POST change and delete are refused.
- Notification settings no longer exposes generic event/policy/template/recipient
  administration or Workspace WhatsApp configuration actions.
- Direct Workspace WhatsApp setup and connection-test GET/POST routes return 404.
- The authenticated WhatsApp webhook, Party phone-verification handoff, existing
  integration/evidence rows, Loans-owned notice creation, and historical batch,
  job, attempt, artifact and receipt readers remain intact.
- No field, choice, table, row, file or provider configuration was deleted.

All 74 Notify v2 tests pass on the isolated PostgreSQL test database, including
the new direct-write boundary, webhook/delivery behavior, RLS, access policy and
historical readers. Ruff passes and Black formats the changed Python files. The
task-owned tmpfs database is destroyed after final verification.
