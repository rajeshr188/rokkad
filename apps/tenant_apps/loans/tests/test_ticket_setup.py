import inspect
from types import SimpleNamespace
from unittest.mock import patch

import fitz
from django.test import RequestFactory, SimpleTestCase

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    built_in_print_profile,
    starter_layout,
)
from apps.tenant_apps.loans.documents.ticket_setup import (
    TICKET_PAPER_PRESETS,
    TICKET_PREPRINTED_PRESETS,
    TICKET_EXACT_PRESETS,
    custom_ticket_layout,
    sample_ticket_payload,
    setup_ticket_layout,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.web import document_layout_setup as views


class TicketSetupPreviewTests(SimpleTestCase):
    def test_classic_sample_reuses_fixed_renderer_geometry_with_preview_footer_only(
        self,
    ):
        from apps.tenant_apps.loans.documents.ticket_setup import (
            classic_ticket_sample_payload,
        )
        from apps.tenant_apps.loans.services.documents import PawnLoanDocumentService
        from apps.tenant_apps.loans.services.ticket_setup import (
            render_classic_ticket_sample,
        )

        payload = classic_ticket_sample_payload(workspace_id=7)
        native = PawnLoanDocumentService.render_payload(payload)
        preview = render_classic_ticket_sample(workspace_id=7)
        with (
            fitz.open(stream=native.pdf, filetype="pdf") as original,
            fitz.open(stream=preview, filetype="pdf") as sample,
        ):
            self.assertEqual(len(original), len(sample))
            self.assertGreaterEqual(len(sample), 2)
            for actual, expected in zip(sample, original):
                self.assertAlmostEqual(actual.rect.width * 25.4 / 72, 210, places=1)
                self.assertAlmostEqual(actual.rect.height * 25.4 / 72, 297, places=1)
                self.assertIn(
                    "FICTIONAL SAMPLE - NOT AN OFFICIAL DOCUMENT", actual.get_text()
                )
                for block in expected.get_text("blocks"):
                    self.assertIn(block, actual.get_text("blocks"))
            text = "\n".join(page.get_text() for page in sample)
            for expected in (
                "Original copy",
                "Duplicate copy",
                "Verification ID",
                "Workspace source ID",
                "Borrower / customer signature",
                "Authorized pawnbroker signature",
                "SAMPLE-00001",
            ):
                self.assertIn(expected, text)
            self.assertNotIn("Workspace:7", text)

    def test_classic_sample_has_original_field_order_and_explicit_font_limit(self):
        from apps.tenant_apps.loans.documents.ticket_setup import (
            classic_ticket_sample_payload,
        )

        payload = classic_ticket_sample_payload(workspace_id=7)
        self.assertEqual(
            [field.label for field in payload.fields[:6]],
            [
                "Workspace",
                "Workspace source ID",
                "Regulatory license",
                "License source ID",
                "License authority",
                "License validity",
            ],
        )
        self.assertEqual(payload.fields[-1].label, "Approval fingerprint")
        self.assertEqual(payload.sections[0].rows[0][-1], "Custody")
        self.assertEqual(payload.media, ())
        with self.assertRaisesMessage(ValueError, "original fonts"):
            classic_ticket_sample_payload(workspace_id=7, case="tamil")

    def test_alignment_pdf_retains_physical_ruler_and_duplex_page_identity(self):
        from apps.tenant_apps.loans.documents.ticket_alignment import (
            ticket_alignment_pdf,
        )

        for composition in (
            "A4_SIDE_BY_SIDE",
            "A5_BOTH_SIMPLEX",
            "A4_SIDE_BY_SIDE_DUPLEX",
            "A5_BOTH_DUPLEX",
        ):
            profile = built_in_print_profile(composition)
            with (
                self.subTest(composition=composition),
                fitz.open(stream=ticket_alignment_pdf(profile), filetype="pdf") as pdf,
            ):
                self.assertEqual(len(pdf), len(profile.sheets))
                for page, surfaces in zip(pdf, profile.sheets):
                    self.assertAlmostEqual(
                        page.rect.width * 25.4 / 72,
                        297 if profile.orientation == "LANDSCAPE" else 148,
                        places=1,
                    )
                    text = page.get_text()
                    self.assertIn("NOT A LOAN TICKET", text)
                    for surface in surfaces:
                        self.assertIn(surface.replace("_", " "), text)
                    rulers = [
                        item
                        for drawing in page.get_drawings()
                        for item in drawing["items"]
                        if item[0] == "l"
                        and abs(abs(item[2].x - item[1].x) * 25.4 / 72 - 100) < 0.01
                        and abs(item[2].y - item[1].y) < 0.01
                    ]
                    self.assertGreaterEqual(len(rulers), len(surfaces))

    def test_extended_samples_keep_fictional_media_and_render_supported_content(self):
        from apps.tenant_apps.loans.documents import DocumentAssetError
        from apps.tenant_apps.loans.documents.ticket_setup import TICKET_SAMPLE_CASES

        for case, _label in TICKET_SAMPLE_CASES:
            payload = sample_ticket_payload(workspace_id=7, case=case)
            self.assertTrue(
                all(
                    media.status.startswith("SAMPLE") and not media.optional
                    for media in payload.media
                )
            )
            if case == "dense":
                self.assertEqual(len(payload.sections[0].rows), 6)
                continue
            with self.subTest(case=case):
                result = ConfigurableDocumentRenderer.render_with_print_profile(
                    payload,
                    custom_ticket_layout(),
                    ticket_paper_preset("EXACT_A4_SIDE_BY_SIDE"),
                    preview=True,
                )
                with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
                    self.assertIn("FICTIONAL SAMPLE", pdf[0].get_text())
                    if case == "amount":
                        self.assertIn("9876543.21", pdf[0].get_text())
                    if case == "tamil":
                        self.assertTrue(
                            any("Tamil" in font[3] for font in pdf[0].get_fonts())
                        )
                with self.assertRaises(DocumentAssetError):
                    ConfigurableDocumentRenderer.render_with_print_profile(
                        payload,
                        custom_ticket_layout(),
                        ticket_paper_preset("EXACT_A4_SIDE_BY_SIDE"),
                    )

    def test_dense_case_reports_overflow_instead_of_dropping_collateral(self):
        from apps.tenant_apps.loans.documents import DocumentLayoutValidator

        payload = sample_ticket_payload(workspace_id=7, case="dense")
        result = ConfigurableDocumentRenderer.render_with_print_profile(
            payload,
            custom_ticket_layout(),
            ticket_paper_preset("PREPRINTED_A5_BOTH_SIMPLEX"),
            preview=True,
        )
        with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
            for page in pdf:
                for index in range(1, 6):
                    self.assertIn(f"Sample chain {index}", page.get_text())
        definition = custom_ticket_layout().canonical_dict()
        next(block for block in definition["blocks"] if block["type"] == "table")[
            "height_mm"
        ] = 5
        with self.assertRaisesRegex(ValueError, "(overflow|exceed|fit)"):
            ConfigurableDocumentRenderer.render_with_print_profile(
                payload,
                DocumentLayoutValidator.load(definition),
                ticket_paper_preset("PREPRINTED_A5_BOTH_SIMPLEX"),
                preview=True,
            )

    def test_custom_photo_layout_previews_with_fictional_placeholders_for_all_stock(
        self,
    ):
        from apps.tenant_apps.loans.documents import DocumentAssetError

        for key, _label in (
            *TICKET_PAPER_PRESETS,
            *TICKET_EXACT_PRESETS,
            *TICKET_PREPRINTED_PRESETS,
        ):
            with self.subTest(preset=key):
                profile = ticket_paper_preset(key)
                result = ConfigurableDocumentRenderer.render_with_print_profile(
                    sample_ticket_payload(workspace_id=7),
                    custom_ticket_layout(),
                    profile,
                    preview=True,
                )
                with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
                    text = "\n".join(page.get_text() for page in pdf)
                    self.assertEqual(text.count("Photo sample"), 4)
                    self.assertIn("FICTIONAL SAMPLE", text)
                    self.assertEqual(len(pdf), 1 if "SIDE_BY_SIDE" in key else 2)
                with self.assertRaises(DocumentAssetError):
                    ConfigurableDocumentRenderer.render_with_print_profile(
                        sample_ticket_payload(workspace_id=7),
                        custom_ticket_layout(),
                        profile,
                    )

    def test_preprinted_design_guide_never_enters_print_preview(self):
        from apps.tenant_apps.loans.documents import (
            DocumentAssetValidator,
            DocumentLayoutValidator,
        )

        with fitz.open() as pdf:
            page = pdf.new_page(width=148 * 72 / 25.4, height=210 * 72 / 25.4)
            page.insert_text((20, 100), "FICTIONAL STATIONERY GUIDE")
            guide = DocumentAssetValidator.validate(
                key="sample.guide",
                kind="BACKGROUND",
                content=pdf.tobytes(),
                workspace_id=7,
            )
        definition = custom_ticket_layout().canonical_dict()
        definition["surfaces"] = {
            "backgrounds": {"original_front": guide.key, "duplicate_front": guide.key}
        }
        for design in (False, True):
            result = ConfigurableDocumentRenderer.render_with_print_profile(
                sample_ticket_payload(workspace_id=7),
                DocumentLayoutValidator.load(definition),
                ticket_paper_preset("PREPRINTED_A5_BOTH_SIMPLEX"),
                preview=True,
                design_preview=design,
                assets=(guide,),
            )
            with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
                text = "\n".join(page.get_text() for page in pdf)
                self.assertEqual("FICTIONAL STATIONERY GUIDE" in text, design)
                self.assertIn("Photo sample", text)

    def test_long_sample_has_complete_collateral_without_reading_a_source(self):
        payload = sample_ticket_payload(workspace_id=7, case="long")
        result = ConfigurableDocumentRenderer.render_with_print_profile(
            payload,
            custom_ticket_layout(),
            ticket_paper_preset("PREPRINTED_A5_BOTH_SIMPLEX"),
            preview=True,
        )
        with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 2)
            for page in pdf:
                for index in range(1, 4):
                    self.assertIn(f"Sample gold chain {index}", page.get_text())
        with self.assertRaises(ValueError):
            sample_ticket_payload(workspace_id=7, case="private-customer")

    def test_ready_made_sample_is_customer_facing_and_matches_each_paper_preset(self):
        payload = sample_ticket_payload(workspace_id=7)
        for key, _label in TICKET_PAPER_PRESETS:
            with self.subTest(preset=key):
                profile = ticket_paper_preset(key)
                result = ConfigurableDocumentRenderer.render_with_print_profile(
                    payload,
                    setup_ticket_layout(),
                    profile,
                    preview=True,
                )
                with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
                    self.assertEqual(len(pdf), 1 if key == "A4_SIDE_BY_SIDE" else 2)
                    self.assertAlmostEqual(
                        pdf[0].rect.width * 25.4 / 72,
                        297 if key == "A4_SIDE_BY_SIDE" else 148,
                        places=0,
                    )
                    text = "\n".join(page.get_text() for page in pdf)
                    self.assertIn("FICTIONAL SAMPLE", text)
                    self.assertIn("SAMPLE-00001", text)
                    self.assertIn("Sample gold chain", text)
                    self.assertIn("ORIGINAL", text)
                    self.assertIn("DUPLICATE", text)
                    self.assertNotIn("Workspace:7", text)
                    self.assertNotIn("fictional-sample-not-approval-evidence", text)

    def _request(self, query):
        request = RequestFactory().get("/preview.pdf", query)
        request.loans_workspace = SimpleNamespace(pk=7)
        request.loans_workspace_access = SimpleNamespace(require=lambda action: None)
        request.user = SimpleNamespace(pk=1)
        return request

    def test_schema_three_selected_profile_controls_preview_geometry(self):
        layout = starter_layout("loan_ticket", schema_version=3)
        revision = SimpleNamespace(
            definition=layout.canonical_dict(),
            layout=SimpleNamespace(document_type="loan_ticket"),
        )
        profile = SimpleNamespace(
            definition=built_in_print_profile("A4_SIDE_BY_SIDE").canonical_dict()
        )
        request = self._request({"sample": "1", "profile": "42"})
        with (
            patch.object(views, "_document_revision", return_value=revision),
            patch.object(views, "_revision_assets", return_value=()),
            patch.object(views, "get_object_or_404", return_value=profile) as lookup,
        ):
            result = inspect.unwrap(views.document_layout_preview)(request, 5)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result["X-Rokkad-Sample"], "true")
        self.assertEqual(lookup.call_args.kwargs["workspace"], request.loans_workspace)
        self.assertEqual(lookup.call_args.kwargs["state__in"], ["DRAFT", "PUBLISHED"])
        with fitz.open(stream=result.content, filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 1)
            self.assertAlmostEqual(pdf[0].rect.width * 25.4 / 72, 297, places=0)

    def test_schema_three_real_preview_resolves_series_profile(self):
        revision = SimpleNamespace(
            definition=starter_layout("loan_ticket", schema_version=3).canonical_dict()
        )
        loan = SimpleNamespace(series=object())
        request = self._request({})
        resolved = SimpleNamespace(definition=built_in_print_profile("A4_SIDE_BY_SIDE"))
        with (
            patch.object(views, "_document_revision", return_value=revision),
            patch.object(
                views,
                "_preview_document_payload",
                return_value=sample_ticket_payload(workspace_id=7),
            ),
            patch.object(views, "_revision_assets", return_value=()),
            patch.object(views, "get_object_or_404", return_value=loan),
            patch.object(
                views.LoanDocumentPrintProfileService, "resolve", return_value=resolved
            ) as resolve,
        ):
            result = inspect.unwrap(views.document_layout_preview)(request, 5)
        self.assertEqual(result.status_code, 200)
        resolve.assert_called_once_with(
            workspace=request.loans_workspace,
            document_type="loan_ticket",
            series=loan.series,
        )
        with fitz.open(stream=result.content, filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 1)

    def test_sample_never_uses_a_real_loan_and_conflicting_source_is_rejected(self):
        revision = SimpleNamespace(
            definition=setup_ticket_layout().canonical_dict(),
            layout=SimpleNamespace(document_type="loan_ticket"),
        )
        for query, status in (
            ({"sample": "1", "preset": "A4_SIDE_BY_SIDE"}, 200),
            ({"sample": "1", "loan": "19"}, 400),
            ({"sample": "1", "preset": "unknown"}, 409),
            ({"sample": "1", "preset": "A4_SIDE_BY_SIDE", "profile": "1"}, 400),
        ):
            with (
                self.subTest(query=query),
                patch.object(views, "_document_revision", return_value=revision),
                patch.object(views, "_revision_assets", return_value=()),
                patch.object(views, "_preview_document_payload") as real_payload,
                patch.object(views, "prepare_ticket_document") as prepare,
            ):
                result = inspect.unwrap(views.document_layout_preview)(
                    self._request(query), 5
                )
                self.assertEqual(result.status_code, status)
                real_payload.assert_not_called()
                prepare.assert_not_called()
