"""Standard uses real workspace assignments, evidence and issue retrieval."""

from unittest.mock import patch
from django.test import override_settings
from django.urls import reverse
from . import test_current_state_origination as current
from ..documents.standard import PAPERS
from ..documents.ticket_setup import ticket_paper_preset
from ..models import (
    LoanDocumentIssue,
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
)
from ..services.standard_ticket import prepare_standard
from ..services.ticket_template_activation import use_ticket_template_preset
from ..services.ticket_workflow_packs import (
    export_ticket_workflow_pack,
    import_ticket_workflow_pack,
)
from ..services.document_assets import revision_assets
from ..services.current_state_origination import originate_current_state_loan


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class StandardIntegrationTests(current.WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "standard-tickets")
    setup_tenant = classmethod(
        current.CurrentStateOriginationTests.setup_tenant.__func__
    )
    command = current.CurrentStateOriginationTests.command

    def setUp(self):
        current.CurrentStateOriginationTests.setUp(self)
        self.start_active_trial()
        licence = self.loan.license
        licence.business_name = "Malar Finance"
        licence.business_address = "Sample Street, Vellore"
        licence.license_number = "DEMO-401"
        licence.save()
        self.series = self.loan.series
        self.series.license = licence
        self.web = self.make_workspace_client()
        self.web.force_login(self.actor)

    def prepare(self, **kw):
        return prepare_standard(
            workspace=self.tenant, series=self.series, actor=self.actor, **kw
        )

    def activate(self, revision, index=0):
        preset = PAPERS[index][0]
        return use_ticket_template_preset(
            workspace=self.tenant,
            series=self.series,
            actor=self.actor,
            revision=revision,
            preset=preset,
            layout_hash=revision.content_hash,
            profile_hash=ticket_paper_preset(preset).content_hash,
        )

    def test_missing_address_with_workspace_name_fallback(self):
        licence = self.series.license
        licence.business_name = ""
        licence.business_address = ""
        licence.save()
        url = reverse("workspace_loans:ticket_setup", args=[self.tenant.slug])
        url += f"?series={self.series.pk}"
        for response in (
            self.web.get(url),
            self.web.post(
                url,
                dict(
                    workflow="standard",
                    action="review",
                    paper=PAPERS[0][0],
                    branding="none",
                ),
            ),
        ):
            self.assertContains(response, "for this licence: printed business address.")
            self.assertContains(
                response,
                reverse(
                    "workspace_loans:license_update",
                    args=[self.tenant.slug, licence.pk],
                ),
            )
        self.assertFalse(LoanDocumentLayoutRevision.objects.exists())
        licence.business_address = "Sample Street, Vellore"
        licence.save()
        self.assertContains(self.web.get(url), "Download both copies")

    def test_reuse_and_invalidation(self):
        rev = self.prepare()
        self.assertEqual(rev.assets.count(), 4)
        with patch(
            "apps.tenant_apps.loans.services.standard_ticket.generate_faces",
            side_effect=AssertionError,
        ):
            self.assertEqual(self.prepare().pk, rev.pk)
        with (
            override_settings(STANDARD_TICKET_PRACTICE=False),
            self.assertRaisesRegex(ValueError, "sample-only"),
        ):
            self.activate(rev)
        self.assertFalse(LoanDocumentLayoutAssignment.objects.exists())
        self.activate(rev)
        self.activate(rev, 2)
        self.assertEqual(LoanDocumentLayoutRevision.objects.count(), 1)
        licence = self.series.license
        licence.business_name = "Changed Shop"
        licence.save()
        with self.assertRaisesRegex(ValueError, "changed"):
            self.activate(rev, 1)
        changed = self.prepare()
        self.assertNotEqual(changed.pk, rev.pk)
        self.assertEqual(
            LoanDocumentLayoutAssignment.objects.get(is_active=True).revision_id, rev.pk
        )
        self.activate(changed)
        with self.assertRaisesRegex(ValueError, "changed"):
            self.activate(rev)
        self.assertEqual(
            LoanDocumentLayoutAssignment.objects.get(is_active=True).revision_id,
            changed.pk,
        )

    def test_pack_is_inactive_and_preserves_face_bytes(self):
        rev = self.prepare(regional="மலர் நிதி")
        profile = ticket_paper_preset(PAPERS[0][0])
        content = export_ticket_workflow_pack(
            revision=rev, profile=profile, actor=self.actor
        )
        restored, paper = import_ticket_workflow_pack(
            workspace=self.tenant, content=content, actor=self.actor
        )
        self.assertEqual(restored.state, "DRAFT")
        self.assertFalse(LoanDocumentLayoutAssignment.objects.exists())
        self.assertEqual(
            {a.key: a.content for a in revision_assets(rev)},
            {a.key: a.content for a in revision_assets(restored)},
        )
        self.assertEqual(paper.definition["composition"], profile.composition)
        self.activate(restored)

    def test_issue_recovery_and_exact_reprint(self):
        self.activate(self.prepare())
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        args = [self.tenant.slug, loan.pk]
        url = reverse("workspace_loans:pawn_loan_ticket_pdf", args=args)
        preview = reverse("workspace_loans:pawn_loan_ticket_preview", args=args)
        with patch(
            "apps.tenant_apps.loans.documents.standard.front",
            side_effect=ValueError("Article list does not fit"),
        ):
            self.assertEqual(self.web.get(url).status_code, 409)
        self.assertFalse(
            LoanDocumentIssue.objects.filter(source_id=str(loan.pk)).exists()
        )
        pre = self.web.get(preview)
        self.assertEqual(pre.status_code, 200, pre.content[:200])
        res = self.web.get(url)
        self.assertEqual(res.status_code, 200, res.content[:200])
        import fitz

        with (
            fitz.open(stream=res.content, filetype="pdf") as issued,
            fitz.open(stream=pre.content, filetype="pdf") as sample,
        ):
            self.assertEqual(len(issued), 2)
            self.assertIn(loan.loan_number, issued[0].get_text())
            self.assertIn("per month", issued[0].get_text())
            self.assertIn("PRACTICE", issued[0].get_text())
            self.assertIn("PREVIEW", sample[0].get_text())
            clip = fitz.Rect(0, 0, 840, 545)
            self.assertEqual(
                issued[0].get_pixmap(clip=clip).samples,
                sample[0].get_pixmap(clip=clip).samples,
            )
        self.activate(self.prepare(regional="மலர் நிதி"), 2)
        with override_settings(STANDARD_TICKET_PRACTICE=False):
            self.assertEqual(self.web.get(url).content, res.content)
        self.assertEqual(
            LoanDocumentIssue.objects.filter(source_id=str(loan.pk)).count(), 1
        )
        loan.refresh_from_db()
        self.assertEqual(loan.current_balance.revision, 1)

    def test_backup_with_issued_standard(self):
        from .test_pawn_recovery import PawnRecoveryTests as Recovery

        self.activate(self.prepare())
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        url = reverse(
            "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, loan.pk]
        )
        first = self.web.get(url)
        self.assertEqual(first.status_code, 200)
        manifest = Recovery.export(self)
        Recovery.empty(self)
        self.assertFalse(Recovery.restore(self)["committed"])
        self.assertTrue(Recovery.restore(self, commit=True)["committed"])
        restored = Recovery.export(self)
        for key in ("tables", "reconciliation", "files"):
            self.assertEqual(manifest[key], restored[key])
        self.assertEqual(self.web.get(url).content, first.content)
        self.assertEqual(
            len(
                revision_assets(
                    LoanDocumentLayoutAssignment.objects.get(is_active=True).revision
                )
            ),
            4,
        )

    def test_logo_choices_edition_and_access(self):
        from django.core.files.base import ContentFile
        from django.core.exceptions import PermissionDenied
        from django.contrib.auth import get_user_model
        from io import BytesIO
        from PIL import Image
        from ..services.standard_ticket import saved_logo

        img = BytesIO()
        Image.new("RGB", (300, 60), "navy").save(img, "PNG")
        self.tenant.logo.save("example.png", ContentFile(img.getvalue()))
        rev = self.prepare(branding="business")
        self.assertEqual(rev.assets.count(), 4)
        self.assertEqual(rev.pk, self.prepare(branding="business").pk)
        override = self.prepare(branding="ticket", logo=img.getvalue())
        self.assertEqual(override.assets.count(), 5)
        self.assertEqual(saved_logo(override), img.getvalue())
        self.assertNotEqual(self.prepare().pk, rev.pk)
        with patch(
            "apps.tenant_apps.loans.services.standard_ticket.edition",
            return_value="next",
        ):
            self.assertNotEqual(self.prepare(branding="business").pk, rev.pk)
        visitor = get_user_model().objects.create_user(username="printing-visitor")
        with self.assertRaises(PermissionDenied):
            prepare_standard(workspace=self.tenant, series=self.series, actor=visitor)

    def test_owner_setup_review_safety_paper_switch_and_restore(self):
        url = (
            reverse("workspace_loans:ticket_setup", args=[self.tenant.slug])
            + f"?series={self.series.pk}"
        )
        home = (
            reverse("workspace_loans:document_layout_list", args=[self.tenant.slug])
            + f"?series={self.series.pk}"
        )
        page = self.web.get(url)
        self.assertContains(page, "Download both copies")
        self.assertFalse(LoanDocumentLayoutRevision.objects.exists())

        def prepare(index=0):
            response = self.web.post(
                url,
                dict(
                    workflow="standard",
                    action="review",
                    paper=PAPERS[index][0],
                    branding="none",
                    regional="மலர்",
                ),
            )
            self.assertContains(response, "Download sample PDF")
            return dict(
                workflow="standard",
                action="confirm",
                approval=response.context["approval"],
            )

        initial = prepare()
        self.assertFalse(LoanDocumentLayoutAssignment.objects.exists())
        self.assertContains(
            self.web.post(url, {**initial, "approval": "bad"}), "Preview expired"
        )
        self.assertEqual(self.web.post(url, initial).status_code, 302)
        self.assertContains(self.web.post(url, initial), "settings changed")
        state = self.web.get(home).context["undo"]["state"]
        self.assertEqual(self.web.post(url, prepare(3)).status_code, 302)
        self.assertEqual(LoanDocumentLayoutRevision.objects.count(), 1)
        self.assertContains(
            self.web.post(
                url, dict(workflow="standard", action="restore", state=state)
            ),
            "settings changed",
        )
        updated = self.web.get(home)
        self.assertContains(updated, "A5")
        data = dict(
            workflow="standard",
            action="restore",
            state=updated.context["undo"]["state"],
        )
        self.assertEqual(self.web.post(url, data).status_code, 302)
        self.assertEqual(
            self.web.get(home).context["active_profile"].definition.composition,
            "A4_SIDE_BY_SIDE_DUPLEX",
        )
        self.assertContains(self.web.post(url, data), "settings changed")

    def test_invalid_owner_paper_and_oversized_logo(self):
        url = (
            reverse("workspace_loans:ticket_setup", args=[self.tenant.slug])
            + f"?series={self.series.pk}"
        )
        from django.core.files.uploadedfile import SimpleUploadedFile

        for data in [
            dict(paper="PREPRINTED_A5_BOTH_SIMPLEX", branding="none"),
            dict(
                paper=PAPERS[0][0],
                branding="ticket",
                upload=SimpleUploadedFile("bad.jpg", b"bad"),
            ),
        ]:
            response = self.web.post(
                url, dict(workflow="standard", action="review", **data)
            )
            self.assertNotContains(response, "Use for A in practice")
            self.assertFalse(LoanDocumentLayoutRevision.objects.exists())

    def test_print_checklist_does_not_issue_on_open(self):
        from ..models import PawnCollateralLabelIssue

        loan = originate_current_state_loan(self.command(), actor=self.actor)
        args = [self.tenant.slug, loan.pk]
        page = self.web.get(reverse("workspace_loans:ticket_and_labels", args=args))
        self.assertContains(page, "Print ticket and labels")
        self.assertContains(
            page, reverse("workspace_loans:pawn_loan_ticket_pdf", args=args)
        )
        self.assertContains(
            page,
            reverse(
                "workspace_loans:pawn_collateral_label_pdf",
                args=[*args, loan.collateral_items.first().pk],
            ),
        )
        self.assertFalse(
            LoanDocumentIssue.objects.filter(source_id=str(loan.pk)).exists()
        )
        self.assertFalse(
            PawnCollateralLabelIssue.objects.filter(collateral_item__loan=loan).exists()
        )
        label = self.web.get(
            reverse("workspace_loans:loan_collateral_label", args=args)
            + "?action=PRINT"
        )
        self.assertEqual(label.status_code, 200)
        saved = PawnCollateralLabelIssue.objects.get(collateral_item__loan=loan)
        self.assertTrue(saved.qr_target.endswith("#collateral-gallery"))
        self.assertFalse(
            LoanDocumentIssue.objects.filter(source_id=str(loan.pk)).exists()
        )
