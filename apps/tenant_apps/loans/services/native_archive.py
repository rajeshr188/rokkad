"""ZIP and manifest checks for trusted, exact-identity Loans and Khata backups."""

import hashlib
from io import BytesIO
import json
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile


def json_bytes(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def write_archive(manifest, files, *, label, max_bytes):
    manifest = dict(
        manifest,
        files={
            name: dict(size=len(content), sha256=digest(content))
            for name, content in files.items()
        },
    )
    raw = json_bytes(manifest)
    if len(raw) + sum(map(len, files.values())) > max_bytes:
        raise ValueError(
            f"{label} archive exceeds the bounded byte size; use full database/media recovery."
        )
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", raw)
        for name, content in files.items():
            archive.writestr("media/" + name, content)
    return buffer.getvalue()


def read_archive(
    content,
    expected_sha256,
    *,
    label,
    archive_format,
    schema,
    guards,
    max_bytes,
    max_rows,
):
    """Check the outer archive before querying the service's live schema and guards."""
    if not expected_sha256 or digest(content) != expected_sha256.lower():
        raise ValueError(
            "Archive SHA-256 does not match the independently retained backup checksum."
        )
    if len(content) > max_bytes:
        raise ValueError("Archive is too large.")
    try:
        with ZipFile(BytesIO(content)) as archive:
            names = archive.namelist()
            if (
                len(names) != len(set(names))
                or sum(i.file_size for i in archive.infolist()) > max_bytes
            ):
                raise ValueError(
                    "Duplicate ZIP members or excessive expanded archive size."
                )
            for name in names:
                path = PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts or "\\" in name:
                    raise ValueError("Unsafe archive member path.")
            manifest = json.loads(archive.read("manifest.json"))
            if (
                manifest["format"] != archive_format
                or manifest["schema"] != schema()
                or manifest["guards_sha256"] != guards()
            ):
                raise ValueError("Unsupported recovery format or changed model schema.")
            if (
                set(manifest["tables"]) != set(manifest["schema"])
                or sum(map(len, manifest["tables"].values())) > max_rows
            ):
                raise ValueError(
                    "Incorrect recovery table inventory or excessive rows."
                )
            if set(names) != {
                "manifest.json",
                *("media/" + name for name in manifest["files"]),
            }:
                raise ValueError("Archive file inventory differs from its manifest.")
            files = {}
            for name, evidence in manifest["files"].items():
                data = archive.read("media/" + name)
                if len(data) != evidence["size"] or digest(data) != evidence["sha256"]:
                    raise ValueError("Archive media bytes differ from their manifest.")
                files[name] = data
            return manifest, files
    except (BadZipFile, KeyError, TypeError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid native {label} archive.") from exc
