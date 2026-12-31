"""Shared native ZIP safeguards, using only synthetic in-memory archives."""

import hashlib
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from django.test import SimpleTestCase

from apps.tenant_apps.loans.services import khata_recovery, pawn_recovery
from apps.tenant_apps.loans.services.native_archive import write_archive


class NativeArchiveTests(SimpleTestCase):
    services = (pawn_recovery, khata_recovery)

    def archive(self, service, files=None):
        manifest = dict(
            format=service.FORMAT,
            schema={"Example": ["id"]},
            guards_sha256="guards",
            tables={"Example": [{"id": 1}]},
        )
        return write_archive(
            manifest, files or {}, label="Test", max_bytes=service.MAX_BYTES
        )

    def test_rejects_other_format_before_database_checks(self):
        for source, target in (self.services, self.services[::-1]):
            content = self.archive(source)
            with (
                self.subTest(source=source.FORMAT),
                patch.object(target, "_schema") as schema,
                patch.object(target, "_guards") as guards,
                self.assertRaisesRegex(ValueError, "Unsupported recovery format"),
            ):
                target._read(content, hashlib.sha256(content).hexdigest())
            schema.assert_not_called()
            guards.assert_not_called()

    def test_rejects_unsafe_media_paths_and_oversized_expansion(self):
        for service in self.services:
            content = self.archive(service, {"../other": b"fixture"})
            with (
                self.subTest(service=service.FORMAT),
                self.assertRaisesRegex(ValueError, "Unsafe archive"),
            ):
                service._read(content, hashlib.sha256(content).hexdigest())
            content = self.archive(service, {"photo": bytes(4096)})
            with (
                self.subTest(service=service.FORMAT),
                patch.object(service, "MAX_BYTES", len(content)),
                self.assertRaisesRegex(ValueError, "expanded archive"),
            ):
                service._read(content, hashlib.sha256(content).hexdigest())

    def test_rejects_changed_media_even_with_a_matching_outer_checksum(self):
        for service in self.services:
            with ZipFile(BytesIO(self.archive(service, {"photo": b"one"}))) as original:
                manifest = original.read("manifest.json")
            stream = BytesIO()
            with ZipFile(stream, "w") as archive:
                archive.writestr("manifest.json", manifest)
                archive.writestr("media/photo", b"two")
            content = stream.getvalue()
            with (
                self.subTest(service=service.FORMAT),
                patch.object(service, "_schema", return_value={"Example": ["id"]}),
                patch.object(service, "_guards", return_value="guards"),
                self.assertRaisesRegex(ValueError, "media bytes differ"),
            ):
                service._read(content, hashlib.sha256(content).hexdigest())
