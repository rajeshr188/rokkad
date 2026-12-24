"""Synthetic counter references. No customer or production assets."""

from dataclasses import replace
from io import BytesIO

import fitz
from django.test import SimpleTestCase
from PIL import Image
from reportlab.lib.units import mm

from ..documents import (
    ConfigurableDocumentRenderer,
    DocumentAssetValidator,
    DocumentLayoutValidator,
)
from ..documents.ticket_setup import (
    custom_ticket_layout,
    sample_ticket_payload,
    ticket_paper_preset,
)


CONTACT = "\n".join(
    (
        "Sample Owner Fictional A",
        "Relation: Sample Parent",
        "Flat 12 Sample Street West",
        "Sample District, S 600001",
    )
)


def reference(preprinted):
    definition = custom_ticket_layout().canonical_dict()
    definition.update(require_interest_rate=False, business_name_preprinted=preprinted)
    payload = sample_ticket_payload(workspace_id=7)
    assets = []
    backgrounds = {}
    signatures = {}
    for copy in ("ORIGINAL", "DUPLICATE"):
        if preprinted:
            signatures[copy] = dict(source="PREPRINTED", asset_key="", sha256="")
            continue
        with fitz.open() as pdf:
            page = pdf.new_page(width=148 * mm, height=210 * mm)
            page.insert_text((12 * mm, 24 * mm), f"SAMPLE ART {copy}")
            page.insert_text((12 * mm, 185 * mm), "Signature area")
            art = DocumentAssetValidator.validate(
                key=copy.lower(),
                kind="BACKGROUND",
                content=pdf.tobytes(),
                workspace_id=7,
            )
            assets.append(art)
            backgrounds[copy.lower() + "_front"] = art.key
            signatures[copy] = dict(
                source="BACKGROUND", asset_key=art.key, sha256=art.sha256
            )
    definition["signature_areas"] = signatures
    if backgrounds:
        definition["surfaces"] = {"backgrounds": backgrounds}
    blocks = []
    for block in definition["blocks"]:
        key = block.get("binding")
        if block["type"] == "signature" or key == "loan.monthly_interest_rate":
            continue
        if preprinted and key == "workspace.name":
            continue
        if key == "borrower.display":
            block.update(
                show_label=False,
                binding="borrower.contact_block",
                x_mm=40,
                y_mm=50,
                width_mm=60,
                height_mm=30,
                padding_pt=6,
                font_size_pt=12 if preprinted else 10,
            )
        if key == "loan.number" and block["type"] == "field":
            block.update(width_mm=30, show_label=False)
        if key == "loan.date":
            block.update(x_mm=101, width_mm=42, y_mm=40, show_label=False)
        if preprinted and key == "borrower.display":
            blocks.append(dict(block, copy_scope="DUPLICATE", x_mm=45))
            block.update(copy_scope="ORIGINAL")
        blocks.append(block)
    definition["blocks"] = blocks
    media = []
    for i, item in enumerate(payload.media):
        buf = BytesIO()
        Image.new("RGB", (90, 90), ("navy", "teal")[i]).save(buf, "PNG")
        asset = DocumentAssetValidator.validate(
            key=f"photo{i}",
            kind="IMAGE",
            content=buf.getvalue(),
            workspace_id=7,
        )
        assets.append(asset)
        media.append(replace(item, status="AVAILABLE", asset_key=asset.key))
    payload = replace(
        payload,
        media=tuple(media),
        fields=tuple(
            replace(f, value=CONTACT) if f.key == "borrower.contact_block" else f
            for f in payload.fields
        ),
    )
    layout = DocumentLayoutValidator.load(definition)
    profile = ticket_paper_preset(
        "PREPRINTED_A5_BOTH_SIMPLEX" if preprinted else "EXACT_A4_SIDE_BY_SIDE"
    )
    return payload, layout, profile, tuple(assets)


