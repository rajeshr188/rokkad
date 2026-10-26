---
status: approved-not-activated
owner: project
updated: 2026-10-27
tags: [whatsapp, service, template, acceptance]
related: [../plans/whatsapp-service-notices-20261026.md]
---

# Service-notice template submitted to Meta

Subsequent checkpoint: Meta shows Active - Quality pending; authenticated API
readiness verifies APPROVED and the exact body. See the
[release preparation](whatsapp-service-release-preparation-20261027.md). The
In review observations below retain the original submission checkpoint. Service
sending remains disabled.

The owner explicitly approves submitting the prepared exact English utility
template. WhatsApp Manager creates the following record on 27 October:

| Field | Observed value |
| --- | --- |
| Business portfolio | Rokkad / `1758180855292885` |
| WhatsApp account | `1076466488355201` |
| Name | `rokkad_service_update_v1` |
| Provider template ID | `1588586743041966` |
| Language / category | English (`en`) / Utility |
| Current UI status | In review |
| Messages sent | 0 |

Exact submitted BODY, with no header, footer or buttons:

> Jai Mataji Sa.Rokkad service notice: {{1}}. Impact period: {{2}} to {{3}}. Help: {{4}}. For assistance, email support@rokkad.com. Reply STOP to stop Rokkad WhatsApp messages.

The four parameters remain reviewed service text, impact start, impact end and
canonical support link. The fictional review examples describe a short
29 October Workspace-settings maintenance window. They are not a real published
incident, a source record or authorization to send that example to an owner.

The original `deploy/whatsapp/service-template.json` in PR 29 retains the
26 October proposal snapshot for its tests. Its draft label is historical;
this submission record supersedes its earlier not-submitted status. Neither
the proposal nor this receipt is an approved runtime template mapping. Read back
fresh provider ID/name/language/category/components/body and actual approval
before binding; an In review result cannot pass sender readiness.

## Sender source acceptance

The complete sender source `15ee6874ecb0a098ffa9c2067a639b15abdfe674` passes all
hosted gates in [CI 40397226966](https://github.com/rajeshr188/rokkad/actions/runs/40397226966).
The independently staged host image `f3889dc1714f` matches all 2,209 runtime files;
22 wrapper cases, systemd syntax and restricted-role read-only startup pass,
with no pending migrations. The earlier public fixture-directory permission
failure is resolved and its successful rerun retained. No live reader, policy,
credential, owner choice or source changes.

## Remaining release boundary

Meta approval remains pending at this observation. Actual credential-fed service
readiness, compatible release bindings and any new dated service activation stay
separate. Sending needs a real reviewed notice and genuine service-specific
consent before the source, with shared aggregate policy/budget coordination.
Do not manufacture maintenance, promote captures, reset capacity or repeat a test.
The accepted setup/subscription rollout continues unchanged. Service/customer
messaging stays off; SMS stays deferred.

Local evidence: `.tmp/whatsapp-service-20261027/meta-template-submission.json`,
`meta-template-submitted.png`, `host-staged.json` and `completion-checkpoint.json`.
The browser result is retained at the provider's template details page.
