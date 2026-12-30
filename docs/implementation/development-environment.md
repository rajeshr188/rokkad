---
status: active
owner: project
updated: 2026-12-30
tags: [consolidation, verification]
---

# Windows development and isolated testing

[Milestone 0](../plans/milestone-0-consolidation.md) / [Containers and CI](container-and-ci.md) / [PostgreSQL roles](postgresql-runtime-role.md)

## Start a synthetic checkout

Use a clean feature checkout with **no .env**. Keep credentials and
database storage in a user-private local profile outside synced directories.
Use a fresh clone after a repository history replacement. Do not copy
old credentials, local backups or Git metadata into the new checkout.
Run the following from the checkout root after creating the environment.

```powershell
git worktree list
$py = (Resolve-Path .venv314/Scripts/python.exe).Path
& $py -m pip check
& $py scripts/check_dependencies.py --installed
& $py -m unittest scripts.test_local_lab
```

On a fresh machine use `py -3.14 -m venv .venv314` first. From source
install `-r requirements.txt -c requirements.lock` with `python -m pip install`
and repeat with requirements-dev and requirements-browser and their
matching locks. Run `python -m playwright install chromium` once in that
environment. Check `Get-Command initdb,pg_ctl,psql` and require version 16.
For a **new** lab only, initialize once with a generated owner password.

```powershell
$lab = Join-Path $env:LOCALAPPDATA 'Rokkad\development16'
if (Test-Path -LiteralPath $lab) { throw 'Inspect existing lab before continuing' }
New-Item -ItemType Directory -Path $lab -ErrorAction Stop | Out-Null
& $py -c "import secrets,sys,pathlib; pathlib.Path(sys.argv[1]).open('x').write(secrets.token_hex(24))" "$lab\pgpass.local"
if ($LASTEXITCODE) { throw 'Password file creation failed' }
initdb -D "$lab\pg" -U m0_owner -A scram-sha-256 --pwfile "$lab\pgpass.local" -E UTF8 --locale=C
if ($LASTEXITCODE) { throw 'Inspect incomplete cluster' }
```

### Daily use

Start the cluster once only when stopped. Check that port 56485 is free
first. Never redirect commands to an existing server after a bind failure.

```powershell
$name = 'development16'
$lab = Join-Path $env:LOCALAPPDATA "Rokkad\$name"
pg_ctl -D "$lab\pg" status
# Only if stopped and port free
pg_ctl -D "$lab\pg" -l "$lab\pg.log" -o "-p 56485 -h 127.0.0.1" -w start
$tool = @('scripts/local_lab.py', '--lab', $name)
& $py @tool prepare
& $py @tool check
& $py @tool serve --port 8500
```

Prepare creates a checkout-specific database and restricted login using
the existing role provisioner, then runs ordinary owner migrations.
Use `& $py @tool migrate` for later schema updates. Check runs the runtime
role, grants and pending-migration gate. Serve binds only to loopback.
Stop it with Ctrl+C in that terminal before any other lab action there.
The wrapper checks actual cluster version and data directory, derives
the database name from the resolved checkout path, sets the test and
migration targets consistently, serializes the checkout and refuses a
pre-existing test database. It rejects redirected media or staticfiles
roots, including Windows junctions. Keep the entire storage trees local.
A path change selects a different database.
Use a new checkout for a different active task. The cluster owner can
access all scratch databases, so this lab is for trusted local code only.

```powershell
& $py @tool test apps.tenant_apps.loans.tests.test_rls apps.tenancy.test_registry
& $py @tool test apps.tenant_apps.jewellery.tests scripts.check_jewellery_exceptions
& $py @tool test scripts.check_jewellery_browser scripts.check_origination_simplification_layouts
& $py @tool test apps.tenant_apps.data_portability.tests.test_owner_copy
& $py @tool test
& $py @tool test apps.tenant_apps.data_portability.tests apps.tenant_apps.party.tests
& $py scripts/check_app_boundaries.py
& $py scripts/check_current_docs.py --all-current
node --test (Get-ChildItem scripts/test_*.js,scripts/test_*.cjs).FullName
```

An unlabeled test runs all Loans. For the full application matrix use
[the CI labels](../../.github/workflows/workspace-checks.yml), one group at
a time including billing, rates, platform, boundaries and recovery.
Operator-only Linux tests require their own isolated Linux environment.
A busy checkout, interrupted test DB or stale path needs inspection.
Never use --noinput manually against an unverified target. When every
client has finished, stop only this lab with
`pg_ctl -D "$lab\pg" -m smart -w stop`. Retain its data.
