from apps.tenancy.testing import workspace_role_permissions
import hashlib
import shutil
import tempfile
import uuid
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import fitz
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.staticfiles.storage import StaticFilesStorage, staticfiles_storage
from django.db import DatabaseError, connection, transaction
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from apps.tenancy.testing import WorkspaceTestCase, start_workspace_trial

from apps.orgs.models import Membership, Role
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanOperationalNotice,
    LoanSeries,
    PawnCollateralItem,
    PawnCollateralLabelIssue,
    PawnCollateralPhoto,
    PawnCollateralStorageMovement,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationResolution,
    PawnLoan,
    PawnStorageLocation,
)
from apps.tenant_apps.loans.services import (
    PawnCollateralMediaError,
    PawnLifecycleError,
    append_collateral_photo,
    approve_pawn_loan,
    create_storage_location,
    place_or_transfer_collateral,
    remove_collateral_from_storage,
    PawnStorageError,
    PawnPhysicalVerificationBlockerError,
    PawnPhysicalVerificationError,
    assert_physical_verification_clear,
    complete_physical_verification,
    record_physical_verification_observation,
    resolve_physical_verification_discrepancy,
    start_physical_verification,
)
from apps.tenant_apps.notify_v2.models import NotificationJob
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.tests.factories import ensure_test_product_version

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="rokkad-collateral-media-")


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    DEBUG=True,
    MEDIA_ROOT=TEST_MEDIA_ROOT,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class PawnCollateralMediaTests(WorkspaceTestCase):
    test_schema_name = f"loans_media_{uuid.uuid4().hex[:8]}"
    test_domain = f"loans-media-{uuid.uuid4().hex[:8]}.test.com"

    @classmethod
    def get_test_schema_name(cls):
        return cls.test_schema_name

    @classmethod
    def get_test_tenant_domain(cls):
        return cls.test_domain

    @classmethod
    def setup_tenant(cls, tenant):
        owner, _ = get_user_model().objects.get_or_create(
            username="loans-media-owner",
            defaults={"email": "loans-media-owner@example.com"},
        )
        tenant.name = f"Loans Media {uuid.uuid4().hex[:8]}"
        tenant.owner = owner
        tenant.creator = owner

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    @classmethod
    def setUpClass(cls):
        # WorkspaceTestCase enters the workspace after Django's setUpTestData.
        super().setUpClass()
        owner = cls.tenant.owner
        start_workspace_trial(cls.tenant)
        role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.get_or_create(
            user=owner,
            company=cls.tenant,
            defaults={"role": role},
        )
        loan, item = create_count_stock(cls.tenant)
        cls.loan_pk = loan.pk
        cls.item_pk = item.pk

    def setUp(self):
        super().setUp()
        # The process-level lazy storage may have been initialized by the
        # production manifest backend before this class override took effect.
        staticfiles_storage._wrapped = StaticFilesStorage()
        self.owner = self.tenant.owner
        self.loan = PawnLoan.objects.get(pk=self.loan_pk)
        self.item = PawnCollateralItem.objects.get(pk=self.item_pk)
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)

    @staticmethod
    def photo(name="ring.jpg"):
        return SimpleUploadedFile(
            name,
            b"\xff\xd8\xff\xe0" + b"collateral-evidence",
            content_type="image/jpeg",
        )

    def test_approval_requires_photo_and_freezes_photo_hash(self):
        from apps.tenant_apps.loans.services.origination_settings import (
            set_collateral_photo_requirement,
        )

        set_collateral_photo_requirement(
            workspace=self.tenant, required=True, actor=self.owner
        )
        with self.assertRaisesRegex(
            PawnLifecycleError, "requires at least one photograph"
        ):
            approve_pawn_loan(self.loan.pk, actor=self.owner)

        photo = append_collateral_photo(
            self.item.pk,
            upload=self.photo(),
            actor=self.owner,
        )
        snapshot = approve_pawn_loan(self.loan.pk, actor=self.owner)

        evidence = snapshot.payload["collateral"][0]["photo_evidence"][0]
        self.assertEqual(evidence["photo_id"], photo.pk)
        self.assertEqual(evidence["sha256"], photo.sha256)
        with self.assertRaises(ValidationError):
            photo.save()
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnCollateralPhoto.objects.filter(pk=photo.pk).update(
                original_filename="changed.jpg"
            )
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnCollateralItem.objects.filter(pk=self.item.pk).update(
                public_id=uuid.uuid4()
            )

    def test_draft_photo_delete_is_post_only_and_blocks_approval_until_replaced(self):
        from apps.tenant_apps.loans.services.origination_settings import (
            set_collateral_photo_requirement,
        )

        set_collateral_photo_requirement(
            workspace=self.tenant, required=True, actor=self.owner
        )
        photo = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        storage, name = photo.file.storage, photo.file.name
        url = reverse(
            "loans:pawn_collateral_photo_delete",
            args=[self.loan.pk, self.item.pk, photo.pk],
        )
        self.assertContains(
            self.client.get(reverse("loans:pawn_loan_detail", args=[self.loan.pk])),
            "Delete photo",
        )
        self.assertEqual(self.client.get(url).status_code, 405)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(PawnCollateralPhoto.objects.filter(pk=photo.pk).exists())
        self.assertTrue(storage.exists(name))
        self.assertTrue(
            self.loan.change_log.filter(
                metadata__file_retained_for_review=True
            ).exists()
        )
        self.assertTrue(
            self.loan.change_log.filter(
                metadata__action="collateral_photo_deleted"
            ).exists()
        )
        with self.assertRaisesRegex(
            PawnLifecycleError, "requires at least one photograph"
        ):
            approve_pawn_loan(self.loan.pk, actor=self.owner)
        append_collateral_photo(
            self.item.pk, upload=self.photo("replacement.jpg"), actor=self.owner
        )
        approve_pawn_loan(self.loan.pk, actor=self.owner)

    def test_removing_collateral_rows_retains_stored_media_after_commit(self):
        from apps.tenant_apps.loans.services.pawn_drafts import _delete_draft_collateral

        photo = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        storage, name, item_id = photo.file.storage, photo.file.name, self.item.pk
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            _delete_draft_collateral(self.item)
        self.assertFalse(PawnCollateralItem.objects.filter(pk=item_id).exists())
        self.assertFalse(PawnCollateralPhoto.objects.filter(pk=photo.pk).exists())
        self.assertTrue(storage.exists(name))

    def test_optional_default_allows_approval_and_freezes_rule(self):
        from apps.tenant_apps.loans.services.origination_settings import (
            set_collateral_photo_requirement,
        )

        url = reverse("loans:pawn_loan_detail", args=[self.loan.pk])
        self.assertNotContains(self.client.get(url), "Required before approval.")
        set_collateral_photo_requirement(
            workspace=self.tenant, required=True, actor=self.owner
        )
        self.assertContains(self.client.get(url), "Required before approval.")
        set_collateral_photo_requirement(
            workspace=self.tenant, required=False, actor=self.owner
        )
        snapshot = approve_pawn_loan(self.loan.pk, actor=self.owner)
        self.assertEqual(
            snapshot.payload["collateral_photo_policy"], {"required": False}
        )
        self.assertEqual(snapshot.payload["collateral"][0]["photo_evidence"], [])
        set_collateral_photo_requirement(
            workspace=self.tenant, required=True, actor=self.owner
        )
        snapshot.refresh_from_db()
        self.assertEqual(
            snapshot.payload["collateral_photo_policy"], {"required": False}
        )

    def test_photo_delete_preserves_approved_evidence_and_rejects_wrong_item(self):
        from apps.tenant_apps.loans.services.collateral_media import (
            delete_draft_collateral_photo,
        )

        photo = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        wrong = reverse(
            "loans:pawn_collateral_photo_delete",
            args=[self.loan.pk, self.item.pk + 999999, photo.pk],
        )
        self.assertEqual(self.client.post(wrong).status_code, 404)
        approve_pawn_loan(self.loan.pk, actor=self.owner)
        with self.assertRaisesRegex(PawnCollateralMediaError, "only be deleted"):
            delete_draft_collateral_photo(self.item.pk, photo.pk, actor=self.owner)
        self.assertNotContains(
            self.client.get(reverse("loans:pawn_loan_detail", args=[self.loan.pk])),
            "Delete photo",
        )
        url = reverse(
            "loans:pawn_collateral_photo_delete",
            args=[self.loan.pk, self.item.pk, photo.pk],
        )
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertTrue(PawnCollateralPhoto.objects.filter(pk=photo.pk).exists())
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnCollateralPhoto.objects.filter(pk=photo.pk).delete()

    def test_photo_delete_rollback_preserves_record_and_file(self):
        from apps.tenant_apps.loans.services.collateral_media import (
            delete_draft_collateral_photo,
        )

        photo = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(RuntimeError), transaction.atomic():
                delete_draft_collateral_photo(self.item.pk, photo.pk, actor=self.owner)
                raise RuntimeError("rollback")
        self.assertTrue(PawnCollateralPhoto.objects.filter(pk=photo.pk).exists())
        self.assertTrue(photo.file.storage.exists(photo.file.name))

    def test_photo_delete_keeps_shared_renewal_file(self):
        from apps.tenant_apps.loans.services.collateral_media import (
            delete_draft_collateral_photo,
            inherit_collateral_photos,
        )

        source = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        copy = inherit_collateral_photos(self.item, self.item, actor=self.owner)[0]
        with self.assertRaisesRegex(PawnCollateralMediaError, "renewal evidence"):
            delete_draft_collateral_photo(self.item.pk, source.pk, actor=self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            delete_draft_collateral_photo(self.item.pk, copy.pk, actor=self.owner)
        self.assertTrue(source.file.storage.exists(source.file.name))
        self.assertTrue(PawnCollateralPhoto.objects.filter(pk=source.pk).exists())

    def test_removing_draft_item_preserves_inherited_file(self):
        from apps.tenant_apps.loans.services.collateral_media import (
            inherit_collateral_photos,
        )
        from apps.tenant_apps.loans.services.pawn_drafts import _delete_draft_collateral

        source = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        other = PawnCollateralItem.objects.create(
            loan=self.loan,
            description="Inherited ring",
            metal="GOLD",
            gross_weight=2,
            net_weight=2,
            purity_percentage=90,
        )
        inherit_collateral_photos(self.item, other, actor=self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            _delete_draft_collateral(other)
        self.assertTrue(source.file.storage.exists(source.file.name))
        self.assertTrue(PawnCollateralPhoto.objects.filter(pk=source.pk).exists())

    def test_viewer_cannot_mutate_draft_or_append_photo(self):
        viewer = get_user_model().objects.create_user(username="draft-read-only")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        detail = self.client.get(reverse("loans:pawn_loan_detail", args=[self.loan.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, "Append photograph")
        for action in ("pawn_loan_cancel", "pawn_loan_reopen", "pawn_loan_split"):
            with self.subTest(action=action):
                url = reverse("loans:" + action, args=[self.loan.pk])
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(
                    self.client.post(url, {"reason": "Forged mutation"}).status_code,
                    403,
                )
        url = reverse(
            "loans:pawn_collateral_photo_add", args=[self.loan.pk, self.item.pk]
        )
        self.assertEqual(
            self.client.post(url, {"photograph": self.photo()}).status_code, 403
        )
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.state, "DRAFT")
        self.assertFalse(self.item.photos.exists())
        self.assertFalse(self.loan.change_log.exists())

    def test_edit_permission_without_create_cannot_split_draft(self):
        from django.contrib.auth.models import Permission

        editor = get_user_model().objects.create_user(username="draft-editor-only")
        role = Role.objects.create(name="Draft editor only")
        from django.contrib.contenttypes.models import ContentType

        content_type = ContentType.objects.get_for_model(self.tenant)
        for code in ("data_view", "data_edit"):
            permission, _ = Permission.objects.get_or_create(
                content_type=content_type, codename=code, defaults={"name": code}
            )
            workspace_role_permissions(role, self.tenant).add(permission)
        Membership.objects.create(user=editor, company=self.tenant, role=role)
        self.client.force_login(editor)
        url = reverse(
            "loans:pawn_collateral_photo_add", args=[self.loan.pk, self.item.pk]
        )
        self.assertEqual(
            self.client.post(url, {"photograph": self.photo()}).status_code, 302
        )
        self.assertTrue(self.item.photos.exists())
        split_url = reverse("loans:pawn_loan_split", args=[self.loan.pk])
        self.assertEqual(self.client.post(split_url).status_code, 403)

    def test_photo_delete_requires_edit_permission(self):
        photo = append_collateral_photo(
            self.item.pk, upload=self.photo(), actor=self.owner
        )
        viewer = get_user_model().objects.create_user(username="photo-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        url = reverse(
            "loans:pawn_collateral_photo_delete",
            args=[self.loan.pk, self.item.pk, photo.pk],
        )
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(PawnCollateralPhoto.objects.filter(pk=photo.pk).exists())

    def test_invalid_photo_is_rejected_without_evidence(self):
        with self.assertRaisesRegex(PawnCollateralMediaError, "valid JPEG or PNG"):
            append_collateral_photo(
                self.item.pk,
                upload=SimpleUploadedFile(
                    "fake.jpg", b"not-an-image", content_type="image/jpeg"
                ),
                actor=self.owner,
            )
        self.assertFalse(PawnCollateralPhoto.objects.exists())

    def test_label_contains_identity_and_scan_opens_owning_loan(self):
        response = self.client.get(
            reverse(
                "loans:pawn_collateral_label_pdf",
                args=[self.loan.pk, self.item.pk],
            ),
            {"action": "PRINT"},
        )
        self.assertEqual(response.status_code, 200)
        text = "".join(
            page.get_text()
            for page in fitz.open(stream=response.content, filetype="pdf")
        )
        self.assertIn(self.loan.loan_number, text)
        self.assertIn(
            f"CI-{str(self.item.public_id).replace('-', '')[:12].upper()}", text
        )
        self.assertIn("Gold ring", text)
        self.assertIn("Media Borrower", text)
        self.assertIn("Weight: 2.0000 g", text)
        issue = PawnCollateralLabelIssue.objects.get()
        self.assertEqual(issue.action, "PRINT")
        self.assertTrue(
            issue.qr_target.endswith(
                reverse(
                    "workspace_loans:pawn_collateral_scan",
                    kwargs={
                        "workspace_slug": self.tenant.slug,
                        "public_id": self.item.public_id,
                    },
                )
            )
        )
        self.assertEqual(
            issue.payload_sha256,
            hashlib.sha256(response.content).hexdigest(),
        )

        scan = self.client.get(
            reverse(
                "workspace_loans:pawn_collateral_scan",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "public_id": self.item.public_id,
                },
            )
        )
        self.assertRedirects(
            scan,
            f"{reverse('workspace_slug_loan_detail', kwargs={'workspace_slug': self.tenant.slug, 'pk': self.loan.pk})}#collateral-{self.item.public_id}",
            fetch_redirect_response=False,
        )

    def test_combined_label_keeps_all_items_quantities_and_separate_metal_totals(self):
        from apps.tenant_apps.loans.services.loan_collateral_label import (
            render_loan_collateral_label,
        )

        second = PawnCollateralItem.objects.create(
            loan=self.loan,
            description="Silver anklets",
            metal="SILVER",
            quantity=2,
            gross_weight=21,
            net_weight=20,
            purity_percentage=80,
        )
        url = reverse("loans:loan_collateral_label", args=[self.loan.pk])
        with patch(
            "apps.tenant_apps.loans.web.loan_collateral_label.render_loan_collateral_label",
            wraps=render_loan_collateral_label,
        ) as render_label:
            response = self.client.get(url, {"action": "PRINT"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        with fitz.open(stream=response.content, filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 1)
            self.assertAlmostEqual(pdf[0].rect.width, 100 * 72 / 25.4, places=3)
            self.assertAlmostEqual(pdf[0].rect.height, 60 * 72 / 25.4, places=3)
            text = pdf[0].get_text()
        for expected in (
            "PL-M-1",
            "Media Borrower",
            "Gold ring",
            "qty not recorded",
            "Silver anklets",
            "qty 2",
            "Gold: 2.0000 g",
            "Silver: 20.0000 g",
            "2 entries",
        ):
            self.assertIn(expected, text)
        issues = list(PawnCollateralLabelIssue.objects.order_by("collateral_item_id"))
        self.assertEqual(
            [issue.collateral_item_id for issue in issues], [self.item.pk, second.pk]
        )
        for issue in issues:
            self.assertEqual(issue.action, "PRINT")
            self.assertEqual(
                issue.payload_sha256, hashlib.sha256(response.content).hexdigest()
            )
            self.assertEqual(
                issue.qr_target, render_label.call_args.kwargs["qr_target"]
            )
            self.assertTrue(
                issue.qr_target.endswith(
                    reverse(
                        "workspace_loans:pawn_loan_detail",
                        kwargs={"workspace_slug": self.tenant.slug, "pk": self.loan.pk},
                    )
                    + "#collateral-gallery"
                )
            )
        self.assertFalse(self.loan.loan_events.exists())

    def test_combined_label_rejects_overflow_and_bad_action_without_partial_audit(self):
        for number in range(20):
            PawnCollateralItem.objects.create(
                loan=self.loan,
                description="Full description " * 12,
                metal="GOLD",
                gross_weight=2,
                net_weight=1,
                purity_percentage=90,
            )
        url = reverse("loans:loan_collateral_label", args=[self.loan.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 409)
        self.assertContains(response, "no text has been omitted", status_code=409)
        self.assertFalse(PawnCollateralLabelIssue.objects.exists())
        response = self.client.get(url, {"action": "INVALID"})
        self.assertEqual(response.status_code, 409)
        self.assertFalse(PawnCollateralLabelIssue.objects.exists())

    def test_combined_label_rejects_missing_scope_and_mixed_loan_items(self):
        from apps.tenant_apps.loans.services.loan_collateral_label import (
            render_loan_collateral_label,
            loan_collateral_label_pdf,
        )

        with (
            patch(
                "apps.tenant_apps.loans.services.loan_collateral_label.current_tenant_workspace_id",
                return_value=None,
            ),
            self.assertRaises(PawnCollateralMediaError),
        ):
            render_loan_collateral_label(
                self.loan.pk,
                qr_target="https://example.test/",
                action="PRINT",
                actor=self.owner,
            )
        with (
            patch(
                "apps.tenant_apps.loans.services.loan_collateral_label.current_tenant_workspace_id",
                return_value=self.tenant.pk + 1000000,
            ),
            self.assertRaises(PawnCollateralMediaError),
        ):
            render_loan_collateral_label(
                self.loan.pk,
                qr_target="https://example.test/",
                action="PRINT",
                actor=self.owner,
            )
        from django.core.exceptions import PermissionDenied

        outsider = get_user_model().objects.create_user(username="label-outsider")
        with self.assertRaises(PermissionDenied):
            render_loan_collateral_label(
                self.loan.pk,
                qr_target="https://example.test/",
                action="PRINT",
                actor=outsider,
            )
        with self.assertRaisesRegex(PawnCollateralMediaError, "no collateral"):
            loan_collateral_label_pdf(self.loan, [], "https://example.test/")
        self.item.loan_id = self.loan.pk + 1000
        with self.assertRaisesRegex(PawnCollateralMediaError, "Every label item"):
            loan_collateral_label_pdf(self.loan, [self.item], "https://example.test/")
        self.assertFalse(PawnCollateralLabelIssue.objects.exists())

    def test_workspace_count_preserves_unticketed_cancelled_collateral(self):
        from apps.tenant_apps.loans.models import PawnPhysicalVerificationSession

        cancelled = PawnLoan.objects.create(
            workspace=self.tenant,
            license=self.loan.license,
            series=self.loan.series,
            product_version=self.loan.product_version,
            borrower=self.loan.borrower,
            principal_amount=self.loan.principal_amount,
            monthly_interest_rate=self.loan.monthly_interest_rate,
            loan_date=self.loan.loan_date,
            tenure_months=self.loan.tenure_months,
            state="CANCELLED",
            loan_number=None,
        )
        item = PawnCollateralItem.objects.create(
            loan=cancelled,
            description="Chain",
            metal="GOLD",
            gross_weight=3,
            net_weight=2,
            purity_percentage=90,
        )
        listing = reverse(
            "workspace_loans:pawn_physical_verification_list", args=[self.tenant.slug]
        )
        started = self.client.post(listing, {"begin": "1"})
        self.assertEqual(started.status_code, 302)
        session = PawnPhysicalVerificationSession.objects.get()
        self.assertEqual(session.expectations.count(), 2)
        row = session.expectations.get(collateral_item=item)
        self.assertEqual(row.loan_number_snapshot, "")
        self.assertContains(self.client.get(listing, {"stock": "all"}), "No ticket")
        detail = self.client.get(started.url)
        self.assertContains(detail, "No ticket")
        self.assertContains(detail, self.loan.loan_number)
        self.assertEqual(detail.context["packet_counts"]["pending"], 2)
        self.assertEqual(
            self.client.post(started.url, {"scan": self.loan.loan_number}).status_code,
            302,
        )
        self.assertFalse(session.observations.filter(collateral_item=item).exists())
        self.assertEqual(
            self.client.post(
                started.url,
                {
                    "collateral_item": item.pk,
                    "classification": "FOUND",
                },
            ).status_code,
            302,
        )
        cancelled.refresh_from_db()
        self.assertIsNone(cancelled.loan_number)
        self.assertEqual(cancelled.state, "CANCELLED")
        self.assertEqual(session.observations.count(), 2)

    def test_shared_count_permissions_and_progress(self):
        from apps.tenant_apps.loans.models import PawnPhysicalVerificationSession

        member = create_counter(self.tenant)
        listing = reverse(
            "workspace_loans:pawn_physical_verification_list", args=[self.tenant.slug]
        )
        private = self.client.post(listing, {"begin": "1"}).url
        shared = self.client.post(listing, {"begin": "1", "counters": [member.pk]}).url
        session = PawnPhysicalVerificationSession.objects.latest("pk")
        self.assertContains(self.client.get(shared), "Share this link")
        complete_url = reverse(
            "workspace_loans:pawn_physical_verification_complete",
            args=[self.tenant.slug, session.pk],
        )
        outsider = create_counter(self.tenant, "unassigned")
        self.client.force_login(outsider.user)
        self.assertEqual(self.client.get(shared).status_code, 403)
        with self.assertRaises(PawnPhysicalVerificationError):
            record_physical_verification_observation(
                session.pk,
                actor=outsider.user,
                collateral_item_id=self.item.pk,
                classification="FOUND",
            )
        with self.assertRaises(PawnPhysicalVerificationError):
            start_physical_verification(actor=self.owner, counter_ids=[-1])
        self.client.force_login(member.user)
        self.assertEqual(self.client.get(private).status_code, 403)
        missing = reverse(
            "workspace_loans:pawn_physical_verification_detail",
            args=[self.tenant.slug, session.pk + 10000],
        )
        self.assertEqual(self.client.get(missing).status_code, 403)
        self.assertEqual(self.client.post(listing, {"begin": "1"}).status_code, 403)
        self.assertNotContains(self.client.get(shared), "Complete and freeze")
        self.assertEqual(
            self.client.get(shared, {"progress": "1"}).json()["pending"], 1
        )
        scan = {"scan": self.loan.loan_number}
        self.assertEqual(self.client.post(shared, scan).status_code, 302)
        self.assertEqual(session.observations.get().recorded_by, member.user)
        self.assertContains(self.client.post(shared, scan), "Already checked")
        self.assertEqual(self.client.post(complete_url).status_code, 403)
        self.assertEqual(
            self.client.get(shared, {"progress": "1"}).json()["contributions"],
            [{"recorded_by__username": member.user.username, "articles": 1}],
        )
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnPhysicalVerificationSession.objects.filter(pk=session.pk).update(
                status="COMPLETED",
                completed_by=self.owner,
                completed_at=timezone.now(),
                counter_membership_ids=[outsider.pk],
                signed_report="attempted change during completion",
            )
        with self.assertRaises(PawnPhysicalVerificationError):
            complete_physical_verification(session.pk, actor=member.user)
        member.role = Role.objects.create(name="No count access")
        member.save()
        self.assertEqual(self.client.get(shared, {"progress": "1"}).status_code, 403)
        self.assertEqual(self.client.post(shared, scan).status_code, 403)
        member.delete()
        # Workspace middleware redirects former members before the view runs.
        self.assertEqual(self.client.get(shared, {"progress": "1"}).status_code, 302)
        with self.assertRaises(PawnPhysicalVerificationError):
            record_physical_verification_observation(
                session.pk,
                actor=member.user,
                collateral_item_id=self.item.pk,
                classification="FOUND",
            )
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.get(shared, {"progress": "1"}).json()["pending"], 0
        )
        complete_physical_verification(session.pk, actor=self.owner)

    def test_shared_count_article_scope_and_completion(self):
        member = create_counter(self.tenant)
        session = start_physical_verification(actor=self.owner, counter_ids=[member.pk])
        new_item = PawnCollateralItem.objects.create(
            loan=self.loan,
            description="Late arrival",
            metal="GOLD",
            gross_weight=3,
            net_weight=2,
            purity_percentage=90,
        )
        url = reverse(
            "workspace_loans:pawn_physical_verification_detail",
            args=[self.tenant.slug, session.pk],
        )
        self.client.force_login(member.user)
        self.assertNotContains(
            self.client.get(url, {"ticket": self.loan.loan_number}), "Late arrival"
        )
        with self.assertRaisesMessage(
            PawnPhysicalVerificationError, "unexpected stock"
        ):
            record_physical_verification_observation(
                session.pk,
                actor=member.user,
                collateral_item_id=new_item.pk,
                classification="UNEXPECTED",
            )
        self.assertEqual(
            self.client.post(
                url, {"collateral_item": self.item.pk, "classification": "FOUND"}
            ).status_code,
            302,
        )
        complete_physical_verification(session.pk, actor=self.owner)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(
            self.client.post(url, {"scan": self.loan.loan_number}).status_code, 403
        )

    def test_blind_zones_and_owner_reveal(self):
        from apps.tenant_apps.loans.models import PawnPhysicalVerificationSession
        from apps.tenant_apps.loans.services.physical_verification import (
            count_action,
            observe_packet,
        )

        east = create_counter(self.tenant, "east")
        west = create_counter(self.tenant, "west")
        branch = self._location("BRANCH", "AREAS", None)
        vault = self._location("VAULT", "VA", branch)
        cabinet = self._location("CABINET", "CA", vault)
        box = self._location("BOX", "EA", cabinet)
        other = self._location("BOX", "WE", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=box.pk, reason="", actor=self.owner
        )
        with self.assertRaisesMessage(PawnPhysicalVerificationError, "overlap"):
            start_physical_verification(
                actor=self.owner,
                counter_ids=[east.pk, west.pk],
                zones={east.pk: vault.pk, west.pk: box.pk},
            )
        listing = reverse(
            "workspace_loans:pawn_physical_verification_list", args=[self.tenant.slug]
        )
        started = self.client.post(
            listing,
            {
                "begin": "1",
                "counters": [east.pk, west.pk],
                "blind": "on",
                f"zone_{east.pk}": box.pk,
                f"zone_{west.pk}": other.pk,
            },
        )
        self.assertEqual(started.status_code, 302)
        session = PawnPhysicalVerificationSession.objects.latest("pk")
        url = started.url
        self.client.force_login(west.user)
        self.assertNotContains(
            self.client.get(url, {"item": self.item.pk}), self.loan.loan_number
        )
        with self.assertRaisesMessage(
            PawnPhysicalVerificationError, "Outside your area"
        ):
            observe_packet(
                session.pk,
                actor=west.user,
                item_id=self.item.pk,
                classification="PRESENT",
                observed_location_id=box.pk,
            )
        self.client.force_login(east.user)
        self.assertEqual(
            self.client.get(url, {"progress": "1"}).json(), {"status": "BLIND"}
        )
        blind = self.client.get(url, {"ticket": self.loan.loan_number})
        self.assertContains(blind, "Blind packet count")
        probe = self.client.get(
            url, {"lookup": self.loan.loan_number}, HTTP_HX_TARGET="packet-list"
        )
        self.assertNotContains(probe, self.item.description)
        self.assertNotContains(probe, 'id="packet-list"')
        self.assertNotContains(blind, self.item.description)
        with self.assertRaises(PawnPhysicalVerificationError):
            count_action(session.pk, actor=east.user, action="reveal")
        with self.assertRaises(PawnPhysicalVerificationError):
            record_physical_verification_observation(
                session.pk,
                actor=east.user,
                collateral_item_id=self.item.pk,
                classification="FOUND",
            )
        self.assertEqual(
            self.client.post(
                url, {"scan": self.loan.loan_number, "actual_location": other.pk}
            ).status_code,
            302,
        )
        self.assertEqual(session.observations.get().classification, "MISPLACED")
        with self.assertRaisesMessage(PawnPhysicalVerificationError, "End blind"):
            complete_physical_verification(session.pk, actor=self.owner)
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.post(url, {"count_action": "reveal"}).status_code, 302
        )
        self.client.force_login(west.user)
        self.assertNotContains(self.client.get(url), self.item.description)
        self.assertEqual(
            self.client.get(url, {"progress": "1"}).json()["contributions"], []
        )
        self.client.force_login(east.user)
        self.assertContains(self.client.get(url), self.item.description)
        obs = session.observations.get()
        count_action(
            session.pk,
            actor=self.owner,
            action="assign",
            reviewer=west.user_id,
            observation_id=obs.pk,
        )
        self.client.force_login(west.user)
        task = self.client.get(url)
        self.assertContains(task, "Independent recount")
        self.assertEqual(task.context["detail"].expected_count, 0)
        self.assertEqual(task.context["detail"].observation_page.paginator.count, 0)
        with self.assertRaisesMessage(
            PawnPhysicalVerificationError, "Outside your area"
        ):
            record_physical_verification_observation(
                session.pk,
                actor=west.user,
                collateral_item_id=self.item.pk,
                classification="FOUND",
            )
        count_action(
            session.pk,
            actor=west.user,
            action="recount",
            observation_id=obs.pk,
            result="PRESENT",
            location_id=other.pk,
            notes="Checked the other box",
        )
        self.assertNotContains(self.client.get(url), self.item.description)
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnPhysicalVerificationSession.objects.filter(pk=session.pk).update(
                count_events=[]
            )

    def test_recount_exception_only_when_no_independent_reviewer_remains(self):
        from apps.tenant_apps.loans.services.physical_verification import count_action

        member = create_counter(self.tenant)
        session = start_physical_verification(actor=self.owner, counter_ids=[member.pk])
        obs = record_physical_verification_observation(
            session.pk,
            actor=self.owner,
            collateral_item_id=self.item.pk,
            classification="MISSING",
        )
        count_action(
            session.pk,
            actor=self.owner,
            action="assign",
            reviewer=member.user_id,
            observation_id=obs.pk,
        )
        with self.assertRaises(PawnPhysicalVerificationError):
            count_action(
                session.pk,
                actor=self.owner,
                action="waive",
                observation_id=obs.pk,
                notes="Skip",
            )
        member.delete()
        count_action(
            session.pk,
            actor=self.owner,
            action="waive",
            observation_id=obs.pk,
            notes="Sole counter left",
        )
        completed = complete_physical_verification(session.pk, actor=self.owner)
        self.assertEqual(completed.recounts[obs.pk]["kind"], "waive")
        with self.assertRaises(PawnPhysicalVerificationBlockerError):
            assert_physical_verification_clear([self.item.pk], operation="Release")

    def test_independent_recount_and_signed_completion(self):
        from django.core.signing import BadSignature
        from apps.tenant_apps.loans.services.physical_verification import count_action
        from apps.tenant_apps.loans.services.verification_report import verified_count

        first = create_counter(self.tenant, "first")
        second = create_counter(self.tenant, "second")
        session = start_physical_verification(
            actor=self.owner, counter_ids=[first.pk, second.pk]
        )
        url = reverse(
            "workspace_loans:pawn_physical_verification_detail",
            args=[self.tenant.slug, session.pk],
        )
        obs = record_physical_verification_observation(
            session.pk,
            actor=first.user,
            collateral_item_id=self.item.pk,
            classification="MISSING",
        )
        with self.assertRaises(PawnPhysicalVerificationError):
            count_action(
                session.pk,
                actor=self.owner,
                action="assign",
                observation_id=obs.pk,
                reviewer=first.user_id,
            )
        self.assertContains(self.client.get(url), "Assign recount")
        self.client.post(
            url,
            {
                "count_action": "assign",
                "observation": obs.pk,
                "reviewer": second.user_id,
            },
        )
        with self.assertRaisesMessage(PawnPhysicalVerificationError, "recounts"):
            complete_physical_verification(session.pk, actor=self.owner)
        with self.assertRaises(PawnPhysicalVerificationError):
            count_action(
                session.pk,
                actor=first.user,
                action="recount",
                observation_id=obs.pk,
                result="PRESENT",
                notes="Wrong actor",
            )
        self.client.force_login(second.user)
        self.assertContains(self.client.get(url), "Independent recount")
        self.assertEqual(self.client.get(url, {"report": "print"}).status_code, 403)
        self.client.post(
            url,
            {
                "count_action": "recount",
                "observation": obs.pk,
                "result": "PRESENT",
                "notes": "Located under tray",
            },
        )
        with self.assertRaises(PawnPhysicalVerificationError):
            count_action(
                session.pk,
                actor=second.user,
                action="recount",
                observation_id=obs.pk,
                result="ABSENT",
                notes="Changed",
            )
        completed = complete_physical_verification(session.pk, actor=self.owner)
        obs.refresh_from_db()
        self.assertEqual(obs.classification, "MISSING")
        with self.assertRaises(PawnPhysicalVerificationBlockerError):
            assert_physical_verification_clear([self.item.pk], operation="Release")
        self.assertEqual(verified_count(completed)["contributions"], {"first": 1})
        self.assertEqual(self.client.get(url, {"report": "download"}).status_code, 403)
        self.client.force_login(self.owner)
        report = self.client.get(url, {"report": "print"})
        from hashlib import sha256

        self.assertContains(report, "Application signature verified")
        self.assertContains(
            report, sha256(completed.signed_report.encode("ascii")).hexdigest()
        )
        self.assertContains(report, "Located under tray")
        self.assertEqual(
            self.client.get(url, {"report": "download"}).content.decode(),
            completed.signed_report,
        )
        completed.signed_report += "modified"
        with self.assertRaises(BadSignature):
            verified_count(completed)

    def test_packet_count_placement_and_unassigned_workspace(self):
        from django.templatetags.static import static

        from apps.tenant_apps.loans.models import PawnPhysicalVerificationSession
        from apps.tenant_apps.loans.services.storage_operations import packet_token

        other = PawnCollateralItem.objects.create(
            loan=self.loan,
            description="Chain",
            metal="GOLD",
            gross_weight=3,
            net_weight=2,
            purity_percentage=90,
        )
        listing = reverse(
            "workspace_loans:pawn_physical_verification_list", args=[self.tenant.slug]
        )
        storage = reverse("workspace_loans:vault_packets", args=[self.tenant.slug])
        for url, order in ((listing, "oldest"), (storage, "location")):
            with self.subTest(order=order):
                ordered = self.client.get(url, {"sort": order})
                self.assertContains(ordered, 'id="list-sort" name="sort"', count=1)
                self.assertContains(ordered, f'value="{order}" selected')
                self.assertContains(ordered, 'class="list-reset ', count=1)
        self.assertNotContains(
            self.client.get(listing), "Place or move selected packets"
        )
        response = self.client.get(storage)
        self.assertNotContains(response, "Freeze scope and start")
        self.assertContains(response, "Vault &amp; Storage")
        guide = static("guides/rokkad-vault-count.pdf")
        self.assertContains(response, f'href="{guide}"')
        self.assertFalse(PawnPhysicalVerificationSession.objects.exists())
        self.assertEqual(response.context["stock_totals"]["held"], 1)
        self.assertEqual(response.context["stock_totals"]["unplaced"], 1)
        token = response.context["stock_page"][0].token
        started = self.client.post(listing, {"begin": "1"})
        self.assertEqual(started.status_code, 302)
        session = PawnPhysicalVerificationSession.objects.get()
        self.assertEqual(session.scope_label, "Whole workspace")
        self.assertEqual(session.expectations.count(), 2)
        detail = self.client.get(started.url)
        self.assertContains(detail, "Packet reconciliation")
        self.assertContains(self.client.get(listing), "Resume count")
        lookup = self.client.get(
            started.url,
            {"lookup": self.loan.loan_number[-2:]},
            HTTP_HX_TARGET="packet-list",
        )
        self.assertEqual(lookup.context["packets"].paginator.count, 1)
        self.assertContains(lookup, "2 articles")
        self.assertContains(lookup, "Report issue")
        self.assertNotContains(lookup, "Review and sign")
        self.assertContains(detail, f'href="{guide}"')
        self.assertFalse(session.observations.exists())
        scan = {"scan": self.loan.loan_number}
        self.assertEqual(self.client.post(started.url, scan).status_code, 302)
        self.assertEqual(session.observations.filter(sealed_packet=1).count(), 2)
        self.assertEqual(
            self.client.get(started.url).context["packet_counts"]["verified"], 1
        )
        self.assertContains(self.client.post(started.url, scan), "Already checked")
        self.assertEqual(session.observations.count(), 2)
        complete_physical_verification(session.pk, actor=self.owner)
        box = self._location("BOX", "TRAY", None, capacity=1)
        placement = {"operation": "place", "packets": [token], "destination": box.pk}
        self.assertContains(self.client.post(listing, placement), "capacity")
        self.assertFalse(
            self.loan.collateral_items.filter(current_storage_location=box).exists()
        )
        box = self._location("BOX", "B", None)
        placement["destination"] = box.pk
        self.assertEqual(self.client.post(listing, placement).status_code, 302)
        self.assertContains(self.client.post(listing, placement), "Stock changed")
        self.assertEqual(
            self.loan.collateral_items.filter(current_storage_location=box).count(), 2
        )
        members = list(self.loan.collateral_items.order_by("pk"))
        group = {
            "operation": "group",
            "packets": [packet_token(members)],
            f"group_{self.item.pk}": 1,
            f"group_{other.pk}": 2,
        }
        self.assertEqual(self.client.post(listing, group).status_code, 302)
        self.assertEqual(self.client.get(storage).context["stock_totals"]["held"], 2)
        placement_view = self.client.get(storage, {"loan": self.loan.pk, "packet": 2})
        self.assertContains(placement_view, " checked", count=1)
        self.assertContains(
            placement_view,
            f'value="{placement_view.context["stock_page"][1].token}" checked',
        )
        ordered = self.client.get(
            storage,
            {"box": box.code, "sort": "location", "ticket": self.loan.loan_number[-2:]},
        )
        self.assertEqual(ordered.context["stock_page"].paginator.count, 2)
        started = self.client.post(listing, {"series": self.loan.series_id})
        self.assertContains(
            self.client.post(started.url, scan), "Choose the correct licence"
        )
        self.assertEqual(
            self.client.post(started.url, {**scan, "choose": other.pk}).status_code, 302
        )
        self.assertEqual(
            self.client.get(started.url).context["packet_counts"]["pending"], 1
        )
        qr = reverse(
            "workspace_loans:pawn_collateral_scan",
            args=[self.tenant.slug, self.item.public_id],
        )
        match = self.client.get(
            started.url, {"lookup": qr}, HTTP_HX_TARGET="packet-list"
        )
        self.assertContains(match, "Packet 1")
        self.assertNotContains(match, "Packet 2")
        self.assertEqual(self.client.post(started.url, {"scan": qr}).status_code, 302)
        self.assertEqual(
            self.client.get(started.url).context["packet_counts"]["verified"], 2
        )

    def test_required_storage_hierarchy_and_owner_only_transfer(self):
        branch = self._location("BRANCH", "BR-1", None)
        vault = self._location("VAULT", "V-1", branch)
        cabinet = self._location("CABINET", "C-1", vault)
        box = self._location("BOX", "B-1", cabinet, capacity=1)
        slot = self._location("SLOT", "S-1", box)

        with self.assertRaises(ValidationError):
            PawnStorageLocation.objects.create(
                workspace=self.tenant,
                parent=branch,
                level="BOX",
                code="SKIP",
                name="Skipped hierarchy",
            )
        outsider = get_user_model().objects.create_user(
            username=f"storage-outsider-{uuid.uuid4().hex[:8]}"
        )
        with self.assertRaisesRegex(PawnStorageError, "Owner"):
            place_or_transfer_collateral(
                self.item.pk,
                destination_id=box.pk,
                reason="",
                actor=outsider,
            )

        placement = place_or_transfer_collateral(
            self.item.pk,
            destination_id=box.pk,
            reason="",
            actor=self.owner,
        )
        self.item.refresh_from_db()
        self.assertEqual(placement.kind, "PLACEMENT")
        self.assertEqual(self.item.current_storage_location, box)

        transfer = place_or_transfer_collateral(
            self.item.pk,
            destination_id=slot.pk,
            reason="Move to dedicated slot",
            actor=self.owner,
        )
        self.item.refresh_from_db()
        self.assertEqual(transfer.from_location, box)
        self.assertEqual(self.item.current_storage_location, slot)
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnCollateralStorageMovement.objects.filter(pk=transfer.pk).update(
                reason="changed"
            )
        removal = remove_collateral_from_storage(
            self.item,
            workflow_source="RELEASE",
            source_reference="release-1",
            actor=self.owner,
        )
        self.item.refresh_from_db()
        self.assertEqual(removal.from_location, slot)
        self.assertIsNone(self.item.current_storage_location_id)

    def test_direct_storage_forms_preserve_validation_and_movements(self):
        from django.urls import resolve
        from apps.tenant_apps.loans.web.pawn_custody_actions import (
            _PENDING_STORAGE_ITEM_SESSION_KEY,
        )

        def url(name, **kwargs):
            return reverse(
                f"workspace_loans:{name}",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    **kwargs,
                },
            )

        register = url("pawn_storage_location_list")
        create = url("pawn_storage_location_create")
        transfer = url(
            "pawn_collateral_storage_transfer", pk=self.loan.pk, item_pk=self.item.pk
        )
        for target in (register, create, transfer):
            self.assertEqual(resolve(target).namespace, "workspace_loans")
            self.assertContains(self.client.get(target), f'action="{target}"')

        invalid = self.client.post(
            create, {"level": "SLOT", "code": "INVALID", "name": "Invalid"}
        )
        self.assertEqual(invalid.status_code, 200)
        self.assertTrue(invalid.context["form"].errors)
        self.assertFalse(PawnStorageLocation.objects.filter(code="INVALID").exists())
        created = self.client.post(
            create, {"level": "BRANCH", "code": "FORM-BR", "name": "Form branch"}
        )
        self.assertRedirects(created, register, fetch_redirect_response=False)
        branch = PawnStorageLocation.objects.get(code="FORM-BR")
        self.assertEqual(branch.workspace_id, self.tenant.pk)
        vault = self._location("VAULT", "FORM-V", branch)
        cabinet = self._location("CABINET", "FORM-C", vault)
        box = self._location("BOX", "FORM-B", cabinet)
        slot = self._location("SLOT", "FORM-S", box)
        invalid = self.client.post(transfer, {"destination": branch.pk})
        self.assertTrue(invalid.context["form"].errors)
        self.assertFalse(
            PawnCollateralStorageMovement.objects.filter(
                collateral_item=self.item
            ).exists()
        )
        placed = self.client.post(transfer, {"destination": box.pk})
        expected = (
            reverse(
                "workspace_slug_loan_detail",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "pk": self.loan.pk,
                },
            )
            + f"#collateral-{self.item.public_id}"
        )
        self.assertRedirects(placed, expected, fetch_redirect_response=False)
        self.assertNotIn(_PENDING_STORAGE_ITEM_SESSION_KEY, self.client.session)
        invalid = self.client.post(transfer, {"destination": slot.pk})
        self.assertTrue(invalid.context["form"].errors)
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_storage_location_id, box.pk)
        moved = self.client.post(
            transfer, {"destination": slot.pk, "reason": "Dedicated slot"}
        )
        self.assertRedirects(moved, expected, fetch_redirect_response=False)
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_storage_location_id, slot.pk)
        self.assertEqual(
            PawnCollateralStorageMovement.objects.filter(
                collateral_item=self.item
            ).count(),
            2,
        )
        viewer = get_user_model().objects.create_user(username="storage-form-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        for target in (register, create, transfer):
            self.assertEqual(self.client.get(target).status_code, 403)
            self.assertEqual(
                self.client.post(target, {"destination": box.pk}).status_code, 403
            )
        self.assertEqual(
            PawnCollateralStorageMovement.objects.filter(
                collateral_item=self.item
            ).count(),
            2,
        )

    def test_storage_label_and_destination_scan(self):
        branch = self._location("BRANCH", "BR-2", None)
        vault = self._location("VAULT", "V-2", branch)
        cabinet = self._location("CABINET", "C-2", vault)
        box = self._location("BOX", "B-2", cabinet)

        label = self.client.get(
            reverse(
                "workspace_loans:pawn_storage_location_label",
                kwargs={"workspace_slug": self.tenant.slug, "pk": box.pk},
            )
        )
        self.assertEqual(label.status_code, 200)
        text = "".join(
            page.get_text() for page in fitz.open(stream=label.content, filetype="pdf")
        )
        self.assertIn("B-2", text)
        from apps.tenant_apps.loans.web.pawn_custody_views import (
            render_storage_location_label,
        )

        with patch(
            "apps.tenant_apps.loans.web.pawn_custody_views.render_storage_location_label",
            wraps=render_storage_location_label,
        ) as renderer:
            self.client.get(
                reverse(
                    "workspace_loans:pawn_storage_location_label",
                    kwargs={"workspace_slug": self.tenant.slug, "pk": box.pk},
                )
            )
        self.assertTrue(
            renderer.call_args.kwargs["qr_target"].endswith(
                reverse(
                    "workspace_loans:pawn_storage_location_scan",
                    kwargs={
                        "workspace_slug": self.tenant.slug,
                        "public_id": box.public_id,
                    },
                )
            )
        )

        scan = self.client.get(
            reverse(
                "workspace_loans:pawn_storage_location_scan",
                kwargs={"workspace_slug": self.tenant.slug, "public_id": box.public_id},
            ),
            {"item": self.item.public_id},
        )
        self.assertRedirects(
            scan,
            f"{reverse('workspace_slug_loans_dispatch', kwargs={'workspace_slug': self.tenant.slug, 'loans_path': f'internal/{self.loan.pk}/collateral/{self.item.pk}/storage/'})}?destination={box.pk}",
            fetch_redirect_response=False,
        )

        item_scan = self.client.get(
            reverse(
                "workspace_loans:pawn_collateral_scan",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "public_id": self.item.public_id,
                },
            )
        )
        self.assertEqual(item_scan.status_code, 302)
        destination_scan = self.client.get(
            reverse(
                "workspace_loans:pawn_storage_location_scan",
                kwargs={"workspace_slug": self.tenant.slug, "public_id": box.public_id},
            )
        )
        self.assertRedirects(
            destination_scan,
            f"{reverse('workspace_slug_loans_dispatch', kwargs={'workspace_slug': self.tenant.slug, 'loans_path': f'internal/{self.loan.pk}/collateral/{self.item.pk}/storage/'})}?destination={box.pk}",
            fetch_redirect_response=False,
        )

        transfer_form = self.client.get(destination_scan.url)
        self.assertContains(transfer_form, "This item is selected for storage")
        self.assertEqual(
            transfer_form.context["form"]["destination"].value(),
            str(box.pk),
        )

    def test_storage_scan_scopes_fallbacks_pending_items_and_verification(self):
        from apps.tenant_apps.loans.web.pawn_custody_views import (
            _PENDING_STORAGE_ITEM_SESSION_KEY,
        )

        branch = self._location("BRANCH", "SCAN-BR", None)
        vault = self._location("VAULT", "SCAN-V", branch)
        cabinet = self._location("CABINET", "SCAN-C", vault)
        box = self._location("BOX", "SCAN-BOX", cabinet)

        def scan(location, **data):
            return self.client.get(
                reverse(
                    "workspace_loans:pawn_storage_location_scan",
                    kwargs={
                        "workspace_slug": self.tenant.slug,
                        "public_id": location.public_id,
                    },
                ),
                data,
            )

        register = reverse(
            "workspace_slug_loans_dispatch",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "loans_path": "setup/storage/",
            },
        )
        with patch(
            "apps.orgs.views.workspace_slug_loans_dispatch",
            side_effect=AssertionError("dispatcher used"),
        ):
            self.assertRedirects(scan(branch), register, fetch_redirect_response=False)
            self.assertRedirects(scan(box), register, fetch_redirect_response=False)
            session = self.client.session
            session[_PENDING_STORAGE_ITEM_SESSION_KEY] = {
                "workspace_id": self.tenant.pk + 10000,
                "item_public_id": str(self.item.public_id),
            }
            session.save()
            self.assertRedirects(scan(box), register, fetch_redirect_response=False)
            session = self.client.session
            session[_PENDING_STORAGE_ITEM_SESSION_KEY] = {
                "workspace_id": self.tenant.pk,
                "item_public_id": str(uuid.uuid4()),
            }
            session.save()
            self.assertRedirects(scan(box), register, fetch_redirect_response=False)
            self.assertNotIn(_PENDING_STORAGE_ITEM_SESSION_KEY, self.client.session)
        place_or_transfer_collateral(
            self.item.pk, destination_id=box.pk, reason="Test setup", actor=self.owner
        )
        verification = start_physical_verification(
            scope_location_id=vault.pk, actor=self.owner
        )
        response = scan(
            box, verification=verification.public_id, item=self.item.public_id
        )
        expected = (
            reverse(
                "workspace_slug_loans_dispatch",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "loans_path": f"setup/verification/{verification.pk}/",
                },
            )
            + f"?location={box.pk}&item={self.item.pk}"
        )
        self.assertRedirects(response, expected, fetch_redirect_response=False)
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_storage_location_id, box.pk)
        self.assertEqual(scan(box, item=uuid.uuid4()).status_code, 404)
        self.assertEqual(scan(box, verification=uuid.uuid4()).status_code, 404)

    def test_storage_movement_history_is_visible_on_loan_detail(self):
        branch = self._location("BRANCH", "BR-H", None)
        vault = self._location("VAULT", "V-H", branch)
        cabinet = self._location("CABINET", "C-H", vault)
        box = self._location("BOX", "B-H", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=box.pk, reason="", actor=self.owner
        )

        response = self.client.get(
            reverse("loans:pawn_loan_detail", args=[self.loan.pk])
        )

        self.assertContains(response, "Storage movement history")
        self.assertContains(response, "Initial placement")
        self.assertContains(response, "BR-H / V-H / C-H / B-H")

    def test_f14_duplicate_scan_missing_and_unexpected_keep_original_custody(self):
        from copy import copy

        branch = self._location("BRANCH", "BR-F14", None)
        vault = self._location("VAULT", "V-F14", branch)
        cabinet = self._location("CABINET", "C-F14", vault)
        box = self._location("BOX", "B-F14", cabinet)
        items = [self.item]
        for number in range(2, 5):
            loan = copy(self.loan)
            loan.pk = None
            loan.loan_number = f"PL-M-{number}"
            loan.save(force_insert=True)
            item = copy(self.item)
            item.pk = None
            item.public_id = uuid.uuid4()
            item.loan = loan
            item.save(force_insert=True)
            items.append(item)
        for item in items[:3]:
            place_or_transfer_collateral(
                item.pk, destination_id=box.pk, reason="", actor=self.owner
            )

        def custody():
            return list(
                PawnCollateralItem.objects.order_by("pk").values_list(
                    "pk", "custody_state", "current_storage_location_id"
                )
            )

        from unittest.mock import patch

        before = custody()
        with patch(
            "apps.tenant_apps.loans.services.physical_verification._COUNT_BATCH_SIZE", 2
        ):
            session = start_physical_verification(
                scope_location_id=vault.pk, actor=self.owner
            )
        self.assertEqual(session.expectations.count(), 3)

        def observe(index, result="FOUND"):
            record_physical_verification_observation(
                session.pk,
                collateral_item_id=items[index].pk,
                classification=result,
                observed_location_id=box.pk if result == "UNEXPECTED" else None,
                actor=self.owner,
            )

        observe(0)
        with self.assertRaisesMessage(PawnPhysicalVerificationError, "already checked"):
            observe(0)
        observe(2)
        observe(3, "UNEXPECTED")
        observe(1, "MISSING")
        complete_physical_verification(session.pk, actor=self.owner)
        self.assertCountEqual(
            session.observations.values_list("classification", flat=True),
            ["FOUND", "FOUND", "MISSING", "UNEXPECTED"],
        )
        self.assertEqual(custody(), before)

    def test_verification_freezes_scope_blocks_operations_and_requires_loss_compensation(
        self,
    ):
        branch = self._location("BRANCH", "BR-V1", None)
        vault = self._location("VAULT", "V-V1", branch)
        cabinet = self._location("CABINET", "C-V1", vault)
        box = self._location("BOX", "B-V1", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=box.pk, reason="", actor=self.owner
        )
        outsider = get_user_model().objects.create_user(
            username=f"verification-outsider-{uuid.uuid4().hex[:8]}"
        )
        with self.assertRaisesRegex(PawnPhysicalVerificationError, "Owner"):
            start_physical_verification(scope_location_id=vault.pk, actor=outsider)

        session = start_physical_verification(
            scope_location_id=vault.pk, actor=self.owner
        )
        expectation = session.expectations.get()
        self.assertEqual(expectation.expected_location, box)
        with self.assertRaisesRegex(PawnPhysicalVerificationError, "remain"):
            complete_physical_verification(session.pk, actor=self.owner)
        observation = record_physical_verification_observation(
            session.pk,
            collateral_item_id=self.item.pk,
            classification="MISSING",
            actor=self.owner,
        )
        complete_physical_verification(session.pk, actor=self.owner)
        with self.assertRaises(PawnPhysicalVerificationBlockerError):
            assert_physical_verification_clear(
                (self.item.pk,), operation="PawnLoan release"
            )
        from apps.tenant_apps.loans.models import (
            PawnLoanCurrentBalance,
            PawnLoanPayment,
        )
        from apps.tenant_apps.loans.services.current_state_closure import (
            close_current_state_loan,
            release_custody_revision,
        )
        from apps.tenant_apps.loans.services.release_batches import (
            preview_release_batch,
        )

        today = timezone.localdate()
        self.loan.state = "ACTIVE"
        self.loan.save(update_fields=("state",))
        balance = PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=self.loan,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            principal_outstanding=self.loan.principal_amount,
            interest_outstanding=0,
            fees_outstanding=0,
            position_date=today,
        )
        preview = preview_release_batch(
            workspace=self.tenant, actor=self.owner, loan_ids=[self.loan.pk]
        )
        self.assertFalse(preview["ready"])
        self.assertIn("physical-verification", preview["rows"][0]["error"])
        with self.assertRaisesMessage(
            PawnPhysicalVerificationBlockerError, "physical-verification"
        ):
            close_current_state_loan(
                self.loan.pk,
                actor=self.owner,
                effective_date=today,
                request_key="blocked-physical-verification",
                expected_revision=balance.revision,
                settlement_amount=balance.total_due,
                expected_custody_revision=release_custody_revision(
                    self.loan.collateral_items.all()
                ),
            )
        self.assertFalse(PawnLoanPayment.objects.filter(loan=self.loan).exists())
        self.assertFalse(self.loan.releases.exists())
        with self.assertRaisesRegex(PawnStorageError, "physical-verification"):
            place_or_transfer_collateral(
                self.item.pk,
                destination_id=box.pk,
                reason="Attempt while missing",
                actor=self.owner,
            )
        with self.assertRaisesRegex(PawnPhysicalVerificationError, "market value"):
            resolve_physical_verification_discrepancy(
                observation.pk,
                outcome="LOST_COMPENSATED",
                reason="Search exhausted",
                actor=self.owner,
            )
        resolution = resolve_physical_verification_discrepancy(
            observation.pk,
            outcome="LOST_COMPENSATED",
            reason="Search exhausted and settlement negotiated",
            current_market_value="6500",
            agreed_compensation="6000",
            compensation_reference="CASH-SETTLEMENT-1",
            actor=self.owner,
        )
        self.assertEqual(
            resolution.outcome,
            PawnPhysicalVerificationResolution.Outcome.LOST_COMPENSATED,
        )
        assert_physical_verification_clear(
            (self.item.pk,), operation="Resolved verification check"
        )
        self.item.refresh_from_db()
        self.assertIsNone(self.item.current_storage_location_id)
        with self.assertRaises(DatabaseError), transaction.atomic():
            PawnPhysicalVerificationObservation.objects.filter(
                pk=observation.pk
            ).update(notes="changed")

    def test_moved_item_cannot_default_to_the_frozen_box(self):
        branch = self._location("BRANCH", "BR-MOVE", None)
        vault = self._location("VAULT", "V-MOVE", branch)
        cabinet = self._location("CABINET", "C-MOVE", vault)
        old = self._location("BOX", "B-OLD", cabinet)
        new = self._location("BOX", "B-NEW", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=old.pk, reason="", actor=self.owner
        )
        session = start_physical_verification(
            scope_location_id=vault.pk, actor=self.owner
        )
        place_or_transfer_collateral(
            self.item.pk, destination_id=new.pk, reason="Transfer", actor=self.owner
        )
        page = self.client.get(
            reverse(
                "workspace_loans:pawn_physical_verification_detail",
                kwargs={"workspace_slug": self.tenant.slug, "pk": session.pk},
            )
        )
        self.assertContains(page, "Custody changed")
        self.assertNotContains(page, "Record found here")
        with self.assertRaisesMessage(PawnPhysicalVerificationError, "Custody changed"):
            record_physical_verification_observation(
                session.pk,
                collateral_item_id=self.item.pk,
                classification="FOUND",
                actor=self.owner,
            )
        self.assertFalse(session.observations.exists())
        self.assertEqual(session.expectations.get().expected_location_id, old.pk)

    def test_misplaced_resolution_corrects_location_and_qr_selects_session_item(self):
        branch = self._location("BRANCH", "BR-V2", None)
        vault = self._location("VAULT", "V-V2", branch)
        cabinet = self._location("CABINET", "C-V2", vault)
        expected_box = self._location("BOX", "B-V2A", cabinet)
        observed_box = self._location("BOX", "B-V2B", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=expected_box.pk, reason="", actor=self.owner
        )
        session = start_physical_verification(
            scope_location_id=vault.pk, actor=self.owner
        )
        observation = record_physical_verification_observation(
            session.pk,
            collateral_item_id=self.item.pk,
            classification="MISPLACED",
            observed_location_id=observed_box.pk,
            notes="Found in adjacent box",
            actor=self.owner,
        )
        complete_physical_verification(session.pk, actor=self.owner)
        resolve_physical_verification_discrepancy(
            observation.pk,
            outcome="LOCATION_CORRECTED",
            reason="Projection corrected to physically observed location",
            actor=self.owner,
        )
        self.item.refresh_from_db()
        self.assertEqual(self.item.current_storage_location, observed_box)
        assert_physical_verification_clear(
            (self.item.pk,), operation="Storage transfer"
        )

        scan = self.client.get(
            reverse(
                "workspace_loans:pawn_collateral_scan",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "public_id": self.item.public_id,
                },
            ),
            {"verification": session.public_id},
        )
        self.assertRedirects(
            scan,
            f"{reverse('workspace_slug_loans_dispatch', kwargs={'workspace_slug': self.tenant.slug, 'loans_path': f'setup/verification/{session.pk}/'})}?item={self.item.pk}",
            fetch_redirect_response=False,
        )

    def test_direct_verification_forms_preserve_evidence_and_permissions(self):
        from django.urls import resolve

        branch = self._location("BRANCH", "HTTP-BR", None)
        vault = self._location("VAULT", "HTTP-V", branch)
        cabinet = self._location("CABINET", "HTTP-C", vault)
        box = self._location("BOX", "HTTP-B", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=box.pk, reason="", actor=self.owner
        )

        def url(action, **kwargs):
            return reverse(
                f"workspace_loans:pawn_physical_verification_{action}",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    **kwargs,
                },
            )

        listing = url("list")
        self.assertContains(self.client.get(listing), f'action="{listing}"')
        invalid = self.client.post(listing, {"scope_location": branch.pk})
        self.assertTrue(invalid.context["form"].errors)
        started = self.client.post(listing, {"scope_location": vault.pk})
        self.assertEqual(started.status_code, 302)
        detail_url = started.url
        match = resolve(detail_url)
        self.assertEqual(
            match.view_name, "workspace_loans:pawn_physical_verification_detail"
        )
        session_pk = match.kwargs["pk"]
        complete = url("complete", pk=session_pk)
        self.assertEqual(self.client.get(complete).status_code, 405)
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.client.post(complete).status_code, 403)
        self.client.handler.enforce_csrf_checks = False
        self.assertRedirects(
            self.client.post(complete), detail_url, fetch_redirect_response=False
        )
        self.assertEqual(self.client.get(detail_url).context["session"].status, "OPEN")
        invalid = self.client.post(
            detail_url, {"collateral_item": -1, "classification": "FOUND"}
        )
        self.assertTrue(invalid.context["form"].errors)
        recorded = self.client.post(
            detail_url, {"collateral_item": self.item.pk, "classification": "MISSING"}
        )
        self.assertRedirects(recorded, detail_url, fetch_redirect_response=False)
        observation = PawnPhysicalVerificationObservation.objects.get(
            session_id=session_pk
        )
        self.assertRedirects(
            self.client.post(complete), detail_url, fetch_redirect_response=False
        )
        self.assertEqual(
            self.client.get(detail_url).context["session"].status, "COMPLETED"
        )
        resolution = url("resolve", observation_pk=observation.pk)
        notice = url("discrepancy_notice", observation_pk=observation.pk)
        self.assertContains(self.client.get(resolution), f'action="{resolution}"')
        invalid = self.client.post(
            resolution, {"outcome": "LOST_COMPENSATED", "reason": "Missing item"}
        )
        self.assertTrue(invalid.context["form"].errors)
        resolved = self.client.post(
            resolution,
            {
                "outcome": "LOST_COMPENSATED",
                "reason": "Search exhausted",
                "current_market_value": "6500",
                "agreed_compensation": "6000",
                "compensation_reference": "TEST-SETTLEMENT",
            },
        )
        self.assertRedirects(resolved, detail_url, fetch_redirect_response=False)
        observation.refresh_from_db()
        filtered = self.client.get(detail_url, {"pending": "1", "issues": "1"})
        self.assertEqual(filtered.context["detail"].expected_count, 1)
        self.assertEqual(filtered.context["detail"].pending_count, 0)
        self.assertEqual(filtered.context["detail"].unresolved_count, 0)
        self.assertContains(filtered, "Discrepancies (1)")
        self.assertEqual(observation.classification, "MISSING")
        self.assertEqual(observation.resolution.outcome, "LOST_COMPENSATED")
        self.item.refresh_from_db()
        self.assertIsNone(self.item.current_storage_location_id)
        self.assertEqual(self.client.get(notice).status_code, 405)
        viewer = get_user_model().objects.create_user(
            username="verification-http-viewer"
        )
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        self.client.force_login(viewer)
        for target in (listing, detail_url, complete, resolution, notice):
            self.assertEqual(self.client.get(target).status_code, 403)
            self.assertEqual(
                self.client.post(target, {"reason": "Denied"}).status_code, 403
            )

    def test_verification_screen_guides_completion_and_preserves_one_alert_intent(self):
        branch = self._location("BRANCH", "BR-V3", None)
        vault = self._location("VAULT", "V-V3", branch)
        cabinet = self._location("CABINET", "C-V3", vault)
        expected_box = self._location("BOX", "B-V3A", cabinet)
        observed_box = self._location("BOX", "B-V3B", cabinet)
        place_or_transfer_collateral(
            self.item.pk, destination_id=expected_box.pk, reason="", actor=self.owner
        )
        session = start_physical_verification(
            scope_location_id=vault.pk, actor=self.owner
        )
        detail_url = reverse(
            "workspace_loans:pawn_physical_verification_detail",
            kwargs={"workspace_slug": self.tenant.slug, "pk": session.pk},
        )

        pending = self.client.get(detail_url)
        self.assertContains(pending, "Frozen items")
        self.assertNotContains(pending, '<option value="%s">PL-M-1 / #' % self.item.pk)
        by_ticket = self.client.get(
            detail_url, {"ticket": self.loan.loan_number.lower()}
        )
        self.assertContains(by_ticket, f"{self.loan.loan_number} / #{self.item.pk}")
        self.assertContains(
            self.client.get(detail_url, {"ticket": "unknown"}), "No matching item"
        )
        self.assertFalse(session.observations.exists())
        self.assertContains(pending, "Observe 1 pending item first.")
        self.assertContains(pending, "Record found here")
        self.assertNotContains(pending, "classification=FOUND&location=")
        self.assertContains(pending, "Review and sign", html=False)
        self.assertContains(pending, "disabled")

        quick_found = self.client.get(
            detail_url,
            {
                "item": self.item.pk,
                "classification": "FOUND",
                "location": expected_box.pk,
            },
        )
        self.assertEqual(
            quick_found.context["form"]["collateral_item"].value(), str(self.item.pk)
        )
        self.assertEqual(quick_found.context["form"]["classification"].value(), "FOUND")
        self.assertEqual(
            quick_found.context["form"]["observed_location"].value(),
            str(expected_box.pk),
        )

        observation = record_physical_verification_observation(
            session.pk,
            collateral_item_id=self.item.pk,
            classification="MISPLACED",
            observed_location_id=observed_box.pk,
            notes="Found in neighbouring box",
            actor=self.owner,
        )
        complete_physical_verification(session.pk, actor=self.owner)
        blocked = self.client.get(detail_url)
        self.assertContains(blocked, "Blocks operations")
        self.assertContains(blocked, "Resolve discrepancy")
        self.assertContains(blocked, "Alert Owner")

        alert_url = reverse(
            "workspace_loans:pawn_physical_verification_discrepancy_notice",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "observation_pk": observation.pk,
            },
        )
        self.assertContains(blocked, f'action="{alert_url}"')
        self.assertRedirects(
            self.client.post(alert_url), detail_url, fetch_redirect_response=False
        )
        self.assertRedirects(
            self.client.post(alert_url), detail_url, fetch_redirect_response=False
        )
        notices = LoanOperationalNotice.objects.filter(
            source_verification_observation=observation
        )
        self.assertEqual(notices.count(), 1)
        evidence = self.client.get(detail_url)
        self.assertContains(evidence, "Owner alert QUEUED")
        self.assertContains(evidence, f"intent {notices.get().pk}")
        self.assertNotContains(evidence, "Retry failed alert")

        notice = notices.get()
        job = NotificationJob.objects.get(pk=notice.notification_job_id)
        job.status = NotificationJob.Status.FAILED
        job.failure_reason = "Pilot provider failure"
        job.attempt_count = 2
        job.last_attempt_at = timezone.now()
        job.save(
            update_fields=[
                "status",
                "failure_reason",
                "attempt_count",
                "last_attempt_at",
                "modified",
            ]
        )
        failed = self.client.get(detail_url)
        self.assertContains(failed, "Owner alert FAILED")
        self.assertContains(failed, "Attempts 2")
        self.assertContains(failed, "Pilot provider failure")
        self.assertContains(failed, "Retry failed alert")
        retry_url = reverse(
            "workspace_loans:operational_notice_retry",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "notice_pk": notice.pk,
            },
        )
        self.assertContains(failed, f'action="{retry_url}"')
        from apps.tenant_apps.loans.services.operational_notices import (
            LoanOperationalNoticeError,
        )

        with patch(
            "apps.tenant_apps.loans.web.operational_notice_actions.retry_operational_notice",
            side_effect=LoanOperationalNoticeError("Delivery unavailable"),
        ) as retry:
            self.assertRedirects(
                self.client.post(retry_url), detail_url, fetch_redirect_response=False
            )
            retry.assert_called_once_with(notice.pk, actor=self.owner)

    def _location(self, level, code, parent, capacity=None):
        return create_storage_location(
            workspace=self.tenant,
            level=level,
            code=code,
            name=code,
            parent=parent,
            capacity=capacity,
            actor=self.owner,
        )


