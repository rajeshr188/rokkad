"""Simple current-state payments remain atomic, explicit and correctable."""

from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoan,
)
from apps.tenant_apps.loans.domain.monthly_contract import anniversary
from apps.tenant_apps.loans.services.current_state_corrections import (
    confirm_current_state_interest,
)
from apps.tenant_apps.loans.services.release_batches import preview_release_batch
from apps.tenant_apps.loans.services.current_balance_shadow import (
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    CurrentStatePaymentError,
    record_current_state_payment,
    void_current_state_payment,
)
from apps.tenant_apps.loans.models import LoanRiskSnapshot, LoanRiskAlert
from apps.tenant_apps.loans.selectors.rate_impact import projected_positions

from . import test_collateral_reappraisal as native


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentStatePaymentTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-state-payment")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(self, method="LATEST_APPRAISAL")

    def activate_balance(self):
        return PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=self.loan,
            position_date=self.today,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            source_fingerprint="1" * 64,
            principal_outstanding=self.loan.principal_amount,
            interest_outstanding="20.00",
            fees_outstanding="5.00",
            updated_by=self.actor,
        )

    def test_record_and_void_payment_update_one_balance_with_plain_audit(self):
        balance = self.activate_balance()
        payment = record_current_state_payment(
            self.loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid="100.00",
            interest_paid="10.00",
            fees_paid="5.00",
            note="Counter receipt",
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        self.assertEqual(payment.status, "RECORDED")
        self.assertEqual(payment.total_paid, 115)
        self.assertEqual(balance.principal_outstanding, 900)
        self.assertEqual(balance.interest_outstanding, 10)
        self.assertEqual(balance.fees_outstanding, 0)
        self.assertEqual(balance.revision, 2)
        audit = LoanChangeLog.objects.get(
            loan=self.loan, event_kind="REPAYMENT_RECORDED"
        )
        self.assertEqual(audit.metadata["profile"], "current-state-payment/1")
        self.assertEqual(audit.metadata["payment_id"], payment.pk)

        void_current_state_payment(
            payment.pk,
            actor=self.actor,
            reason="Entered against the wrong receipt",
            expected_revision=balance.revision,
        )
        payment.refresh_from_db()
        balance.refresh_from_db()
        self.assertEqual(payment.status, "VOID")
        self.assertEqual(balance.principal_outstanding, 1000)
        self.assertEqual(balance.interest_outstanding, 20)
        self.assertEqual(balance.fees_outstanding, 5)
        self.assertEqual(balance.revision, 3)
        self.assertTrue(
            LoanChangeLog.objects.filter(
                loan=self.loan,
                event_kind="REVERSAL_RECORDED",
                metadata__profile="current-state-payment-void/1",
            ).exists()
        )

    def test_legacy_shadow_is_rejected(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        with self.assertRaisesMessage(CurrentStatePaymentError, "legacy shadow"):
            record_current_state_payment(
                self.loan.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid=1,
                expected_revision=shadow.revision,
            )
        self.assertFalse(PawnLoanPayment.objects.exists())

    def test_stale_revision_and_overpayment_are_rejected(self):
        balance = self.activate_balance()
        with self.assertRaisesMessage(CurrentStatePaymentError, "exceeds"):
            record_current_state_payment(
                self.loan.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid="1000.01",
                expected_revision=balance.revision,
            )
        with self.assertRaisesMessage(CurrentStatePaymentError, "changed"):
            record_current_state_payment(
                self.loan.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid=1,
                expected_revision=balance.revision + 1,
            )
        self.assertFalse(PawnLoanPayment.objects.exists())

    def test_payment_changes_live_exposure_without_snapshot_or_alert(self):
        balance = self.activate_balance()

        def exposure():
            rows, _ = projected_positions(
                PawnLoan.objects.filter(pk=self.loan.pk), today=self.today
            )
            return rows[self.loan.pk].recorded_due

        self.assertEqual(exposure(), 1025)
        record_current_state_payment(
            self.loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=balance.revision,
        )
        self.assertEqual(exposure(), 925)
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan=self.loan).exists())
        self.assertFalse(LoanRiskAlert.objects.filter(loan=self.loan).exists())

    def test_cross_period_principal_void_requires_interest_review(self):
        balance = self.activate_balance()
        PawnLoan.objects.filter(pk=self.loan.pk).update(
            agreed_interest_terms={
                "interest_method": "SIMPLE",
                "minimum_first_month": True,
                "partial_month_method": "FULL_MONTH",
                "rounding_method": "PER_ACCRUAL_PERIOD",
                "currency_quantum": "0.01",
                "advance_interest_periods": 0,
            },
            advance_interest_deducted=0,
        )
        accepted = confirm_current_state_interest(
            self.loan.pk,
            actor=self.actor,
            reason="Confirmed opening interest",
            expected_revision=balance.revision,
            interest_outstanding=20,
            position_date=self.today,
            opening_items={self.item.pk: (1000, 1000, 0)},
        )
        first = record_current_state_payment(
            self.loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=accepted.revision,
        )
        later_date = anniversary(self.loan.loan_date, 4) + timedelta(days=1)
        with patch("django.utils.timezone.localdate", return_value=later_date):
            balance.refresh_from_db()
            record_current_state_payment(
                self.loan.pk,
                actor=self.actor,
                payment_date=later_date,
                interest_paid=1,
                expected_revision=balance.revision,
            )
            balance.refresh_from_db()
            void_current_state_payment(
                first.pk,
                actor=self.actor,
                reason="Incorrect principal payment",
                expected_revision=balance.revision,
            )
            balance.refresh_from_db()
            self.assertEqual(balance.principal_outstanding, 1000)
            self.assertTrue(balance.interest_review_required)
            self.assertIsNone(balance.interest_position)
            with self.assertRaisesMessage(
                CurrentStatePaymentError, "Confirm outstanding interest"
            ):
                record_current_state_payment(
                    self.loan.pk,
                    actor=self.actor,
                    payment_date=later_date,
                    interest_paid=1,
                    expected_revision=balance.revision,
                )
            preview = preview_release_batch(
                workspace=self.tenant, actor=self.actor, loan_ids=[self.loan.pk]
            )
            self.assertFalse(preview["ready"])
            self.assertTrue(preview["rows"][0]["needs_interest_confirmation"])
            reviewed = confirm_current_state_interest(
                self.loan.pk,
                actor=self.actor,
                reason="Reviewed interest after correcting the receipt",
                expected_revision=balance.revision,
                interest_outstanding=30,
                position_date=later_date,
            )
            self.assertFalse(reviewed.interest_review_required)
            self.assertTrue(
                preview_release_batch(
                    workspace=self.tenant, actor=self.actor, loan_ids=[self.loan.pk]
                )["ready"]
            )
