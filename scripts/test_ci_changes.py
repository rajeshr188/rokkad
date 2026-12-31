"""Fail-closed path selection, including real Git deletion/rename history."""

import os
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.ci_changes import (
    LOAN_UI_FILES,
    changed_paths,
    documentation_only,
    main,
    matrix_for_mode,
    select_checks,
)
from scripts.check_ci_result import validate_results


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
            for name, paths in (
                ("docs", ["docs/STATUS.md"]),
                ("loan-ui", ["static/js/loan-sections.js"]),
                ("full", None),
            ):
                output = Path(directory) / name
                summary = Path(directory) / (name + "-summary")
                with (
                    patch.dict(
                        os.environ,
                        {
                            "CI_EVENT": "pull_request",
                            "GITHUB_OUTPUT": str(output),
                            "GITHUB_STEP_SUMMARY": str(summary),
                        },
                    ),
                    patch("scripts.ci_changes.changed_paths", return_value=paths),
                ):
                    self.assertEqual(main(), 0)
                values = dict(
                    line.split("=", 1) for line in output.read_text().splitlines()
                )
                self.assertEqual(values["mode"], name)
                self.assertEqual(values["docs_only"], str(name == "docs").lower())
                self.assertEqual(values["browser_checks"], str(name != "docs").lower())
                self.assertEqual(json.loads(values["matrix"]), matrix_for_mode(name))
                self.assertIn("CI selection: " + name, summary.read_text())
                validate_results(
                    {
                        "CI_MODE": values["mode"],
                        "CI_MATRIX": values["matrix"],
                        "DOCS_ONLY": values["docs_only"],
                        "BROWSER_CHECKS": values["browser_checks"],
                        "JEWELLERY_BROWSER": values["jewellery_browser"],
                        "CI_EVENT": "pull_request",
                        "CHANGES": "success",
                        "QUALITY": "success",
                        "DOCS": "success" if name == "docs" else "skipped",
                        "SUITES": "skipped" if name == "docs" else "success",
                    }
                )

    def test_jewellery_browser_selection_and_shared_navigation(self):
        for event in ("pull_request", "push"):
            for path in (
                "apps/tenant_apps/jewellery/views.py",
                "templates/components/navigation/sidebar.html",
                "templates/components/list_toolbar.html",
                "templates/party/list.html",
                "static/css/accessible-ui.css",
                "scripts/check_jewellery_browser.py",
            ):
                with self.subTest(event=event, path=path):
                    plan = select_checks([path], event=event)
                    self.assertEqual(plan["mode"], "full")
                    self.assertTrue(plan["jewellery_browser"])
            mixed = select_checks(
                ["templates/jewellery/base.html", "static/js/loan-sections.js"],
                event=event,
            )
            self.assertTrue(mixed["browser_checks"] and mixed["jewellery_browser"])
            for other in (
                "docs/STATUS.md",
                "static/js/loan-sections.js",
            ):
                self.assertFalse(
                    select_checks([other], event=event)["jewellery_browser"]
                )
        self.assertTrue(select_checks(None, event="pull_request")["jewellery_browser"])
        self.assertTrue(
            select_checks(["README.md"], event="workflow_dispatch")["jewellery_browser"]
        )

    def test_shared_shell_and_selection_changes_check_both_browsers(self):
        for path in (
            "templates/base_tenant.html",
            "templates/layouts/workspace.html",
            ".github/workflows/workspace-checks.yml",
            "scripts/ci_changes.py",
        ):
            with self.subTest(path=path):
                plan = select_checks([path], event="pull_request")
                self.assertEqual(plan["mode"], "full")
                self.assertTrue(plan["browser_checks"])
                self.assertTrue(plan["jewellery_browser"])

    def test_monitoring_runs_browser_with_full_matrix(self):
        for path in (
            "apps/tenant_apps/loans/selectors/live_risk.py",
            "scripts/check_monitoring_evidence_layouts.py",
        ):
            plan = select_checks([path], event="pull_request")
            self.assertEqual(plan["mode"], "full")
            self.assertTrue(plan["browser_checks"])

    def test_reviewed_presentation_prs_keep_all_loan_shards_and_boundaries(self):
        for path in LOAN_UI_FILES:
            with self.subTest(path=path):
                plan = select_checks([path, "docs/STATUS.md"], event="pull_request")
                self.assertEqual(plan["mode"], "loan-ui")
                self.assertTrue(plan["browser_checks"])
                self.assertFalse(plan["docs_only"])
                rows = plan["matrix"]["include"]
                self.assertEqual(len(rows), 8)
                self.assertEqual(
                    {row["suite"] for row in rows},
                    {"foundation", "boundary", "portability", "loans"},
                )
                self.assertEqual(
                    [row["shard"] for row in rows if row["suite"] == "loans"],
                    [1, 2, 3, 4, 5],
                )

    def test_full_plan_preserves_the_existing_eight_job_contract(self):
        self.assertEqual(
            matrix_for_mode("full"),
            {
                "include": [
                    {"suite": "foundation"},
                    {"suite": "boundary"},
                    {"suite": "portability"},
                    {"suite": "loans", "shard": 1},
                    {"suite": "loans", "shard": 2},
                    {"suite": "loans", "shard": 3},
                    {"suite": "loans", "shard": 4},
                    {"suite": "loans", "shard": 5},
                ]
            },
        )

    def test_code_pushes_and_manual_runs_retain_full_coverage(self):
        paths = ["templates/loans/pawn/detail.html"]
        for event in ("push", "workflow_dispatch", "schedule", "unknown", ""):
            with self.subTest(event=event):
                plan = select_checks(paths, event=event)
                self.assertEqual(plan["mode"], "full")
                self.assertTrue(plan["browser_checks"])
                self.assertEqual(len(plan["matrix"]["include"]), 8)
        self.assertEqual(
            select_checks(["docs/STATUS.md"], event="push")["mode"], "docs"
        )
        self.assertEqual(
            select_checks(["docs/STATUS.md"], event="workflow_dispatch")["mode"], "full"
        )

    def test_mixed_or_unmapped_changes_never_reduce_checks(self):
        for unknown in (
            "templates/base_tenant.html",
            "templates/loans/pawn/collateral_correction.html",
            "apps/tenant_apps/loans/web/pawn_reads.py",
            "apps/tenant_apps/loans/services/agreement_corrections.py",
            "apps/tenant_apps/loans/models/pawn.py",
            "apps/tenant_apps/loans/migrations/0101_example.py",
            "apps/tenancy/context.py",
            "django_project/settings/test.py",
            "requirements.lock",
            "apps/tenant_apps/data_portability/tests/test_loan_history.py",
            "scripts/ci_changes.py",
            ".github/workflows/workspace-checks.yml",
            "static/js/loan-sections.js.map",
            "static/css/loan-detail-layouts.css.backup",
            "Templates/loans/pawn/detail.html",
            "docs/contracts/example.md",
        ):
            for paths in (
                [unknown, "static/js/loan-sections.js"],
                ["static/js/loan-sections.js", unknown],
            ):
                with self.subTest(paths=paths):
                    plan = select_checks(paths, event="pull_request")
                    self.assertEqual(plan["mode"], "full")
                    self.assertTrue(plan["browser_checks"])
                    self.assertEqual(plan["matrix"], matrix_for_mode("full"))

    def test_missing_or_malformed_paths_fail_to_full(self):
        for paths in (
            None,
            [],
            "docs/STATUS.md",
            [None],
            ["../static/js/loan-sections.js"],
            ["static\\js\\loan-sections.js"],
            ["./static/js/loan-sections.js"],
            ["static//js/loan-sections.js"],
            ["docs/implementation/example\n.md"],
        ):
            with self.subTest(paths=paths):
                plan = select_checks(paths, event="pull_request")
                self.assertEqual(plan["mode"], "full")
                self.assertTrue(plan["browser_checks"])

    def test_unreadable_diff_fails_to_full(self):
        with patch("scripts.ci_changes.subprocess.check_output", return_value=b"\xff"):
            paths = changed_paths("push", before="a" * 40, head="b" * 40)
        self.assertIsNone(paths)
        self.assertEqual(select_checks(paths, event="pull_request")["mode"], "full")

    def test_rename_of_code_into_mapped_path_still_requires_full(self):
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
            base = git("rev-parse", "HEAD")
            target = root / "static/js/loan-sections.js"
            target.parent.mkdir(parents=True)
            (root / "example.py").rename(target)
            git("add", "-A")
            git("commit", "-qm", "rename")
            paths = changed_paths(
                "pull_request", base=base, head=git("rev-parse", "HEAD"), root=root
            )
            self.assertEqual(set(paths), {"example.py", "static/js/loan-sections.js"})
            self.assertEqual(select_checks(paths, event="pull_request")["mode"], "full")

    def test_pr_uses_merge_base_when_target_branch_advances(self):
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
            (root / "README.md").write_text("base\n")
            git("add", ".")
            git("commit", "-qm", "base")
            original = git("rev-parse", "HEAD")
            git("switch", "-qc", "feature")
            target = root / "static/css/loan-detail-layouts.css"
            target.parent.mkdir(parents=True)
            target.write_text(".loan { color: black; }\n")
            git("add", ".")
            git("commit", "-qm", "style")
            head = git("rev-parse", "HEAD")
            git("switch", "--detach", original)
            (root / "shared.py").write_text("pass\n")
            git("add", ".")
            git("commit", "-qm", "base advanced")
            paths = changed_paths(
                "pull_request", base=git("rev-parse", "HEAD"), head=head, root=root
            )
            self.assertEqual(paths, ["static/css/loan-detail-layouts.css"])
            self.assertEqual(
                select_checks(paths, event="pull_request")["mode"], "loan-ui"
            )