def create_counter(workspace, name="vault-counter"):
    from django.contrib.auth.models import Permission

    editor = get_user_model().objects.create_user(username=name)
    role = Role.objects.create(name=name)
    from django.contrib.contenttypes.models import ContentType

    content_type = ContentType.objects.get_for_model(workspace)
    for code in ("data_view", "data_edit"):
        permission, _ = Permission.objects.get_or_create(
            content_type=content_type, codename=code, defaults={"name": code}
        )
        workspace_role_permissions(role, workspace).add(permission)
    return Membership.objects.create(user=editor, company=workspace, role=role)


def create_count_stock(workspace):
    from apps.tenant_apps.rates.models import Rate, RateSource

    quote_source = RateSource.objects.create(name="Origination", location="Local")
    Rate.objects.create(rate_source=quote_source, buying_rate=10000, selling_rate=10100)
    borrower = Party.objects.create(display_name="Media Borrower")
    license = LoanLicense.objects.create(
        workspace=workspace,
        name="Media License",
        license_number="MEDIA-1",
        issuing_authority="Authority",
        issued_on=date(2026, 1, 1),
        expires_on=date(2027, 1, 1),
    )
    series = LoanSeries.objects.create(license=license, code="M", name="Media")
    loan = PawnLoan.objects.create(
        workspace=workspace,
        license=license,
        series=series,
        product_version=ensure_test_product_version(workspace),
        borrower=borrower,
        loan_number="PL-M-1",
        principal_amount=Decimal("5000.00"),
        monthly_interest_rate=Decimal("2.000000"),
        loan_date=timezone.localdate(),
        tenure_months=3,
    )
    item = PawnCollateralItem.objects.create(
        loan=loan,
        description="Gold ring",
        metal="GOLD",
        gross_weight=Decimal("2.1000"),
        net_weight=Decimal("2.0000"),
        purity_percentage=Decimal("91.6000"),
    )
    return loan, item


