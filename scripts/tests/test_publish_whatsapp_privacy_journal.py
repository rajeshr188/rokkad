"""Fictional encrypted journal and fake object store; no provider/network IO."""

import copy
import io
import json
import os
from pathlib import Path
import secrets
import tempfile
import unittest
import uuid

from botocore.exceptions import ClientError

from apps.platform_whatsapp.privacy_journal import Journal, JournalError, canonical
from scripts import publish_whatsapp_privacy_journal as publisher


class Store:
    def __init__(self):
        self.objects = {}
        self.puts = 0
        self.denied = False
        self.corrupt = False
        self.race = False

    def get_object(self, *, Bucket, Key):
        assert Bucket == publisher.BUCKET
        if self.denied:
            raise ClientError({"Error": {"Code": "AccessDenied"}}, "GetObject")
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        data = self.objects[Key]
        if self.corrupt:
            data = b"x" + data[1:]
        return {"Body": io.BytesIO(data), "ContentLength": len(data)}

    def put_object(self, *, Bucket, Key, Body, IfNoneMatch, ContentType):
        assert Bucket == publisher.BUCKET and IfNoneMatch == "*"
        assert ContentType == "application/octet-stream"
        if self.race:
            self.objects[Key] = Body
        if Key in self.objects:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        self.objects[Key] = Body
        self.puts += 1


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.key, self.lineage = secrets.token_bytes(32), str(uuid.uuid4())
        self.journal = self.journal_at("source")
        self.journal.initialize()
        self.journal.append("withdrawal", {"contact_id": 17, "revision": 4})
        self.store = Store()

    def journal_at(self, name, **kwargs):
        directory = self.root / name
        directory.mkdir()
        return Journal(
            path=directory / "journal.bin",
            checkpoint=directory / "checkpoint.json",
            key=kwargs.get("key", self.key),
            lineage=kwargs.get("lineage", self.lineage),
        )

    def test_publish_readback_idempotent_and_restore_twice_refused(self):
        receipt = publisher.publish(self.store, self.journal)
        self.assertEqual(receipt, publisher.publish(self.store, self.journal))
        self.assertEqual(self.store.puts, 2)
        self.assertEqual(len(self.store.objects), 2)
        self.assertFalse(
            any(b"contact_id" in data for data in self.store.objects.values())
        )
        target = self.journal_at("restored")
        publisher.restore(self.store, receipt, target)
        self.assertEqual(target.read(), self.journal.read())
        with self.assertRaises(ValueError):
            publisher.restore(self.store, receipt, target)
        self.assertFalse(target.path.with_name("journal.bin.lock").exists())

    def test_concurrent_identical_immutable_upload_is_verified(self):
        self.store.race = True
        receipt = publisher.publish(self.store, self.journal)
        publisher.download(self.store, receipt, self.key, self.lineage)

    def test_conflicting_remote_evidence_never_replaced(self):
        receipt = publisher.publish(self.store, self.journal)
        object_key = receipt["objects"]["journal.bin"]["key"]
        self.store.objects[object_key] = b"corrupted evidence"
        with self.assertRaises(ValueError):
            publisher.publish(self.store, self.journal)
        self.assertEqual(self.store.objects[object_key], b"corrupted evidence")

    def test_readback_corruption_fails(self):
        self.store.corrupt = True
        with self.assertRaises(ValueError):
            publisher.publish(self.store, self.journal)

    def test_access_denial_is_not_missing(self):
        self.store.denied = True
        with self.assertRaises(ClientError):
            publisher.publish(self.store, self.journal)
        self.assertEqual(self.store.puts, 0)

    def test_missing_remote_artifact_blocks_restore_without_partial_files(self):
        receipt = publisher.publish(self.store, self.journal)
        del self.store.objects[receipt["objects"]["checkpoint.json"]["key"]]
        target = self.journal_at("missing")
        with self.assertRaises(ClientError):
            publisher.restore(self.store, receipt, target)
        self.assertFalse(target.path.exists())
        self.assertFalse(target.checkpoint.exists())

    def test_independent_receipt_detects_stale_snapshot_substitution(self):
        old = publisher.publish(self.store, self.journal)
        self.journal.append("withdrawal", {"contact_id": 18, "revision": 5})
        latest = publisher.publish(self.store, self.journal)
        self.assertEqual(latest["sequence"], 2)
        for name, spec in latest["objects"].items():
            self.store.objects[spec["key"]] = self.store.objects[
                old["objects"][name]["key"]
            ]
        with self.assertRaises(ValueError):
            publisher.download(self.store, latest, self.key, self.lineage)
        # An honestly older receipt still verifies: latest custody is an operator gate.
        publisher.download(self.store, old, self.key, self.lineage)

    def test_receipt_tampering_wrong_key_and_lineage_fail(self):
        receipt = publisher.publish(self.store, self.journal)
        tampered = copy.deepcopy(receipt)
        tampered["sequence"] += 1
        cases = [
            (tampered, self.key, self.lineage),
            (receipt, secrets.token_bytes(32), self.lineage),
            (receipt, self.key, str(uuid.uuid4())),
        ]
        for value, key, lineage in cases:
            with self.subTest(lineage=lineage), self.assertRaises(ValueError):
                publisher.download(self.store, value, key, lineage)

    def test_authenticated_but_malformed_receipt_fails(self):
        receipt = publisher.publish(self.store, self.journal)
        for field, value in (
            ("key", "../other"),
            ("size", 16_000_001),
            ("sha256", "x"),
        ):
            bad = copy.deepcopy(receipt)
            bad["objects"]["journal.bin"][field] = value
            del bad["mac"]
            bad["mac"] = publisher.signature(bad, self.key)
            with self.subTest(field=field), self.assertRaises(ValueError):
                publisher.validate_receipt(bad, self.key, self.lineage)

    def test_local_checkpoint_corruption_prevents_any_upload(self):
        self.journal.checkpoint.write_bytes(b"{}")
        with self.assertRaises(JournalError):
            publisher.publish(self.store, self.journal)
        self.assertEqual(self.store.puts, 0)

    def test_remote_length_bound_and_mismatch_fail(self):
        self.store.objects["oversized"] = b"abcdef"
        with self.assertRaises(ValueError):
            publisher.remote_bytes(self.store, "oversized", 3)

    def test_output_exclusive_and_private_configuration(self):
        path = self.root / "config.json"
        config = {
            "bucket": publisher.BUCKET,
            "endpoint": "https://" + "a" * 32 + ".r2.cloudflarestorage.com",
            "access_key_id": "fictional",
            "secret_access_key": "fictional",
        }
        publisher.exclusive_write(path, canonical(config))
        self.assertEqual(publisher.configuration(path), config)
        with self.assertRaises(FileExistsError):
            publisher.exclusive_write(path, b"overwrite")
        config["bucket"] = "rokkad-production-backups"
        path.write_text(json.dumps(config))
        with self.assertRaises(ValueError):
            publisher.configuration(path)
        if os.name == "posix":
            path.chmod(0o644)
            with self.assertRaises(ValueError):
                publisher.private_file(path, 8192)


if __name__ == "__main__":
    unittest.main()
