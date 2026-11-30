---
status: active
owner: project
updated: 2026-11-14
tags: [development, contributing]
---

# Contributing to Rokkad

Read [AGENTS.md](AGENTS.md), [agent memory](docs/AGENT_MEMORY.md) and
[Status](docs/STATUS.md) before changing the project. Use the existing Django
services, selectors and tests; preserve domain authority, immutable evidence and
Workspace isolation. Check the relevant ADR and domain guide first.
The [active work index](docs/plans/active.md) identifies the checkout to open
and the current development and recovery branches.

Follow the [development-to-production flow](docs/flows/development-to-production.md)
for task scope, local commits, final-revision CI, build-once artifacts, preflight,
controlled deployment and preservation-led retention. Its scripts do not assert
that repository protection or unattended production deployment is configured.
The older [workflow proposal](docs/implementation/development-workflow.md) retains
the broader background and options.
The owner's 14 November Git/worktree housekeeping expectations are active in
[AGENTS.md](AGENTS.md#git-workflow-and-working-set-discipline); configured repository
enforcement and production authorization remain separate.

## Git checkpoints for every task

Agents should proactively recommend the next Git action at each stage:

| Stage | Agent responsibility |
| --- | --- |
| Start | Identify current branch, dirty/local-only work, remote freshness and existing task checkouts; recommend a clean base or consolidation first |
| Implement | Keep one coherent task branch; add a worktree only for needed isolation; keep reusable source out of ignored output folders |
| Verified checkpoint | Review the scoped diff and recommend a meaningful commit; state tests and remaining limits |
| Share/review | Recommend the branch push and PR when ready, with the exact target, checks and scope; respect existing authorization |
| Integrate | Require the applicable final-revision checks and review; state whether integration actually happened |
| Finish/switch | Reconcile main safely, retire completed checkouts through verified recovery, and explicitly account for remaining uncommitted/local-only work |

Use a short delivery state at handoff: uncommitted / local commit / pushed / merged /
deployed, followed by the next concrete Git action. Recommend the smallest coherent
commit or PR, rather than accumulate unrelated tasks or create a permanent branch
for every review. Preserved historical/recovery refs remain protected until their
own retention decision. Never mix unrelated local changes into a housekeeping commit.

## Development and checks

Use Python 3.14 with pinned requirements and a disposable PostgreSQL database.
Run development checks locally to save hosted CI minutes. Keep the PR in draft
while making changes, batch the push, and mark the reviewed revision ready when
it is time to run the required hosted checks.
The [README](README.md#local-development), [container runbook](docs/implementation/container-and-ci.md)
and [testing guide](docs/implementation/testing-and-migrations.md) describe setup.
Keep owner-only migration credentials separate from restricted web/worker roles.
Never aim tests at normal development or production business data.

Install development tools with
`python -m pip install -r requirements-dev.txt -c requirements-dev.lock`.
The project pins uv 0.13.1, Black 26.10.1, Ruff 0.17.1 and pip-audit 2.10.1;
activate the project virtual environment to avoid older global executables.
`python scripts/check_python_quality.py` runs Ruff correctness checks over
maintained source and Black over changed Python files (including new files).
Use `--base <revision>` for a branch/PR comparison. Historical migrations and
archived docs/prototypes are excluded. Broader style/import/type checks remain
future work; this is not a claim of full lint or typing coverage.

```sh
python scripts/check_dependencies.py --installed
python scripts/check_python_quality.py
python scripts/check_current_docs.py --all-current
python scripts/check_repository_hygiene.py
python scripts/check_app_boundaries.py
python scripts/check_document_archives.py
python -m unittest scripts.test_repository_hygiene scripts.test_app_boundaries
node --test scripts/test_loan_directory.cjs scripts/test_counter_entry.cjs
python manage.py test <affected.test.module> --settings django_project.settings.test --noinput
```

Run relevant lifecycle, permission, accounting and RLS checks for behavioral
changes. Current integration/default is `main`; create new task branches from it.
CI runs on pull requests, main/rls-mvp and the retained handover checkpoint
`work/loan-servicing-contract-ld01`; manual dispatch remains available.
Do not move the remote default branch or remove release/checkpoint refs as cleanup.

VS Code automatic pytest/unittest discovery is disabled: use Django with explicit
test settings and isolated owner/runtime roles from its terminal. Do not run
competing suites against one test database.

## Files and documentation

Author static assets in `static/` or app-owned static directories. Generate
`staticfiles/` using collectstatic; never commit collected output, runtime media,
logs, local backups or test outputs. Put task logs under `.tmp/<dated-task>/` and
synthetic visual evidence under `outputs/<dated-task>/`. Keep secrets local.

Use `outputs/` for new synthetic visual captures; the singular `output/` is a
legacy location, not a second default. Existing `outputs/` also contains historical
source/admission packages, provider/release evidence and operator scripts. Do not
delete or rename it wholesale. Put reusable maintained code in the normal source
or `scripts/` with review; retain one-off helpers with their dated task evidence.
Classify originals, recovery dependencies and reproducible generated files before
any later archival/expiry. Keep normal Git/source searches ignore-aware.

Browser checks use [pinned offline fixtures](scripts/fixtures/bootstrap-5.3.8/README.md).
See [browser verification](docs/implementation/browser-layout-verification.md).
Original reference documents and sample PDFs are indexed in
[reference assets](docs/archive/reference/README.md).

Update Status after meaningful work; keep stable rules in memory, accepted
decisions in `docs/adr/`, flows in `docs/flows/`, implementation evidence in
`docs/implementation/`, and plans in `docs/plans/`. Archive dated execution history
with provenance and maintained links. Preserve customer-source, recovery and
untracked work; an ignored file is not necessarily disposable.

