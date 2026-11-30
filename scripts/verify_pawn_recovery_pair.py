"""Verify a local pawn backup pair against its checkpoint receipt and restored references."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def file_hash(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def verify_pair(database_dump, archive, restored, reference_hashes):
    if not reference_hashes:
        raise ValueError("The restored database supplied no media references.")
    if not restored.is_dir() or restored.is_symlink() or restored.is_junction():
        raise ValueError("Choose the isolated media restore directory.")
    restored = restored.resolve()

    def unreadable_tree(error):
        raise ValueError("The restored media tree could not be enumerated.") from error

    restored_names = set()
    for directory, subdirs, files in restored.walk(on_error=unreadable_tree):
        if any((directory / name).is_junction() for name in subdirs):
            raise ValueError("The restored media tree contains a linked path.")
        for name in files:
            target = directory / name
            if target.is_symlink() or not target.is_file():
                raise ValueError("The restored media tree contains a non-regular file.")
            restored_names.add(target.relative_to(restored).as_posix())
    media_inventory = sha256()
    total_bytes = 0
    with ZipFile(archive) as zipped:
        members = [entry for entry in zipped.infolist() if not entry.is_dir()]
        names = {entry.filename for entry in members}
        if len(names) != len(members):
            raise ValueError("Archive contains duplicate object keys.")
        if names != set(reference_hashes):
            raise ValueError(
                "Archive keys differ from the restored database references."
            )
        for entry in sorted(members, key=lambda member: member.filename):
            path = PurePosixPath(entry.filename)
            target = restored.joinpath(*path.parts)
            if (
                path.is_absolute()
                or "\\" in entry.filename
                or ":" in entry.filename
                or ".." in path.parts
                or path.as_posix() != entry.filename
                or not target.resolve().is_relative_to(restored)
            ):
                raise ValueError("Archive contains an unsafe object key.")
            if not target.is_file() or target.stat().st_size != entry.file_size:
                raise ValueError(
                    "A restored media file is missing or has the wrong size."
                )
            with zipped.open(entry) as source:
                digest = file_digest(source, "sha256").hexdigest()
            if file_hash(target) != digest:
                raise ValueError("The restored media hash differs from the archive.")
            expected_hash = reference_hashes[entry.filename]
            if expected_hash and expected_hash != digest:
                raise ValueError(
                    "A document differs from the hash recorded in the database."
                )
            identity = json.dumps(
                [entry.filename, entry.file_size, digest], ensure_ascii=True
            )
            media_inventory.update(identity.encode("ascii") + b"\n")
            total_bytes += entry.file_size
        if restored_names != names:
            raise ValueError("The restored media tree differs from the archive keys.")
    return {
        "database_sha256": file_hash(database_dump),
        "media_archive_sha256": file_hash(archive),
        "media_inventory_sha256": media_inventory.hexdigest(),
        "media_objects": len(members),
        "media_bytes": total_bytes,
        "database_media_hashes_checked": sum(
            bool(digest) for digest in reference_hashes.values()
        ),
    }


def verify_receipt(database_dump, archive, restored, reference_hashes, expected):
    actual = verify_pair(database_dump, archive, restored, reference_hashes)
    if actual != expected:
        raise ValueError("The recovery pair differs from the protected receipt.")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-dump", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--restored-media", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    parser.add_argument("--expected-receipt", type=Path, required=True)
    options = parser.parse_args()
    expected = json.loads(options.expected_receipt.read_text(encoding="utf-8"))
    references = json.loads(options.references.read_text(encoding="utf-8"))
    try:
        actual = verify_receipt(
            options.database_dump,
            options.archive,
            options.restored_media,
            references,
            expected,
        )
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(actual, sort_keys=True))


if __name__ == "__main__":
    main()
