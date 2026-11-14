# Agent operating contract: standalone Android rebuild

Build only in this new isolated project. Do not edit maintained Rokkad or use its
customer records, secrets or database. Android is independent of Django.

Required reading:
1. docs/AGENT_MEMORY.md
2. docs/STATUS.md
3. docs/ROADMAP.md and docs/AGENT_WORKFLOW.md
4. docs/DOMAIN.md and fixtures/loan-examples.json
5. docs/ARCHITECTURE.md, docs/DEV_SETUP.md and docs/adr/
6. docs/UX.md and docs/ACCEPTANCE.md
7. Relevant implementation, Room schema, ViewModels and tests before editing.

Use native Kotlin, Compose/Material 3, ViewModels, coroutines/StateFlow and Room.
One app module initially, with a pure Kotlin calculation package and explicit
transactional commands. No financial logic in composables, no Double/Float money,
no DAO calls from screens, no network/backend dependency or fake persistent book.
Manual dependency injection is sufficient; avoid empty Clean Architecture layers.

Complete earliest slices through P5. Preserve contract/evidence, ownership,
atomicity, command recovery and actual custody. Update STATUS/roadmap/setup after
meaningful work. Declare missing emulator/SDK checks honestly; a JVM test is not
device acceptance. Synthetic local development is authorized; no Play publication,
cloud connection, real payments or production customer data.
