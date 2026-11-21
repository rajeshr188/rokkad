"""Simple origination creates current rows without lifecycle evidence."""

from decimal import Decimal

from django.test import override_settings

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanNumberSequence,
    PawnCollateralCustodyEvent,
    PawnLoanApprovalSnapshot,
    PawnLoanCurrentBalance,
    PawnLoanDisbursalSnapshot,
    PawnLoanEvent,
    PawnLoanRelease,
    PawnLoanReleaseItem,
    RepaymentScheduleVersion,
)
from apps.tenant_apps.loans.documents.payloads import (
    PawnLoanDocumentProjectionBuilder,
)
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
)
from apps.tenant_apps.loans.services.current_state_origination import (
    CurrentStateOriginationError,
    originate_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_closure import (
    CurrentStateClosureError,
    close_current_state_loan,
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
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=self.loan.series,
            document_kind="PAWN_LOAN_RELEASE",
            prefix="REL-",
            width=5,
            maximum_number=10000,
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

    def test_zero_balance_closure_releases_collateral_and_builds_document(self):
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20, initial_fees=5
        )
        balance = loan.current_balance
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=500,
            interest_paid=20,
            fees_paid=5,
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        result = close_current_state_loan(
            loan.pk,
            actor=self.actor,
            effective_date=self.today,
            request_key="close-1",
            expected_revision=balance.revision,
        )
        result.loan.refresh_from_db()
        balance.refresh_from_db()
        self.assertEqual(result.loan.state, "CLOSED")
        self.assertEqual(balance.total_due, 0)
        self.assertIsNone(result.release.loan_event)
        self.assertEqual(result.release.settlement_amount, 0)
        self.assertEqual(PawnLoanRelease.objects.filter(loan=loan).count(), 1)
        self.assertEqual(PawnLoanReleaseItem.objects.filter(release=result.release).count(), 1)
        self.assertEqual(
            PawnCollateralCustodyEvent.objects.get(release=result.release).to_state,
            "WITH_CUSTOMER",
        )
        self.assertEqual(
            loan.collateral_items.get().custody_state, "WITH_CUSTOMER"
        )
        payload = PawnLoanDocumentProjectionBuilder.release_memo(result.release)
        self.assertEqual(payload.document_type, "release_memo")
        self.assertIn(
            ("Record basis", "Current accepted rows"), payload.details
        )
        repeated = close_current_state_loan(
            loan.pk,
            actor=self.actor,
            effective_date=self.today,
            request_key="close-1",
            expected_revision=balance.revision,
        )
        self.assertTrue(repeated.already_closed)
        self.assertEqual(repeated.release.pk, result.release.pk)

    def test_closure_rejects_nonzero_balance_without_releasing_collateral(self):
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        with self.assertRaisesMessage(CurrentStateClosureError, "Pay"):
            close_current_state_loan(
                loan.pk,
                actor=self.actor,
                effective_date=self.today,
                request_key="close-unpaid",
                expected_revision=loan.current_balance.revision,
            )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.collateral_items.get().custody_state, "IN_VAULT")
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
