"""Encrypt and verify one completed backup in the dedicated private R2 bucket.

Host-only operator. No Django, database writes, expiry, or private decryption key.
The existing dump service and retention stay unchanged until restore acceptance.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext, suppress
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import threading
import stat
import subprocess
import sys
import time
import tarfile
import tempfile
import uuid

from retain_operational_backups import NAME, regular, catalogue
from backup_lock import backup_lock

ROOT = Path("/home/rokkad/deploy/cutover-20260924")
BUCKET = "rokkad-production-backups"
PREFIX = "operational/v1/"
RELEASE_PREFIX = "releases/v1/"
PROFILE = "rokkad-encrypted-recovery/1"
CONFIG = Path("/etc/rokkad/backup-r2.json")
AGE_HEADER = b"age-encryption.org/v1\n"
PART_BYTES = 8 * 1024**2
RANGE_SECONDS = 30
MAX_ARCHIVE_BYTES = 4 * 1024**3


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def validate_config(config):
    required = {"bucket", "endpoint", "access_key_id", "secret_access_key", "recipient"}
    if set(config) != required or any(
        not isinstance(config[k], str) or not config[k] for k in required
    ):
        raise ValueError("Dedicated backup configuration is incomplete")
    if config["bucket"] != BUCKET:
        raise ValueError("Only the dedicated private backup bucket is supported")
    if not re.fullmatch(
        r"https://[0-9a-f]{32}\.r2\.cloudflarestorage\.com", config["endpoint"]
    ):
        raise ValueError("Expected the account R2 HTTPS endpoint")
    if not re.fullmatch(
        r"age1[023456789acdefghjklmnpqrstuvwxyz]{58}", config["recipient"]
    ):
        raise ValueError(
            "An age X25519 public recipient is required, never a private key"
        )
    return config


def load_config(path):
    info = path.stat()
    if path.is_symlink() or not stat.S_ISREG(info.st_mode):
        raise ValueError("Configuration must be a regular private file")
    if os.name == "posix" and (info.st_uid != 0 or info.st_mode & 0o077):
        raise ValueError("Configuration must be root-owned and mode 0600")
    return validate_config(json.loads(path.read_text()))


def validate_latest(folder, now, check_catalogue=catalogue):
    latest = json.loads((folder / "latest.json").read_text())
    path = Path(latest["file"])
    fingerprint = regular(path, folder)
    match = NAME.fullmatch(path.name)
    if not match or not fingerprint[2]:
        raise ValueError("Expected a completed operational dump")
    stamp = datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    if stamp > now + timedelta(minutes=5) or now - stamp > timedelta(minutes=120):
        raise ValueError("A fresh completed backup is required")
    sidecar = path.with_suffix(".dump.sha256")
    regular(sidecar, folder)
    digest = sha256(path)
    if (
        latest.get("created_utc") != match[1]
        or latest.get("sha256") != digest
        or latest.get("size_bytes") != fingerprint[2]
        or latest.get("archive_catalog_checked") is not True
        or sidecar.read_text().split()[0] != digest
    ):
        raise ValueError("Backup checksum or completion metadata does not match")
    check_catalogue(path)
    if regular(path, folder) != fingerprint:
        raise ValueError("Backup changed during validation")
    return path, latest, fingerprint


def write_package(dump, deployment, target):
    with target:
        with tarfile.open(fileobj=target, mode="w|") as package:
            info = tarfile.TarInfo("database.dump")
            info.size = dump.stat().st_size
            info.mode = 0o600
            with dump.open("rb") as source:
                package.addfile(info, source)
            for name, data in deployment.items():
                if name not in {
                    "recovery.json",
                    "runtime.env",
                    "production_settings.py",
                    "production-compose.yml",
                    "production-release.json",
                }:
                    raise ValueError("Unrecognized recovery package member")
                info = tarfile.TarInfo(name)
                info.mode = 0o600
                info.size = len(data)
                package.addfile(info, io.BytesIO(data))


@contextmanager
def encrypted_stream(dump, deployment, recipient, age_binary):
    with (
        subprocess.Popen(
            [age_binary, "--encrypt", "--recipient", recipient],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as process,
        ThreadPoolExecutor(max_workers=1) as writer,
    ):
        packaged = writer.submit(write_package, dump, deployment, process.stdin)
        try:
            yield process.stdout
            packaged.result(timeout=120)
            if process.wait(timeout=120):
                raise ValueError("Backup encryption failed")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def encrypt_package(dump, deployment, destination, recipient, age_binary="age"):
    """Stream a fixed package to age; no second plaintext database dump is written."""
    with destination.open("xb") as ciphertext:
        with encrypted_stream(dump, deployment, recipient, age_binary) as stream:
            shutil.copyfileobj(stream, ciphertext, length=1024 * 1024)
    with destination.open("rb") as incoming:
        if incoming.read(len(AGE_HEADER)) != AGE_HEADER:
            raise ValueError("Expected an encrypted age artifact")


def upload_encrypted(
    client, key, dump, deployment, recipient, check_source, *, age_binary="age"
):
    """Complete the multipart object only after tar, age, and the source check pass."""
    object_args = {"Bucket": BUCKET, "Key": key}
    upload_id = client.create_multipart_upload(
        **object_args, ContentType="application/octet-stream"
    )["UploadId"]
    upload_args = {**object_args, "UploadId": upload_id}
    parts = []
    digest = hashlib.sha256()
    size = 0
    try:
        with encrypted_stream(dump, deployment, recipient, age_binary) as stream:
            while chunk := stream.read(PART_BYTES):
                if not parts and not chunk.startswith(AGE_HEADER):
                    raise ValueError("Expected an encrypted age artifact")
                size += len(chunk)
                if size > MAX_ARCHIVE_BYTES:
                    raise ValueError(
                        "Archive exceeds the operational backup size limit"
                    )
                number = len(parts) + 1
                result = client.upload_part(
                    **upload_args, PartNumber=number, Body=chunk
                )
                parts.append({"PartNumber": number, "ETag": result["ETag"]})
                digest.update(chunk)
        if not parts:
            raise ValueError("Empty encrypted archive")
        check_source()
        client.complete_multipart_upload(
            **upload_args, MultipartUpload={"Parts": parts}
        )
    except BaseException:
        # Preserve the original failure even if the provider cannot confirm abort.
        with suppress(Exception):
            client.abort_multipart_upload(**upload_args)
        raise
    return digest.hexdigest(), size


@contextmanager
def stage(name):
    """Flush fixed stage names before blocking calls. Never log inputs or exceptions."""
    started = time.monotonic()

    def emit(event):
        record = {
            "backup_stage": name,
            "event": event,
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
        with suppress(OSError):
            print(json.dumps(record), file=sys.stderr, flush=True)

    emit("start")
    try:
        yield
    except BaseException:
        emit("failed")
        raise
    else:
        emit("complete")


def _range_timeout(signum, frame):
    raise TimeoutError("Encrypted readback range exceeded its time budget")


def _read_chunk(stream, deadline):
    # A socket inactivity timeout alone permits an indefinitely slow trickle.
    # Limit only the blocking read. Never interrupt the caller hashing/writing
    # a yielded chunk, or replace an existing alarm in an embedding program.
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Encrypted readback range exceeded its time budget")
    if (
        not hasattr(signal, "setitimer")
        or threading.current_thread() is not threading.main_thread()
        or signal.getsignal(signal.SIGALRM) != signal.SIG_DFL
        or any(signal.getitimer(signal.ITIMER_REAL))
    ):
        return stream.read(1024 * 1024)
    previous = signal.signal(signal.SIGALRM, _range_timeout)
    try:
        signal.setitimer(signal.ITIMER_REAL, remaining)
        return stream.read(1024 * 1024)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def _artifact_chunks(client, key, size):
    """Retry interrupted bodies from the last hashed byte, never from zero."""
    retryable = (TimeoutError,)
    # The offline recovery tests also use a standard-library store without boto.
    with suppress(ImportError):
        from botocore.exceptions import ReadTimeoutError, ResponseStreamingError

        retryable += (ReadTimeoutError, ResponseStreamingError)

    offset = retries = stalls = 0
    window = PART_BYTES
    etag = None
    while offset < size:
        start = offset
        end = min(offset + window, size) - 1
        request = {"Bucket": BUCKET, "Key": key}
        if size > PART_BYTES or offset:
            request["Range"] = f"bytes={offset}-{end}"
        if etag:
            request["IfMatch"] = etag
        response = client.get_object(**request)
        stream = response["Body"]
        try:
            if "Range" in request:
                expected = f"bytes {offset}-{end}/{size}"
                if response.get("ContentRange") != expected:
                    raise ValueError("Unexpected remote artifact range")
            # A small, initially un-ranged GET can also break mid-body.
            identity = response.get("ETag")
            if ("Range" in request and not identity) or (etag and identity != etag):
                raise ValueError("Remote artifact identity changed")
            etag = identity
            deadline = time.monotonic() + RANGE_SECONDS
            while chunk := _read_chunk(stream, deadline):
                offset += len(chunk)
                if offset > end + 1:
                    raise ValueError("Remote artifact exceeds its accepted size")
                yield chunk
            if offset != end + 1:
                raise ValueError("Remote artifact size does not match")
            stalls = 0
        except retryable as error:
            # A slow range can deliver bytes before the deadline. Bound
            # both total retries and consecutive failures without progress.
            stalls = stalls + 1 if offset == start else 0
            if offset > start and window > 2 * 1024**2:
                window = max(2 * 1024**2, window // 2)
            retry = (
                retries < 6
                and stalls < 3
                and offset != end + 1
                and (not offset or bool(etag))
            )
            with suppress(OSError):
                print(
                    json.dumps(
                        {
                            "backup_readback": "resume" if retry else "stop",
                            "bytes_read": offset,
                            "attempt": retries + 1,
                            "error_type": type(error).__name__,
                        }
                    ),
                    file=sys.stderr,
                    flush=True,
                )
            if not retry:
                raise
            retries += 1
        finally:
            stream.close()


def download_verified(client, key, destination, digest, size, *, prefix=PREFIX):
    """Verify the remote stream, optionally saving a copy for restore."""
    if (
        prefix not in (PREFIX, RELEASE_PREFIX)
        or not key.startswith(prefix)
        or not re.fullmatch(r"[0-9a-f]{64}", digest)
        or type(size) is not int
        or size <= 0
    ):
        raise ValueError("Invalid remote artifact evidence")
    hashed = hashlib.sha256()
    output = destination.open("xb") if destination is not None else nullcontext()
    with output as target:
        for chunk in _artifact_chunks(client, key, size):
            if target is not None:
                target.write(chunk)
            hashed.update(chunk)
    if hashed.hexdigest() != digest:
        raise ValueError("Remote artifact checksum or size does not match")


def existing_completion(client, key):
    try:
        response = client.get_object(Bucket=BUCKET, Key=key)
    except Exception as error:
        # Only actual absence permits a fresh publication; access/network failures do not.
        code = getattr(error, "response", {}).get("Error", {}).get("Code")
        if code in ("NoSuchKey", "404"):
            return None
        raise
    stream = response["Body"]
    try:
        raw = stream.read(65537)
    finally:
        stream.close()
    if len(raw) > 65536:
        raise ValueError("Remote completion record is oversized")
    return json.loads(raw)


def publish(
    client,
    dump,
    latest,
    deployment,
    image_id,
    config,
    staging,
    encrypt=encrypt_package,
    *,
    streaming=False,
):
    """Completion is published only after verifying downloaded encrypted bytes."""
    recipient_id = hashlib.sha256(config["recipient"].encode()).hexdigest()
    image_match = re.fullmatch(r"sha256:([0-9a-f]{64})", image_id)
    if not image_match:
        raise ValueError("An exact compatible runtime image is required")
    base = (
        PREFIX
        + latest["created_utc"]
        + "/"
        + latest["sha256"]
        + "/"
        + recipient_id
        + "/"
        + image_match[1]
        + "/"
    )
    marker_key = base + "complete.json"
    expected = {
        "profile": PROFILE,
        "created_utc": latest["created_utc"],
        "dump_sha256": latest["sha256"],
        "dump_bytes": latest["size_bytes"],
        "recipient": config["recipient"],
        "runtime_image": image_id,
    }
    existing = existing_completion(client, marker_key)
    if existing is not None:
        if any(existing.get(k) != v for k, v in expected.items()):
            raise ValueError(
                "Existing completion belongs to different recovery evidence"
            )
        if not existing.get("artifact_key", "").startswith(base):
            raise ValueError("Existing artifact is outside its exact completion scope")
        with stage("existing_readback"):
            download_verified(
                client,
                existing["artifact_key"],
                None,
                existing["artifact_sha256"],
                existing["artifact_bytes"],
            )
        return existing
    artifact_key = base + uuid.uuid4().hex + ".tar.age"

    def check_source():
        if (
            sha256(dump) != latest["sha256"]
            or dump.stat().st_size != latest["size_bytes"]
        ):
            raise ValueError("Source backup changed during encryption; upload refused")

    if streaming:
        with stage("stream_encrypt_upload"):
            digest, size = upload_encrypted(
                client,
                artifact_key,
                dump,
                deployment,
                config["recipient"],
                check_source,
            )
    else:
        ciphertext = staging / "recovery.tar.age"
        with stage("encrypt_and_check"):
            encrypt(dump, deployment, ciphertext, config["recipient"])
            check_source()
            digest = sha256(ciphertext)
            size = ciphertext.stat().st_size
            if size > MAX_ARCHIVE_BYTES:
                raise ValueError("Archive exceeds the operational backup size limit")
        with stage("upload"):
            with ciphertext.open("rb") as body:
                client.put_object(
                    Bucket=BUCKET,
                    Key=artifact_key,
                    Body=body,
                    ContentLength=size,
                    ContentType="application/octet-stream",
                )
    with stage("publication_readback"):
        download_verified(client, artifact_key, None, digest, size)
    marker = {
        **expected,
        "artifact_key": artifact_key,
        "artifact_sha256": digest,
        "artifact_bytes": size,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }
    client.put_object(
        Bucket=BUCKET,
        Key=marker_key,
        Body=encoded(marker),
        ContentType="application/json",
        IfNoneMatch="*",
    )
    if existing_completion(client, marker_key) != marker:
        raise ValueError("Remote completion readback does not match")
    return marker


def capture_deployment(latest, config):
    live = json.loads(
        subprocess.check_output(["docker", "inspect", "rokkad-production-web-1"])
    )[0]
    if not live["State"]["Running"]:
        raise ValueError("A running compatible application is required")
    stamp = datetime.strptime(latest["created_utc"], "%Y%m%dT%H%M%SZ").replace(
        tzinfo=timezone.utc
    )
    started = datetime.fromisoformat(live["State"]["StartedAt"].replace("Z", "+00:00"))
    if started > stamp:
        raise ValueError(
            "Create a fresh backup after the latest application switch or restart"
        )
    env = dict(x.split("=", 1) for x in live["Config"]["Env"])
    if (
        config["access_key_id"] in env.values()
        or config["secret_access_key"] in env.values()
    ):
        raise ValueError(
            "Dedicated backup credentials must not be application credentials"
        )
    if (
        env.get("DB_NAME") != "rokkad_production_20260924"
        or env.get("DB_USER") != "rokkad_prod_runtime"
    ):
        raise ValueError("Unexpected production database or runtime role")
    if any(k.startswith("DB_MIGRATION_") and value for k, value in env.items()):
        raise ValueError("Owner credentials must not be present in the application")
    if any("\n" in k + v or "\r" in k + v for k, v in env.items()):
        raise ValueError(
            "Runtime environment needs an explicit multiline recovery format"
        )
    package = {
        name: (ROOT / name).read_bytes()
        for name in (
            "production_settings.py",
            "production-compose.yml",
            "production-release.json",
        )
    }
    package["runtime.env"] = "".join(
        k + "=" + v + "\n" for k, v in sorted(env.items())
    ).encode()
    metadata = {
        "profile": PROFILE,
        "database": env["DB_NAME"],
        "runtime_role": env["DB_USER"],
        "runtime_image": live["Image"],
        "backup": latest,
        "configuration_sha256": {
            k: hashlib.sha256(v).hexdigest() for k, v in package.items()
        },
        "image_availability": "Retained on host; independently recoverable image/source must be verified before retention activation",
        "restore": "Owner-only isolated database, then restricted runtime checks; never production",
    }
    package["recovery.json"] = encoded(metadata)
    return live["Image"], package


def main():
    import boto3
    from botocore.config import Config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG)
    args = parser.parse_args()
    os.umask(0o077)
    if os.geteuid() != 0:
        raise ValueError("The backup operator requires root-owned host configuration")
    config = load_config(args.config)
    folder = ROOT / "backups/operational"
    if folder.resolve() != folder or any(
        p.is_symlink() for p in (folder, *folder.parents)
    ):
        raise ValueError("Unexpected operational backup directory")
    regular(folder / ".backup.lock", folder)
    with backup_lock(folder / ".backup.lock"):
        dump, latest, _ = validate_latest(folder, datetime.now(timezone.utc))
        streaming = os.environ.get("ROKKAD_BACKUP_STREAM_UPLOAD") == "1"
        staging_bytes = 0 if streaming else dump.stat().st_size + 128 * 1024**2
        if shutil.disk_usage(folder).free - staging_bytes < 5 * 1024**3:
            raise ValueError(
                "Insufficient guarded space for encryption and download verification"
            )
        image_id, deployment = capture_deployment(latest, config)
        work = ROOT / "backups/off-server"
        work.mkdir(mode=0o700, exist_ok=True)
        if work.is_symlink() or work.resolve() != work:
            raise ValueError("Unexpected private staging directory")
        client = boto3.client(
            "s3",
            endpoint_url=config["endpoint"],
            region_name="auto",
            aws_access_key_id=config["access_key_id"],
            aws_secret_access_key=config["secret_access_key"],
            config=Config(
                connect_timeout=15,
                read_timeout=120,
                retries={"max_attempts": 3},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )
        with tempfile.TemporaryDirectory(prefix="publish-", dir=work) as temporary:
            marker = publish(
                client,
                dump,
                latest,
                deployment,
                image_id,
                config,
                Path(temporary),
                streaming=streaming,
            )
        # This is upload acceptance only, never a retention/restore acceptance flag.
        report = {
            **marker,
            "bucket": BUCKET,
            "download_checksum_verified": True,
            "actual_restore_accepted": False,
            "local_retention_changed": False,
        }
        partial = work / ".remote-last.partial"
        partial.write_bytes(encoded(report))
        partial.replace(work / "remote-last.json")
        print(
            json.dumps(
                {
                    "remote_backup_verified": True,
                    "actual_restore_accepted": False,
                    "local_retention_changed": False,
                    "created_utc": latest["created_utc"],
                }
            )
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Provider exceptions may contain URLs or credentials; never emit them to journals.
        print(
            json.dumps(
                {
                    "remote_backup_verified": False,
                    "error_type": type(error).__name__,
                    "local_retention_changed": False,
                }
            )
        )
        raise SystemExit(1)
