# Rokkad loan rebuild: independent Android prototype

Prepared 2026-11-08. Implementation has not started. Copy this folder's contents into
a new empty Android project repository outside maintained Rokkad. Give its agent
[START-HERE.md](START-HERE.md). No other handover folder is required.

Build a standalone Kotlin + Jetpack Compose application with Room local persistence.
It must operate in airplane mode, including origination, servicing, operating queues,
risk and recovery. No Django, API, Firebase, WebView, remote login or cloud setup.

Start with [AGENTS.md](AGENTS.md), [status](docs/STATUS.md),
[roadmap](docs/ROADMAP.md), [setup](docs/DEV_SETUP.md),
[architecture](docs/ARCHITECTURE.md), [domain](docs/DOMAIN.md),
[UX](docs/UX.md), [acceptance](docs/ACCEPTANCE.md),
[agent workflow](docs/AGENT_WORKFLOW.md) and [future work](docs/FUTURE_WORK.md).
Implement [the JSON examples](fixtures/loan-examples.json) as executable Kotlin tests.

First useful demo P1; complete requested prototype P5. Local operator attribution
is not server-grade authentication. Synthetic data only. Documentation describes
the setup interface to create; no Gradle project or APK exists yet.
