"""Fail-closed path selection, including real Git deletion/rename history."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.ci_changes import changed_paths, documentation_only, main


class ChangeSelectionTests(unittest.TestCase):
    def test_prose_checkpoint_and_implementation_changes_are_lightweight(self):
        self.assertTrue(
            documentation_only(
                [
                    "docs/STATUS.md",
                    "docs/README.md",
                    "docs/implementation/ci-speedup-20261020.md",
                    "README.md",
                ]
            )
        )

    def test_executable_contract_and_unknown_changes_require_full_checks(self):
        for path in [
            "apps/loans.py",
            "apps/tests/test_loan.py",
            "scripts/ci_changes.py",
            "scripts/test_ci_changes.py",
            ".github/workflows/workspace-checks.yml",
            "requirements.lock",
            "requirements-dev.lock",
            "Dockerfile",
            "docker-compose.yml",
            ".gitattributes",
            "static/js/form-submit-guard.js",
            "apps/orgs/migrations/0014_simple_workflow_default.py",
            "AGENTS.md",
            "docs/contracts/loan.json",
            "docs/contracts/loan.md",
            "docs/architecture/control-plane-contracts.md",
            "docs/domain/pawn.md",
            "docs/constitution.md",
            "docs/implementation/fixture.json",
            "docs/plans/loan-rebuild-handover-20261108/django/fixtures/loan-examples.json",
            "docs/plans/loan-rebuild-handover-20261108/django/MANIFEST.sha256",
            "docs/implementation/../../apps/code.md",
            "docs/../apps/code.md",
            "docs\\README.md",
            "/docs/README.md",
            "docs/README.md.py",
            "unknown.md",
        ]:
            with self.subTest(path=path):
                for paths in (["docs/README.md", path], [path, "docs/README.md"]):
                    self.assertFalse(documentation_only(paths))
        self.assertFalse(documentation_only([]))
        self.assertFalse(documentation_only(None))

    def test_manual_runs_invalid_shas_and_missing_history_fail_closed(self):
        with patch("scripts.ci_changes.subprocess.check_output") as git:
            self.assertIsNone(
                changed_paths(
                    "workflow_dispatch", before="a" * 40, base="a" * 40, head="b" * 40
                )
            )
            git.assert_not_called()
        self.assertIsNone(changed_paths("push", before="0" * 40, head="a" * 40))
        self.assertIsNone(
            changed_paths("pull_request", base="$(unsafe)", head="a" * 40)
        )
        with patch(
            "scripts.ci_changes.subprocess.check_output",
            side_effect=subprocess.CalledProcessError(128, "git"),
        ):
            self.assertIsNone(changed_paths("push", before="a" * 40, head="b" * 40))

    def test_code_renamed_to_markdown_still_requires_full_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return subprocess.check_output(
                    [
                        "git",
                        "-c",
                        "user.name=CI Test",
                        "-c",
                        "user.email=ci@example.invalid",
                        *args,
                    ],
                    cwd=root,
                    stderr=subprocess.PIPE,
                    text=True,
                ).strip()

            git("init", "-q")
            (root / "example.py").write_text("pass\n")
            git("add", ".")
            git("commit", "-qm", "code")
            before = git("rev-parse", "HEAD")
            (root / "docs/implementation").mkdir(parents=True)
            (root / "example.py").rename(root / "docs/implementation/example.md")
            git("add", "-A")
            git("commit", "-qm", "move")
            head = git("rev-parse", "HEAD")
            for event in ("push", "pull_request"):
                paths = changed_paths(
                    event, before=before, base=before, head=head, root=root
                )
                self.assertEqual(
                    set(paths), {"example.py", "docs/implementation/example.md"}
                )
                self.assertFalse(documentation_only(paths))

    def test_outputs_explicit_boolean_for_both_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            with (
                patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}),
                patch(
                    "scripts.ci_changes.changed_paths", return_value=["docs/STATUS.md"]
                ),
            ):
                self.assertEqual(main(), 0)
            with (
                patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}),
                patch("scripts.ci_changes.changed_paths", return_value=None),
            ):
                self.assertEqual(main(), 0)
            self.assertEqual(
                output.read_text().splitlines(), ["docs_only=true", "docs_only=false"]
            )


if __name__ == "__main__":
    unittest.main()
