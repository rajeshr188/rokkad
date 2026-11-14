# Rokkad loan rebuild: independent Django prototype

Prepared 2026-11-08. Implementation has not started. This is a self-contained
handover pack for a new project, not a branch of maintained Rokkad.
Copy this folder's contents into a new empty repository outside that checkout.
Then give an implementing agent [START-HERE.md](START-HERE.md).

Build a complete staff-operated Django web prototype: origination, servicing,
operating queues and explainable risk. Android is an independent implementation;
no API/backend work for Android is required.

Read [AGENTS.md](AGENTS.md), [status](docs/STATUS.md),
[roadmap](docs/ROADMAP.md), [setup](docs/DEV_SETUP.md),
[architecture](docs/ARCHITECTURE.md), [domain](docs/DOMAIN.md),
[UX](docs/UX.md), [acceptance](docs/ACCEPTANCE.md),
[agent workflow](docs/AGENT_WORKFLOW.md) and [future work](docs/FUTURE_WORK.md).
Use [the JSON examples](fixtures/loan-examples.json) as executable tests.

First demo: P1, a persisted loan from draft through settlement/return.
Requested completed prototype: P5, including recovery and developer/user handover.
All commands in DEV_SETUP describe the interface the P0 agent must create; they
are not evidence of currently existing scripts. Status owns actual verification.
