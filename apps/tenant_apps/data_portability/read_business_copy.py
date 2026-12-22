"""Offline access to an owner's encrypted business ZIP. Requires only cryptography."""

import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"ROKKAD6\n"
BLOCK = 256 * 1024
MAX_COPY = 1024**3


class CopyError(ValueError):
    pass


def derive(password, salt):
    return Scrypt(salt=salt, length=32, n=32768, r=8, p=1).derive(password.encode())


def decrypt(source, plain, key_for):
    """Write only into a private scratch file until authentication succeeds."""
    size = source.seek(0, 2)
    if not 96 < size <= MAX_COPY:
        raise CopyError("The copy is incomplete or too large.")
    source.seek(-16, 2)
    tag = source.read(16)
    source.seek(0)
    if source.read(len(MAGIC)) != MAGIC:
        raise CopyError("Unknown business copy version.")
    salt, nonce = source.read(16), source.read(12)
    decryptor = Cipher(algorithms.AES(key_for(salt)), modes.GCM(nonce, tag)).decryptor()
    signature = decryptor.update(source.read(43))
    digest = hashlib.sha256()
    remaining = size - 16 - source.tell()
    while remaining:
        block = source.read(min(BLOCK, remaining))
        if not block:
            raise CopyError("Incomplete business copy.")
        remaining -= len(block)
        data = decryptor.update(block)
        digest.update(data)
        plain.write(data)
    decryptor.finalize()
    plain.seek(0)
    return digest.hexdigest(), signature


if __name__ == "__main__":
    import argparse
    import getpass
    import os
    import shutil
    from tempfile import TemporaryFile
    from cryptography.exceptions import InvalidTag

    parser = argparse.ArgumentParser(
        description="Open your Rokkad business copy offline. Keep the resulting unencrypted ZIP private."
    )
    parser.add_argument("copy")
    parser.add_argument("output")
    args = parser.parse_args()
    with open(args.copy, "rb") as source, TemporaryFile() as plain:
        try:
            decrypt(
                source,
                plain,
                lambda salt: derive(getpass.getpass("Copy password: "), salt),
            )
        except InvalidTag, ValueError:
            parser.error("Check the password and copy. No ZIP was saved.")
        with os.fdopen(
            os.open(
                args.output,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                0o600,
            ),
            "wb",
        ) as output:
            shutil.copyfileobj(plain, output, BLOCK)
