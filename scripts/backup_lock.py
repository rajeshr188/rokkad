"""One POSIX file-description lock across the root-only backup pipeline."""

from contextlib import contextmanager
import os
from pathlib import Path
import stat

LOCK_FD_ENV = "ROKKAD_BACKUP_LOCK_FD"


@contextmanager
def backup_lock(path, *, blocking=False):
    import fcntl

    path = Path(path)
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Expected the canonical backup lock")
    expected = path.stat()
    if (
        not stat.S_ISREG(expected.st_mode)
        or expected.st_uid != os.geteuid()
        or expected.st_mode & 0o022
    ):
        raise ValueError("Unsafe backup lock owner or permissions")
    inherited = os.environ.get(LOCK_FD_ENV)
    lock = os.fdopen(os.dup(int(inherited)), "a") if inherited else path.open("a")
    with lock:
        current = os.fstat(lock.fileno())
        if (current.st_dev, current.st_ino) != (expected.st_dev, expected.st_ino):
            raise ValueError("Inherited descriptor is not the canonical backup lock")
        fcntl.flock(lock, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        # Closing a duplicate does not release a lock held by the pipeline parent.
        yield lock


def child_lock_options(lock=None):
    descriptor = lock.fileno() if lock is not None else os.environ.get(LOCK_FD_ENV)
    if descriptor is None:
        return {}
    descriptor = int(descriptor)
    return {
        "pass_fds": (descriptor,),
        "env": {**os.environ, LOCK_FD_ENV: str(descriptor)},
    }
