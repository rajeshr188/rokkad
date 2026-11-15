import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import release_artifact as release


class ReleaseArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.source = "a" * 40
        self.payload = b"fictional image archive"
        (self.folder / release.IMAGE_FILE).write_bytes(self.payload)
        self.manifest = {
            "profile": release.PROFILE,
            "source_commit": self.source,
            "platform": "linux/amd64",
            "image_config_digest": "sha256:" + "b" * 64,
            "archive_file": release.IMAGE_FILE,
            "archive_bytes": len(self.payload),
            "archive_sha256": hashlib.sha256(self.payload).hexdigest(),
        }
        self.write_manifest()

    def write_manifest(self):
        (self.folder / "manifest.json").write_text(json.dumps(self.manifest))

    def test_hash_verification_neither_loads_nor_claims_acceptance(self):
        with patch.object(release.subprocess, "run") as run:
            result = release.verify(self.folder)
        run.assert_not_called()
        self.assertTrue(result["archive_verified"])
        self.assertFalse(result["image_loaded_and_identity_verified"])
        self.assertFalse(result["ci_acceptance_asserted"])
        self.assertFalse(result["deployed"])

    def test_corrupt_bytes_block_load(self):
        (self.folder / release.IMAGE_FILE).write_bytes(b"corrupt")
        with (
            patch.object(release.subprocess, "run") as run,
            self.assertRaises(ValueError),
        ):
            release.verify(self.folder, load=True)
        run.assert_not_called()

    def test_path_escape_and_mutable_source_refuse(self):
        for field, value in (
            ("archive_file", "../private"),
            ("source_commit", "main"),
            ("image_config_digest", "rokkad:latest"),
            ("platform", "linux/arm64"),
        ):
            original = self.manifest.copy()
            self.manifest[field] = value
            self.write_manifest()
            with self.subTest(field=field), self.assertRaises(ValueError):
                release.verify(self.folder)
            self.manifest = original

    def test_load_checks_actual_image_identity_and_platform(self):
        details = {
            "Id": self.manifest["image_config_digest"],
            "Config": {"Labels": {"org.opencontainers.image.revision": self.source}},
            "Os": "linux",
            "Architecture": "amd64",
        }
        with (
            patch.object(release.subprocess, "run") as run,
            patch.object(release, "image_details", return_value=details),
        ):
            self.assertTrue(
                release.verify(self.folder, load=True)[
                    "image_loaded_and_identity_verified"
                ]
            )
        self.assertEqual(
            run.call_args.args[0][-1], str(self.folder / release.IMAGE_FILE)
        )
        details["Config"]["Labels"]["org.opencontainers.image.revision"] = "c" * 40
        with self.assertRaises(ValueError):
            release.verify_image(details, self.source)

    def test_revision_requires_exact_committed_sha(self):
        for invalid in ("main", "latest", "HEAD", "a" * 12):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                release.revision(invalid)
        with (
            patch.object(release, "command", return_value="b" * 40),
            self.assertRaises(ValueError),
        ):
            release.revision(self.source)

    def test_export_build_uses_committed_archive_and_no_host_context(self):
        # A failed build must not publish a success manifest or use '.' as context.
        from unittest.mock import Mock

        archive = Mock(stdout=Mock())
        archive.wait.return_value = 0
        archive.poll.return_value = 0
        builder = Mock()
        builder.wait.return_value = 1
        builder.poll.return_value = 1
        with (
            patch.object(release, "revision", return_value=self.source),
            patch.object(
                release.subprocess, "Popen", side_effect=[archive, builder]
            ) as popen,
            self.assertRaises(ValueError),
        ):
            release.build(self.source, self.folder)
        self.assertEqual(
            popen.call_args_list[0].args[0],
            ["git", "archive", "--format=tar", self.source],
        )
        self.assertEqual(popen.call_args_list[1].args[0][-1], "-")
        self.assertFalse((self.folder / self.source / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
