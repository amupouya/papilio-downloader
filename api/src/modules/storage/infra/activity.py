"""Cross-process artifact use/delete exclusion on the shared local volume."""

import asyncio
import fcntl
import hashlib
import os
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from uuid import UUID

LOCK_DIRECTORY = ".artifact-locks"


def validate_lock_directory(path: Path) -> None:
    if path.is_symlink() or not path.is_dir():
        raise ValueError("invalid_artifact_locks")
    allowed = {f"{index:02x}.lock" for index in range(256)}
    if any(
        item.name not in allowed or item.is_symlink() or not item.is_file()
        for item in path.iterdir()
    ):
        raise ValueError("invalid_artifact_locks")


class ArtifactActivity:
    def __init__(self, root: Path):
        self.root = root

    def _open(self, id: str, token: str) -> int:
        stem = f"{UUID(id)}-{UUID(token)}"
        directory = self.root / LOCK_DIRECTORY
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("invalid_artifact_locks")
        stripe = hashlib.sha256(stem.encode()).digest()[0]
        # Stripes are bounded and never unlinked: replacing a lock inode while
        # another process holds it would defeat exclusion. Collisions only
        # defer cleanup; active users hold compatible shared locks.
        return os.open(
            directory / f"{stripe:02x}.lock",
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )

    @asynccontextmanager
    async def hold(self, id: str, token: str):
        fd = self._open(id, token)
        try:
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    await asyncio.sleep(0.05)
            yield
        finally:
            os.close(fd)

    @contextmanager
    def process_hold(self, id: str, token: str):
        fd = self._open(id, token)
        try:
            fcntl.flock(fd, fcntl.LOCK_SH)
            yield
        finally:
            os.close(fd)

    @contextmanager
    def deleting(self, id: str, token: str):
        fd = self._open(id, token)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                yield False
            else:
                yield True
        finally:
            os.close(fd)