class SharedCountConcurrencyTests(TransactionTestCase):
    def test_two_counters_scan_same_then_different_packets(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from django.db import connections
        from apps.orgs.models import Company
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.services.physical_verification import observe_packet

        owner = get_user_model().objects.create_user(username="audit-owner")
        workspace = Company.objects.create(
            name="Concurrent count",
            schema_name=uuid.uuid4().hex,
            owner=owner,
            creator=owner,
        )
        role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.create(user=owner, company=workspace, role=role)
        with workspace_context(workspace.pk):
            members = [create_counter(workspace, name) for name in ("east", "west")]
            loan, item = create_count_stock(workspace)
            PawnCollateralItem.objects.create(
                loan=loan,
                description="Chain",
                metal="GOLD",
                gross_weight=3,
                net_weight=2,
                purity_percentage=90,
            )
            separate = [
                PawnCollateralItem.objects.create(
                    loan=loan,
                    description=f"Ring {number}",
                    packet_number=number,
                    metal="GOLD",
                    gross_weight=3,
                    net_weight=2,
                    purity_percentage=90,
                )
                for number in (2, 3)
            ]
            session = start_physical_verification(
                actor=owner, counter_ids=[m.pk for m in members]
            )

        ready = Barrier(2)

        def scan(member, packet):
            try:
                with workspace_context(workspace.pk):
                    ready.wait(timeout=10)
                    observe_packet(
                        session.pk,
                        actor=member.user,
                        item_id=packet.pk,
                        classification="FOUND",
                    )
                return member.user_id
            except PawnPhysicalVerificationError as error:
                self.assertIn("Already checked", str(error))
                return None
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(scan, members, [item, item]))
        self.assertEqual(results.count(None), 1)
        with workspace_context(workspace.pk):
            winner = next(value for value in results if value is not None)
            self.assertEqual(
                list(session.observations.values_list("recorded_by_id", flat=True)),
                [winner, winner],
            )
            with self.assertRaises(PawnPhysicalVerificationError):
                complete_physical_verification(session.pk, actor=owner)
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(
                list(pool.map(scan, members, separate)), [m.user_id for m in members]
            )
        with workspace_context(workspace.pk):
            self.assertEqual(session.observations.count(), 4)
            complete_physical_verification(session.pk, actor=owner)
            with self.assertRaises(PawnPhysicalVerificationError):
                observe_packet(
                    session.pk,
                    actor=members[0].user,
                    item_id=item.pk,
                    classification="FOUND",
                )
