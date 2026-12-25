"""Routine editor continuity and collection-position disclosure."""

from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.urls import reverse
from django.test import SimpleTestCase
from django.contrib.auth import get_user_model

from apps.orgs.models import Membership, Role

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.borrower_position import borrower_position_summary
from apps.tenant_apps.loans.selectors.loan_summary import get_loan_summary
from apps.tenant_apps.loans.web.lending_setup_forms import (
    LendingTermsAmendForm,
    LendingTermsPreviewForm,
    LoanEntryPreferenceForm,
)
from apps.tenant_apps.loans.web.pawn_reads import _primary_action
from . import test_origination_review as fixtures
from .test_continuation_admissions import AdmissionFixture


class RoutineEditorTests(fixtures.OriginationReviewTests):
    @classmethod
    def get_test_schema_name(cls):
        return "origination-ux-editor"

    def amounts(self, **changes):
        data = self._payload(self.license, self.series)
        for key in (
            "borrower",
            "product_version",
            "tenure_months",
            "collateral-0-photograph",
        ):
            data.pop(key, None)
        data.update(request_key="17", **changes)
        return self.client.post(reverse("loans:pawn_draft_amounts"), data)

    def setUp(self):
        super().setUp()
        m.LoanEntryPreference.objects.update_or_create(
            workspace=self.tenant,
            license=None,
            series=None,
            defaults={"purpose": "DIRECT", "updated_by": self.owner},
        )

    def test_save_missing_appraisal_or_price_or_excess_ltv_then_approval_stays_blocked(
        self,
    ):
        from apps.tenant_apps.loans.services.pawn_lifecycle import approve_pawn_loan

        for changes in (
            {"collateral-0-latest_appraised_value": ""},
            {"collateral-0-allocated_principal": "999999"},
        ):
            facts = self._payload(self.license, self.series)
            facts.update(changes, action="save")
            result = self.client.post(reverse("loans:pawn_loan_create"), facts)
            self.assertEqual(result.status_code, 302)
            loan = m.PawnLoan.objects.latest("pk")
            self.assertEqual(loan.state, "DRAFT")
            self.assertIsNone(loan.loan_number)
            with self.assertRaises(ValueError):
                approve_pawn_loan(loan.pk, actor=self.owner)
            self.assertFalse(loan.approval_snapshots.exists())
            self.assertFalse(loan.loan_events.exists())
        m.PawnLoanEconomicPolicy.objects.update(
            valuation_method="CALCULATED_METAL_VALUE"
        )
        result = self.client.post(
            reverse("loans:pawn_loan_create"),
            dict(self._payload(self.license, self.series), action="save"),
        )
        self.assertEqual(result.status_code, 302)
        with self.assertRaises(ValueError):
            approve_pawn_loan(m.PawnLoan.objects.latest("pk").pk, actor=self.owner)

    def test_current_editor_rejects_missing_and_stale_revisions_without_overwrite(self):
        loan, _, _, _ = self.start_review()
        item = loan.collateral_items.get()
        path = reverse("loans:pawn_loan_update", args=[loan.pk])
        page = self.client.get(path)
        revision = page.context["draft_revision"]
        values = self._payload(self.license, self.series)
        values.pop("collateral-0-photograph")
        values.update(
            action="save", **{"collateral-0-collateral_item_id": str(item.pk)}
        )
        self.assertContains(self.client.post(path, values), "draft changed")
        values["draft_revision"] = revision
        values["collateral-0-description"] = "Newer saved description"
        self.assertEqual(self.client.post(path, values).status_code, 302)
        values["collateral-0-description"] = "Older browser description"
        self.assertContains(self.client.post(path, values), "draft changed")
        item.refresh_from_db()
        self.assertEqual(item.description, "Newer saved description")

    def test_viewer_can_review_but_cannot_approve_or_confirm_a_payout(self):
        loan, path, _, _ = self.start_review()
        viewer = get_user_model().objects.create_user(username="review-only-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        page = self.client.get(path)
        self.assertContains(page, "An authorized approver")
        self.assertNotContains(page, "Confirm payout")
        self.assertEqual(self.confirm(path, page).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("loans:pawn_loan_approve", args=[loan.pk])
            ).status_code,
            403,
        )
        self.assertFalse(loan.loan_events.exists())

    def test_live_amounts_match_existing_preview_without_saving_or_allocating(self):
        before = list(m.LoanNumberSequence.objects.values())
        page = self.amounts()
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'data-request-key="17"')
        self.assertEqual(page.context["amounts_state"], "calculated")
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data["action"] = "preview"
        manual = self.client.post(reverse("loans:pawn_loan_create"), data)
        self.assertEqual(
            page.context["economics_preview"].economics,
            manual.context["economics_preview"].economics,
        )
        self.assertFalse(m.PawnLoan.objects.exists())
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), before)
        self.assertIn("no-store", page["Cache-Control"])
        self.assertNotContains(page, "Review Borrower")

    def test_live_amounts_explain_missing_invalid_and_excess_principal(self):
        incomplete = self.amounts(**{"collateral-0-net_weight": ""})
        self.assertEqual(incomplete.context["amounts_state"], "incomplete")
        invalid = self.amounts(**{"collateral-0-net_weight": "not a number"})
        self.assertEqual(invalid.context["amounts_state"], "attention")
        excessive = self.amounts(**{"collateral-0-allocated_principal": "999999"})
        self.assertEqual(excessive.context["amounts_state"], "attention")
        self.assertContains(excessive, "Needs attention")
        for page in (incomplete, invalid, excessive):
            self.assertIsNone(page.context.get("economics_preview"))
        oversized = self.amounts(**{"collateral-TOTAL_FORMS": "1001"})
        self.assertEqual(oversized.status_code, 400)
        self.assertFalse(m.PawnLoan.objects.exists())

    def test_live_amounts_respect_permissions_and_draft_state(self):
        self.assertEqual(
            self.client.get(reverse("loans:pawn_draft_amounts")).status_code, 405
        )
        loan, path, _, review = self.start_review()
        self.confirm(path, review)
        self.assertEqual(self.amounts(draft=str(loan.pk)).status_code, 404)
        viewer = get_user_model().objects.create_user(username="amounts-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        self.assertEqual(self.amounts().status_code, 403)
        self.assertEqual(self.amounts(draft=str(loan.pk)).status_code, 403)

    def test_live_amounts_preserve_saved_override_for_staff_and_ignore_forged_override(
        self,
    ):
        loan, _, _, _ = self.start_review(
            **{
                "collateral-0-interest_rate_override": "1.1",
                "collateral-0-interest_override_reason": "Agreed lower rate",
            }
        )
        staff = get_user_model().objects.create_user(username="amounts-staff")
        role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(user=staff, company=self.tenant, role=role)
        self.client.force_login(staff)
        page = self.amounts(
            draft=str(loan.pk),
            **{
                "collateral-0-collateral_item_id": str(loan.collateral_items.get().pk),
                "collateral-0-interest_rate_override": "90",
                "collateral-0-interest_override_reason": "forged",
            },
        )
        self.assertEqual(page.context["amounts_state"], "calculated")
        self.assertEqual(
            page.context["economics_preview"].economics.effective_monthly_rate,
            Decimal("1.1"),
        )
        self.assertEqual(
            loan.collateral_items.get().interest_override_reason, "Agreed lower rate"
        )
        self.assertFalse(loan.loan_events.exists())
        self.assertFalse(loan.approval_snapshots.exists())

        invalid = self.amounts(
            draft=str(loan.pk),
            **{
                "collateral-0-collateral_item_id": str(
                    loan.collateral_items.get().pk + 100000
                )
            },
        )
        self.assertEqual(invalid.context["amounts_state"], "attention")
        self.assertIsNone(invalid.context.get("economics_preview"))

    def test_appraisal_only_guidance_and_quote_control_are_contextual(self):
        page = self.client.get(reverse("loans:pawn_loan_create") + "?entry=direct")
        self.assertContains(page, "Loan limit is based on the staff appraisal")
        self.assertContains(page, "data-live-amounts")
        self.assertContains(page, "Recalculate")
        self.assertNotContains(page, "Check amounts")
        self.assertContains(page, "Save, approve and record payout")
        self.assertContains(page, "Save draft")

    def test_live_amounts_reject_foreign_scope_and_require_csrf(self):
        from uuid import uuid4
        from apps.orgs.models import Company
        from apps.tenancy.context import without_workspace_context, workspace_context

        other = Company.objects.create(
            name="Other quote workspace",
            schema_name=uuid4().hex,
            owner=self.owner,
            creator=self.owner,
        )
        with without_workspace_context(), workspace_context(other.pk):
            license_ = m.LoanLicense.objects.create(
                workspace=other,
                name="Other license",
                license_number="FOREIGN",
                issued_on=date(2026, 1, 1),
                expires_on=date(2026, 12, 31),
            )
            series = m.LoanSeries.objects.create(
                workspace=other, license=license_, name="Other register", code="Z"
            )
        page = self.amounts(series=str(series.pk))
        self.assertEqual(page.context["amounts_state"], "attention")
        self.assertIsNone(page.context.get("economics_preview"))
        self.assertNotContains(page, "FOREIGN")
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.amounts().status_code, 403)

    def test_live_amounts_use_price_based_policy_and_report_missing_quotes(self):
        from apps.tenant_apps.rates.models import Rate, RateSource
        from django.utils import timezone

        m.PawnLoanEconomicPolicy.objects.update(
            valuation_method="LOWER_OF_CALCULATED_AND_APPRAISAL"
        )
        missing = self.amounts()
        self.assertEqual(missing.context["amounts_state"], "attention")
        self.assertIsNone(missing.context.get("economics_preview"))
        source = RateSource.objects.create(
            workspace=self.tenant, name="Fictional quote", location="Local"
        )
        Rate.objects.create(
            workspace=self.tenant,
            rate_source=source,
            metal="Gold",
            purity="24k",
            currency="INR",
            buying_rate="7000",
            selling_rate="7100",
            effective_at=timezone.make_aware(datetime(2026, 7, 18, 9)),
        )
        quote = self.amounts()
        self.assertEqual(quote.context["amounts_state"], "calculated")
        self.assertEqual(
            quote.context["economics_preview"].economics.gross_principal,
            Decimal("10000"),
        )
        self.assertFalse(m.PawnLoan.objects.exists())

    def test_edit_and_review_preserves_identity_photos_and_unissued_number(self):
        loan, review_path, _, _ = self.start_review()
        item = loan.collateral_items.get()
        photo_ids = list(item.photos.values_list("pk", flat=True))
        path = reverse("loans:pawn_loan_update", args=[loan.pk])
        page = self.client.get(path)
        self.assertTemplateUsed(page, "loans/pawn/routine_entry.html")
        self.assertContains(page, "Save and review")
        self.assertContains(page, "Recalculate")
        self.assertContains(page, "data-direct-item-fields")
        self.assertNotContains(page, 'name="submission_token"')
        self.assertNotContains(page, 'name="entry_selection"')
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="review",
            **{
                "collateral-0-collateral_item_id": str(item.pk),
                "collateral-0-description": "Corrected original chain",
                "collateral-0-allocated_principal": "11500.00",
            },
        )
        data["draft_revision"] = self.client.get(path).context["draft_revision"]
        result = self.client.post(path, data)
        self.assertEqual(result.status_code, 302)
        self.assertEqual(result.url, review_path)
        loan.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(loan.principal_amount, Decimal("11500"))
        self.assertEqual(item.description, "Corrected original chain")
        self.assertEqual(list(item.photos.values_list("pk", flat=True)), photo_ids)
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
        self.assertFalse(loan.loan_events.exists())
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertContains(self.client.get(review_path), "11,500")

    def test_edit_preview_and_add_item_do_not_save(self):
        loan, _, _, _ = self.start_review()
        path = reverse("loans:pawn_loan_update", args=[loan.pk])
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="preview",
            **{
                "collateral-0-collateral_item_id": str(loan.collateral_items.get().pk),
                "collateral-0-description": "Unsaved check",
            },
        )
        page = self.client.post(path, data)
        self.assertEqual(page.status_code, 200)
        self.assertIsNotNone(page.context["economics_preview"])
        self.assertEqual(loan.collateral_items.get().description, "Gold chain")
        data["action"] = "add_collateral"
        added = self.client.post(path, data)
        self.assertEqual(len(added.context["formset"].forms), 2)
        self.assertEqual(loan.collateral_items.count(), 1)
        self.assertFalse(loan.loan_events.exists())

    def test_earlier_draft_date_does_not_assume_payment(self):
        loan, _, _, _ = self.start_review(loan_date="2026-07-17")
        action = _primary_action(
            loan,
            dict(
                today=date(2026, 7, 18),
                can_edit_loan=True,
                can_record_completed_payout=True,
                can_complete_payout=True,
            ),
        )
        self.assertEqual(action["label"], "Review draft date")
        self.assertIn("/edit/", action["url"])
        self.assertEqual(loan.state, "DRAFT")
        self.assertFalse(loan.loan_events.exists())

    def test_viewing_terms_date_is_distinct_from_amendment_date(self):
        preview = LendingTermsPreviewForm(workspace=self.tenant)
        amendment = LendingTermsAmendForm(workspace=self.tenant)
        self.assertEqual(preview.fields["effective_from"].label, "View terms as of")
        self.assertEqual(amendment.fields["effective_from"].label, "Applies from")
        choices = dict(
            LoanEntryPreferenceForm(workspace=self.tenant).fields["purpose"].choices
        )
        self.assertEqual(set(choices), {"DIRECT", "PAPER"})

    def test_staff_review_submission_only_saves_draft_and_never_grants_payout(self):
        loan, _, _, _ = self.start_review()
        staff = get_user_model().objects.create_user(username="routine-editor-staff")
        role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(user=staff, company=self.tenant, role=role)
        self.client.force_login(staff)
        path = reverse("loans:pawn_loan_update", args=[loan.pk])
        page = self.client.get(path)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'value="review"')
        self.assertNotContains(page, "Use a different item interest rate")
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="review",
            **{
                "collateral-0-collateral_item_id": str(loan.collateral_items.get().pk),
                "collateral-0-description": "Staff corrected description",
            },
        )
        data["draft_revision"] = self.client.get(path).context["draft_revision"]
        result = self.client.post(path, data)
        self.assertEqual(result.status_code, 302)
        self.assertEqual(
            result.url,
            reverse(
                "workspace_loans:pawn_loan_review_disburse",
                args=[self.tenant.slug, loan.pk],
            ),
        )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
        self.assertFalse(loan.loan_events.exists())
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertEqual(
            loan.collateral_items.get().description, "Staff corrected description"
        )

    def test_origination_uses_one_application_view_without_changing_loan_facts(self):
        page = self.client.get(reverse("loans:pawn_loan_create") + "?entry=direct")
        self.assertNotContains(page, "data-ui-density")
        self.assertNotContains(page, "data-density-control")
        self.assertNotContains(page, "data-guidance-key=")
        loan, _, _, review = self.start_review()
        self.assertNotContains(review, "data-ui-density")
        self.assertNotContains(review, "data-density-control")
        self.assertContains(review, "Confirm payout")
        self.assertContains(review, "9,800")
        self.assertContains(review, "Gold chain")
        self.assertContains(review, "data-guidance-disclosure")
        edit = self.client.get(reverse("loans:pawn_loan_update", args=[loan.pk]))
        self.assertNotContains(edit, "data-ui-density")
        self.assertNotContains(edit, "data-density-control")
        self.assertEqual(loan.state, "DRAFT")
        self.assertFalse(loan.loan_events.exists())

    def test_viewer_cannot_create_loan(self):
        viewer = get_user_model().objects.create_user(username="viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        self.assertEqual(
            self.client.get(reverse("loans:pawn_loan_create")).status_code, 403
        )
        self.assertFalse(m.PawnLoan.objects.exists())


