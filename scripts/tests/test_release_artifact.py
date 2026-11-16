import hashlib
import ast
import json
import gzip
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts import release_artifact as release
from scripts.image_archive import inspect_archive


def image_files(source, *, oci=False, compressed=False, tag=None, runtime_extra=None):
    layers = [b"first synthetic layer", b"second synthetic layer"]
    config = {
        "os": "linux",
        "architecture": "amd64",
        "config": {"Labels": {"org.opencontainers.image.revision": source}},
        "rootfs": {
            "type": "layers",
            "diff_ids": [
                "sha256:" + hashlib.sha256(layer).hexdigest() for layer in layers
            ],
        },
    }
    config["config"].update(runtime_extra or {})
    encoded = json.dumps(config, sort_keys=True).encode()
    config_hash = hashlib.sha256(encoded).hexdigest()
    config_name = "blobs/sha256/" + config_hash if oci else config_hash + ".json"
    files = {config_name: encoded}
    names, descriptors = [], []
    for index, layer in enumerate(layers):
        content = gzip.compress(layer, mtime=0) if compressed else layer
        sha = hashlib.sha256(content).hexdigest()
        name = "blobs/sha256/" + sha if oci else str(index) + "/layer.tar"
        names.append(name)
        files[name] = content
        descriptors.append(
            {
                "mediaType": "application/vnd.oci.image.layer.v1.tar"
                + ("+gzip" if compressed else ""),
                "digest": "sha256:" + sha,
                "size": len(content),
            }
        )
    files["manifest.json"] = json.dumps(
        [{"Config": config_name, "Layers": names, "RepoTags": [tag] if tag else None}]
    ).encode()
    if oci:
        manifest = {
            "schemaVersion": 2,
            "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "config": {
                "mediaType": "application/vnd.oci.image.config.v1+json",
                "digest": "sha256:" + config_hash,
                "size": len(encoded),
            },
            "layers": descriptors,
        }
        raw = json.dumps(manifest).encode()
        sha = hashlib.sha256(raw).hexdigest()
        files["blobs/sha256/" + sha] = raw
        index = {
            "schemaVersion": 2,
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [
                {
                    "mediaType": manifest["mediaType"],
                    "digest": "sha256:" + sha,
                    "size": len(raw),
                }
            ],
        }
        raw = json.dumps(index).encode()
        sha = hashlib.sha256(raw).hexdigest()
        files["blobs/sha256/" + sha] = raw
        files["index.json"] = json.dumps(
            {
                "schemaVersion": 2,
                "manifests": [
                    {
                        "mediaType": index["mediaType"],
                        "digest": "sha256:" + sha,
                        "size": len(raw),
                    }
                ],
            }
        ).encode()
        files["oci-layout"] = b'{"imageLayoutVersion":"1.0.0"}'
    return files


def write_tar(path, files):
    with tarfile.open(path, "w:gz") as archive:
        for name, content in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))


