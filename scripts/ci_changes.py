"""Select the small documentation check only for a known prose-only diff."""

import os
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOC_FILES = {
    "README.md",
    "CONTRIBUTING.md",
    "docs/README.md",
    "docs/STATUS.md",
    "docs/AGENT_MEMORY.md",
}
DOC_FOLDERS = ("docs/implementation/", "docs/plans/", "docs/archive/")


def documentation_only(paths):
    if not paths:
        return False
    for path in paths:
        parts = PurePosixPath(path).parts
        if ".." in parts or "\\" in path or path.startswith("/"):
            return False
        if path in DOC_FILES:
            continue
        if not (path.endswith(".md") and path.startswith(DOC_FOLDERS)):
            return False
    return True


def changed_paths(event, *, before="", base="", head="", root=ROOT):
    """None means full checks: manual run, empty/unavailable history or bad SHAs."""
    if event not in {"push", "pull_request"}:
        return None
    start = before if event == "push" else base
    if not all(
        re.fullmatch(r"[0-9a-fA-F]{40}", sha or "") and set(sha) != {"0"}
        for sha in (start, head)
    ):
        return None
    try:
        if event == "pull_request":
            start = subprocess.check_output(
                ["git", "merge-base", start, head],
                cwd=root,
                stderr=subprocess.PIPE,
                text=True,
            ).strip()
        # Treat renames as deletion + addition: moving code into docs cannot
        # conceal the deleted executable path from the safe allowlist.
        raw = subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "-z", start, head],
            cwd=root,
            stderr=subprocess.PIPE,
        )
        return [path for path in raw.decode("utf-8").split("\0") if path]
    except subprocess.CalledProcessError, UnicodeError:
        return None


def main():
    paths = changed_paths(
        os.environ.get("CI_EVENT", ""),
        before=os.environ.get("CI_BEFORE", ""),
        base=os.environ.get("CI_BASE", ""),
        head=os.environ.get("CI_HEAD", ""),
    )
    selected = documentation_only(paths)
    value = "true" if selected else "false"
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.write(f"docs_only={value}\n")
    print("Documentation checks selected." if selected else "Full checks selected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
