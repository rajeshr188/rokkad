"""Password-encrypted ZIP on private storage. Only Cloud-signed copies may restore."""

import base64
import hashlib
import os
from contextlib import contextmanager
from tempfile import TemporaryFile

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from django.core import signing
from django.core.files import File
from django.core.files.storage import default_storage
from django.utils.crypto import salted_hmac

from .read_business_copy import BLOCK, MAGIC, MAX_COPY, CopyError, decrypt, derive


def copy_path(job):
    return f"business_copies/{job.workspace_id}/{job.public_id}.rokkad"


def _wrapper(job):
    context = f"{job.workspace_id}:{job.requested_by_id}:{job.public_id}"
    return Fernet(
        base64.urlsafe_b64encode(
            salted_hmac("business-copy-task", context, algorithm="sha256").digest()
        )
    )


def prepare(job, password, upload):
    if not 12 <= len(password) <= 256:
        raise CopyError("Use a copy password of 12 to 256 characters.")
    salt = os.urandom(16)
    if job.operation == job.Operation.CHECK:
        if (
            not upload
            or not 0 < upload.size <= MAX_COPY
            or upload.read(len(MAGIC)) != MAGIC
        ):
            raise CopyError("Choose a Rokkad business copy up to 1 GB.")
        salt = upload.read(16)
        if len(salt) != 16:
            raise CopyError("Incomplete copy.")
        upload.seek(0)
        _save(job, upload)
    key = derive(password, salt)
    job.workbook = _wrapper(job).encrypt(salt + key)


def _save(job, file):
    path = copy_path(job)
    saved = default_storage.save(path, file)
    if saved != path:
        default_storage.delete(saved)
        raise CopyError("This copy already exists. Please start a new request.")


def _key(job, salt):
    wrapped = _wrapper(job).decrypt(bytes(job.workbook))
    if wrapped[:16] != salt:
        raise CopyError("The copy changed. Preview it again.")
    return wrapped[16:]


def _signature(digest):
    return signing.Signer(salt="business-copy-v6").signature(digest).encode()


def seal(job, plain):
    plain.seek(0)
    checksum = hashlib.file_digest(plain, "sha256").hexdigest()
    if plain.seek(0, 2) > MAX_COPY - 128:
        raise CopyError("Copy exceeds the 1 GB limit. Nothing was omitted.")
    plain.seek(0)
    salt, nonce = _wrapper(job).decrypt(bytes(job.workbook))[:16], os.urandom(12)
    encryptor = Cipher(algorithms.AES(_key(job, salt)), modes.GCM(nonce)).encryptor()
    with TemporaryFile() as target:
        target.write(MAGIC + salt + nonce)
        target.write(encryptor.update(_signature(checksum)))
        while block := plain.read(BLOCK):
            target.write(encryptor.update(block))
        target.write(encryptor.finalize() + encryptor.tag)
        target.seek(0)
        _save(job, File(target))


@contextmanager
def unseal(job):
    with TemporaryFile() as plain:
        with default_storage.open(copy_path(job), "rb") as source:
            checksum, signature = decrypt(source, plain, lambda salt: _key(job, salt))
        signing.Signer(salt="business-copy-v6").unsign(
            checksum + ":" + signature.decode("ascii")
        )
        plain.seek(0)
        yield plain, checksum