class CounterReferenceTests(SimpleTestCase):
    def test_blank_duplex_and_reverse_preprinted_share_front(self):
        from apps.tenant_apps.loans.documents.print_profiles import (
            built_in_print_profile,
        )

        payload, layout, profile, assets = reference(False)
        definition = layout.canonical_dict()
        for key, label in (
            ("original_back", "Sample terms"),
            ("duplicate_back", "Sample D3"),
        ):
            with fitz.open() as pdf:
                pdf.new_page(width=148 * mm, height=210 * mm).insert_text(
                    (50, 60), label
                )
                art = DocumentAssetValidator.validate(
                    key=key, kind="BACKGROUND", content=pdf.tobytes(), workspace_id=7
                )
            assets += (art,)
            definition["surfaces"]["backgrounds"][key] = key
        layout = DocumentLayoutValidator.load(definition)

        def render(composition):
            paper = replace(
                built_in_print_profile(composition),
                scaling_policy=profile.scaling_policy,
            )
            result = ConfigurableDocumentRenderer.render_with_print_profile(
                payload, layout, paper, assets=assets, preview=False
            )
            return fitz.open(stream=result.pdf, filetype="pdf")

        with (
            render("A4_SIDE_BY_SIDE") as front,
            render("A4_SIDE_BY_SIDE_DUPLEX") as duplex,
        ):
            self.assertEqual((len(front), len(duplex)), (1, 2))
            self.assertEqual(
                front[0].get_pixmap().samples, duplex[0].get_pixmap().samples
            )
            self.assertLess(
                duplex[1].search_for("Sample terms")[0].x0, duplex[1].rect.width / 2
            )
            self.assertGreater(
                duplex[1].search_for("Sample D3")[0].x0, duplex[1].rect.width / 2
            )
        with render("A5_BOTH_DUPLEX") as split:
            self.assertEqual(len(split), 4)
            self.assertIn("Sample terms", split[1].get_text())
            self.assertIn("Sample D3", split[3].get_text())

    def test_large_bound_photo_is_resampled_once_without_changing_source_or_frame(self):
        from unittest.mock import patch
        from hashlib import sha256

        for stock in (True, False):
            payload, layout, profile, assets = reference(stock)
            buf = BytesIO()
            Image.new("RGB", (2000, 1500), "teal").save(buf, "JPEG")
            source = DocumentAssetValidator.validate(
                key="photo0",
                kind="IMAGE",
                content=buf.getvalue(),
                workspace_id=7,
            )
            assets = tuple(source if a.key == source.key else a for a in assets)
            with patch.object(
                Image.Image,
                "thumbnail",
                autospec=True,
                side_effect=Image.Image.thumbnail,
            ) as resize:
                result = ConfigurableDocumentRenderer.render_with_print_profile(
                    payload,
                    layout,
                    profile,
                    assets=assets,
                    preview=False,
                )
            self.assertEqual(resize.call_count, 1)
            self.assertIn("photo450", result.renderer_version)
            self.assertEqual(
                dict(result.asset_hashes)[source.key],
                sha256(buf.getvalue()).hexdigest(),
            )
            self.assertEqual(source.content, buf.getvalue())
            with fitz.open(stream=result.pdf, filetype="pdf") as doc:
                images = [im for page in doc for im in page.get_image_info()]
                photos = [im for im in images if im["width"] > 100]
                self.assertEqual(len(photos), 2)
                for im in photos:
                    self.assertEqual((im["width"], im["height"]), (425, 319))
                    frame = fitz.Rect(im["bbox"])
                    self.assertAlmostEqual(frame.width / mm, 24, places=2)
                    self.assertAlmostEqual(frame.height / mm, 18, places=2)
                self.assertEqual(sum(im["width"] == 90 for im in images), 2)

    def test_counter_output_and_print_preview(self):
        self.assertEqual(len(CONTACT), 101)
        for stock in (False, True):
            payload, layout, profile, assets = reference(stock)
            expected = []
            for preview in (False, True):
                result = ConfigurableDocumentRenderer.render_with_print_profile(
                    payload,
                    layout,
                    profile,
                    assets=assets,
                    preview=preview,
                )
                with fitz.open(stream=result.pdf, filetype="pdf") as doc:
                    self.assertEqual(len(doc), 2 if stock else 1)
                    for i, name in enumerate(("ORIGINAL", "DUPLICATE")):
                        page = doc[i if stock else 0]
                        self.assertAlmostEqual(
                            page.rect.width / mm, 148 if stock else 297, places=1
                        )
                        self.assertAlmostEqual(page.rect.height / mm, 210, places=1)
                        offset = 0 if stock else 0.25 + 148.5 * i

                        def frame(x, y, width, height):
                            return fitz.Rect(
                                (x + offset) * mm,
                                y * mm,
                                (x + offset + width) * mm,
                                (y + height) * mm,
                            )

                        self.assertIn(name, page.get_text(clip=frame(7, 1, 100, 8)))
                        self.assertEqual("SAMPLE ART" in page.get_text(), not stock)
                        if not stock:
                            self.assertIn(
                                "SAMPLE ART " + name,
                                page.get_text(clip=frame(10, 18, 100, 8)),
                            )
                            self.assertIn(
                                "Signature area",
                                page.get_text(clip=frame(10, 178, 100, 10)),
                            )
                        else:
                            self.assertNotIn("Signature area", page.get_text())
                        x = 40 + (5 * i if stock else 0)
                        rect = frame(x, 50, 60, 30)
                        self.assertIn(CONTACT, page.get_text(clip=rect))
                        if not stock:
                            spans = [
                                span
                                for b in page.get_text("dict", clip=rect)["blocks"]
                                for line in b.get("lines", [])
                                for span in line["spans"]
                                if "Owner" in span["text"]
                            ]
                            self.assertAlmostEqual(spans[0]["size"], 10, places=1)
                        contact = page.search_for("Owner", clip=rect)[0]
                        self.assertTrue(rect.contains(contact))
                        images = [
                            fitz.Rect(im["bbox"])
                            for im in page.get_image_info()
                            if frame(113, 54, 26, 121).contains(fitz.Rect(im["bbox"]))
                        ]
                        self.assertEqual(len(images), 2)
                        for image, y in zip(images, (55, 150)):
                            self.assertTrue(frame(113, y - 1, 26, 26).contains(image))
                        qr = [
                            p["rect"]
                            for p in page.get_drawings()
                            if frame(8, 151, 20, 20).contains(p["rect"])
                        ]
                        self.assertGreater(len(qr), 50)
                        geometry = (contact, images, qr)
                        if preview:
                            self.assertEqual(geometry, expected[i])
                        else:
                            expected.append(geometry)
