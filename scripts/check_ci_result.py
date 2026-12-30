"""Reject missing plans, skipped required jobs and unsuccessful selected checks."""

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ci_changes import matrix_for_mode


def validate_results(values):
    mode = values.get("CI_MODE", "")
    expected = matrix_for_mode(mode)
    matrix = json.loads(values.get("CI_MATRIX", ""))
    if json.dumps(matrix, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("Selected matrix does not match the required CI plan.")
    docs_only = values.get("DOCS_ONLY", "")
    if docs_only != str(mode == "docs").lower():
        raise ValueError("Documentation flag and CI plan disagree.")
    browser = values.get("BROWSER_CHECKS", "")
    if browser not in {"true", "false"}:
        raise ValueError("Browser-check selection is missing or invalid.")
    jewellery = values.get("JEWELLERY_BROWSER", "")
    if jewellery not in {"true", "false"} or (mode != "full" and jewellery == "true"):
        raise ValueError("Invalid Jewellery browser selection.")
    event = values.get("CI_EVENT", "")
    if not event:
        raise ValueError("CI event is missing.")
    if mode == "loan-ui" and (event != "pull_request" or browser != "true"):
        raise ValueError("The reduced UI plan requires a PR and browser checks.")
    if mode == "docs" and (event not in {"push", "pull_request"} or browser != "false"):
        raise ValueError("The prose plan is invalid for this event.")
    if event not in {"push", "pull_request"} and (
        browser != "true" or jewellery != "true"
    ):
        raise ValueError("A full manual/fallback run requires browser checks.")
    required = {
        "CHANGES": "success",
        "QUALITY": "success",
        "DOCS": "success" if mode == "docs" else "skipped",
        "SUITES": "skipped" if mode == "docs" else "success",
    }
    for key, expected_status in required.items():
        if values.get(key) != expected_status:
            raise ValueError(f"{key} must be {expected_status} for the selected plan.")


def main():
    try:
        validate_results(os.environ)
    except (ValueError, TypeError) as exc:
        print(f"CI result rejected: {exc}", file=sys.stderr)
        return 1
    print("Every required check in the validated CI plan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
