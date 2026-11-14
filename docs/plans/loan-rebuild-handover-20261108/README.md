# Independent loan-management rebuild handovers

Prepared 2026-11-08. This deliverable contains specifications only; implementation
of both prototypes is NOT STARTED.

The owner selected two independent applications: a Django web prototype and a
standalone native Kotlin/Jetpack Compose Android prototype. Android has no Django
API/backend dependency and owns its local Room book. Both use synthetic data.

| Agent | Self-contained pack | Paste-ready first instruction |
|---|---|---|
| Django | [Django README](django/README.md) | [Django START-HERE](django/START-HERE.md) |
| Android | [Android README](android/README.md) | [Android START-HERE](android/START-HERE.md) |

Copy one pack's contents to its own new empty repository outside maintained Rokkad.
Give each agent only its pack and its START-HERE text. No access to this repository
or the other project is required. Each has AGENTS instructions, setup contract,
architecture, domain rules, UX flows, acceptance IDs, roadmap, initial status,
future work, durable memory, ADR and machine-readable examples.

Shared specification pawn-prototype/1.0 comprises identical DOMAIN, UX, ACCEPTANCE,
AGENT_WORKFLOW and loan-examples.json in each pack. These are behavioral copies,
not shared running code. The 16 example cases expose cross-language drift.
Version any deliberate divergence rather than silently redefining 1.0.

P0: reproducible setup + persisted shell + exact calculators.
P1: full narrow origination-to-settlement/return demo.
P2: partial servicing and supported corrections.
P3: operating queues, history and daily cash.
P4: explainable risk and follow-up.
P5: recovery, visual/accessibility acceptance, build and complete handover.

P1 is the first useful demo; P5 is the requested completed prototype. The default
daily interest profile is a fictional deterministic demonstration convention,
not existing Rokkad parity, recommended lending terms or real-use acceptance.
Each STATUS explicitly distinguishes specification from implemented/tested software.

Maintained Rokkad source, production data, release, credentials and current
origination work are outside scope. No application implementation, production
operation, deployment, remote repository creation or publication is part of this
handover task. Root STATUS records packet validation only.
