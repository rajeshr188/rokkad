from datetime import date, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.exceptions import PermissionDenied
from django.core.management.base import CommandError
from django.test import SimpleTestCase
from django.utils import timezone

from apps.tenant_apps.loans.services.risk_snapshots import RiskSnapshotRefreshError

MODULE = "apps.tenant_apps.loans.management.commands.reassess_pawn_loans."
EMPTY = {"selected": 0, "current": 0, "errors": []}
SUCCESS = {"selected": 2, "current": 2, "errors": []}


class ReassessPawnLoansCommandTests(SimpleTestCase):
    @patch(MODULE + "reassess_pawn_loans_pass", return_value=EMPTY)
    def test_quiet_pilot_is_explicit_and_never_automatic(self, run):
        with self.assertRaises(CommandError):
            call_command(
                "reassess_pawn_loans", eligible_workspaces=True, defer_quiet=True
            )
        for options in (
            dict(eligible_workspaces=True),
            dict(workspace_id=[5], defer_quiet=True),
        ):
            with self.assertRaises(CommandError):
                call_command("reassess_pawn_loans", material_changes=True, **options)
        run.assert_not_called()
        for enabled in (False, True):
            call_command(
                "reassess_pawn_loans",
                workspace_id=[5],
                stdout=StringIO(),
                **({"defer_quiet": True} if enabled else {}),
            )
            self.assertEqual(run.call_args.kwargs["defer_quiet"], enabled)

    @patch(MODULE + "connection")
    @patch(MODULE + "reassess_pawn_loans_pass", side_effect=KeyboardInterrupt)
    def test_material_overlap_and_interruption_release_only_held_lock(self, run, db):
        cursor = db.cursor.return_value.__enter__.return_value
        cursor.fetchone.side_effect = [(False,), (True,)]
        output = StringIO()
        options = dict(workspace_id=[5], material_changes=True, stdout=output)
        with self.assertRaises(CommandError):
            call_command("reassess_pawn_loans", **options)
        self.assertIn("skipped=overlap", output.getvalue())
        run.assert_not_called()
        self.assertEqual(cursor.execute.call_count, 1)
        with self.assertRaisesMessage(CommandError, "interrupted"):
            call_command("reassess_pawn_loans", **options)
        run.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 3)
        acquire, release = cursor.execute.call_args_list[-2:]
        self.assertIn("pg_try_advisory_lock", acquire.args[0])
        self.assertIn("pg_advisory_unlock", release.args[0])
        self.assertEqual(acquire.args[1], release.args[1])
        self.assertEqual(acquire.args[1], ["rokkad:material-monitoring:5"])

    @patch(MODULE + "connection")
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_material_drain_bounds_and_early_exit(self, run, db):
        cursor = db.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (True,)
        for responses, reason in (
            ([SUCCESS, SUCCESS], "limit"),
            ([EMPTY], "idle"),
            ([dict(selected=1, current=0, screened=1, errors=[]), EMPTY], "idle"),
            (
                [dict(selected=1, current=0, errors=[dict(loan_id=2, error="retry")])],
                "failure",
            ),
        ):
            run.reset_mock()
            run.side_effect = responses
            output = StringIO()
            options = dict(
                workspace_id=[5],
                material_changes=True,
                max_batches=2,
                stdout=output,
                stderr=StringIO(),
            )
            if reason == "failure":
                with self.assertRaises(CommandError):
                    call_command("reassess_pawn_loans", **options)
            else:
                call_command("reassess_pawn_loans", **options)
            self.assertEqual(run.call_count, len(responses))
            self.assertIn(f"stopped={reason}", output.getvalue())
            self.assertEqual(
                [c.kwargs["reconcile"] for c in run.call_args_list],
                [True, False][: len(responses)],
            )
        self.assertEqual(cursor.execute.call_count, 8)

    def test_scope_is_mandatory_and_exclusive(self):
        for opts in ({}, {"workspace_id": [5], "eligible_workspaces": True}):
            with self.assertRaises(CommandError):
                call_command("reassess_pawn_loans", **opts)

    @patch(MODULE + "record_pass")
    @patch(MODULE + "close_old_connections")
    @patch(MODULE + "time.sleep", side_effect=[None, None, KeyboardInterrupt])
    @patch(MODULE + "eligible_workspace_ids", side_effect=[(5,), (), (5, 6)])
    @patch(MODULE + "reassess_pawn_loans_pass", return_value=EMPTY)
    def test_repeat_rediscovers_after_expiry_and_empty_round(
        self, reassess, discover, sleep, close, receipt
    ):
        call_command(
            "reassess_pawn_loans",
            eligible_workspaces=True,
            repeat_seconds=300,
            stdout=StringIO(),
        )
        self.assertEqual(discover.call_count, 3)
        self.assertEqual(
            [c.kwargs["workspace_id"] for c in reassess.call_args_list], [5, 5, 6]
        )
        self.assertTrue(all(c.kwargs["reconcile"] for c in reassess.call_args_list))
        self.assertEqual(
            [c.kwargs["scopes"] for c in receipt.call_args_list], [[5], [], [5, 6]]
        )

    @patch(MODULE + "signal.signal")
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_termination_stops_cleanly_and_restores_handler(self, reassess, register):
        previous = object()
        register.return_value = previous

        def terminate(**kwargs):
            register.call_args.args[1](15, None)

        reassess.side_effect = terminate
        output = StringIO()
        call_command(
            "reassess_pawn_loans", workspace_id=5, repeat_seconds=300, stdout=output
        )
        self.assertIn("Monitoring stopped.", output.getvalue())
        self.assertEqual(register.call_count, 2)
        self.assertIs(register.call_args.args[1], previous)

    @patch(MODULE + "signal.signal")
    @patch(
        MODULE + "reassess_pawn_loans_pass",
        side_effect=RuntimeError("Unexpected failure"),
    )
    def test_unexpected_failure_restores_termination_handler(self, reassess, register):
        previous = object()
        register.return_value = previous
        with self.assertRaisesMessage(RuntimeError, "Unexpected failure"):
            call_command("reassess_pawn_loans", workspace_id=5)
        self.assertEqual(register.call_count, 2)
        self.assertIs(register.call_args.args[1], previous)

    @patch(MODULE + "threading.current_thread", return_value=object())
    @patch(MODULE + "signal.signal")
    @patch(MODULE + "reassess_pawn_loans_pass", return_value=EMPTY)
    def test_non_main_thread_does_not_install_signal_handler(
        self, reassess, register, current
    ):
        call_command("reassess_pawn_loans", workspace_id=5, stdout=StringIO())
        register.assert_not_called()

    def test_invalid_options_are_rejected_before_database_work(self):
        for options in (
            {"repeat_seconds": 1},
            {"repeat_seconds": 60, "as_of": date(2026, 1, 1)},
            {"busy_seconds": 0},
            {"busy_seconds": 61},
            {"batch_size": 1001},
            {"max_batches": 0},
            {"max_batches": 101, "material_changes": True},
            {"max_batches": 2},
            {"max_batches": 2, "material_changes": True, "repeat_seconds": 300},
        ):
            with self.assertRaises(CommandError):
                call_command("reassess_pawn_loans", workspace_id=5, **options)

    @patch(MODULE + "close_old_connections")
    @patch(MODULE + "time.sleep", side_effect=[None, KeyboardInterrupt])
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_repeat_recomputes_date_after_failure(self, reassess, sleep, close):
        reassess.side_effect = [
            RiskSnapshotRefreshError("Workspace unavailable"),
            EMPTY,
        ]
        with patch(
            MODULE + "timezone.localdate",
            side_effect=[date(2026, 9, 11), date(2026, 9, 12)],
        ):
            call_command(
                "reassess_pawn_loans",
                workspace_id=5,
                repeat_seconds=300,
                stdout=StringIO(),
                stderr=StringIO(),
            )
        self.assertEqual(reassess.call_args.kwargs["as_of_date"], date(2026, 9, 12))
        self.assertEqual(close.call_count, 4)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [300, 300])

    @patch(MODULE + "reassess_pawn_loans_pass", return_value=SUCCESS)
    def test_reports_successful_bounded_pass(self, reassess):
        output = StringIO()
        today = timezone.localdate()
        call_command(
            "reassess_pawn_loans",
            workspace_id=5,
            as_of=today,
            batch_size=50,
            stdout=output,
        )
        self.assertIn("workspace=5 selected=2 current=2 errors=0", output.getvalue())
        reassess.assert_called_once_with(
            workspace_id=5,
            as_of_date=today,
            batch_size=50,
            reconcile=True,
            defer_quiet=False,
            material=False,
        )

    @patch(MODULE + "reassess_pawn_loans_pass", return_value=EMPTY)
    def test_reconciliation_runs_on_start_then_periodically_per_workspace(
        self, reassess
    ):
        from apps.tenant_apps.loans.management.commands.reassess_pawn_loans import (
            Command,
        )

        command = Command(stdout=StringIO())
        clock = [0]
        with patch(MODULE + "time.monotonic", side_effect=lambda: clock[0]):
            for at, workspace in ((0, 5), (10, 5), (20, 6), (301, 5)):
                clock[0] = at
                command._run_batch(
                    {"workspace_id": workspace, "as_of": None, "batch_size": 10}
                )
        self.assertEqual(
            [call.kwargs["reconcile"] for call in reassess.call_args_list],
            [True, False, True, True],
        )

    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_non_today_override_is_rejected_before_any_workspace_turn(self, reassess):
        for days in (-1, 1):
            with (
                self.subTest(days=days),
                self.assertRaisesMessage(CommandError, "only be refreshed for today"),
            ):
                call_command(
                    "reassess_pawn_loans",
                    workspace_id=[5, 6],
                    as_of=timezone.localdate() + timedelta(days=days),
                )
        reassess.assert_not_called()

    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_access_denial_does_not_skip_the_next_workspace(self, reassess):
        reassess.side_effect = [PermissionDenied("Business writes denied"), SUCCESS]
        errors, output = StringIO(), StringIO()
        with self.assertRaisesMessage(CommandError, "1 PawnLoan"):
            call_command(
                "reassess_pawn_loans", workspace_id=[5, 6], stderr=errors, stdout=output
            )
        self.assertIn("workspace=5 Business writes denied", errors.getvalue())
        self.assertIn("workspace=6 selected=2 current=2 errors=0", output.getvalue())
        self.assertEqual(
            [call.kwargs["workspace_id"] for call in reassess.call_args_list], [5, 6]
        )

    @patch(MODULE + "time.sleep", side_effect=[None, KeyboardInterrupt])
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_repeating_worker_continues_after_access_denial(self, reassess, sleep):
        reassess.side_effect = [PermissionDenied("Read-only"), SUCCESS, EMPTY, EMPTY]
        call_command(
            "reassess_pawn_loans",
            workspace_id=[5, 6],
            repeat_seconds=300,
            busy_seconds=2,
            stdout=StringIO(),
            stderr=StringIO(),
        )
        self.assertEqual(
            [call.kwargs["workspace_id"] for call in reassess.call_args_list],
            [5, 6, 5, 6],
        )
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 300])

    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_one_shot_reports_partial_failure_after_other_workspace_turns(
        self, reassess
    ):
        reassess.side_effect = [
            {
                "selected": 2,
                "current": 1,
                "errors": [{"loan_id": 9, "error": "Missing policy."}],
            },
            SUCCESS,
        ]
        errors = StringIO()
        with self.assertRaisesMessage(CommandError, "1 PawnLoan"):
            call_command(
                "reassess_pawn_loans",
                workspace_id=[5, 6],
                stderr=errors,
                stdout=StringIO(),
            )
        self.assertIn("workspace=5 loan=9 error=Missing policy.", errors.getvalue())
        self.assertEqual(
            [call.kwargs["workspace_id"] for call in reassess.call_args_list], [5, 6]
        )

    @patch(MODULE + "time.sleep", side_effect=[None, None, KeyboardInterrupt])
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_busy_workspaces_take_turns_and_empty_or_failed_rounds_back_off(
        self, reassess, sleep
    ):
        partial = {
            "selected": 2,
            "current": 1,
            "errors": [{"loan_id": 9, "error": "Invalid evidence"}],
        }
        reassess.side_effect = [
            partial,
            SUCCESS,
            RiskSnapshotRefreshError("Suspended"),
            SUCCESS,
            EMPTY,
            EMPTY,
        ]
        call_command(
            "reassess_pawn_loans",
            workspace_id=[5, 6, 5],
            repeat_seconds=300,
            busy_seconds=2,
            stdout=StringIO(),
            stderr=StringIO(),
        )
        self.assertEqual(
            [call.kwargs["workspace_id"] for call in reassess.call_args_list],
            [5, 6, 5, 6, 5, 6],
        )
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [2, 2, 300])
