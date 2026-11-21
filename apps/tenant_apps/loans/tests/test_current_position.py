"""Current-position compatibility boundary and monitoring parity."""

from datetime import timedelta

from django.test import override_settings

from apps.orgs.models import Company
from apps.tenancy.context import without_workspace_context, workspace_context
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
)
from apps.tenant_apps.loans.selectors.delinquency import get_pawn_loan_delinquency
from apps.tenant_apps.loans.selectors.exposure import get_pawn_loan_exposure
from apps.tenant_apps.loans.selectors.financial_inputs import (
    get_pawn_loan_financial_inputs,
)
from apps.tenant_apps.loans.selectors.risk import get_pawn_loan_risk_assessment

from . import test_collateral_reappraisal as native


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentPositionTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-position")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(self, method="LATEST_APPRAISAL")

    def test_position_matches_supported_financial_and_monitoring_reads(self):
        inputs = get_pawn_loan_financial_inputs(self.loan.pk, as_of_date=self.today)
        exposure = get_pawn_loan_exposure(
            self.loan.pk, as_of_date=self.today, financial_inputs=inputs
        )
        delinquency = get_pawn_loan_delinquency(
            self.loan.pk, as_of_date=self.today, financial_inputs=inputs
        )
        with self.assertNumQueries(0):
            position = get_current_loan_position(
                self.loan.pk,
                as_of_date=self.today,
                financial_inputs=inputs,
                exposure=exposure,
                delinquency=delinquency,
            )

        self.assertEqual(position.principal_outstanding, exposure.principal_outstanding)
        self.assertEqual(
            position.recorded_interest_outstanding, exposure.recorded_interest
        )
        self.assertEqual(position.projected_interest, exposure.projected_interest)
        self.assertEqual(
            position.collection_interest_outstanding,
            exposure.recorded_interest + exposure.projected_interest,
        )
        self.assertEqual(position.recorded_total_due, exposure.recorded_total_due)
        self.assertEqual(
            position.collection_total_due,
            exposure.recorded_total_due + exposure.projected_interest,
        )
        self.assertEqual(
            position.collection_basis, "COLLECTION_WITH_UNPOSTED_INTEREST"
        )
        self.assertEqual(
            position.total_economic_exposure, exposure.total_economic_exposure
        )
        self.assertEqual(position.days_past_due, delinquency.assessment.days_past_due)
        self.assertEqual(position.collateral_state, "HELD")
        self.assertEqual(
            get_pawn_loan_risk_assessment(
                self.loan.pk,
                as_of_date=self.today,
                current_position=position,
            ),
            get_pawn_loan_risk_assessment(
                self.loan.pk,
                as_of_date=self.today,
                financial_inputs=inputs,
            ),
        )

    def test_position_rejects_other_date_and_workspace_without_queries(self):
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        with (
            self.assertNumQueries(0),
            self.assertRaisesMessage(ValueError, "Prepared current position"),
        ):
            position.require(self.loan.pk, self.today + timedelta(days=1))

        with without_workspace_context():
            other = Company.objects.create(
                name="Other current position",
                schema_name="other-current-position",
                owner=self.actor,
                creator=self.actor,
            )
        with without_workspace_context(), workspace_context(other.pk):
            with (
                self.assertNumQueries(0),
                self.assertRaisesMessage(ValueError, "Workspace"),
            ):
                position.require(self.loan.pk, self.today)
