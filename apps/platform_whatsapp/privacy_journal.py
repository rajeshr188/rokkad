"""Encrypted operator journal. Paths/key custody are external to database backups."""

from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class JournalError(ValueError):
    pass


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _write(path, data):
    """Atomic file replacement; a cross-file crash is detected by the checkpoint."""
    temporary = path.with_name(path.name + "." + secrets.token_hex(8) + ".tmp")
    try:
        with temporary.open("xb") as output:
            os.chmod(temporary, 0o600)
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Journal:
    """Caller must provision independently recoverable key and checkpoint custody.

    A matching older journal/checkpoint pair cannot prove freshness. Operators must
    recover the latest independently held checkpoint; never auto-repair mismatches.
    """

    def __init__(self, *, path, checkpoint, key, lineage):
        self.path, self.checkpoint = Path(path), Path(checkpoint)
        self.key, self.lineage = key, str(lineage)
        if len(key) != 32 or self.path.resolve() == self.checkpoint.resolve():
            raise JournalError("Invalid journal custody configuration")

    @contextmanager
    def locked(self):
        lock = self.path.with_name(self.path.name + ".lock")
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise JournalError("Journal locked; operator recovery required") from None
        try:
            os.close(fd)
            yield
        finally:
            lock.unlink()

    def _save(self, entries):
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(self.key).encrypt(
            nonce, canonical(entries), self.lineage.encode()
        )
        proof = {
            "version": 1,
            "lineage": self.lineage,
            "sequence": len(entries),
            "sha256": hashlib.sha256(blob).hexdigest(),
        }
        proof["mac"] = hmac.new(self.key, canonical(proof), hashlib.sha256).hexdigest()
        _write(self.path, blob)
        _write(self.checkpoint, canonical(proof))
        self.read()  # Completion requires authenticated readback of both artifacts.

    def initialize(self):
        with self.locked():
            if self.path.exists() or self.checkpoint.exists():
                raise JournalError("Refusing to replace existing recovery evidence")
            self._save([])

    def read(self):
        try:
            if (
                self.path.stat().st_size > 16_000_000
                or self.checkpoint.stat().st_size > 2048
            ):
                raise ValueError
            blob = self.path.read_bytes()
            proof = json.loads(self.checkpoint.read_bytes())
            mac = proof.pop("mac")
            if not hmac.compare_digest(
                mac, hmac.new(self.key, canonical(proof), hashlib.sha256).hexdigest()
            ):
                raise ValueError
            if (
                proof["version"] != 1
                or proof["lineage"] != self.lineage
                or proof["sha256"] != hashlib.sha256(blob).hexdigest()
            ):
                raise ValueError
            entries = json.loads(
                AESGCM(self.key).decrypt(blob[:12], blob[12:], self.lineage.encode())
            )
            if not isinstance(entries, list) or len(entries) != proof["sequence"]:
                raise ValueError
            previous = ""
            for number, entry in enumerate(entries, 1):
                if entry["sequence"] != number or entry["previous"] != previous:
                    raise ValueError
                previous = digest(entry)
            return entries
        except Exception as exc:
            raise JournalError(
                "Journal/checkpoint verification failed; keep messaging disabled"
            ) from exc

    def append(self, kind, payload):
        with self.locked():
            entries = self.read()
            if len(entries) >= 10000:
                raise JournalError("Journal capacity requires operator review")
            entry = {
                "sequence": len(entries) + 1,
                "previous": digest(entries[-1]) if entries else "",
                "kind": kind,
                "payload": payload,
            }
            entries.append(entry)
            self._save(entries)
            return entry
