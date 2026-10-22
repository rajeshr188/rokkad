"""Attended encrypted journal publication/recovery; never grants sending authority.

An independently held *latest* receipt is required for recovery. Keeping the receipt
beside the journal (locally or remotely) does not establish freshness.
"""

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.platform_whatsapp.privacy_journal import Journal, canonical  # noqa: E402

BUCKET = "rokkad-whatsapp-privacy"
PROFILE = "rokkad-whatsapp-privacy-snapshot/1"
LIMITS = {"journal.bin": 16_000_000, "checkpoint.json": 2048}


def private_file(path, limit):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError("Expected a bounded regular private file")
    if os.name == "posix" and (info.st_uid != 0 or info.st_mode & 0o077):
        raise ValueError("Operator files must be root-owned and private")
    return path.read_bytes()


def configuration(path):
    value = json.loads(private_file(path, 8192))
    if (
        set(value) != {"bucket", "endpoint", "access_key_id", "secret_access_key"}
        or any(not isinstance(v, str) or not v for v in value.values())
        or value["bucket"] != BUCKET
        or not re.fullmatch(
            r"https://[0-9a-f]{32}\.r2\.cloudflarestorage\.com", value["endpoint"]
        )
    ):
        raise ValueError("Dedicated journal storage configuration required")
    return value


def signature(value, key):
    return hmac.new(
        key, PROFILE.encode() + b"\0" + canonical(value), hashlib.sha256
    ).hexdigest()


def receipt_for(blobs, key, lineage, sequence):
    fingerprint = hashlib.sha256(blobs["journal.bin"]).hexdigest()
    prefix = f"privacy/v1/{lineage}/{sequence:08d}/{fingerprint}/"
    value = {
        "profile": PROFILE,
        "bucket": BUCKET,
        "lineage": lineage,
        "sequence": sequence,
        "objects": {
            name: {
                "key": prefix + name,
                "size": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
            }
            for name, blob in blobs.items()
        },
    }
    return {**value, "mac": signature(value, key)}


def validate_receipt(receipt, key, lineage):
    try:
        value = dict(receipt)
        mac = value.pop("mac")
        if not hmac.compare_digest(mac, signature(value, key)):
            raise ValueError
        if (
            set(value) != {"profile", "bucket", "lineage", "sequence", "objects"}
            or value["profile"] != PROFILE
            or value["bucket"] != BUCKET
            or value["lineage"] != str(uuid.UUID(lineage))
            or type(value["sequence"]) is not int
            or not 0 <= value["sequence"] <= 10000
            or set(value["objects"]) != set(LIMITS)
        ):
            raise ValueError
        fingerprint = value["objects"]["journal.bin"]["sha256"]
        prefix = f"privacy/v1/{lineage}/{value['sequence']:08d}/{fingerprint}/"
        for name, spec in value["objects"].items():
            if (
                set(spec) != {"key", "size", "sha256"}
                or spec["key"] != prefix + name
                or type(spec["size"]) is not int
                or not 0 < spec["size"] <= LIMITS[name]
                or not re.fullmatch(r"[0-9a-f]{64}", spec["sha256"])
            ):
                raise ValueError
        return receipt
    except ValueError, KeyError, TypeError, AttributeError:
        raise ValueError("Invalid recovery receipt; keep messaging disabled") from None


def remote_bytes(client, name, limit, *, missing_ok=False):
    from botocore.exceptions import ClientError

    try:
        response = client.get_object(Bucket=BUCKET, Key=name)
    except ClientError as exc:
        if missing_ok and exc.response.get("Error", {}).get("Code") in {
            "NoSuchKey",
            "404",
        }:
            return None
        raise
    stream = response["Body"]
    try:
        if response["ContentLength"] > limit:
            raise ValueError("Remote artifact exceeds its bound")
        blob = stream.read(limit + 1)
        if len(blob) > limit or len(blob) != response["ContentLength"]:
            raise ValueError("Remote artifact length mismatch")
        return blob
    finally:
        stream.close()


def authenticated_blobs(blobs, key, lineage, sequence):
    # Only encrypted artifacts are written to temporary disk; plaintext stays in memory.
    with tempfile.TemporaryDirectory(prefix="rokkad-privacy-check-") as folder:
        paths = {name: Path(folder) / name for name in LIMITS}
        for name, path in paths.items():
            exclusive_write(path, blobs[name])
        entries = Journal(
            path=paths["journal.bin"],
            checkpoint=paths["checkpoint.json"],
            key=key,
            lineage=lineage,
        ).read()
        if len(entries) != sequence:
            raise ValueError("Recovery sequence mismatch")


