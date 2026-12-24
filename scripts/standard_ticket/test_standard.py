"""No database, reference templates or private assets are needed."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import fitz
from reportlab.lib.units import mm

from .__main__ import BASE, ALT, generate, stationery


class StandardProofTests(TestCase):
    def test_sheet_contracts_and_copy_specific_footer(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            generate(out)
            fronts = []
            for name, width, count in [
                ("A-front-a4", 297, 1),
                ("B-duplex-a4", 297, 2),
                ("C-separate-a5", 148, 2),
                ("C-duplex-a5", 148, 4),
                ("D-alternate-a4", 297, 2),
            ]:
                with self.subTest(name=name), fitz.open(out / (name + ".pdf")) as doc:
                    self.assertEqual(len(doc), count)
                    for page in doc:
                        self.assertAlmostEqual(page.rect.width / mm, width, places=1)
                        self.assertAlmostEqual(page.rect.height / mm, 210, places=1)
                        self.assertFalse(
                            any(
                                c[1] == 0
                                for span in page.get_texttrace()
                                for c in span["chars"]
                            )
                        )
                        for block in page.get_text("blocks"):
                            self.assertTrue(page.rect.contains(fitz.Rect(block[:4])))
                    first = doc[0]
                    if width == 297:
                        if name.startswith(("A-", "B-")):
                            fronts.append(first.get_pixmap().samples)
                        left = fitz.Rect(0, 0, first.rect.width / 2, first.rect.height)
                        right = fitz.Rect(
                            left.width, 0, first.rect.width, first.rect.height
                        )
                        original = first.get_text(clip=left)
                        duplicate = first.get_text(clip=right)
                        if count == 2:
                            self.assertIn("Conditions", doc[1].get_text(clip=left))
                            self.assertIn("D3", doc[1].get_text(clip=right))
                    else:
                        original = first.get_text()
                        duplicate = doc[2 if count == 4 else 1].get_text()
                        if count == 4:
                            self.assertIn("Conditions", doc[1].get_text())
                            self.assertIn("D3", doc[3].get_text())
                    shop = ALT if name.startswith("D-") else BASE
                    self.assertIn("Original Copy", original)
                    self.assertIn("Duplicate Copy", duplicate)
                    self.assertIn("redeemed", duplicate)
                    self.assertNotIn("redeemed", original)
                    for content in (original, duplicate):
                        self.assertIn(shop.name, content)
                        self.assertIn(shop.licence, content)
                        self.assertIn("FICTIONAL SAMPLE", content)
                        self.assertIn("60,000", content)
                        self.assertIn("22 ct", content)
                    self.assertIn(shop.tamil, first.get_text())
                    self.assertEqual(
                        len(first.get_image_info()),
                        6 if name.startswith("D-") else 4 if width == 297 else 2,
                    )
            self.assertEqual(fronts[0], fronts[1])

    def test_extreme_text_is_rejected_instead_of_clipped(self):
        with self.assertRaisesRegex(ValueError, "does not fit"):
            stationery(replace(BASE, name="Long business name " * 100), False)
