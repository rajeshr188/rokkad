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
    def test_portfolio_pilot_is_explicit_and_never_automatic(self, run):
        with self.assertRaises(CommandError):
            call_command(
                "reassess_pawn_loans", eligible_workspaces=True, review_portfolio=True
            )
        with self.assertRaises(CommandError):
            call_command(
                "reassess_pawn_loans",
                workspace_id=[5],
                review_portfolio=True,
                repeat_seconds=60,
            )
        run.assert_not_called()
        for enabled in (False, True):
            call_command(
                "reassess_pawn_loans",
                workspace_id=[5],
                stdout=StringIO(),
                **({"review_portfolio": True} if enabled else {}),
            )
            self.assertEqual(run.call_args.kwargs["review_portfolio"], enabled)
            self.assertEqual(run.call_args.kwargs["reconcile"], not enabled)
        run.return_value = dict(EMPTY, reviewed=1, skipped=1)
        with patch(MODULE + "record_pass") as receipt, self.assertRaises(CommandError):
            call_command(
                "reassess_pawn_loans",
                workspace_id=[5],
                stdout=StringIO(),
                review_portfolio=True,
            )
        self.assertEqual(receipt.call_args.kwargs["errors"], 1)
        self.assertIn("review_started", receipt.call_args.kwargs)

    @patch(MODULE + "record_pass")
    @patch(MODULE + "reassess_pawn_loans_pass")
    def test_review_flags_late_completion_across_workspaces(self, run, receipt):
        elapsed = 0
        durations = iter((450, 450, 450, 451))

        def review(**kwargs):
            nonlocal elapsed
            elapsed += next(durations)
            return dict(SUCCESS, reviewed=2, skipped=0)

        run.side_effect = review
        options = dict(workspace_id=[5, 6], review_portfolio=True, stdout=StringIO())
        with patch(MODULE + "time.monotonic", side_effect=lambda: elapsed):
            call_command("reassess_pawn_loans", **options)
            with self.assertRaisesMessage(CommandError, "exceeded 15 minutes"):
                call_command("reassess_pawn_loans", **options)
        self.assertEqual(receipt.call_count, 2)
        self.assertEqual(receipt.call_args.kwargs["scopes"], [5, 6])
        self.assertEqual(receipt.call_args.kwargs["errors"], 1)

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
            review_portfolio=False,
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