class ReleaseArtifactTests(unittest.TestCase):
    def test_host_tools_keep_python_311_syntax_compatibility(self):
        # Standalone stdlib operators need no application environment. Current
        # production uses 3.14.4; file_digest establishes the 3.11 API minimum.
        for name in (
            "release_artifact.py",
            "image_archive.py",
            "check_release_host.py",
        ):
            source = Path(release.__file__).with_name(name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                ast.parse(source, filename=name, feature_version=(3, 11))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.source = "a" * 40
        self.files = image_files(self.source)
        artifact = self.folder / release.IMAGE_FILE
        write_tar(artifact, self.files)
        self.graph = inspect_archive(artifact, self.source)
        self.manifest = {
            "profile": release.PROFILE,
            "source_commit": self.source,
            "platform": "linux/amd64",
            "image_config_digest": self.graph["config_digest"],
            "builder_engine_image_id": self.graph["config_digest"],
            "archive_graph": self.graph,
            "archive_file": release.IMAGE_FILE,
            "archive_bytes": artifact.stat().st_size,
            "archive_sha256": release.digest(artifact),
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
            "RootFS": {"Layers": self.graph["diff_ids"]},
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
            patch.object(release, "existing_image", return_value=None),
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

    def test_builder_config_id_and_target_oci_index_id_can_differ(self):
        artifact = self.folder / release.IMAGE_FILE
        write_tar(artifact, image_files(self.source, oci=True, compressed=True))
        graph = inspect_archive(artifact, self.source)
        target_id = next(
            value
            for value in graph["engine_identity_candidates"]
            if value != graph["config_digest"]
        )
        self.manifest.update(
            archive_graph=graph,
            image_config_digest=graph["config_digest"],
            builder_engine_image_id=graph["config_digest"],
            archive_bytes=artifact.stat().st_size,
            archive_sha256=release.digest(artifact),
        )
        self.write_manifest()
        details = {
            "Id": target_id,
            "Os": "linux",
            "Architecture": "amd64",
            "RootFS": {"Layers": graph["diff_ids"]},
            "Config": {"Labels": {"org.opencontainers.image.revision": self.source}},
        }
        with (
            patch.object(release.subprocess, "run"),
            patch.object(release, "image_details", return_value=details),
        ):
            result = release.verify(self.folder, load=True)
        self.assertEqual(result["target_engine_image_id"], target_id)
        self.assertEqual(result["image_config_digest"], graph["config_digest"])
        self.assertNotEqual(result["builder_engine_image_id"], target_id)

    def test_old_manifest_profile_and_mislabeled_builder_identity_are_rejected(self):
        for values in (
            {"profile": "rokkad-release-artifact/1"},
            {"builder_engine_image_id": "rokkad:latest"},
        ):
            original = self.manifest.copy()
            self.manifest.update(values)
            self.write_manifest()
            with self.subTest(values=values), self.assertRaises(ValueError):
                release.verify(self.folder)
            self.manifest = original

    def test_occupied_tag_cannot_be_overwritten_by_load(self):
        artifact = self.folder / release.IMAGE_FILE
        write_tar(artifact, image_files(self.source, tag="rokkad:occupied"))
        graph = inspect_archive(artifact, self.source)
        self.manifest.update(
            archive_graph=graph,
            archive_bytes=artifact.stat().st_size,
            archive_sha256=release.digest(artifact),
        )
        self.write_manifest()
        different = {
            "Id": "sha256:" + "f" * 64,
            "Config": {"Labels": {}},
            "Os": "linux",
            "Architecture": "amd64",
        }
        with (
            patch.object(release, "image_details", return_value=different),
            patch.object(release.subprocess, "run") as run,
            self.assertRaisesRegex(ValueError, "occupied"),
        ):
            release.verify(self.folder, load=True)
        run.assert_not_called()

    def test_occupied_build_tag_stops_before_build(self):
        with (
            patch.object(release, "revision", return_value=self.source),
            patch.object(release, "existing_image", return_value={}),
            patch.object(release.subprocess, "Popen") as popen,
            self.assertRaisesRegex(ValueError, "already exists"),
        ):
            release.build(self.source, self.folder)
        popen.assert_not_called()

    def test_layer_order_and_descriptor_bytes_are_bound_before_load(self):
        artifact = self.folder / release.IMAGE_FILE
        for fault in ("missing", "corrupt", "order", "size"):
            files = image_files(self.source, oci=True, compressed=True)
            docker = json.loads(files["manifest.json"])
            layer = docker[0]["Layers"][0]
            if fault == "missing":
                del files[layer]
            elif fault == "corrupt":
                files[layer] = b"changed"
            elif fault == "order":
                docker[0]["Layers"].reverse()
                files["manifest.json"] = json.dumps(docker).encode()
            else:
                index = json.loads(files["index.json"])
                index["manifests"][0]["size"] += 1
                files["index.json"] = json.dumps(index).encode()
            write_tar(artifact, files)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                inspect_archive(artifact, self.source)

    def test_unsafe_duplicate_and_link_members_are_rejected(self):
        artifact = self.folder / release.IMAGE_FILE
        for fault in ("../outside", "manifest.json", "link"):
            with tarfile.open(artifact, "w:gz") as archive:
                for name, content in self.files.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(content)
                    archive.addfile(info, io.BytesIO(content))
                info = tarfile.TarInfo(fault)
                if fault == "link":
                    info.type = tarfile.SYMTYPE
                    info.linkname = "outside"
                archive.addfile(info, io.BytesIO(b""))
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                inspect_archive(artifact, self.source)

    def test_loaded_identity_requires_the_same_ordered_layers(self):
        details = {
            "Id": self.graph["config_digest"],
            "Os": "linux",
            "Architecture": "amd64",
            "RootFS": {"Layers": list(reversed(self.graph["diff_ids"]))},
            "Config": {"Labels": {"org.opencontainers.image.revision": self.source}},
        }
        with self.assertRaises(ValueError):
            release.verify_image(details, self.source, self.graph)

    def test_graph_changes_cannot_hide_behind_matching_outer_archive_bytes(self):
        self.manifest["archive_graph"]["diff_ids"] = list(
            reversed(self.graph["diff_ids"])
        )
        self.write_manifest()
        with (
            patch.object(release.subprocess, "run") as run,
            self.assertRaises(ValueError),
        ):
            release.verify(self.folder, load=True)
        run.assert_not_called()

    def test_wrong_source_and_ambiguous_or_wrong_platform_oci_root_are_rejected(self):
        artifact = self.folder / release.IMAGE_FILE
        write_tar(artifact, image_files("f" * 40, oci=True))
        with self.assertRaises(ValueError):
            inspect_archive(artifact, self.source)
        for fault in ("multiple", "platform"):
            files = image_files(self.source, oci=True)
            index = json.loads(files["index.json"])
            if fault == "multiple":
                index["manifests"] *= 2
            else:
                index["manifests"][0]["platform"] = {
                    "os": "linux",
                    "architecture": "arm64",
                }
            files["index.json"] = json.dumps(index).encode()
            write_tar(artifact, files)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                inspect_archive(artifact, self.source)

    def test_engine_normalized_id_is_bound_by_a_streamed_config_export(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        normalized = "sha256:" + "f" * 64
        self.assertNotIn(normalized, self.graph["engine_identity_candidates"])
        details = {
            "Id": normalized,
            "Os": "linux",
            "Architecture": "amd64",
            "RootFS": {"Layers": self.graph["diff_ids"]},
            "Config": {"Labels": {"org.opencontainers.image.revision": self.source}},
        }
        exporter = Mock(
            stdout=io.BytesIO((self.folder / release.IMAGE_FILE).read_bytes())
        )
        exporter.wait.return_value = 0
        with (
            patch.object(release, "image_details", return_value=details),
            patch.object(
                release.subprocess,
                "run",
                return_value=SimpleNamespace(
                    stdout="Loaded image ID: " + normalized + "\n"
                ),
            ),
            patch.object(release.subprocess, "Popen", return_value=exporter) as popen,
        ):
            result = release.verify(self.folder, load=True)
        self.assertTrue(result["target_reexport_verified"])
        self.assertEqual(result["target_engine_image_id"], normalized)
        self.assertEqual(popen.call_args.args[0][-1], normalized)

    def test_normalized_identity_cannot_hide_a_changed_runtime_config(self):
        from unittest.mock import Mock

        other = self.folder / "different-config.tar.gz"
        write_tar(other, image_files(self.source, runtime_extra={"User": "root"}))
        details = {
            "Id": "sha256:" + "f" * 64,
            "Os": "linux",
            "Architecture": "amd64",
            "RootFS": {"Layers": self.graph["diff_ids"]},
            "Config": {"Labels": {"org.opencontainers.image.revision": self.source}},
        }
        exporter = Mock(stdout=io.BytesIO(other.read_bytes()))
        exporter.wait.return_value = 0
        with (
            patch.object(release.subprocess, "Popen", return_value=exporter),
            self.assertRaisesRegex(ValueError, "config/layers differ"),
        ):
            release.verify_target_image(details, self.source, self.graph)


if __name__ == "__main__":
    unittest.main()
