"""CI cannot pass by losing a selected lane or skipping a required job."""

from copy import deepcopy
import json
from unittest import TestCase
from unittest.mock import patch

from scripts.check_ci_result import main, validate_results
from scripts.ci_changes import matrix_for_mode


def values(mode="full", event="pull_request"):
    return {
        "CI_MODE": mode,
        "CI_MATRIX": json.dumps(matrix_for_mode(mode)),
        "DOCS_ONLY": str(mode == "docs").lower(),
        "BROWSER_CHECKS": str(
            mode == "loan-ui" or event == "workflow_dispatch"
        ).lower(),
        "CI_EVENT": event,
        "JEWELLERY_BROWSER": str(event == "workflow_dispatch").lower(),
        "CHANGES": "success",
        "QUALITY": "success",
        "DOCS": "success" if mode == "docs" else "skipped",
        "SUITES": "skipped" if mode == "docs" else "success",
    }


class ResultGateTests(TestCase):
    def test_complete_valid_plans_pass(self):
        for mode, event in (
            ("docs", "pull_request"),
            ("docs", "push"),
            ("loan-ui", "pull_request"),
            ("full", "pull_request"),
            ("full", "push"),
            ("full", "workflow_dispatch"),
        ):
            with self.subTest(mode=mode, event=event):
                self.assertIsNone(validate_results(values(mode, event)))

    def test_every_required_status_is_enforced(self):
        for mode in ("docs", "loan-ui", "full"):
            original = values(mode)
            for key in ("CHANGES", "QUALITY", "DOCS", "SUITES"):
                for status in ("", "failure", "cancelled", "skipped", "success"):
                    if status == original[key]:
                        continue
                    with self.subTest(mode=mode, key=key, status=status):
                        with self.assertRaises(ValueError):
                            validate_results(dict(original, **{key: status}))

    def test_missing_or_inconsistent_plan_is_rejected(self):
        original = values()
        for key in original:
            changed = dict(original)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                validate_results(changed)
        for change in (
            {"CI_MODE": "unknown"},
            {"CI_MATRIX": "{"},
            {"CI_MATRIX": "null"},
            {"DOCS_ONLY": "true"},
            {"BROWSER_CHECKS": "False"},
            {"JEWELLERY_BROWSER": "False"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_results(dict(original, **change))

    def test_omitted_duplicate_or_additional_matrix_jobs_are_rejected(self):
        for mode in ("loan-ui", "full"):
            original = values(mode)
            matrix = json.loads(original["CI_MATRIX"])
            for index in range(len(matrix["include"])):
                changed = deepcopy(matrix)
                del changed["include"][index]
                with (
                    self.subTest(mode=mode, omitted=index),
                    self.assertRaises(ValueError),
                ):
                    validate_results(dict(original, CI_MATRIX=json.dumps(changed)))
            for extra in ({"suite": "foundation"}, {"suite": "unknown"}):
                changed = deepcopy(matrix)
                changed["include"].append(extra)
                with (
                    self.subTest(mode=mode, extra=extra),
                    self.assertRaises(ValueError),
                ):
                    validate_results(dict(original, CI_MATRIX=json.dumps(changed)))

    def test_browser_checks_and_event_scope_cannot_be_lost(self):
        for change in (
            {"BROWSER_CHECKS": "false"},
            {"CI_EVENT": "push"},
            {"CI_EVENT": "workflow_dispatch"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_results(dict(values("loan-ui"), **change))
        with self.assertRaises(ValueError):
            validate_results(
                dict(values("full", "workflow_dispatch"), BROWSER_CHECKS="false")
            )
        with self.assertRaises(ValueError):
            validate_results(dict(values("docs"), CI_EVENT="workflow_dispatch"))

    def test_jewellery_browser_needs_full_matrix_and_is_required_on_manual_runs(self):
        validate_results(dict(values(), JEWELLERY_BROWSER="true"))
        for mode in ("docs", "loan-ui"):
            with self.assertRaises(ValueError):
                validate_results(dict(values(mode), JEWELLERY_BROWSER="true"))
        with self.assertRaises(ValueError):
            validate_results(
                dict(values("full", "workflow_dispatch"), JEWELLERY_BROWSER="false")
            )

    def test_invalid_matrix_types_do_not_compare_equal_to_valid_shards(self):
        for replacement in (True, 1.0, "1"):
            original = values()
            matrix = json.loads(original["CI_MATRIX"])
            next(row for row in matrix["include"] if row.get("shard") == 1)[
                "shard"
            ] = replacement
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                validate_results(dict(original, CI_MATRIX=json.dumps(matrix)))

    def test_cli_returns_failure_for_missing_results(self):
        with patch.dict("os.environ", {}, clear=True), patch("sys.stderr"):
            self.assertEqual(main(), 1)
        with (
            patch.dict("os.environ", values("loan-ui"), clear=True),
            patch("sys.stdout"),
        ):
            self.assertEqual(main(), 0)
