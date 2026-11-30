from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.verify_pawn_recovery_pair import verify_pair, verify_receipt


class PawnRecoveryPairTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        root = Path(folder)
        self.dump = root / "database.dump"
        self.dump.write_bytes(b"fictional PostgreSQL dump")
        self.archive = root / "media.zip"
        self.restored = root / "restored"
        self.restored.mkdir()
        self.key = "tickets/sample.pdf"
        self.content = b"fictional ticket"
        self.references = {self.key: sha256(self.content).hexdigest()}
        self.target = self.restored / self.key
        self.target.parent.mkdir()
        self.target.write_bytes(self.content)
        with ZipFile(self.archive, "w") as archive:
            archive.writestr(self.key, self.content)

    def observed(self):
        return verify_pair(self.dump, self.archive, self.restored, self.references)

    def test_matching_receipt_checks_records_and_media(self):
        receipt = self.observed()
        self.assertEqual(receipt["media_objects"], 1)
        self.assertEqual(receipt["database_media_hashes_checked"], 1)
        self.assertEqual(receipt["media_bytes"], len(self.content))
        self.assertEqual(
            verify_receipt(
                self.dump, self.archive, self.restored, self.references, receipt
            ),
            receipt,
        )
        self.dump.write_bytes(b"different database checkpoint")
        with self.assertRaisesRegex(ValueError, "protected receipt"):
            verify_receipt(
                self.dump, self.archive, self.restored, self.references, receipt
            )

    def test_wrong_reference_keys_and_tampered_media_are_rejected(self):
        self.references["missing.pdf"] = None
        with self.assertRaisesRegex(ValueError, "differ from the restored database"):
            self.observed()
        self.references.pop("missing.pdf")
        self.target.write_bytes(b"x" * len(self.content))
        with self.assertRaisesRegex(ValueError, "hash differs from the archive"):
            self.observed()
        self.target.write_bytes(self.content)
        self.references[self.key] = "0" * 64
        with self.assertRaisesRegex(ValueError, "hash recorded in the database"):
            self.observed()

    def test_unsafe_member_is_rejected_before_reading_it(self):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("../outside.pdf", self.content)
        self.references = {"../outside.pdf": None}
        with self.assertRaisesRegex(ValueError, "unsafe object key"):
            self.observed()

    def test_restore_with_an_extra_object_is_rejected(self):
        (self.restored / "unrelated.pdf").write_bytes(b"fictional extra media")
        with self.assertRaisesRegex(ValueError, "tree differs from the archive keys"):
            self.observed()
