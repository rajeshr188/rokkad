"""Simple origination creates current rows without lifecycle evidence."""

from decimal import Decimal

from django.test import override_settings

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanApprovalSnapshot,
    PawnLoanCurrentBalance,
    PawnLoanDisbursalSnapshot,
    PawnLoanEvent,
    RepaymentScheduleVersion,
)
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
)
from apps.tenant_apps.loans.services.current_state_origination import (
    CurrentStateOriginationError,
    originate_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    record_current_state_payment,
)
from apps.tenant_apps.loans.services.pawn_drafts import (
    CollateralDraftInput,
    CreatePawnDraftCommand,
)
from apps.tenant_apps.party.models import Party

from . import test_collateral_reappraisal as native


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentStateOriginationTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-state-origination")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(
            self, method="LATEST_APPRAISAL", age_days=0
        )

    def command(self):
        borrower = Party.objects.create(display_name="Simple borrower")
        return CreatePawnDraftCommand(
            workspace_id=self.tenant.pk,
            borrower_id=borrower.pk,
            license_id=self.loan.license_id,
            series_id=self.loan.series_id,
            product_version_id=self.loan.product_version_id,
            principal_amount=Decimal("500"),
            monthly_interest_rate=Decimal("2"),
            loan_date=self.today,
            tenure_months=6,
            collateral=(
                CollateralDraftInput(
                    description="Gold chain",
                    metal="GOLD",
                    gross_weight=Decimal("1"),
                    net_weight=Decimal("1"),
                    purity_percentage=Decimal("100"),
                    latest_appraised_value=Decimal("1000"),
                    allocated_principal=Decimal("500"),
                ),
            ),
        )

    def test_origination_creates_current_rows_without_lifecycle_evidence(self):
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20, initial_fees=5
        )
        self.assertEqual(loan.state, "ACTIVE")
        self.assertTrue(loan.loan_number)
        balance = PawnLoanCurrentBalance.objects.get(loan=loan)
        self.assertEqual(balance.source, "CURRENT_STATE")
        self.assertEqual(balance.principal_outstanding, 500)
        self.assertEqual(balance.interest_outstanding, 20)
        self.assertEqual(balance.fees_outstanding, 5)
        self.assertFalse(PawnLoanEvent.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanApprovalSnapshot.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanDisbursalSnapshot.objects.filter(loan=loan).exists())
        self.assertFalse(RepaymentScheduleVersion.objects.filter(loan=loan).exists())
        audit = LoanChangeLog.objects.get(loan=loan)
        self.assertEqual(audit.event_kind, "CURRENT_STATE_ORIGINATED")
        self.assertEqual(audit.metadata["profile"], "current-state-origination/1")

        position = get_current_loan_position(loan.pk, as_of_date=self.today)
        self.assertEqual(position.recorded_total_due, 525)
        payment = record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=balance.revision,
        )
        self.assertEqual(payment.principal_paid, 100)
        balance.refresh_from_db()
        self.assertEqual(balance.principal_outstanding, 400)

    def test_invalid_opening_amount_fails_before_creating_a_loan(self):
        before = self.tenant.pawn_loans.count()
        with self.assertRaisesMessage(CurrentStateOriginationError, "nonnegative"):
            originate_current_state_loan(
                self.command(), actor=self.actor, initial_fees=-1
            )
        self.assertEqual(self.tenant.pawn_loans.count(), before)