class SchemaPreparationTests(unittest.TestCase):
    """Exercise the actual workflow shell without a database or Django."""

    @classmethod
    def setUpClass(cls):
        cls.workflow = (
            Path(__file__).resolve().parents[1]
            / ".github/workflows/workspace-checks.yml"
        ).read_text()
        git = Path(shutil.which("git")).resolve()
        bundled_bash = git.parent.parent / "bin/bash.exe"
        cls.bash = str(bundled_bash) if bundled_bash.exists() else shutil.which("bash")
        if not cls.bash:
            raise RuntimeError("Workflow safeguards require Bash.")

    def test_draft_pull_requests_do_not_start_runners(self):
        triggers, jobs = self.workflow.split("\njobs:\n", 1)
        self.assertIn("ready_for_review", triggers)
        self.assertIn("converted_to_draft", triggers)
        self.assertIn("workflow_dispatch:", triggers)
        draft_gate = (
            "github.event_name != 'pull_request' || !github.event.pull_request.draft"
        )
        for job in ("changes", "python-quality", "result"):
            with self.subTest(job=job):
                definition = jobs.split(f"  {job}:\n", 1)[1].split("    steps:", 1)[0]
                self.assertIn(draft_gate, definition)
        for job in ("documentation", "foundation"):
            with self.subTest(job=job):
                definition = jobs.split(f"  {job}:\n", 1)[1].split("    steps:", 1)[0]
                self.assertIn("needs: changes", definition)
                self.assertNotIn("always()", definition)

    def step(self, name):
        lines = self.workflow.splitlines()
        start = lines.index("      - name: " + name)
        end = next(
            (
                i
                for i in range(start + 1, len(lines))
                if lines[i].startswith("      - ")
            ),
            len(lines),
        )
        run = next(i for i in range(start, end) if lines[i] == "        run: |")
        return "\n".join(lines[start:run]), "\n".join(
            line[10:] for line in lines[run + 1 : end]
        )

    def execute(self, body, prefix, directory, **values):
        return subprocess.run(
            [
                self.bash,
                "--noprofile",
                "--norc",
                "-eo",
                "pipefail",
                "-c",
                prefix + body,
            ],
            cwd=directory,
            env={**os.environ, **values},
            capture_output=True,
            text=True,
        )

    def test_role_setup_runs_everywhere_and_only_foundation_builds_base_schema(self):
        header, body = self.step(
            "Provision runtime role and validate foundation schema"
        )
        self.assertNotIn("\n        if:", header)
        self.assertIn("id: schema", header)
        self.assertIn(
            "DJANGO_SETTINGS_MODULE: django_project.settings.migration", header
        )
        self.assertIn("CHECK_BASE_SCHEMA: ${{ matrix.suite == 'foundation' }}", header)
        expected = [
            "scripts/provision_runtime_role.py",
            "manage.py migrate --settings django_project.settings.migration --noinput",
            "manage.py makemigrations --settings django_project.settings.migration --check --dry-run",
        ]
        prefix = 'python() { printf "%s\\n" "$*"; }\n'
        with tempfile.TemporaryDirectory() as directory:
            for row in matrix_for_mode("full")["include"]:
                with self.subTest(row=row):
                    foundation = row["suite"] == "foundation"
                    result = self.execute(
                        body,
                        prefix,
                        directory,
                        CHECK_BASE_SCHEMA=str(foundation).lower(),
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(
                        result.stdout.splitlines(),
                        expected if foundation else expected[:1],
                    )

    def test_preparation_failure_cannot_be_hidden_by_later_commands(self):
        _, body = self.step("Provision runtime role and validate foundation schema")
        prefix = (
            'python() { printf "%s\\n" "$*"; '
            'if [ "$1" = "$FAIL_COMMAND" ] || [ "$2" = "$FAIL_COMMAND" ]; '
            "then return 19; fi; }\n"
        )
        for flag, failure, count in (
            ("true", "scripts/provision_runtime_role.py", 1),
            ("false", "scripts/provision_runtime_role.py", 1),
            ("true", "migrate", 2),
            ("true", "makemigrations", 3),
        ):
            with self.subTest(flag=flag, failure=failure):
                with tempfile.TemporaryDirectory() as directory:
                    result = self.execute(
                        body,
                        prefix,
                        directory,
                        CHECK_BASE_SCHEMA=flag,
                        FAIL_COMMAND=failure,
                    )
                self.assertEqual(result.returncode, 19)
                self.assertEqual(len(result.stdout.splitlines()), count)

    def test_foundation_runtime_gate_requires_runtime_success_and_exact_owner_rejection(
        self,
    ):
        header, body = self.step("Verify runtime and reject owner startup")
        self.assertIn("if: matrix.suite == 'foundation'", header)
        prefix = (
            'python() { if [ "$DJANGO_SETTINGS_MODULE" = django_project.settings.prod ]; '
            'then return "$PROD_RESULT"; fi; '
            'if [ "$OWNER_RESULT" = accept ]; then return 0; fi; '
            'printf "%s\\n" "$OWNER_ERROR"; return 1; }\n'
        )
        for runtime, owner, message, expected in (
            ("0", "reject", "tenancy.E020", 0),
            ("0", "reject", "unrelated error", 1),
            ("0", "accept", "", 1),
            ("21", "reject", "tenancy.E020", 21),
        ):
            with self.subTest(runtime=runtime, owner=owner, message=message):
                with tempfile.TemporaryDirectory() as directory:
                    result = self.execute(
                        body,
                        prefix,
                        directory,
                        PROD_RESULT=runtime,
                        OWNER_RESULT=owner,
                        OWNER_ERROR=message,
                    )
                    if runtime != "0":
                        self.assertFalse((Path(directory) / "owner-check.log").exists())
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_full_lanes_require_separate_fresh_clones_before_tests(self):
        for suite, name, module in (
            (
                "billing",
                "Recurring billing and platform mail regressions",
                "apps.subscriptions.test_release_migration",
            ),
            (
                "rates",
                "Quote history, migration and isolation regressions",
                "apps.tenant_apps.rates.test_rls",
            ),
        ):
            header, body = self.step(name)
            self.assertIn(
                "matrix.suite == 'foundation' && needs.changes.outputs.mode == 'full'",
                header,
            )
            self.assertIn(f"DB_MIGRATION_NAME: rokkad_ci_{suite}", header)
            prefix = (
                'createdb() { echo "$*"; return "$CLONE"; }\npython() { echo "$*"; }\n'
            )
            with tempfile.TemporaryDirectory() as directory:
                for status in ("0", "1"):
                    result = self.execute(
                        body,
                        prefix,
                        directory,
                        CLONE=status,
                        DB_NAME="rokkad_ci",
                        DB_MIGRATION_NAME=f"rokkad_ci_{suite}",
                    )
                    self.assertEqual(result.returncode, int(status), result.stderr)
                    self.assertIn(
                        f"--template=rokkad_ci test_rokkad_ci_{suite}", result.stdout
                    )
                    self.assertEqual("manage.py test" in result.stdout, status == "0")
                    if status == "0":
                        self.assertIn("--keepdb", result.stdout)
                        self.assertIn(module, result.stdout)

    def test_preparation_success_still_gates_every_regression_lane(self):
        foundation = self.workflow.split("  foundation:\n", 1)[1].split(
            "  result:\n", 1
        )[0]
        guards = [
            line for line in foundation.splitlines() if "steps.schema.outcome" in line
        ]
        self.assertEqual(len(guards), 6)
        for line in guards:
            self.assertIn("!cancelled() && steps.schema.outcome == 'success'", line)
        self.assertIn("if: needs.changes.outputs.docs_only != 'true'", foundation)
        for mode in ("full", "loan-ui"):
            self.assertEqual(
                sum(
                    row["suite"] == "foundation"
                    for row in matrix_for_mode(mode)["include"]
                ),
                1,
            )


if __name__ == "__main__":
    unittest.main()
