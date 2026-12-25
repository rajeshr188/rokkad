---
status: active
owner: project
updated: 2026-11-15
tags: [deployment, docker, ci, rls]
related: [postgresql-runtime-role.md, ../plans/project-hardening.md]
---

# Containers and CI

The [development-to-production flow](../flows/development-to-production.md)
defines artifact promotion and current operator checks. The production Compose
template now includes the existing report-reader role, explicit resource/log
limits and external volumes. Set `ROKKAD_MEDIA_VOLUME` to the existing persistent
volume and `ROKKAD_STATIC_VOLUME` to a collected/verified release static volume;
all three runtime readers share those bindings. `ROKKAD_NETWORK` selects the
existing DB-connected external network. This template change does not
recreate any existing production service automatically.

The image uses Python 3.14 and a non-root application user. PostgreSQL 16 is the
development/CI baseline. The multi-stage build keeps compilers out of the runtime
image. The Dockerfile explicitly copies runtime directories, six operator scripts
and docs/contracts. The committed tar stream used by CI and release builds can
include tracked files outside the local .dockerignore allowlist. Keep both lists
aligned. Local environment files, uploads, dumps, Git history, virtual environments
and archived documentation stay out of the release. No credentials are build args.

The Python base is pinned by digest. `requirements.txt` names direct dependencies;
`requirements.lock` constrains the complete resolved runtime distribution set for
the consolidated candidate. CI and Docker install with these constraints. Update
both deliberately when resolving dependency security findings, then rebuild and
validate. Supply `--build-arg ROKKAD_REVISION=<source-commit>` to record the source
identity in the image. Retain the final image digest, since apt repositories and
other build infrastructure are not fully hermetic. The bound cutover template
installer is included; private template packs and target manifests stay outside.
See the [candidate report](release-candidate-20260924.md) for current promotion gates.

The [17 October audit](python-dependency-audit-20261017.md) separates 41 direct
runtime requirements from the 65-package uv-generated universal Python 3.14 lock.
Development tools have their own `requirements-dev.txt`/`requirements-dev.lock`;
Docker's allowlist excludes them. The dependency checker rejects mismatched direct
pins and checks installed runtime versions in every CI suite. A separate quality
job installs pinned tools, runs Ruff correctness checks and Black on changed Python
files; it needs no database. The existing pip-based Docker/runtime install remains.

## Local development, separate from the existing local database

Runtime builds use Docker BuildKit's temporary read-only mount of builder wheels
for installation. The same pinned base and locked packages are installed without
retaining a wheel-archive COPY layer in the final image. Modern Docker Desktop/
Compose use BuildKit; legacy non-BuildKit builders are not supported by this
Dockerfile. Builder caches are distinct from the deployed runtime image; this
change does not claim lower server RSS or delete existing build/recovery images.

Copy `.env.container.example` to `.env.container` and replace its three placeholders.
Use different passwords for owner and runtime. All commands below run from the repo
root and explicitly select that file; they do not use your normal development `.env`.

```sh
docker compose --env-file .env.container config --quiet
docker compose --env-file .env.container build
docker compose --env-file .env.container up -d db
# First initialization only: create a NEW runtime role and owner default grants.
docker compose --env-file .env.container run --rm migrate python scripts/provision_runtime_role.py
docker compose --env-file .env.container run --rm migrate
docker compose --env-file .env.container up -d web
```

Open http://localhost:8000. Stop any other server using that port first. Data is in
the `rokkad-dev` Compose project's named PostgreSQL/media volumes, not your existing
host database. PostgreSQL is not published on a host port. The database container's
owner is an administrator of this disposable development cluster; only the separate
runtime login enters the web service. Compose explicitly lists web environment
variables instead of loading owner secrets into it.

The provisioning script refuses an existing runtime role, rather than resetting its
password or extending its grants. Reuse the existing role for subsequent runs. Its
default table/sequence grants apply only to objects created by the same migration
owner. An existing external role/database should use the reviewed SQL in
[the role guide](postgresql-runtime-role.md), including default privileges for the
actual owner. Do not rerun provisioning as an unrelated database administrator and
assume future migrations by another owner inherit those grants.

For code updates: rebuild, run the migration service explicitly, then recreate web.
The web entry point runs deployment/database checks and rejects pending migrations;
it never applies migrations. Local `container_dev` settings allow HTTP cookies and
console email; they are separate from production and ordinary Windows dev settings.

Use `docker compose --env-file .env.container down` to stop this stack while retaining
data. Do not use `down --volumes` unless you intend to erase this development data.

## Production recipe

`docker-compose.production.yml` runs a versioned image against separately managed
PostgreSQL. It does not provision a database, publish private media, configure a TLS
proxy, activate billing or claim production acceptance.

Prepare private `.env.production.runtime` and `.env.production.migration` files using
your secret manager. These files are Git-ignored and excluded from the image.

- Runtime: explicit `DB_RUNTIME_USER`/`DB_RUNTIME_PASSWORD`; `DB_USER`/`DB_PASSWORD`
  must also contain the runtime identity because base settings read them. Include
  database host/port/name, a strong SECRET_KEY, exact DJANGO_ALLOWED_HOSTS, and the
  normal email/optional-provider settings required by settings. Do not include owner
  credentials. `DEBUG=False`; choose TLS/redirect configuration with your proxy.
- Migration: explicit `DB_MIGRATION_NAME`, `DB_MIGRATION_USER` and
  `DB_MIGRATION_PASSWORD`, plus base settings inputs. Never rely on the migration
  module's development database-name default for a production operation.
