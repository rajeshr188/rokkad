"""Simple current-state payments remain atomic, explicit and correctable."""

from django.test import override_settings

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.services.current_balance_shadow import (
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    CurrentStatePaymentError,
    record_current_state_payment,
    void_current_state_payment,
)
from apps.tenant_apps.loans.services.risk_snapshots import refresh_loan_risk_snapshot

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
        balance = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        PawnLoanCurrentBalance.objects.filter(pk=balance.pk).update(
            source="CURRENT_STATE",
            interest_outstanding="20.00",
            fees_outstanding="5.00",
        )
        balance.refresh_from_db()
        return balance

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

    def test_legacy_shadow_stale_revision_and_overpayment_are_rejected(self):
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

    def test_payment_invalidates_and_refreshes_accepted_exposure(self):
        balance = self.activate_balance()
        snapshot = refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        self.assertEqual(snapshot.status, "CURRENT")
        self.assertEqual(snapshot.exposure, 1025)

        record_current_state_payment(
            self.loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=balance.revision,
        )
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.status, "STALE")

        snapshot = refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        self.assertEqual(snapshot.status, "CURRENT")
        self.assertEqual(snapshot.exposure, 925)
