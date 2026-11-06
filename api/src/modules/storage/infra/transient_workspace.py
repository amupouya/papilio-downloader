"""Exclusive scratch for a stateless source engine."""

import fcntl
import shutil
from pathlib import Path
from uuid import UUID

from src.modules.storage.infra.activity import (
    LOCK_DIRECTORY,
    ArtifactActivity,
    validate_lock_directory,
)


class TransientWorkspace:
    def __init__(self, root: Path):
        self.root = root
        self.lock = None

    def reset(self) -> None:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.is_symlink():
            raise ValueError("invalid_transient_workspace")
        lock_path = self.root / ".engine-workspace.lock"
        if lock_path.is_symlink():
            raise ValueError("invalid_transient_workspace")
        self.lock = lock_path.open("a+b")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            paths = [p for p in self.root.iterdir() if p != lock_path]
            marker = self.root / ".engine-workspace.kind"
            signature = b"papilio-transient-source-v1\n"
            if not marker.exists():
                if paths:
                    raise ValueError("invalid_transient_workspace")
                with marker.open("xb") as target:
                    target.write(signature)
            elif marker.is_symlink() or marker.read_bytes() != signature:
                raise ValueError("invalid_transient_workspace")
            paths = [p for p in paths if p != marker]
            activity = self.root / LOCK_DIRECTORY
            if activity in paths:
                validate_lock_directory(activity)
                paths.remove(activity)
            # Validate the complete top-level set before deleting any entry.
            for path in paths:
                stem = path.stem
                if path.suffix not in {
                    ".work",
                    ".part",
                    ".dat",
                    ".sha256",
                    ".items",
                }:
                    raise ValueError("invalid_transient_workspace")
                if stem != f"{UUID(stem[:36])}-{UUID(stem[37:])}":
                    raise ValueError("invalid_transient_workspace")
            for path in paths:
                stem = path.stem
                with ArtifactActivity(self.root).deleting(
                    stem[:36], stem[37:]
                ) as allowed:
                    if not allowed:
                        raise RuntimeError("transient_workspace_busy")
                    if path.is_symlink() or not path.is_dir():
                        path.unlink()
                    else:
                        shutil.rmtree(path)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self.lock is not None:
            self.lock.close()
            self.lock = None
