# Development setup contract

This pack contains no application yet. P0 must create and verify the following
interface, then replace unverified details with exact tested values and results.
Do not tell a developer these scripts already exist.

## Selected baseline and pinning

Python 3.14, PostgreSQL 16, Django 5.2 LTS (5.2.19 checked 2026-11-08), psycopg 3.
Use the supported security patch available at bootstrap, verify compatibility and
pin it. This separate rebuild's pins do not change maintained Rokkad dependencies.
Django's [support table](https://www.djangoproject.com/download/) and
[Python compatibility](https://docs.djangoproject.com/en/5.2/faq/install/) are sources.

Use ordinary pip/venv, runtime requirements + exact resolved lock, separate dev/
browser dependencies. Choose one formatter/linter (Ruff is sufficient), Django's
test runner and Playwright only for meaningful user journeys. No Node frontend
build, DRF, Celery, Redis or cloud account is required for P0/P1. Vendor/pin any
small CSS/JS assets; core UI must work without a CDN or external network.

## Project files P0 must supply

- .python-version, pyproject.toml, requirements.in/requirements.lock (or documented
  equivalent), separate development/browser locks, .gitignore, .env.example.
- compose.yaml with task-specific PostgreSQL service/port/named volume. Default
  bind 127.0.0.1; do not reuse another project's DB/volume or port implicitly.
- scripts/dev.py: doctor, bootstrap, migrate, seed-demo, run, test, check.
- scripts/dev.py: backup and restore by P5. Non-destructive defaults; restore to an
  explicitly named empty destination, never a blanket reset/volume deletion.
- Manage.py, config/settings/base.py, local.py, migration.py, test.py.
- README quickstart and exact Windows/macOS/Linux differences actually verified.

The setup helper must be a thin convenience wrapper, not a new framework. Print
actionable missing-tool errors and never log credentials. Document direct
manage.py alternatives alongside wrapper commands.

## Intended fresh-start commands (agent must implement them)

Windows PowerShell, from the new project root:

~~~powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
Copy-Item .env.example .env
docker compose up -d db
.venv\Scripts\python.exe scripts/dev.py doctor
.venv\Scripts\python.exe scripts/dev.py bootstrap
.venv\Scripts\python.exe scripts/dev.py migrate
.venv\Scripts\python.exe scripts/dev.py seed-demo
.venv\Scripts\python.exe scripts/dev.py run
~~~

POSIX: python3.14 -m venv .venv, then .venv/bin/python for the same Python tasks;
cp .env.example .env. Shell activation is optional. Define localhost:8000 as the
default app address. Generate demo accounts/secrets locally; no committed working
passwords or reused production values. Demo-seed is idempotent and synthetic-only.

## Roles and settings

.env.example documents DB name/host/port, separate migration-owner and restricted
runtime credentials, SECRET_KEY, DEBUG, ALLOWED_HOSTS, timezone and private media
root. Ignore .env, DB dumps/media/local artifacts. Parse variables explicitly;
never connect to a production URL as fallback.

All schema migration uses:
python manage.py migrate --settings config.settings.migration
Tests use:
python manage.py test --settings config.settings.test
Web uses local/runtime credentials without superuser/BYPASSRLS/table ownership.
Owner credentials must not be available through ordinary web settings.

bootstrap provisions only the named local database/roles. test creates a uniquely
named disposable test DB with an owner setup step, then executes application/
adversarial DML under restricted role. Never prove isolation with superuser tests.
Doctor detects wrong DB/role, missing PostgreSQL/Docker, conflicts and pending
configuration without printing secrets. Document a local-PostgreSQL alternative.

## Verification and troubleshooting

After P0 document tested OS, Python/Django/PostgreSQL/container versions, startup,
migration, seed and test outputs. Check wrong credentials, DB unavailable, occupied
port, missing environment and expired session errors. Browser dependencies install
separately. After P5 rehearse fresh checkout to first loan, backup and isolated
restore; never claim unrun platform paths were verified.