def download(client, receipt, key, lineage):
    validate_receipt(receipt, key, lineage)
    blobs = {}
    for name, spec in receipt["objects"].items():
        blob = remote_bytes(client, spec["key"], LIMITS[name])
        if (
            len(blob) != spec["size"]
            or hashlib.sha256(blob).hexdigest() != spec["sha256"]
        ):
            raise ValueError(
                "Remote recovery artifact differs from independent receipt"
            )
        blobs[name] = blob
    authenticated_blobs(blobs, key, lineage, receipt["sequence"])
    return blobs


def exclusive_write(path, blob):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(blob)
        output.flush()
        os.fsync(output.fileno())


def publish(client, journal):
    from botocore.exceptions import ClientError

    with journal.locked():
        sequence = len(journal.read())
        blobs = {
            "journal.bin": private_file(journal.path, LIMITS["journal.bin"]),
            "checkpoint.json": private_file(
                journal.checkpoint, LIMITS["checkpoint.json"]
            ),
        }
        receipt = receipt_for(blobs, journal.key, journal.lineage, sequence)
        authenticated_blobs(blobs, journal.key, journal.lineage, sequence)
        for name, spec in receipt["objects"].items():
            existing = remote_bytes(client, spec["key"], LIMITS[name], missing_ok=True)
            if existing is None:
                try:
                    client.put_object(
                        Bucket=BUCKET,
                        Key=spec["key"],
                        Body=blobs[name],
                        ContentType="application/octet-stream",
                        IfNoneMatch="*",
                    )
                except ClientError as exc:
                    if exc.response.get("Error", {}).get("Code") not in {
                        "PreconditionFailed",
                        "412",
                    }:
                        raise
            elif existing != blobs[name]:
                raise ValueError("Refusing to replace conflicting recovery evidence")
        download(client, receipt, journal.key, journal.lineage)
        return receipt


def restore(client, receipt, journal):
    with journal.locked():
        if journal.path.exists() or journal.checkpoint.exists():
            raise ValueError("Recovery targets must both be absent")
        blobs = download(client, receipt, journal.key, journal.lineage)
        # A partial filesystem failure intentionally leaves evidence and blocks retry.
        exclusive_write(journal.path, blobs["journal.bin"])
        exclusive_write(journal.checkpoint, blobs["checkpoint.json"])
        journal.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("publish", "verify", "restore"))
    for name in ("config", "key-file", "journal", "checkpoint", "receipt", "lineage"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    if os.name != "posix" or os.geteuid() != 0:
        parser.error("Run only as the isolated Linux root recovery operator")
    paths = [
        Path(v).absolute()
        for v in (
            args.config,
            args.key_file,
            args.journal,
            args.checkpoint,
            args.receipt,
        )
    ]
    if len({p.resolve() for p in paths}) != len(paths):
        parser.error("All operator paths must be distinct")
    # Protect against symlinked parents and writable/shared directories.
    for path in paths:
        for parent in (path.parent, *path.parent.parents):
            info = parent.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or info.st_uid != 0
                or info.st_mode & 0o022
            ):
                parser.error(
                    "Operator directories must be root-owned and not writable by others"
                )
    import boto3
    from botocore.config import Config

    config = configuration(args.config)
    key = private_file(args.key_file, 32)
    lineage = str(uuid.UUID(args.lineage))
    journal = Journal(
        path=args.journal, checkpoint=args.checkpoint, key=key, lineage=lineage
    )
    client = boto3.client(
        "s3",
        endpoint_url=config["endpoint"],
        aws_access_key_id=config["access_key_id"],
        aws_secret_access_key=config["secret_access_key"],
        region_name="auto",
        config=Config(connect_timeout=10, read_timeout=30, retries={"max_attempts": 2}),
    )
    if args.operation == "publish":
        if Path(args.receipt).exists():
            raise ValueError("Use a new receipt path for each publication")
        receipt = publish(client, journal)
        exclusive_write(args.receipt, canonical(receipt))
        print(
            "Published and readback verified. Independent latest-receipt custody remains required."
        )
    else:
        receipt = json.loads(private_file(args.receipt, 8192))
        if args.operation == "restore":
            restore(client, receipt, journal)
        else:
            download(client, receipt, key, lineage)
        print(
            "Encrypted recovery artifacts verified against supplied receipt; freshness requires independent custody."
        )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Never print SDK responses, configuration, linked evidence or key material.
        print(
            "Recovery operation failed; keep messaging disabled and investigate privately.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
