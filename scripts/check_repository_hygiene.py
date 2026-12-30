"""Reject tracked generated files; never delete local files or inspect their contents."""

from pathlib import PurePosixPath
import subprocess
import sys

GENERATED_ROOTS = {
    "staticfiles",
    "outputs",
    "output",
    "media",
    ".tmp",
    "tmp",
    ".worktrees",
    ".local-backups",
    "backup",
    "%SystemDrive%",
    "pgdata",
    "docker-data",
    "playwright-report",
    "test-results",
}


def private_asset(path):
    name = PurePosixPath(path).name.lower()
    if name in {".env.example", ".env.container.example"}:
        return False
    return (
        name in {".env", "pgpass.local", "runtime.local"}
        or name.startswith(".env.")
        or name.endswith(
            (
                ".dump",
                ".backup",
                ".bak",
                ".db",
                ".sqlite",
                ".sqlite3",
                ".sql",
                ".sql.gz",
                ".tar.gz",
                ".pfx",
                ".p12",
                ".key",
                ".age",
                ".bundle",
            )
        )
    )


def violations(paths):
    return [
        path
        for path in paths
        if private_asset(path)
        or path.split("/", 1)[0] in GENERATED_ROOTS
        or "__pycache__" in path.split("/")
        or path.endswith((".pyc", ".pyo"))
    ]


def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
    errors = violations(filter(None, paths))
    if errors:
        print("Private and generated files must not be tracked:\n" + "\n".join(errors))
        return 1
    print("No tracked private file patterns or protected generated outputs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