- The dormant Cloudflare configuration currently requires its four settings even
  when FileSystemStorage is used. Supply non-secret placeholders if it is unused;
  do not mistake those settings for an enabled private storage integration.

After backup/recovery and target-database checks, an operator can run:

```sh
# Export ROKKAD_IMAGE to a reviewed, explicitly versioned image tag first.
docker compose -f docker-compose.production.yml run --rm migrate
docker compose -f docker-compose.production.yml run --rm web python manage.py collectstatic --noinput
docker compose -f docker-compose.production.yml up -d web
```

The image's default web command runs `scripts/start_web.py`, which enforces the
restricted-role and schema checks before Gunicorn. Non-container deployments should
use the same entry point (or run its checks as a mandatory release gate). Directly
invoking Gunicorn bypasses this launcher. Deploy checks currently fail on errors;
TLS/HSTS warnings require assessment for the actual proxy arrangement, not silent
dismissal. The proxy may serve static files but must not expose a broad `/media/`
alias. Complete [private-media acceptance](private-media-access.md) and restore
rehearsals before production.

## CI

The owner-approved [CI improvement](ci-speedup-20261020.md) partitions Loans into
three independent ordinary Django jobs, each with its own PostgreSQL service.
The committed timing profile balances complete test classes. Every job audits
its exact assignment against current whole-package discovery before running;
new tests are admitted independently of timing data. Owner migrations, restricted
runtime startup and adversarial RLS checks retain their roles.

A conservative diff selector now has three plans, verified locally on 14 November.
The implementation is in [ci_changes.py](../../scripts/ci_changes.py); read
[Status](../STATUS.md) for integration state.

| Change/event | Database jobs | Required checks |
| --- | ---: | --- |
| Only allowlisted prose, PR or push | 0 | Python quality, selection/shard guards, documentation links/archive/hygiene |
| PR limited to the five presentation files below, optionally with eligible prose | 6 | Foundation, boundary, portability, all three Loans shards; native/imported loan-detail browser checks |
| Code push, manual dispatch, shared/unmapped change or uncertain history | 8 | Full existing matrix; browser checks also run for mapped UI changes, manual runs and uncertain history |

The reviewed presentation map contains only these exact files:

- `templates/loans/pawn/detail.html`
- `templates/loans/pawn/_detail_header.html`
- `templates/loans/pawn/_correction_actions.html`
- `static/css/loan-detail-layouts.css`
- `static/js/loan-sections.js`

These files serve the same detail page; its view, authorization, correction and
imported-history consumers retain Loans, boundary and portability coverage. The
reduced PR plan skips only recurring billing and Rates. Browser dependencies are
installed from existing pinned browser requirements on the foundation runner;
the two existing acceptance cases share its ordinary Django test command and
database setup. No runtime image dependency is added. This first map reduces
selected PR work, not the longest Loans job; hosted minutes/cost are unmeasured.

The existing prose allowlist includes `docs/README.md`, so eligible status/plan/
implementation updates can include their index without selecting database jobs.
Root agent instructions, architecture/domain contracts, JSON/hash fixtures,
checkout attributes, Python/tests, shared templates/assets, financial services,
models, migrations, RLS, settings, dependencies and CI implementation select full
checks. Mixed diffs with any unmapped path select full, regardless of path order.
Renames count both old and new paths; missing history, empty diffs and malformed
paths fail to full coverage. All code pushes, including main, retain all eight
jobs. Manual dispatch always selects full coverage and browser checks.

Python quality and the database-free selector/result/shard tests run independently
of the selected matrix. The final `CI result` uses
[check_ci_result.py](../../scripts/check_ci_result.py) to reject an invalid or
incomplete matrix, inconsistent flags/events and failed/cancelled/skipped required
jobs. Dynamic expansion follows GitHub's
[JSON output matrix pattern](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions#example-returning-a-json-object).
Draft pull requests use local verification. Their hosted jobs wait until the
pull request is marked ready for review. Mark it ready once the revision is
stable. Converting it back to draft cancels any in-flight run through the
existing concurrency group. A skipped draft result is never release acceptance.
Ready pull requests, the configured push branches and manual dispatch retain the
existing checks. Keep development commits local and batch the publication so
the final hosted check is useful.

`.github/workflows/workspace-checks.yml` runs on PRs, main/rls-mvp pushes and manual
dispatch. Every selected database lane provisions a restricted runtime role in its
own disposable PostgreSQL service and runs ordinary owner-backed Django test
migrations. Mandatory foundation also migrates the base database with owner-only
settings, checks drift and verifies runtime startup. Its negative check proves
owner startup fails specifically with tenancy.E020. The other lanes leave the
base schema empty; their test databases remain independent and fully migrated.
The `schema` step still runs everywhere, so existing preparation-success guards
continue to protect every test command. See the [setup profile](ci-setup-profile-20261114.md).
Explicit test labels cover context/metadata, deployment configuration, canonical
control-plane contracts, app authorization and the real first-loan HTTP journey;
Loans regressions use a separate fresh test DB run. RLS adversarial tests deliberately
use restricted roles; the test runner retains owner access for database lifecycle.

The workflow then builds (never publishes) the image and checks it against the
migrated database and collects production static assets with runtime credentials
only. CI credentials are disposable
constants, not deployment secrets. Dependency pins remain in requirements.txt;
the Docker build is a clean-install check, not an advisory/vulnerability audit.
