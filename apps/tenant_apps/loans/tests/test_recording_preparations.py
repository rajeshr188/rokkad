"""Delayed entry shares ordinary draft identity without inventing financial facts."""

from copy import deepcopy
import hashlib
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection, transaction
from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.recording_preparations import (
    save_recording_preparation,
)
from apps.tenant_apps.loans.services.draft_preparation import (
    recording_data,
    draft_revision,
)
from apps.tenant_apps.loans.services.recorded_history import (
    new_recording_intent,
    preview_recorded_history,
    admit_recorded_history,
)
from apps.tenant_apps.loans.services.pawn_lifecycle import approve_pawn_loan
from . import test_multi_item_paper as fixtures
from . import test_routine_entry as routines
from . import test_pawn_recovery as recovery_fixtures


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class RecordingPreparationTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.MultiItemPaperTests.setup_tenant.__func__)
    make_snapshot = fixtures.MultiItemPaperTests.make_snapshot
    prepare_history = fixtures.MultiItemPaperTests.prepare_history
    row = fixtures.MultiItemPaperTests.row
    configure = fixtures.MultiItemPaperTests.configure
    _entry_client = fixtures.MultiItemPaperTests._entry_client
    _direct_entry_facts = fixtures.MultiItemPaperTests._direct_entry_facts
    paper_facts = routines.RoutineEntryTests.paper_facts
    photo = routines.RoutineEntryTests.photo

    def setUp(self):
        fixtures.MultiItemPaperTests.setUp(self)
        m.LoanEntryPreference.objects.update_or_create(
            workspace=self.tenant,
            license=None,
            series=None,
            defaults={"purpose": "PAPER", "updated_by": self.actor},
        )
        self.data["recording_mode"] = "TRANSACTION_ENTRY"
        self.initial_loan_count = m.PawnLoan.objects.count()

    @classmethod
    def get_test_schema_name(cls):
        return "recording-preparations"

    def save(self, data=None, **extra):
        return save_recording_preparation(**self.args, data=data or self.data, **extra)

    def test_save_is_an_unnumbered_draft_without_any_financial_or_policy_evidence(self):
        counts = (
            m.LoanPolicySnapshot.objects.count(),
            m.LoanRiskSnapshot.objects.count(),
        )
        loan = self.save()
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
        self.assertFalse(loan.loan_events.exists())
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertFalse(loan.disbursal_snapshots.exists())
        self.assertEqual(
            (m.LoanPolicySnapshot.objects.count(), m.LoanRiskSnapshot.objects.count()),
            counts,
        )
        self.seq.refresh_from_db()
        self.assertEqual(self.seq.next_number, 1)
        self.assertEqual(loan.recording_preparation["data"]["number"], "P-0010")

    def test_common_facts_live_in_rows_and_old_preparations_remain_readable(self):
        loan = self.save()
        data = recording_data(loan)
        self.assertNotIn("borrower_id", loan.recording_preparation["data"])
        self.assertNotIn("collateral", loan.recording_preparation["data"])
        self.assertEqual(data["borrower_id"], loan.borrower_id)
        self.assertEqual(len(data["collateral"]), loan.collateral_items.count())
        legacy = dict(loan.recording_preparation)
        legacy.pop("storage")
        legacy.pop("itemized")
        legacy["data"] = data
        loan.recording_preparation = legacy
        loan.save(update_fields=["recording_preparation"])
        self.assertEqual(recording_data(loan), data)
        self.assertEqual(self.save().pk, loan.pk)

    def test_draft_can_keep_unreconciled_cash_but_review_cannot_post_it(self):
        loan = self.save(dict(self.data, cash_paid="9999"))
        data = recording_data(loan)
        self.assertEqual(data["cash_paid"], "9999.00")
        with self.assertRaisesMessage(ValueError, "Calculated original proceeds"):
            preview_recorded_history(
                workspace=self.tenant,
                actor=self.actor,
                data=data,
                draft_id=loan.pk,
                intent_token=new_recording_intent(
                    workspace=self.tenant, actor=self.actor, draft_id=loan.pk
                ),
            )
        self.assertFalse(loan.loan_events.exists())
        self.assertIsNone(loan.loan_number)

    def test_common_revision_detects_changed_rows_even_without_metadata_edit(self):
        loan = self.save()
        revision = draft_revision(loan)
        data = recording_data(loan)
        item = loan.collateral_items.order_by("pk").first()
        item.description = "Changed in another browser"
        item.save(update_fields=["description"])
        with self.assertRaisesMessage(ValueError, "draft changed"):
            save_recording_preparation(
                workspace=self.tenant,
                actor=self.actor,
                data=data,
                intent_token=new_recording_intent(
                    workspace=self.tenant, actor=self.actor, draft_id=loan.pk
                ),
                draft_id=loan.pk,
                expected_revision=revision,
                item_ids=tuple(
                    loan.collateral_items.order_by("pk").values_list("pk", flat=True)
                ),
            )

    def test_create_only_staff_save_lands_on_accessible_detail(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from apps.orgs.models import Company, Role, Membership
        from apps.tenancy.testing import workspace_role_permissions

        client, path = self._entry_client()
        staff = get_user_model().objects.create_user(username="create-only-preparer")
        role = Role.objects.create(name="CreateOnlyPreparer")
        Membership.objects.create(user=staff, company=self.tenant, role=role)
        content_type = ContentType.objects.get_for_model(Company)
        permissions = [
            Permission.objects.get_or_create(
                content_type=content_type, codename=code, defaults={"name": code}
            )[0]
            for code in ("data_view", "data_create")
        ]
        workspace_role_permissions(role, self.tenant).set(permissions)
        client.force_login(staff)
        page = client.get(path + "?entry=paper")
        self.assertNotContains(page, ">Review loan</button>")
        values = dict(self.paper_facts(page), action="save", prepare_completed="1")
        saved = client.post(path, values)
        self.assertEqual(saved.status_code, 302)
        loan = m.PawnLoan.objects.exclude(recording_preparation={}).get()
        self.assertEqual(
            saved.url,
            reverse(
                "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
            ),
        )
        self.assertEqual(client.get(saved.url).status_code, 200)
        self.assertIsNotNone(client.get(saved.url).context.get("agreement"))
        self.assertFalse(loan.loan_events.exists())

    def test_preparer_reviews_actual_agreement_without_simulating_or_recording_money(
        self,
    ):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from apps.orgs.models import Company, Role, Membership
        from apps.tenancy.testing import workspace_role_permissions

        client, path = self._entry_client()
        staff = get_user_model().objects.create_user(
            username="agreement-review-preparer"
        )
        role = Role.objects.create(name="AgreementReviewPreparer")
        Membership.objects.create(user=staff, company=self.tenant, role=role)
        content_type = ContentType.objects.get_for_model(Company)
        permissions = [
            Permission.objects.get_or_create(
                content_type=content_type, codename=code, defaults={"name": code}
            )[0]
            for code in ("data_view", "data_create", "data_edit")
        ]
        workspace_role_permissions(role, self.tenant).set(permissions)
        client.force_login(staff)
        page = client.get(path + "?entry=paper")
        values = dict(self.paper_facts(page), action="review", prepare_completed="1")
        saved = client.post(path, values)
        self.assertEqual(saved.status_code, 302)
        with patch(
            "apps.tenant_apps.loans.web.recorded_history.preview_recorded_history"
        ) as simulate:
            page = client.get(saved.url)
            simulate.assert_not_called()
        self.assertTrue(page.context["agreement_only_review"])
        self.assertNotContains(page, "data-unsaved-entry")
        self.assertContains(page, "Review saved agreement")
        self.assertNotContains(page, ">Record completed payout</button>")
        loan = m.PawnLoan.objects.exclude(recording_preparation={}).get()
        values = page.context["form"].data.copy()
        values.update(
            action="confirm",
            confirm_review="on",
            intent_token=page.context["intent_token"],
        )
        self.assertEqual(client.post(saved.url.split("?")[0], values).status_code, 403)
        self.assertFalse(loan.loan_events.exists())
        self.assertIsNone(loan.loan_number)

    def test_same_submission_retries_keep_one_draft_and_reject_changed_facts(self):
        first = self.save()
        self.assertEqual(self.save().pk, first.pk)
        with self.assertRaisesMessage(ValueError, "already saved"):
            self.save(dict(self.data, source_reference="Another original source"))
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)
        self.assertEqual(first.change_log.count(), 1)

    def test_edits_keep_loan_and_item_ids_and_bind_the_saved_revision(self):
        loan = self.save()
        ids = tuple(loan.collateral_items.order_by("pk").values_list("pk", flat=True))
        source = recording_data(loan)
        source["collateral"][0]["description"] = "Corrected chain"
        token = new_recording_intent(
            workspace=self.tenant, actor=self.actor, draft_id=loan.pk
        )
        args = dict(
            workspace=self.tenant,
            actor=self.actor,
            data=source,
            intent_token=token,
            draft_id=loan.pk,
            expected_revision=loan.recording_preparation["revision"],
            item_ids=ids,
        )
        saved = save_recording_preparation(**args)
        self.assertEqual(saved.pk, loan.pk)
        self.assertEqual(
            tuple(saved.collateral_items.order_by("pk").values_list("pk", flat=True)),
            ids,
        )
        self.assertEqual(
            saved.collateral_items.get(pk=ids[0]).description, "Corrected chain"
        )
        with self.assertRaisesMessage(ValueError, "draft changed"):
            save_recording_preparation(**args)

    def test_confirmation_reuses_the_draft_and_freezes_original_date_without_an_approval(
        self,
    ):
        draft = self.save()
        ids = tuple(draft.collateral_items.order_by("pk").values_list("pk", flat=True))
        args = dict(
            workspace=self.tenant,
            actor=self.actor,
            draft_id=draft.pk,
            intent_token=new_recording_intent(
                workspace=self.tenant, actor=self.actor, draft_id=draft.pk
            ),
            data=recording_data(draft),
        )
        _, review = preview_recorded_history(**args)
        draft.refresh_from_db()
        self.assertEqual(draft.state, "DRAFT")
        self.assertTrue(draft.recording_preparation)
        loan, created = admit_recorded_history(
            **args, review_token=review, confirmed=True
        )
        self.assertTrue(created)
        self.assertEqual(loan.pk, draft.pk)
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_date, self.day)
        self.assertEqual(loan.loan_number, "P-0010")
        self.assertFalse(loan.recording_preparation)
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertEqual(
            tuple(loan.collateral_items.order_by("pk").values_list("pk", flat=True)),
            ids,
        )
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)
        same, created = admit_recorded_history(
            **args, review_token=review, confirmed=True
        )
        self.assertEqual(same.pk, loan.pk)
        self.assertFalse(created)

    def test_new_approval_is_rejected_before_creating_evidence(self):
        loan = self.save()
        with self.assertRaisesMessage(ValueError, "completed payout"):
            approve_pawn_loan(loan.pk, actor=self.actor)
        self.assertFalse(loan.approval_snapshots.exists())

    def test_database_rejects_activation_number_assignment_and_unconfirmed_clearing(
        self,
    ):
        loan = self.save()
        for values in ({"state": "ACTIVE"}, {"loan_number": "P-0010"}):
            with self.assertRaises(DatabaseError), transaction.atomic():
                m.PawnLoan.objects.filter(pk=loan.pk).update(**values)
        with (
            self.assertRaisesMessage(DatabaseError, "Confirm the completed payout"),
            transaction.atomic(),
        ):
            m.PawnLoan.objects.filter(pk=loan.pk).update(recording_preparation={})
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET CONSTRAINTS loans_recording_preparation_confirmation IMMEDIATE"
                )

    def test_item_identity_forgery_rolls_back_the_draft_update(self):
        loan = self.save()
        before = deepcopy(loan.recording_preparation)
        with self.assertRaisesMessage(ValueError, "Collateral identities"):
            save_recording_preparation(
                workspace=self.tenant,
                actor=self.actor,
                data=self.data,
                intent_token=new_recording_intent(
                    workspace=self.tenant, actor=self.actor, draft_id=loan.pk
                ),
                draft_id=loan.pk,
                expected_revision=before["revision"],
                item_ids=(999999, None),
            )
        loan.refresh_from_db()
        self.assertEqual(loan.recording_preparation, before)

    def test_missing_preparation_authority_cannot_create_a_draft(self):
        with patch(
            "apps.tenant_apps.loans.services.recording_preparations.require_workspace_action",
            side_effect=PermissionDenied,
        ):
            with self.assertRaises(PermissionDenied):
                self.save()
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_save_review_and_confirm_use_the_same_editor_and_stable_draft_url(self):
        client, path = self._entry_client()
        page = client.get(path + "?entry=paper")
        values = dict(self.paper_facts(page), prepare_completed="1")
        response = client.post(path, values)
        self.assertEqual(response.status_code, 302)
        draft = m.PawnLoan.objects.exclude(recording_preparation={}).get()
        edit = reverse(
            "workspace_loans:pawn_loan_update", args=[self.tenant.slug, draft.pk]
        )
        self.assertEqual(response.url, edit + "?review=1")
        page = client.get(response.url)
        self.assertEqual(page.status_code, 200)
        self.assertTemplateUsed(page, "loans/pawn/routine_entry.html")
        self.assertIsNotNone(
            page.context["review"],
            (
                page.context["form"].errors,
                page.context["formset"].errors,
                page.context["rows"].errors,
                page.context["rows"].non_form_errors(),
                page.context["formset"].non_form_errors(),
                page.context["form"].data.get("action"),
                page.context["form"].is_bound,
                page.context["form"].is_valid(),
                page.request,
            ),
        )
        self.assertTrue(page.context["recording_preparation"])
        values = page.context["form"].data.copy()
        values.update(
            action="confirm",
            intent_token=page.context["intent_token"],
            review_token=page.context["review_token"],
            confirm_review="on",
        )
        result = client.post(edit, values)
        self.assertEqual(result.status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.state, "ACTIVE")
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)

    def test_save_draft_then_resume_preserves_actual_terms_without_current_setup_replacement(
        self,
    ):
        client, path = self._entry_client()
        page = client.get(path + "?entry=paper")
        values = dict(
            self.paper_facts(page),
            action="save_draft",
            prepare_completed="1",
            exceptions="on",
            exception_reason="Actual original agreement",
            tenure="7",
        )
        response = client.post(path, values)
        self.assertEqual(response.status_code, 302)
        draft = m.PawnLoan.objects.exclude(recording_preparation={}).get()
        page = client.get(response.url)
        self.assertEqual(str(page.context["form"]["tenure"].value()), "7")
        self.assertEqual(
            str(page.context["form"]["number"].value()), self.data["number"]
        )
        self.assertFalse(draft.loan_events.exists())

    def test_detail_uses_completed_review_instead_of_new_approval_or_date_warning(self):
        client, _ = self._entry_client()
        draft = self.save()
        page = client.get(
            reverse(
                "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, draft.pk]
            )
        )
        self.assertEqual(page.status_code, 200)
        self.assertEqual(
            page.context["primary_action"]["label"], "Review completed payout"
        )
        self.assertFalse(page.context["can_approve"])
        self.assertFalse(page.context["can_complete_payout"])

    def draft_args(self, draft):
        return dict(
            workspace=self.tenant,
            actor=self.actor,
            draft_id=draft.pk,
            intent_token=new_recording_intent(
                workspace=self.tenant, actor=self.actor, draft_id=draft.pk
            ),
            data=recording_data(draft),
        )

    def test_saved_payment_history_is_staged_then_posted_once_with_the_payout(self):
        source = deepcopy(self.data)
        source["events"] = [self.row(amount="100")]
        draft = self.save(source)
        self.assertFalse(draft.loan_events.exists())
        args = self.draft_args(draft)
        _, review = preview_recorded_history(**args)
        self.assertFalse(draft.loan_events.exists())
        loan, _ = admit_recorded_history(**args, review_token=review, confirmed=True)
        same, created = admit_recorded_history(
            **args, review_token=review, confirmed=True
        )
        self.assertFalse(created)
        self.assertEqual(same.pk, loan.pk)
        self.assertEqual(loan.loan_events.filter(event_kind="REPAYMENT").count(), 1)

    def test_compact_edit_preserves_book_assurance_and_payout_evidence_without_posting(
        self,
    ):
        from html.parser import HTMLParser

        class HiddenInputs(HTMLParser):
            def __init__(self):
                super().__init__()
                self.values = {}

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if (
                    tag == "input"
                    and attrs.get("type") == "hidden"
                    and attrs.get("name")
                ):
                    self.values[attrs["name"]] = attrs.get("value", "")

        draft = self.save(
            dict(
                self.data,
                confirmed_history=True,
                complete_through=self.today.isoformat(),
                payout_basis="CASH",
                document_charge="0",
                cash_paid="10000",
            )
        )
        client, _ = self._entry_client()
        edit = reverse(
            "workspace_loans:pawn_loan_update", args=[self.tenant.slug, draft.pk]
        )
        page = client.get(edit)
        hidden = HiddenInputs()
        hidden.feed(page.content.decode())
        self.assertIn(hidden.values["confirmed_history"], ("True", "true", "on"))
        self.assertEqual(hidden.values["complete_through"], self.today.isoformat())
        self.assertNotContains(page, "Optional paper-book verification")
        values = dict(self.paper_facts(page), **hidden.values)
        values.update(
            payout_basis="CASH",
            cash_paid="10000",
            exception_reason=page.context["form"]["exception_reason"].value(),
            action="preview",
        )
        response = client.post(edit, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                response.context["form"].errors
                if response.status_code == 200
                else response.url
            ),
        )
        review = client.get(response.url)
        self.assertTrue(review.context["review"]["confirmed_complete"])
        draft.refresh_from_db()
        facts = recording_data(draft)
        self.assertTrue(facts["confirmed_history"])
        self.assertEqual(facts["payout_basis"], "CASH")
        self.assertFalse(draft.loan_events.exists())
        self.assertIsNone(draft.loan_number)

    def test_review_requires_the_saved_facts_and_old_create_intent_cannot_bypass_the_draft(
        self,
    ):
        draft = self.save()
        args = self.draft_args(draft)
        args["data"]["source_reference"] = "Unsaved history"
        with self.assertRaisesMessage(ValueError, "Save the changed agreement"):
            preview_recorded_history(**args)
        with self.assertRaisesMessage(ValueError, "already saved"):
            preview_recorded_history(**self.args, data=self.data)
        self.assertFalse(draft.loan_events.exists())

    def test_even_an_identical_resave_invalidates_the_earlier_review(self):
        draft = self.save()
        args = self.draft_args(draft)
        _, review = preview_recorded_history(**args)
        save_recording_preparation(
            **args,
            expected_revision=draft.recording_preparation["revision"],
            item_ids=tuple(
                draft.collateral_items.order_by("pk").values_list("pk", flat=True)
            ),
        )
        with self.assertRaisesMessage(ValueError, "changed since review"):
            admit_recorded_history(**args, review_token=review, confirmed=True)
        draft.refresh_from_db()
        self.assertEqual(draft.state, "DRAFT")
        self.assertTrue(draft.recording_preparation)
        self.assertFalse(draft.loan_events.exists())

    def test_photo_retry_keeps_one_file_and_confirmation_keeps_its_identity(self):
        draft = self.save(photos=((1, self.photo()),))
        photo = m.PawnCollateralPhoto.objects.get(collateral_item__loan=draft)
        self.assertEqual(self.save(photos=((1, self.photo()),)).pk, draft.pk)
        self.assertEqual(
            m.PawnCollateralPhoto.objects.filter(collateral_item__loan=draft).count(), 1
        )
        args = self.draft_args(draft)
        _, review = preview_recorded_history(**args)
        admit_recorded_history(**args, review_token=review, confirmed=True)
        photo.refresh_from_db()
        self.assertEqual(photo.collateral_item.loan_id, draft.pk)
        self.assertEqual(photo.workflow_source, "DRAFT")

    def test_failed_photo_write_rolls_back_the_whole_preparation_and_cleans_the_file(
        self,
    ):
        from apps.tenant_apps.loans.services import pawn_drafts

        append = pawn_drafts._append_collateral_photo
        stored = []

        def fail_second(*args, **kwargs):
            if stored:
                raise RuntimeError("fictional storage failure")
            row = append(*args, **kwargs)
            stored.append((row.file.storage, row.file.name))
            return row

        with patch.object(
            pawn_drafts, "_append_collateral_photo", side_effect=fail_second
        ):
            with self.assertRaisesMessage(RuntimeError, "storage failure"):
                self.save(photos=((1, self.photo()), (2, self.photo("second.png"))))
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)
        self.assertFalse(stored[0][0].exists(stored[0][1]))

    def test_preparation_does_not_grant_financial_confirmation_authority(self):
        with patch(
            "apps.tenant_apps.loans.services.recorded_history.require_workspace_action",
            side_effect=PermissionDenied,
        ):
            token = new_recording_intent(
                workspace=self.tenant, actor=self.actor, for_preparation=True
            )
            draft = save_recording_preparation(
                workspace=self.tenant,
                actor=self.actor,
                data=self.data,
                intent_token=token,
            )
            with self.assertRaises(PermissionDenied):
                preview_recorded_history(
                    workspace=self.tenant,
                    actor=self.actor,
                    data=self.data,
                    intent_token=token,
                    draft_id=draft.pk,
                )
        self.assertFalse(draft.loan_events.exists())

    def test_wrong_workspace_context_fails_before_reading_or_saving_facts(self):
        from apps.tenancy.context import without_workspace_context

        with without_workspace_context(), self.assertRaises(PermissionDenied):
            self.save()
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_downgrade_refuses_to_drop_unconfirmed_facts(self):
        from importlib import import_module

        self.save()
        migration = import_module(
            "apps.tenant_apps.loans.migrations.0098_recording_preparation"
        )
        with (
            self.assertRaisesMessage(DatabaseError, "prevent downgrade"),
            transaction.atomic(),
        ):
            with connection.cursor() as cursor:
                cursor.execute(migration.REVERSE)

    def test_native_backup_captures_the_pending_facts_and_saved_photos(self):
        from apps.tenant_apps.loans.services import pawn_recovery

        draft = self.save(photos=((1, self.photo()),))
        content = pawn_recovery.export_archive(workspace=self.tenant, actor=self.actor)
        manifest, files = pawn_recovery._read(
            content, hashlib.sha256(content).hexdigest()
        )
        row = next(
            row
            for row in manifest["tables"]["loans.PawnLoan"]
            if row["id"] == str(draft.pk)
        )
        self.assertEqual(row["recording_preparation"], draft.recording_preparation)
        self.assertTrue(files)

    def test_old_completed_payout_link_opens_the_saved_complete_review(self):
        client, _ = self._entry_client()
        draft = self.save()
        response = client.get(
            reverse(
                "workspace_loans:pawn_loan_record_completed_payout",
                args=[self.tenant.slug, draft.pk],
            )
        )
        self.assertRedirects(
            response,
            reverse(
                "workspace_loans:pawn_loan_update", args=[self.tenant.slug, draft.pk]
            )
            + "?review=1",
            fetch_redirect_response=False,
        )

    def test_repayment_default_is_current_even_when_entry_preference_says_completed(
        self,
    ):
        client, _ = self._entry_client()
        self.configure(
            license=self.series.license,
            series=self.series,
            default_entry_purpose="PAPER",
        )
        draft = self.save()
        args = self.draft_args(draft)
        _, review = preview_recorded_history(**args)
        loan, _ = admit_recorded_history(**args, review_token=review, confirmed=True)
        page = client.get(
            reverse("workspace_loans:pawn_loan_repay", args=[self.tenant.slug, loan.pk])
        )
        self.assertEqual(page.context["form"]["recording_purpose"].value(), "CURRENT")
        self.assertContains(page, "Record a payment already received")

    def test_borrower_date_principal_and_collateral_are_corrected_in_the_same_saved_draft(
        self,
    ):
        from datetime import timedelta
        from apps.tenant_apps.party.models import Party

        client, _ = self._entry_client()
        draft = self.save(photos=((1, self.photo()),))
        items = list(draft.collateral_items.order_by("pk").values_list("pk", flat=True))
        borrower = Party.objects.create(
            workspace=self.tenant, display_name="Correct borrower"
        )
        edit = reverse(
            "workspace_loans:pawn_loan_update", args=[self.tenant.slug, draft.pk]
        )
        page = client.get(edit + "?review=1")
        values = page.context["form"].data.copy()
        day = self.day + timedelta(days=1)
        values.update(
            action="preview",
            prepare_completed="1",
            preparation_revision=draft.recording_preparation["revision"],
            intent_token=page.context["intent_token"],
            borrower_id=str(borrower.pk),
            date=day.isoformat(),
            cash_paid="11500",
        )
        values["collateral-0-allocated_principal"] = "7500"
        values["collateral-0-description"] = "Corrected chain"
        values["exceptions"] = ""
        result = client.post(edit, values)
        self.assertEqual(result.status_code, 302)
        page = client.get(result.url)
        self.assertIsNotNone(page.context["review"], page.context["form"].errors)
        values = page.context["form"].data.copy()
        values.update(
            action="confirm",
            intent_token=page.context["intent_token"],
            review_token=page.context["review_token"],
            confirm_review="on",
        )
        self.assertEqual(client.post(edit, values).status_code, 302)
        draft.refresh_from_db()
        self.assertEqual(draft.borrower_id, borrower.pk)
        self.assertEqual(draft.principal_amount, 11500)
        self.assertEqual(draft.loan_date, day)
        self.assertEqual(
            list(draft.collateral_items.order_by("pk").values_list("pk", flat=True)),
            items,
        )
        self.assertEqual(
            draft.collateral_items.get(pk=items[0]).description, "Corrected chain"
        )
        self.assertEqual(
            draft.collateral_items.get(pk=items[1]).monthly_interest_rate, 4
        )
        self.assertEqual(
            m.PawnCollateralPhoto.objects.get(
                collateral_item__loan=draft
            ).collateral_item_id,
            items[0],
        )

    def test_incomplete_history_review_retains_the_saved_cutoff_on_a_later_day(self):
        from datetime import timedelta

        client, _ = self._entry_client()
        draft = self.save(dict(self.data, confirmed_history=False))
        with patch(
            "django.utils.timezone.localdate",
            return_value=self.today + timedelta(days=1),
        ):
            page = client.get(
                reverse(
                    "workspace_loans:pawn_loan_update",
                    args=[self.tenant.slug, draft.pk],
                )
                + "?review=1"
            )
        self.assertIsNotNone(page.context["review"], page.context["form"].errors)
        self.assertFalse(page.context["review"]["confirmed_complete"])
        self.assertEqual(
            page.context["review"]["complete_through"], self.today.isoformat()
        )

    def test_restricted_role_saves_previews_and_confirms_and_sql_cannot_escape_workspace(
        self,
    ):
        from uuid import uuid4
        from apps.orgs.models import Company

        foreign = Company.objects.create(
            name="Other fictional workspace",
            schema_name=uuid4().hex,
            owner=self.actor,
            creator=self.actor,
        )
        role = connection.ops.quote_name("preparation_test_" + uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
            cursor.execute(f"SET LOCAL ROLE {role}")
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
                self.assertEqual(cursor.fetchone(), (False, False))
            draft = self.save()
            with self.assertRaises(DatabaseError), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE loans_pawnloan SET workspace_id=%s WHERE id=%s",
                        [foreign.pk, draft.pk],
                    )
            args = self.draft_args(draft)
            _, review = preview_recorded_history(**args)
            loan, _ = admit_recorded_history(
                **args, review_token=review, confirmed=True
            )
            self.assertEqual(loan.state, "ACTIVE")
            self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class PreparationRecoveryTests(WorkspaceTestCase):
    setup_tenant = classmethod(RecordingPreparationTests.setup_tenant.__func__)
    make_snapshot = RecordingPreparationTests.make_snapshot
    prepare_history = RecordingPreparationTests.prepare_history
    row = RecordingPreparationTests.row
    save = RecordingPreparationTests.save

    @classmethod
    def get_test_schema_name(cls):
        return "preparation-native-recovery"

    def setUp(self):
        from apps.tenant_apps.loans.services import pawn_recovery

        # Exact recovery rehearses owner DDL. Take locks before fixture DML so
        # autovacuum cannot deadlock a later trigger-disable lock upgrade.
        with connection.cursor() as cursor:
            cursor.execute(
                "LOCK TABLE "
                + ", ".join(
                    connection.ops.quote_name(model._meta.db_table)
                    for model in pawn_recovery._models()
                )
                + " IN ACCESS EXCLUSIVE MODE"
            )
        fixtures.MultiItemPaperTests.setUp(self)
        self.data["recording_mode"] = "TRANSACTION_ENTRY"

    def test_exact_native_restore_retains_the_pending_agreement_and_all_guards(self):
        from apps.tenant_apps.loans.services import pawn_recovery

        draft = self.save()
        original = deepcopy(draft.recording_preparation)
        content = pawn_recovery.export_archive(workspace=self.tenant, actor=self.actor)
        digest = hashlib.sha256(content).hexdigest()
        recovery_fixtures.PawnRecoveryTests.empty(self)
        args = dict(
            workspace=self.tenant,
            actor=self.actor,
            content=content,
            expected_sha256=digest,
        )
        self.assertFalse(pawn_recovery.restore_archive(**args)["committed"])
        self.assertTrue(pawn_recovery.restore_archive(**args, commit=True)["committed"])
        draft.refresh_from_db()
        self.assertEqual(draft.recording_preparation, original)
        self.assertEqual(draft.state, "DRAFT")
        self.assertIsNone(draft.loan_number)
        self.assertFalse(draft.loan_events.exists())
        with self.assertRaises(DatabaseError), transaction.atomic():
            m.PawnLoan.objects.filter(pk=draft.pk).update(state="ACTIVE")
