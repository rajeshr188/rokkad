"""Native tickets use the same four physical profiles and asset boundary."""

from dataclasses import replace
from unittest import TestCase
import fitz
from django.test import override_settings
from reportlab.lib.units import mm
from ..documents import (
    ConfigurableDocumentRenderer as Renderer,
    DocumentLayoutValidator,
)
from ..documents.standard import PAPERS, generate_faces
from ..documents.standard_faces import Shop
from ..documents.ticket_setup import sample_ticket_payload, ticket_paper_preset


class StandardFacesTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.layout, cls.assets = generate_faces(
            7,
            Shop(
                "Example Finance",
                "மலர் அடகு வியாபாரம்",
                "Sample Road, Madurai",
                "",
                "",
                "DEMO-8888",
            ),
            dict(
                version=1,
                identity="a" * 64,
                licence="b" * 64,
                regional="",
                branding="none",
            ),
        )

    def render(self, paper=PAPERS[0][0], case="standard", assets=None, payload=None):
        return Renderer.render_with_print_profile(
            payload or sample_ticket_payload(workspace_id=7, case=case),
            self.layout,
            ticket_paper_preset(paper),
            preview=True,
            assets=self.assets if assets is None else assets,
        )

    def test_compositions_and_pairing(self):
        self.assertEqual(
            self.layout, DocumentLayoutValidator.load(self.layout.canonical_dict())
        )
        for (key, _), count in zip(PAPERS, [2, 1, 2, 4], strict=True):
            with (
                self.subTest(key=key),
                fitz.open(stream=self.render(key).pdf, filetype="pdf") as doc,
            ):
                self.assertEqual(len(doc), count)
                self.assertAlmostEqual(
                    doc[0].rect.width / mm, 297 if "A4" in key else 148, places=1
                )
                self.assertAlmostEqual(doc[0].rect.height / mm, 210, places=1)
                self.assertIn("Original", doc[0].get_text())
                self.assertIn(
                    "Duplicate", doc[0 if "A4" in key else count // 2].get_text()
                )
                if "DUPLEX" in key:
                    self.assertIn("Conditions", doc[1].get_text())
                    self.assertNotIn("12% per annum", doc[1].get_text())
                    self.assertIn(
                        "D3", doc[-1].get_text().replace(" ", "").replace("-", "")
                    )

    def test_media_boundary_and_physical_restrictions(self):
        for key in ("A4_SIDE_BY_SIDE", "PREPRINTED_A5_BOTH_SIMPLEX"):
            with self.assertRaises(ValueError):
                self.render(key)
        for change in [dict(workspace_id=8), dict(content=b"bad")]:
            with self.assertRaises(ValueError):
                self.render(
                    assets=(replace(self.assets[0], **change), *self.assets[1:])
                )
        with self.assertRaises(ValueError):
            self.render(assets=self.assets[:-1])
        with self.assertRaisesRegex(ValueError, "fixed"):
            data = self.layout.canonical_dict()
            data["blocks"][0]["x_mm"] = 2
            DocumentLayoutValidator.load(data)

    def test_variable_content_and_failure(self):
        for case in ("tamil", "missing_photo", "address", "long", "dense"):
            with self.subTest(case=case):
                self.assertTrue(self.render(case=case).pdf)
        payload = sample_ticket_payload(workspace_id=7)
        for key in (
            "borrower.name",
            "borrower.address",
            "collateral.description_lines",
            "loan.principal_words",
        ):
            fields = tuple(
                replace(f, value="தமிழ் sample " * 120) if f.key == key else f
                for f in payload.fields
            )
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(ValueError, "does not fit"),
            ):
                self.render(payload=replace(payload, fields=fields))

    @override_settings(STANDARD_TICKET_PRACTICE=False)
    def test_production_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "sample-only"):
            Renderer.render_with_print_profile(
                sample_ticket_payload(workspace_id=7),
                self.layout,
                ticket_paper_preset(PAPERS[0][0]),
                assets=self.assets,
            )

    def test_large_amount_and_long_licence_with_wide_logo(self):
        from io import BytesIO
        from PIL import Image
        from ..documents.standard_faces import stationery

        logo = BytesIO()
        Image.new("RGB", (800, 112), "navy").save(logo, "PNG")
        shop = Shop(
            "Southern District Community Finance and Pawn Brokers",
            "மலர் அடகு வியாபாரம்",
            "42, Fictional Market Road, North Gate, Madurai · 625001",
            "",
            "Sample Proprietor",
            "DEMO-2026-REG-40011223344",
            logo.getvalue(),
            "0000000000",
        )
        self.assertTrue(stationery(shop, False))
        self.assertTrue(self.render(case="amount").pdf)
        for field in ("licence", "name", "address", "tamil"):
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(ValueError, "does not fit"),
            ):
                stationery(replace(shop, **{field: "X" * 480}), False)
