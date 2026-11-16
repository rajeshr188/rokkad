"""Immediate completion must review persisted one-loan exception inputs."""

from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.loan_workflow import set_loan_workflow
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.rates.models import Rate, RateSource
from . import test_origination_review as fixtures


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class ImmediateLtvCompletionTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.OriginationReviewTests.setup_tenant.__func__)
    _configured_setup = fixtures.OriginationReviewTests._configured_setup
    _payload = fixtures.OriginationReviewTests._payload
    day = date(2026, 11, 14)
    cases = (
        ("56.0000", "585900.00", "500000.00", "527310.00", "489990.00"),
        ("1.0000", "10462.50", "9000.00", "9416.25", "8810.00"),
    )

    @classmethod
    def get_test_schema_name(cls):
        return "immediate-ltv-completion"

    def setUp(self):
        super().setUp()
        for mock in (
            patch("django.utils.timezone.localdate", return_value=self.day),
            patch(
                "django.utils.timezone.now",
                return_value=datetime(2026, 11, 14, 14, 40, tzinfo=dt_timezone.utc),
            ),
            patch(
                "django.templatetags.static.StaticNode.handle_simple",
                side_effect=lambda path: f"/static/{path}",
            ),
        ):
            mock.start()
            self.addCleanup(mock.stop)
        self.owner = self.tenant.owner
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.party = Party.objects.create(display_name="Synthetic lending borrower")
        self.product_version = next(
            version
            for version in _seed_default_loan_products()
            if version.repayment_structure == "FLEXIBLE_PARTIAL_PAYMENT"
        )
        type(self.product_version).objects.filter(pk=self.product_version.pk).update(
            status="ACTIVE"
        )
        self.license, self.series = self._configured_setup()
        m.PawnLoanEconomicPolicy.objects.all().delete()
        m.PawnMetalInterestRatePolicy.objects.all().delete()
        m.PawnLoanEconomicPolicy.objects.create(
            workspace=self.tenant,
            valuation_method="LOWER_OF_CALCULATED_AND_APPRAISAL",
            maximum_ltv_ratio=Decimal("0.800000"),
            advance_interest_periods=1,
            effective_from=date(2026, 9, 25),
        )
        m.PawnMetalInterestRatePolicy.objects.create(
            workspace=self.tenant,
            metal="GOLD",
            monthly_interest_rate=Decimal("2.000000"),
            effective_from=date(2026, 9, 25),
        )
        m.PawnLoanFeePolicy.objects.create(
            workspace=self.tenant,
            code="DOCUMENT_CHARGE",
            name="Document charge",
            calculation_type="FIXED",
            value=Decimal("10.000000"),
            deducted_at_disbursal=True,
            effective_from=date(2026, 9, 25),
        )
        m.LoanOriginationSettings.objects.update_or_create(
            workspace=self.tenant,
            defaults={"maximum_quote_age_days": 7, "require_collateral_photos": False},
        )
        source = RateSource.objects.create(name="Synthetic market", location="Local")
        self.quote = Rate.objects.create(
            rate_source=source,
            buying_rate=Decimal("13950.00"),
            selling_rate=Decimal("13950.00"),
            recorded_by=self.owner,
            effective_at=datetime(2026, 11, 14, 5, 27, tzinfo=dt_timezone.utc),
        )
        set_loan_workflow(actor=self.owner, mode="SIMPLE")
        self.path = reverse("workspace_loans:pawn_loan_create", args=[self.tenant.slug])

    def facts(self, case, ratio="0.90"):
        weight, appraisal, principal, _, _ = case
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="complete",
            entry_mode="direct",
            loan_date=self.day.isoformat(),
            effective_date=self.day.isoformat(),
            confirmed="on",
            ltv_override_ratio=ratio,
            ltv_override_reason="Synthetic exposure decision",
            **{
                "collateral-0-gross_weight": weight,
                "collateral-0-net_weight": weight,
                "collateral-0-purity_percentage": "75.0000",
                "collateral-0-latest_appraised_value": appraisal,
                "collateral-0-allocated_principal": principal,
            },
        )
        return data

    def assert_economics(self, loan, case):
        _, appraisal, principal, maximum, net = case
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.principal_amount, Decimal(principal))
        self.assertEqual(loan.policy_snapshot.maximum_ltv_ratio, Decimal(".9"))
        frozen = loan.approval_snapshots.get().payload
        economics = frozen["collateral_economics"]
        self.assertEqual(economics, loan.disbursal_snapshot.evidence)
        self.assertEqual(economics["tranches"][0]["selected_value"], appraisal)
        self.assertEqual(economics["tranches"][0]["maximum_principal"], maximum)
        self.assertEqual(economics["net_disbursed"], net)
        self.assertEqual(economics["deducted_fees"], "10.00")
        self.assertEqual(economics["ltv_exception"]["approved_ltv_ratio"], "0.900000")
        self.assertEqual(
            frozen["origination_rates"]["quotes"]["GOLD"]["buying_rate"], "13950.00"
        )
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)

    def test_immediate_completion_accepts_equivalent_decimal_scales(self):
        for case in self.cases:
            for ratio in ("0.9", "0.90", "0.900000"):
                with self.subTest(principal=case[2], ratio=ratio):
                    data = self.facts(case, ratio=ratio)
                    response = self.client.post(self.path, data)
                    self.assertEqual(
                        response.status_code,
                        302,
                        response.context and str(response.context["form"].errors),
                    )
                    loan = m.PawnLoan.objects.latest("pk")
                    self.assert_economics(loan, case)
                    self.assertEqual(self.client.post(self.path, data).status_code, 302)
                    self.assert_economics(loan, case)

    def test_save_draft_then_review_completes_with_same_economics(self):
        for case in self.cases:
            with self.subTest(principal=case[2]):
                data = self.facts(case)
                data["action"] = "save"
                self.assertEqual(self.client.post(self.path, data).status_code, 302)
                loan = m.PawnLoan.objects.latest("pk")
                path = reverse(
                    "workspace_loans:pawn_loan_review_disburse",
                    args=[self.tenant.slug, loan.pk],
                )
                page = self.client.get(path)
                response = self.client.post(
                    path,
                    {
                        "effective_date": self.day.isoformat(),
                        "confirmed": "on",
                        "review_token": page.context["form"].initial["review_token"],
                    },
                )
                self.assertEqual(response.status_code, 302)
                self.assert_economics(loan, case)

    def test_record_loan_is_the_declaration_and_uses_the_ticket_date_once(self):
        for case in self.cases:
            data = self.facts(case)
            data.update(action="record", effective_date="1999-01-01")
            data.pop("confirmed")
            page = self.client.get(self.path)
            self.assertContains(page, 'value="record">Record loan')
            self.assertNotContains(page, 'name="confirmed"')
            self.assertNotContains(page, 'name="effective_date"')
            self.assertEqual(self.client.post(self.path, data).status_code, 302)
            loan = m.PawnLoan.objects.latest("pk")
            self.assert_economics(loan, case)
            self.assertEqual(
                loan.loan_events.get(event_kind="DISBURSAL").effective_date, self.day
            )
            original = list(loan.loan_events.values())
            data["tenure_months"] = "6"
            self.assertEqual(self.client.post(self.path, data).status_code, 302)
            loan.refresh_from_db()
            self.assertEqual(loan.tenure_months, 3)
            self.assertEqual(list(loan.loan_events.values()), original)

    def test_record_does_not_depend_on_retained_extended_preference(self):
        from apps.orgs.models import Company

        Company.objects.filter(pk=self.tenant.pk).update(loan_workflow="EXTENDED")
        data = self.facts(self.cases[0])
        data["action"] = "record"
        data.pop("confirmed")
        data.pop("effective_date")
        self.assertEqual(self.client.post(self.path, data).status_code, 302)
        self.assert_economics(m.PawnLoan.objects.get(), self.cases[0])
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.loan_workflow, "EXTENDED")

    def test_saved_draft_records_without_a_second_payout_form(self):
        data = self.facts(self.cases[0])
        data["action"] = "save"
        self.assertEqual(self.client.post(self.path, data).status_code, 302)
        loan = m.PawnLoan.objects.get()
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
        self.assertEqual(loan.loan_events.count(), 0)
        path = reverse(
            "workspace_loans:pawn_loan_review_disburse",
            args=[self.tenant.slug, loan.pk],
        )
        page = self.client.get(path)
        self.assertContains(page, 'value="record">Record loan')
        self.assertNotContains(page, 'name="confirmed"')
        self.assertNotContains(page, 'name="effective_date"')
        facts = {
            "action": "record",
            "review_token": page.context["form"].initial["review_token"],
        }
        self.assertEqual(self.client.post(path, facts).status_code, 302)
        self.assertEqual(self.client.post(path, facts).status_code, 302)
        self.assert_economics(loan, self.cases[0])

    def test_old_approval_request_cannot_record_payout_or_consume_number(self):
        data = self.facts(self.cases[0])
        data["action"] = "save"
        self.client.post(self.path, data)
        loan = m.PawnLoan.objects.get()
        counters = list(m.LoanNumberSequence.objects.values())
        response = self.client.post(
            reverse(
                "workspace_loans:pawn_loan_approve", args=[self.tenant.slug, loan.pk]
            )
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("review-disburse", response.url)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "DRAFT")
        self.assertEqual(loan.approval_snapshots.count(), 0)
        self.assertEqual(loan.loan_events.count(), 0)
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), counters)

    def test_failed_record_rolls_back_all_rows_and_number_allocation(self):
        data = self.facts(self.cases[0])
        data["action"] = "record"
        data.pop("confirmed")
        counters = list(m.LoanNumberSequence.objects.values())
        with patch(
            "apps.tenant_apps.loans.services.loan_workflow._record_pawn_disbursal",
            side_effect=ValueError("Synthetic payout failure"),
        ):
            self.assertContains(
                self.client.post(self.path, data), "Synthetic payout failure"
            )
        self.assertEqual(m.PawnLoan.objects.count(), 0)
        self.assertEqual(m.PawnLoanApprovalSnapshot.objects.count(), 0)
        self.assertEqual(m.PawnLoanEvent.objects.count(), 0)
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), counters)

    def test_old_complete_request_still_requires_its_original_confirmation(self):
        data = self.facts(self.cases[0])
        data.pop("confirmed")
        response = self.client.post(self.path, data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("confirmed", response.context["completion_form"].errors)
        self.assertEqual(m.PawnLoan.objects.count(), 0)

    def test_record_action_preserves_each_financial_grant_boundary(self):
        from .test_staff_completion import StaffCompletionTests
        from apps.tenant_apps.loans.services.draft_submissions import (
            new_draft_submission,
        )

        for codes in (
            ("data_view", "data_create"),
            ("data_view", "data_create", "loan_approve"),
            ("data_view", "data_create", "loan_disburse"),
        ):
            with self.subTest(codes=codes):
                actor, _ = StaffCompletionTests.staff(
                    self, "record-grants-" + str(len(codes)) + codes[-1], codes
                )
                self.client.force_login(actor)
                data = self.facts(self.cases[1])
                data["action"] = "record"
                data["submission_token"] = new_draft_submission(
                    workspace=self.tenant, actor=actor
                )
                data["collateral-0-allocated_principal"] = "8000"
                for key in (
                    "confirmed",
                    "effective_date",
                    "ltv_override_ratio",
                    "ltv_override_reason",
                ):
                    data.pop(key)
                self.assertEqual(self.client.post(self.path, data).status_code, 403)
                self.assertEqual(m.PawnLoan.objects.count(), 0)
                self.assertEqual(m.PawnLoanEvent.objects.count(), 0)

        actor, _ = StaffCompletionTests.staff(
            self,
            "record-authorized",
            (
                "data_view",
                "data_create",
                "loan_approve",
                "loan_disburse",
                "loan_ltv_override",
            ),
        )
        self.client.force_login(actor)
        data = self.facts(self.cases[1])
        data.update(
            action="record",
            submission_token=new_draft_submission(workspace=self.tenant, actor=actor),
        )
        data.pop("confirmed")
        data.pop("effective_date")
        self.assertEqual(self.client.post(self.path, data).status_code, 302)
        loan = m.PawnLoan.objects.get()
        self.assert_economics(loan, self.cases[1])
        self.assertEqual(loan.created_by_id, actor.pk)
        self.assertEqual(loan.approval_snapshots.get().approved_by_id, actor.pk)

    def test_retired_workflow_choice_cannot_restore_separate_recording(self):
        path = reverse(
            "workspace_loans:loan_workflow_settings", args=[self.tenant.slug]
        )
        self.assertEqual(self.client.post(path, {"mode": "EXTENDED"}).status_code, 410)
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.loan_workflow, "SIMPLE")

    def test_recorded_payout_cannot_be_a_future_fact(self):
        from datetime import timedelta
        from apps.tenant_apps.loans.services.loan_workflow import (
            make_review,
            review_and_disburse,
        )

        data = self.facts(self.cases[0])
        data["action"] = "save"
        self.client.post(self.path, data)
        loan = m.PawnLoan.objects.get()
        future = self.day + timedelta(days=1)
        _, token = make_review(loan, actor=self.owner, effective_date=future)
        with self.assertRaisesMessage(ValueError, "cannot be in the future"):
            review_and_disburse(
                loan.pk, actor=self.owner, effective_date=future, token=token
            )
        self.assertEqual(loan.loan_events.count(), 0)
        self.assertEqual(loan.approval_snapshots.count(), 0)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
