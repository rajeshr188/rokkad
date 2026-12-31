"""Verify exact originals and reading copies retained by FW-024."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    count = 0
    evidence_count = 0
    for name, key in (
        ("docs/archive/context/2026-10-17/snapshot-manifest.json", "documents"),
        ("docs/archive/context/2026-10-31/snapshot-manifest.json", "documents"),
        ("docs/archive/context/2026-11-17/snapshot-manifest.json", "documents"),
        ("docs/archive/context/2026-12-31/snapshot-manifest.json", "documents"),
        ("docs/archive/retired-documents-20261017.json", "files"),
        ("docs/archive/reference/manifest.json", "files"),
    ):
        manifest = json.loads((ROOT / name).read_text(encoding="utf-8"))
        for relative, expected in manifest.get("evidence", {}).items():
            evidence = (ROOT / name).parent / relative
            if hashlib.sha256(evidence.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Archive evidence checksum mismatch: {evidence}")
            evidence_count += 1
        for row in manifest[key]:
            path = ROOT / row.get("original", row.get("destination", ""))
            data = path.read_bytes()
            if (
                len(data) != row["bytes"]
                or hashlib.sha256(data).hexdigest() != row["sha256"]
            ):
                raise ValueError(
                    f"Original document checksum mismatch: {path.relative_to(ROOT)}"
                )
            if "archive_sha256" in row:
                archive = ROOT / row["archive"]
                if (
                    hashlib.sha256(archive.read_bytes()).hexdigest()
                    != row["archive_sha256"]
                ):
                    raise ValueError(
                        f"Archive reading copy changed: {archive.relative_to(ROOT)}"
                    )
            count += 1
    print(f"Verified {count} preserved originals and all associated reading copies.")
    if evidence_count:
        print(f"Verified {evidence_count} associated preservation evidence records.")


if __name__ == "__main__":
    main()