class BorrowerPositionTests(AdmissionFixture):
    def test_widget_uses_same_collection_position_for_all_origins_without_posting(self):
        day = date(2026, 7, 6)
        with self.scoped(), patch("django.utils.timezone.localdate", return_value=day):
            before = list(
                m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")
            )
            for party_id in {loan.borrower_id for loan in self.loans}:
                owned = [loan for loan in self.loans if loan.borrower_id == party_id]
                party = owned[0].borrower
                result = borrower_position_summary(
                    workspace=self.a, party=party, as_of_date=day
                )
                self.assertEqual(result["unavailable"], 0)
                self.assertEqual(result["count"], len(owned))
                for field, attr in (
                    ("principal", "principal_outstanding"),
                    ("interest", "interest_outstanding"),
                    ("fees", "fees_outstanding"),
                    ("total", "total_due"),
                ):
                    expected = sum(
                        getattr(get_loan_summary(loan, as_of_date=day).balance, attr)
                        for loan in owned
                    )
                    self.assertEqual(result["totals"][field], expected)
            self.assertEqual(
                before,
                list(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")),
            )

    def test_cross_workspace_borrower_rejected_before_query(self):
        with self.assertRaisesMessage(ValueError, "this Workspace"):
            borrower_position_summary(
                workspace=self.a,
                party=SimpleNamespace(workspace_id=-1),
                as_of_date=date(2026, 7, 6),
            )


class BorrowerPositionDisclosureTests(SimpleTestCase):
    def read(self, *, origin=1, total="125", khata_unavailable=0):
        source = "apps.tenant_apps.loans.selectors.borrower_position."
        loan = SimpleNamespace(pk=1)
        position = SimpleNamespace(
            contract=SimpleNamespace(origin_event_id=origin),
            balance_basis="RECORDED_DEBT",
            balance=SimpleNamespace(
                principal_outstanding=Decimal(100),
                interest_outstanding=Decimal(20),
                fees_outstanding=Decimal(5),
                due_date=date(2026, 7, 5),
                total_due=Decimal(total),
            ),
        )
        with (
            patch(source + "PawnLoan.objects.filter", return_value=[loan]),
            patch(source + "prefetch_related_objects"),
            patch(source + "unresolved_verifications"),
            patch(
                "apps.tenant_apps.loans.selectors.servicing_contract.get_servicing_position",
                return_value=position,
            ),
            patch(
                source + "get_current_state_position_overrides",
                return_value=SimpleNamespace(positions={}, errors={}),
            ),
            patch(
                source + "portfolio_summary",
                return_value=dict(
                    active_count=2,
                    unavailable=khata_unavailable,
                    principal=Decimal(200),
                    interest=Decimal(30),
                ),
            ),
        ):
            return borrower_position_summary(
                workspace=SimpleNamespace(pk=7),
                party=SimpleNamespace(workspace_id=7),
                as_of_date=date(2026, 7, 6),
            )

    def test_khata_interest_is_in_breakdown_and_total_and_recorded_basis_is_disclosed(
        self,
    ):
        result = self.read()
        self.assertEqual(result["past_due"], 1)
        self.assertEqual(result["count"], 3)
        self.assertEqual(
            result["totals"],
            dict(
                principal=Decimal(300),
                interest=Decimal(50),
                fees=Decimal(5),
                total=Decimal(355),
            ),
        )
        self.assertEqual(result["recorded_only"], 1)

    def test_missing_origins_nonfinite_debt_and_unknown_khata_withhold_complete_total(
        self,
    ):
        for values in ({"origin": None}, {"total": "NaN"}, {"khata_unavailable": 1}):
            with self.subTest(values=values):
                self.assertEqual(self.read(**values)["unavailable"], 1)
