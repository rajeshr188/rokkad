# Agent operating contract: Django rebuild

Work only in this new prototype repository. Do not edit maintained Rokkad or read
its customer data/secrets. This project is independent of the Android prototype.

Required reading order:
1. docs/AGENT_MEMORY.md
2. docs/STATUS.md
3. docs/ROADMAP.md and docs/AGENT_WORKFLOW.md
4. docs/DOMAIN.md and fixtures/loan-examples.json
5. docs/ARCHITECTURE.md, docs/DEV_SETUP.md and docs/adr/
6. docs/UX.md and docs/ACCEPTANCE.md
7. Relevant existing implementation/tests before changing behavior.

Build the earliest incomplete vertical slice, then continue through P5. Preserve
money/custody evidence, exact arithmetic, scope, atomicity and retry safety.
Commands own financial writes; views/forms/templates contain no financial posting.
No float, generic workflow engine, microservices, general ledger, API for Android
or premature package hierarchy. Ordinary Django models/services/selectors suffice.

Web/workers use a restricted PostgreSQL role; migrations use separate owner-only
settings. Workspace-owned rows require direct ownership, forced RLS, registry
coverage and restricted-role adversarial tests. SQLite cannot prove this boundary.

Update STATUS after every meaningful slice; keep setup, roadmap, durable memory
and ADRs accurate. Do not report planned checks as passed. Use synthetic data.
Local implementation/tests are authorized; no deployment/publication/provider
activation or production migration is implied. Follow docs/AGENT_WORKFLOW.md.
