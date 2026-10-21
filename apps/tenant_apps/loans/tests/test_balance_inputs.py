"""Multi-date reads reuse validation, with canonical dated results and isolation."""

from copy import deepcopy
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.selectors.balances import (
    calculate_pawn_loan_balance,
    prepare_pawn_balance_inputs,
)
from apps.tenant_apps.loans.services.opening_evidence import read_opening_evidence
from .test_opening_evidence import loan_reference, opening_event


class BalanceInputsTests(TestCase):
    def setUp(self):
        self.loan = loan_reference()
        self.origin = opening_event(self.loan)
        self.policy = SimpleNamespace(currency_quantum=Decimal("0.01"))

    def inputs(self, events):
        return dict(events=events, collateral_items=(), policy_snapshot=self.policy)

    def test_opening_validation_runs_once_for_all_dates_without_skipping_errors(self):
        payment = SimpleNamespace(
            pk=2,
            event_kind="REPAYMENT",
            effective_date=date(2021, 1, 21),
            payload={"values": {"principal": "100", "interest": "10"}},
        )
        events = (self.origin, payment)
        dates = (date(2021, 1, 20), date(2021, 1, 21), date(2021, 4, 2))
        expected = [
            calculate_pawn_loan_balance(
                self.loan,
                as_of_date=day,
                pending_delivery_blocks=False,
                **self.inputs(events),
            )
            for day in dates
        ]
        with (
            workspace_context(self.loan.workspace_id),
            patch(
                "apps.tenant_apps.loans.services.opening_evidence.read_opening_evidence",
                wraps=read_opening_evidence,
            ) as validate,
        ):
            inputs = prepare_pawn_balance_inputs(self.loan, **self.inputs(events))
            self.assertEqual(
                [inputs.balance(as_of_date=day) for day in dates], expected
            )
            self.assertEqual(validate.call_count, 1)
            with self.assertRaisesMessage(ValueError, "before the migration cutover"):
                inputs.balance(as_of_date=date(2021, 1, 19))
        with workspace_context(self.loan.workspace_id + 1):
            with self.assertRaisesMessage(ValueError, "Workspace"):
                inputs.balance(as_of_date=dates[0])

    def test_bad_later_balance_does_not_poison_a_subsequent_reversed_position(self):
        overpayment = SimpleNamespace(
            pk=2,
            event_kind="REPAYMENT",
            effective_date=date(2021, 1, 21),
            payload={"values": {"principal": "9999"}},
        )
        reversal = SimpleNamespace(
            pk=3,
            event_kind="REVERSAL",
            effective_date=date(2021, 1, 22),
            payload={
                "values": {"principal": "9999"},
                "reversal": {"original_event_kind": "REPAYMENT"},
            },
        )
        events = (self.origin, overpayment, reversal)
        with workspace_context(self.loan.workspace_id):
            inputs = prepare_pawn_balance_inputs(self.loan, **self.inputs(events))
            for day in (date(2021, 1, 20), date(2021, 1, 22)):
                self.assertEqual(
                    inputs.balance(as_of_date=day),
                    calculate_pawn_loan_balance(
                        self.loan,
                        as_of_date=day,
                        pending_delivery_blocks=False,
                        **self.inputs(events),
                    ),
                )
            with self.assertRaisesMessage(ValueError, "over-settles"):
                inputs.balance(as_of_date=date(2021, 1, 21))

    def test_new_read_validates_changed_sources_and_context_again(self):
        with workspace_context(self.loan.workspace_id):
            prepare_pawn_balance_inputs(self.loan, **self.inputs((self.origin,)))
            corrupt = deepcopy(self.origin)
            corrupt.payload["values"]["principal"] = "901"
            with self.assertRaises(ValueError):
                prepare_pawn_balance_inputs(self.loan, **self.inputs((corrupt,)))
        with self.assertRaisesMessage(ValueError, "Workspace"):
            prepare_pawn_balance_inputs(self.loan, **self.inputs((self.origin,)))

    def test_input_cannot_be_rebound_by_mutating_the_loan_identity(self):
        with workspace_context(self.loan.workspace_id):
            inputs = prepare_pawn_balance_inputs(
                self.loan, **self.inputs((self.origin,))
            )
            self.loan.pk += 1
            with self.assertRaisesMessage(ValueError, "Workspace"):
                inputs.balance(as_of_date=date(2021, 1, 20))
        self.loan.workspace_id += 1
        with workspace_context(self.loan.workspace_id):
            with self.assertRaisesMessage(ValueError, "Workspace"):
                inputs.balance(as_of_date=date(2021, 1, 20))
