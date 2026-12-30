"""Windows, synthetic data only. See docs/implementation/development-environment.md."""

import argparse
from contextlib import closing
from hashlib import sha256
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

import psycopg2
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["prepare", "check", "migrate", "serve", "test"]
    )
    parser.add_argument("labels", nargs="*")
    parser.add_argument("--port", type=int, default=8500)
    parser.add_argument("--lab", default="development16")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.lab) or any(
        (folder / ".env").exists() for folder in (ROOT, ROOT / "django_project")
    ):
        parser.error("Use a local lab name and a checkout without .env")
    for path in (ROOT / "media", ROOT / "staticfiles"):
        if path.is_symlink() or path.is_junction() or path.resolve() != path:
            parser.error("Use checkout-local media and staticfiles directories")
    if args.labels and (
        args.action != "test"
        or not all(re.fullmatch(r"\w+(?:\.\w+)*", label) for label in args.labels)
    ):
        parser.error("Only dotted test labels are accepted")
    if not 8000 <= args.port <= 8999:
        parser.error("Use a development port in 8000-8999")
    lab = Path(os.environ["LOCALAPPDATA"]) / "Rokkad" / args.lab
    os.chdir(ROOT)
    # Do not inherit provider, cloud, libpq, settings or proxy overrides.
    allowed = "SYSTEMROOT TEMP TMP PATH USERPROFILE APPDATA LOCALAPPDATA COMSPEC PATHEXT WINDIR SYSTEMDRIVE PROCESSOR_ARCHITECTURE NUMBER_OF_PROCESSORS PROGRAMFILES"
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed.split()}
    os.environ.clear()
    os.environ.update(env)
    suffix = sha256(os.fsencode(os.path.normcase(ROOT))).hexdigest()[:16]
    database = "rokkad_lab_" + suffix
    role = "reader_writer_" + suffix
    password = (lab / "pgpass.local").read_text().strip()
    with closing(
        psycopg2.connect(
            dbname="postgres",
            user="m0_owner",
            password=password,
            host="127.0.0.1",
            port=56485,
            connect_timeout=3,
        )
    ) as connection:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("SHOW data_directory")
            if (
                Path(cursor.fetchone()[0]).resolve() != (lab / "pg").resolve()
                or connection.server_version // 10000 != 16
            ):
                parser.error("Unexpected PostgreSQL cluster")
            # One command per checkout. No unattended destruction of a prior test DB.
            cursor.execute("SELECT pg_try_advisory_lock(hashtext(%s))", [database])
            if not cursor.fetchone()[0]:
                parser.error("This checkout is busy")
            cursor.execute("SELECT datname FROM pg_database")
            names = {row[0] for row in cursor}
            if args.action == "test" and "test_" + database in names:
                parser.error("Existing test database requires review")
            if args.action == "prepare" and database not in names:
                cursor.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database))
                )
            elif database not in names:
                parser.error("Run prepare first")

        local = lab / suffix
        local.mkdir(exist_ok=True)
        key = local / "runtime.local"
        if args.action == "prepare" and not key.exists():
            with key.open("x") as stream:
                stream.write(secrets.token_hex(32))
        runtime = key.read_text()
        owner = args.action in ("prepare", "migrate", "test")
        env.update(
            SECRET_KEY=sha256(("django:" + runtime).encode()).hexdigest(),
            ADMINS="Lab <lab@example.invalid>",
            DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1,testserver",
            DB_HOST="127.0.0.1",
            DB_PORT="56485",
            DB_NAME=database,
            DB_MIGRATION_NAME=database,
            DB_RUNTIME_USER=role,
            DB_RUNTIME_PASSWORD=runtime,
            DB_USER="m0_owner" if owner else role,
            DB_PASSWORD=password if owner else runtime,
            DJANGO_SETTINGS_MODULE="django_project.settings."
            + ("migration" if owner else "base"),
            DEBUG=str(args.action == "serve"),
            TEMP=str(local),
            TMP=str(local),
            PYTHONUTF8="1",
        )
        print(database, args.action, flush=True)

        def run(*command):
            subprocess.run([sys.executable, *command], check=True, env=env)

        if args.action == "prepare":
            env["ROKKAD_RUNTIME_GRANT_EXISTING"] = "1"
            run("scripts/provision_runtime_role.py")
        if args.action in ("prepare", "migrate"):
            run(
                "manage.py",
                "migrate",
                "--settings",
                "django_project.settings.migration",
                "--noinput",
            )
        elif args.action == "test":
            run(
                "manage.py",
                "test",
                "--settings",
                "django_project.settings.test",
                "--noinput",
                "--timing",
                *(args.labels or ["apps.tenant_apps.loans.tests"]),
            )
        else:
            run("scripts/start_web.py")
            if args.action == "serve":
                run("manage.py", "runserver", f"127.0.0.1:{args.port}", "--noreload")


if __name__ == "__main__":
    main()
