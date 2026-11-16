import copy
import unittest

from scripts import check_release_host as check


class ReleaseHostTests(unittest.TestCase):
    def setUp(self):
        self.image = "sha256:" + "a" * 64
        self.rows = {
            name: {
                "State": {"Running": True, "StartedAt": "fixture"},
                "Image": self.image,
                "Mounts": [{"Source": "shared-static", "Destination": check.STATIC}],
            }
            for name in check.READERS
        }
        self.health = {"status": "OK"}
        self.role = {
            "superuser": False,
            "bypassrls": False,
            "transaction_read_only": "on",
            "forced_rls_tables": 1,
        }

    def evaluate(self, **kwargs):
        values = dict(
            containers=self.rows,
            expected_image=self.image,
            health=self.health,
            free_bytes=10 * check.GIB,
            role=self.role,
            tls_http="200",
        )
        values.update(kwargs)
        return check.evaluate(**values)

    def test_healthy_host_does_not_claim_candidate_or_ci_acceptance(self):
        report = self.evaluate()
        self.assertTrue(report["checks_passed"])
        self.assertFalse(report["candidate_artifact_verified_by_this_check"])
        self.assertFalse(report["ci_acceptance_asserted"])
        self.assertFalse(report["deployed"])

    def test_wrong_reader_or_static_binding_blocks(self):
        for field in ("image", "static", "running"):
            rows = copy.deepcopy(self.rows)
            reader = rows[check.READERS[-1]]
            if field == "image":
                reader["Image"] = "sha256:" + "b" * 64
            elif field == "static":
                reader["Mounts"][0]["Source"] = "stale-static"
            else:
                reader["State"]["Running"] = False
            with self.subTest(field=field):
                self.assertFalse(self.evaluate(containers=rows)["checks_passed"])

    def test_privilege_backup_tls_or_space_failure_blocks(self):
        for values in (
            {"role": {**self.role, "bypassrls": True}},
            {"health": {"status": "WARNING"}},
            {"tls_http": "503"},
            {"free_bytes": 7 * check.GIB},
        ):
            with self.subTest(values=values):
                self.assertFalse(self.evaluate(**values)["checks_passed"])

    def test_candidate_size_and_identity_cannot_bypass_staging_reserve(self):
        candidate = {
            "profile": "rokkad-release-artifact/1",
            "source_commit": "b" * 40,
            "image_config_digest": "sha256:" + "c" * 64,
            "platform": "linux/amd64",
            "archive_bytes": check.GIB,
            "image_virtual_bytes": 5 * check.GIB,
        }
        self.assertIn(
            "insufficient_staging_reserve", self.evaluate(candidate=candidate)["errors"]
        )
        candidate["source_commit"] = "main"
        self.assertIn(
            "invalid_candidate_manifest", self.evaluate(candidate=candidate)["errors"]
        )

    def test_version_two_candidate_is_only_staging_metadata_not_artifact_acceptance(
        self,
    ):
        candidate = {
            "profile": "rokkad-release-artifact/2",
            "source_commit": "b" * 40,
            "image_config_digest": "sha256:" + "c" * 64,
            "platform": "linux/amd64",
            "archive_bytes": 200 * 1024**2,
            "image_virtual_bytes": 450 * 1024**2,
        }
        report = self.evaluate(candidate=candidate)
        self.assertTrue(report["checks_passed"])
        self.assertFalse(report["candidate_artifact_verified_by_this_check"])


if __name__ == "__main__":
    unittest.main()
