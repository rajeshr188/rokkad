"""One entry identity and Record loan action retain source-specific safeguards."""

from copy import deepcopy
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from apps.orgs.models import Membership, Role
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.draft_submissions import (
    recording_intent_for_submission,
)
from . import test_routine_entry as fixtures


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class UnifiedLoanEntryTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.RoutineEntryTests.setup_tenant.__func__)
    make_snapshot = fixtures.RoutineEntryTests.make_snapshot
    prepare_history = fixtures.RoutineEntryTests.prepare_history
    row = fixtures.RoutineEntryTests.row
    configure = fixtures.RoutineEntryTests.configure
    set_entry_path = fixtures.RoutineEntryTests.set_entry_path
    _entry_client = fixtures.RoutineEntryTests._entry_client
    _direct_entry_facts = fixtures.RoutineEntryTests._direct_entry_facts
    paper_facts = fixtures.RoutineEntryTests.paper_facts

    @classmethod
    def get_test_schema_name(cls):
        return "unified-loan-entry"

    def setUp(self):
        fixtures.RoutineEntryTests.setUp(self)
        self.initial_loan_count = m.PawnLoan.objects.count()

    def original_facts(self, client, path):
        page = client.get(path + "?entry=paper")
        return dict(
            self.paper_facts(page),
            action="record",
            submission_token=page.context["submission_token"],
        )

    def test_old_preferences_and_disagreement_do_not_choose_or_block_new_loan(self):
        client, path = self._entry_client()
        for purpose in ("PAPER", "DIRECT"):
            self.set_entry_path(purpose)
            page = client.get(path)
            self.assertEqual(page.context["entry_purpose"], "direct")
            self.assertContains(page, "data-original-loan-number")
            self.assertContains(page, 'value="record"')
            self.assertNotContains(page, 'name="confirmed"')
        setup = client.get(
            reverse("workspace_loans:pawn_economics_setup", args=[self.tenant.slug])
        )
        self.assertNotContains(setup, "New loan path for this Workspace")
        self.assertEqual(
            {row["kind"] for row in setup.context["narrow_forms"]}, {"rates", "terms"}
        )

    def test_original_number_expands_source_details_and_keeps_entered_facts(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {"number": "P-0010"}
        expanded = client.post(path, values)
        self.assertEqual(expanded.status_code, 200)
        self.assertEqual(expanded.context["entry_purpose"], "paper")
        self.assertEqual(
            str(expanded.context["form"]["borrower_id"].value()),
            str(self.data["borrower_id"]),
        )
        self.assertEqual(str(expanded.context["form"]["date"].value()), str(self.day))
        self.assertEqual(expanded.context["form"]["number"].value(), "P-0010")
        self.assertEqual(
            expanded.context["formset"][0]["description"].value(), "Retained chain"
        )
        self.assertEqual(
            expanded.context["submission_token"], page.context["submission_token"]
        )
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_number_intent_has_one_section_and_does_not_reserve_a_number(self):
        client, path = self._entry_client()
        page = client.get(path)
        self.assertContains(page, "Record an existing paper loan")
        self.assertContains(page, "data-loan-number-section", count=1)
        self.assertContains(page, 'name="number"', count=1)
        self.assertNotContains(page, "Original loan details, for an existing record")
        self.assertContains(page, "Assigned when you choose Record loan")
        self.seq.refresh_from_db()
        self.assertEqual(self.seq.next_number, 1)

    def test_explicit_paper_intent_with_blank_number_never_records_a_new_loan(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {
            "existing_paper_loan": "on",
            "number": "",
            "action": "record",
        }
        response = client.post(path, values)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["entry_purpose"], "paper")
        self.assertIn("number", response.context["form"].errors)
        self.assertEqual(response.context["form"]["number"].value(), "")
        self.assertContains(response, "Existing paper loan")
        self.assertNotContains(response, 'id="expected-loan-number"')
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)
        self.seq.refresh_from_db()
        self.assertEqual(self.seq.next_number, 1)

    def test_explicit_paper_intent_stays_blank_across_presentation_changes(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {
            "existing_paper_loan": "on",
            "number": "",
            "action": "entry_change",
        }
        response = client.post(path, values)
        self.assertEqual(response.context["entry_purpose"], "paper")
        self.assertEqual(response.context["form"]["number"].value(), "")
        self.assertContains(response, 'name="existing_paper_loan" value="on"')
        self.assertContains(response, "data-loan-number-section", count=1)
        self.assertEqual(
            response.context["submission_token"], page.context["submission_token"]
        )
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_paper_intent_before_customer_selection_keeps_the_shared_editor(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {
            "existing_paper_loan": "on",
            "number": "P-0010",
            "action": "entry_change",
        }
        values.pop("borrower")
        values.pop("series")
        response = client.post(path, values)
        self.assertEqual(response.context["entry_purpose"], "paper")
        self.assertTrue(response.context["routine_editor"])
        self.assertContains(response, "data-routine-loan-editor")
        self.assertContains(response, "data-loan-number-section", count=1)
        self.assertEqual(response.context["form"]["number"].value(), "P-0010")
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_record_original_loan_once_without_another_confirmation(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path)
        before = m.PawnLoan.objects.count()
        self.assertNotIn("confirm_review", values)
        self.assertNotIn("review_token", values)
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_number, self.data["number"])
        self.assertEqual(loan.loan_date, self.day)
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)
        self.assertFalse(loan.approval_snapshots.exists())
        frozen = deepcopy(loan.disbursal_snapshot.evidence)
        retry = client.post(
            path, values | {"number": "DIFFERENT", "principal": "99999"}
        )
        self.assertEqual(retry.status_code, 302)
        self.assertEqual(retry.url, response.url)
        self.assertEqual(m.PawnLoan.objects.count(), before + 1)
        loan.refresh_from_db()
        self.assertEqual(loan.disbursal_snapshot.evidence, frozen)

    def test_canonical_fields_record_original_facts_without_javascript(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {
            "number": "P-0010",
            "action": "record",
        }
        values["collateral-0-interest_rate_override"] = "2"
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_number, "P-0010")
        self.assertEqual(loan.tenure_months, 9)
        self.assertEqual(loan.principal_amount, Decimal("6000"))

    def test_original_record_cannot_be_recorded_twice_as_a_current_loan(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path)
        response = client.post(path, values)
        current = self._direct_entry_facts(client.get(path))
        current.update(action="record", submission_token=values["submission_token"])
        again = client.post(path, current)
        self.assertEqual(again.status_code, 302)
        self.assertEqual(again.url, response.url)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)

    def test_a_saved_current_draft_is_recovered_without_recording_a_second_origin(self):
        client, path = self._entry_client()
        page = client.get(path)
        values = self._direct_entry_facts(page) | {"action": "save"}
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        historical = self.original_facts(client, path) | {
            "submission_token": values["submission_token"]
        }
        result = client.post(path, historical)
        self.assertEqual(result.status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "DRAFT")
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)
        self.assertFalse(loan.loan_events.exists())

    def test_invalid_original_amounts_save_no_loan_number_or_photograph(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path)
        values.update(payout_basis="CASH", cash_paid="1")
        before = list(m.LoanNumberSequence.objects.values())
        response = client.post(path, values)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), before)

    def test_photograph_is_saved_with_original_record_only_once(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path)
        image = BytesIO()
        Image.new("RGB", (8, 8), "gold").save(image, format="PNG")
        values["collateral-0-photograph"] = SimpleUploadedFile(
            "original-review.png", image.getvalue(), content_type="image/png"
        )
        self.assertEqual(client.post(path, values).status_code, 302)
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(
            sum(item.photos.count() for item in loan.collateral_items.all()), 1
        )

    def test_bad_submission_identity_cannot_fall_back_to_historical_entry(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path) | {"submission_token": "forged"}
        response = client.post(path, values)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "save reference is missing or invalid")
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_source_identity_is_bound_to_actor_and_workspace(self):
        client, path = self._entry_client()
        token = client.get(path).context["submission_token"]
        other = get_user_model().objects.create_user(
            username="different-original-recorder"
        )
        Membership.objects.create(
            user=other,
            company=self.tenant,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        from django.core.exceptions import PermissionDenied

        with self.assertRaises(PermissionDenied):
            recording_intent_for_submission(
                workspace=self.tenant, actor=other, token=token
            )

    def test_original_amount_basis_and_paise_are_preserved(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path)
        values["payout_basis"] = "PROCEEDS"
        values["collateral-0-allocated_principal"] = "6000.25"
        values["principal"] = "10000.25"
        values["cash_paid"] = "10000.25"
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(
            loan.disbursal_snapshot.evidence["recording"]["funding"]["basis"],
            "PROCEEDS",
        )
        self.assertEqual(loan.principal_amount, Decimal("10000.25"))
        self.assertIsNone(
            loan.disbursal_snapshot.evidence["recording"]["funding"]["actual_cash_paid"]
        )

    def test_saved_original_draft_records_in_place_with_its_items_and_revision(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path) | {"action": "save"}
        saved = client.post(path, values)
        self.assertEqual(saved.status_code, 302)
        draft = m.PawnLoan.objects.latest("pk")
        self.assertEqual(draft.state, "DRAFT")
        items = list(draft.collateral_items.values_list("pk", flat=True))
        review = client.get(saved.url + "?review=1")
        post = review.context["form"].data.copy()
        post.update(
            action="record",
            intent_token=review.context["intent_token"],
            preparation_revision=review.context["preparation_revision"],
        )
        result = client.post(saved.url, post)
        self.assertEqual(
            result.status_code,
            302,
            (
                str(result.context["form"].errors)
                if result.status_code == 200
                else result.status_code
            ),
        )
        draft.refresh_from_db()
        self.assertEqual(draft.state, "ACTIVE")
        self.assertEqual(
            list(draft.collateral_items.values_list("pk", flat=True)), items
        )
        self.assertEqual(draft.loan_events.filter(event_kind="DISBURSAL").count(), 1)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)

    def test_stale_original_draft_cannot_record_without_reload(self):
        client, path = self._entry_client()
        saved = client.post(
            path, self.original_facts(client, path) | {"action": "save"}
        )
        draft = m.PawnLoan.objects.latest("pk")
        review = client.get(saved.url + "?review=1")
        post = review.context["form"].data.copy()
        post.update(
            action="record",
            intent_token=review.context["intent_token"],
            preparation_revision="stale",
        )
        result = client.post(saved.url, post)
        self.assertEqual(result.status_code, 200)
        self.assertContains(result, "draft changed")
        draft.refresh_from_db()
        self.assertEqual(draft.state, "DRAFT")
        self.assertFalse(draft.loan_events.exists())

    def test_original_detail_refresh_keeps_a_bad_save_identity_visible(self):
        client, path = self._entry_client()
        values = self.original_facts(client, path) | {
            "action": "entry_change",
            "submission_token": "invalid",
        }
        response = client.post(path, values)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "save reference is missing or invalid")
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)
