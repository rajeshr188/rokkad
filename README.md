---
status: active
owner: project
updated: 2026-12-30
tags: [readme, pawn-lending, workspace, architecture]
related: [docs/README.md, docs/STATUS.md, AGENTS.md]
---

# Rokkad

<img src="static/images/brand/rokkad-hindi.png" alt="Rokkad — रोक्कड़" width="480">

Rokkad Cloud is a digital pawn register for recording loans, receiving
payments, releasing pledges and monitoring a lending portfolio.

- **Counter staff** record new or earlier loans, print tickets, collect payments
  and record pledge handovers. [Pawn workflows](docs/domain/pawn-mvp-workflows.md)
- **Owners** set up licences, registers and lending defaults, and review cash
  reports, pledge books, portfolio health and Business Data exports.
  [First-loan setup](docs/flows/first-loan-setup.md)
- **Developers** use the [documentation index](docs/README.md) for the
  architecture, domain rules, verification and operating procedures.

[Status](docs/STATUS.md) records the last verified production release and
recovery. See [active work](docs/plans/active.md) for pending acceptance,
[Milestone 0](docs/plans/milestone-0-consolidation.md) for the local combined rehearsal
and the [Windows lab](docs/implementation/development-environment.md) for isolated development.

## Architecture

Django serves Workspace-scoped data through PostgreSQL forced row-level
security and a restricted runtime role. Identity, Workspace authority and
billing live in the [control plane](docs/architecture/control-plane-contracts.md).
Party owns borrower identity. Loans owns agreements, payments and custody.
Rates supplies valuation inputs, and Notify v2 handles authorized delivery.

Ordinary pawn servicing uses accepted loan records and balances. Earlier
agreements keep their approved terms and continue through the relevant
historical readers. Monitoring projects the current position, valuation
and maturity. [Current-state architecture](docs/adr/2026-11-21-current-state-lending-architecture.md)
and the [constitution](docs/constitution.md) define these boundaries.

Business Data exchanges supported operational records. Complete recovery
uses the database and private media, including saved document copies.
[Workbook contract](docs/implementation/simple-business-xlsx-20261121.md)
and [release and recovery](docs/flows/development-to-production.md).

## Runtime

Python **3.14**, Django pinned in [requirements.txt](requirements.txt),
PostgreSQL **16** development/CI baseline,
standard Django backend and distinct owner/runtime roles. The UI uses Django
templates, HTMX, Bootstrap/crispy forms and Select2. Docker/Gunicorn/WhiteNoise
serve the app. Production media is private Cloudflare R2; database/runtime recovery
uses separately scoped encrypted off-server artifacts. Optional Redis supports
existing cache uses; risk monitoring needs no Redis queue or cross-request cache.

Install with `requirements.txt` and `requirements.lock` constraints. See
[private media](docs/implementation/private-media-access.md) and
[cache configuration](docs/implementation/cache-configuration.md).

## Local development

Use the [container runbook](docs/implementation/container-and-ci.md) for an isolated
database/media stack. Copy `.env.container.example` to `.env.container`, replace
placeholders and use separate owner/runtime passwords. Do not use production or
existing business data for experiments.

```sh
docker compose --env-file .env.container config --quiet
docker compose --env-file .env.container build
docker compose --env-file .env.container up -d db
# First initialization only: provision a NEW restricted runtime role.
docker compose --env-file .env.container run --rm migrate python scripts/provision_runtime_role.py
docker compose --env-file .env.container run --rm migrate
docker compose --env-file .env.container up -d web
```

Open `http://localhost:8000`. `docker compose --env-file .env.container down`
stops the stack while retaining named volumes.

For separate Windows worktrees use the [synthetic lab](docs/implementation/development-environment.md).
The legacy dev settings below share rokkad_shared_dev. Verify the actual
database and media targets before running any migration or test.

For host development, create and activate a Python 3.14 virtual environment:

```sh
python -m venv .venv
# Activate .venv using your shell's command.
python -m pip install -r requirements.txt -c requirements.lock
python -m pip check
```

For development tools, also install `requirements-dev.txt` with
`requirements-dev.lock` constraints. Run `python scripts/check_dependencies.py --installed`
and `python scripts/check_python_quality.py` before submitting changes. The
[dependency/tooling audit](docs/implementation/python-dependency-audit-20261017.md)
lists package usage, available upgrades and the pinned uv workflow.

`manage.py` defaults to `django_project.settings.dev`. Configure `.env` using the
[PostgreSQL role guide](docs/implementation/postgresql-runtime-role.md). Web and
worker must never use owner-only migration settings.

```sh
python manage.py migrate --settings django_project.settings.migration --noinput
python manage.py check --database default
python manage.py runserver
```

Read [business setup](docs/flows/business-setup.md) and
[testing and migrations](docs/implementation/testing-and-migrations.md).

## Verification and contributions

Follow [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md). Update Status
and relevant guidance with meaningful changes. Prefer the smallest coherent
Django implementation preserving evidence, authority and Workspace isolation.

```sh
python scripts/check_current_docs.py
python scripts/check_app_boundaries.py
python manage.py makemigrations --settings django_project.settings.test --check --dry-run
python manage.py test apps.tenant_apps.loans.tests --settings django_project.settings.test --noinput
```

Tests create/drop a disposable database. Adversarial RLS DML uses restricted
`NOSUPERUSER NOBYPASSRLS`. Never run suites concurrently against one test database
or point tests at normal development data.

CI is [workspace-checks.yml](.github/workflows/workspace-checks.yml): documentation,
imports, migrations, runtime-role startup, control-plane/business regressions and
container smoke checks. See [CI details](docs/implementation/container-and-ci.md).

## License

See [LICENSE](LICENSE) for repository and dependency notices.

