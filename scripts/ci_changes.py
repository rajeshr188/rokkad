"""Select reviewed PR impact plans; unknown changes and code pushes stay full."""

import json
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
LOAN_UI_FILES = frozenset(
    {
        "templates/loans/pawn/detail.html",
        "templates/loans/pawn/_detail_header.html",
        "templates/loans/pawn/_correction_actions.html",
        "static/css/loan-detail-layouts.css",
        "static/js/loan-sections.js",
    }
)
SHARED_BROWSER_PATHS = (
    ".github/workflows/workspace-checks.yml",
    "scripts/ci_changes.py",
    "templates/base_tenant.html",
    "templates/layouts/workspace.html",
    "templates/components/navigation/",
    "static/css/accessible-ui.css",
)
JEWELLERY_BROWSER_PATHS = (
    "apps/tenant_apps/jewellery/",
    "apps/subscriptions/entitlements.py",
    "apps/subscriptions/route_policy.py",
    "templates/jewellery/",
    "templates/party/",
    "templates/components/list_toolbar.html",
    "static/css/jewellery.css",
    "static/js/jewellery.js",
    "scripts/check_jewellery_browser.py",
)
MONITORING_BROWSER_PATHS = (
    "apps/tenant_apps/loans/selectors/live_risk.py",
    "apps/tenant_apps/loans/selectors/risk_portfolio.py",
    "apps/tenant_apps/loans/selectors/dashboard_health.py",
    "apps/tenant_apps/loans/services/risk_",
    "templates/loans/setup/_monitoring_readiness.html",
    "templates/loans/setup/risk_portfolio.html",
    "templates/loans/pawn/live_rate_impact.html",
    "apps/tenant_apps/loans/selectors/rate_impact.py",
    "apps/tenant_apps/loans/web/operations.py",
    "templates/company/_financial_health.html",
    "templates/company/_dashboard_health.html",
    "scripts/check_monitoring_evidence_layouts.py",
)
# Billing and Rates use independent clones of the migrated foundation DB.
# Keep the same eight-runner ceiling and spend the freed slots on Loans.
LOAN_SHARDS = 5
DB_SUITES = ("foundation", "boundary", "portability", "loans")


def safe_path(path):
    return (
        isinstance(path, str)
        and bool(path)
        and not any(ord(char) < 32 or ord(char) == 127 for char in path)
        and "\\" not in path
        and ".." not in PurePosixPath(path).parts
        and not PurePosixPath(path).is_absolute()
        and PurePosixPath(path).as_posix() == path
    )


def documentation_only(paths):
    if not paths:
        return False
    for path in paths:
        if not safe_path(path):
            return False
        if path in DOC_FILES:
            continue
        if not (path.endswith(".md") and path.startswith(DOC_FOLDERS)):
            return False
    return True


def matrix_for_mode(mode):
    if mode not in {"docs", "loan-ui", "full"}:
        raise ValueError("Unknown CI selection mode.")
    # A nonempty unused matrix avoids empty-matrix expansion for the skipped job.
    return {
        "include": [
            {"suite": suite, **({"shard": shard} if shard else {})}
            for suite in DB_SUITES
            for shard in (range(1, LOAN_SHARDS + 1) if suite == "loans" else (None,))
        ]
    }


def select_checks(paths, *, event):
    valid = (
        isinstance(paths, (list, tuple))
        and bool(paths)
        and all(safe_path(path) for path in paths)
    )
    known_event = event in {"push", "pull_request"}
    shared = (
        not valid
        or not known_event
        or any(path.startswith(SHARED_BROWSER_PATHS) for path in paths)
    )
    jewellery_browser = shared or any(
        path.startswith(JEWELLERY_BROWSER_PATHS) for path in paths
    )
    browser = shared or any(
        path in LOAN_UI_FILES or path.startswith(MONITORING_BROWSER_PATHS)
        for path in paths
    )
    if valid and known_event and documentation_only(paths):
        mode, browser, reason = "docs", False, "Only allowlisted prose changed."
    elif (
        valid
        and event == "pull_request"
        and all(path in LOAN_UI_FILES or documentation_only([path]) for path in paths)
    ):
        mode, reason = (
            "loan-ui",
            "Only reviewed loan-detail presentation files changed.",
        )
    else:
        mode, reason = (
            "full",
            "Code push, manual run, protected path or uncertain history.",
        )
    return {
        "mode": mode,
        "docs_only": mode == "docs",
        "browser_checks": browser,
        "jewellery_browser": jewellery_browser,
        "matrix": matrix_for_mode(mode),
        "reason": reason,
    }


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
    event = os.environ.get("CI_EVENT", "")
    paths = changed_paths(
        event,
        before=os.environ.get("CI_BEFORE", ""),
        base=os.environ.get("CI_BASE", ""),
        head=os.environ.get("CI_HEAD", ""),
    )
    plan = select_checks(paths, event=event)
    values = {
        "docs_only": str(plan["docs_only"]).lower(),
        "mode": plan["mode"],
        "browser_checks": str(plan["browser_checks"]).lower(),
        "jewellery_browser": str(plan["jewellery_browser"]).lower(),
        "matrix": json.dumps(plan["matrix"], separators=(",", ":")),
    }
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            for name, value in values.items():
                stream.write(f"{name}={value}\n")
    summary = (
        f"CI selection: {plan['mode']}. {plan['reason']}\n"
        f"Database jobs: {0 if plan['docs_only'] else len(plan['matrix']['include'])}; "
        f"loan browser checks: {plan['browser_checks']}, "
        f"Jewellery browser: {plan['jewellery_browser']}.\n"
    )
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(summary)
    print(summary, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
