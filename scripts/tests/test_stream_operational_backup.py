from contextlib import contextmanager
import hashlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import publish_operational_backup as publisher


class MultipartStore:
    def __init__(self):
        self.parts = []
        self.completed = False
        self.aborted = False
        self.fail_part = False

    def create_multipart_upload(self, **kwargs):
        return {"UploadId": "test-upload"}

    def upload_part(self, *, Body, PartNumber, **kwargs):
        if self.fail_part and PartNumber == 2:
            raise OSError("injected transfer failure")
        self.parts.append(Body)
        return {"ETag": str(PartNumber)}

    def complete_multipart_upload(self, **kwargs):
        self.completed = True

    def abort_multipart_upload(self, **kwargs):
        self.aborted = True
        self.parts.clear()


class StreamingUploadTests(unittest.TestCase):
    def setUp(self):
        self.client = MultipartStore()
        self.payload = publisher.AGE_HEADER + b"x" * 60

    def upload(self, check_source=lambda: None, *, fail_encryption=False):
        @contextmanager
        def stream(*args):
            yield io.BytesIO(self.payload)
            if fail_encryption:
                raise ValueError("injected encryption failure")

        with (
            patch.object(publisher, "PART_BYTES", 32),
            patch.object(publisher, "encrypted_stream", stream),
        ):
            return publisher.upload_encrypted(
                self.client, "test.age", None, {}, "test-recipient", check_source
            )

    def test_streams_equal_sized_parts_and_hashes_exact_bytes(self):
        digest, size = self.upload()
        self.assertEqual(
            self.client.parts,
            [self.payload[:32], self.payload[32:64], self.payload[64:]],
        )
        self.assertEqual(digest, hashlib.sha256(self.payload).hexdigest())
        self.assertEqual(size, len(self.payload))
        self.assertTrue(self.client.completed)

    def test_failed_part_aborts_and_next_attempt_can_complete(self):
        self.client.fail_part = True
        with self.assertRaises(OSError):
            self.upload()
        self.assertTrue(self.client.aborted)
        self.assertFalse(self.client.completed)
        self.client.fail_part = False
        self.upload()
        self.assertTrue(self.client.completed)

    def test_encryption_failure_aborts_before_completion(self):
        with self.assertRaises(ValueError):
            self.upload(fail_encryption=True)
        self.assertTrue(self.client.aborted)
        self.assertFalse(self.client.completed)

    def test_changed_source_aborts_before_completion(self):
        def changed():
            raise ValueError("source changed")

        with self.assertRaises(ValueError):
            self.upload(changed)
        self.assertTrue(self.client.aborted)
        self.assertFalse(self.client.completed)
