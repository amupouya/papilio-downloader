import hashlib
from uuid import UUID

from src.config.settings import Runtime
from src.modules.storage.domain.collections import StoredMember


class LocalPlaylistFiles:
    def __init__(self, config: Runtime):
        self.config = config

    def stage(
        self, id: str, token: str, index: int, filename: str, size: int
    ) -> StoredMember:
        if not 0 <= index < 50 or not 0 < size <= self.config.max_bytes:
            raise ValueError("too_large")
        stem = f"{UUID(id)}-{UUID(token)}"
        root = self.config.artifact_root
        source, checksum = root / f"{stem}.dat", root / f"{stem}.sha256"
        if (
            source.is_symlink()
            or checksum.is_symlink()
            or source.stat().st_size != size
        ):
            raise ValueError("incomplete_file")
        with source.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if checksum.read_text().strip() != digest:
            raise ValueError("incomplete_file")
        directory = root / f"{stem}.items"
        if directory.is_symlink():
            raise ValueError("incomplete_file")
        if index == 0:
            directory.mkdir(mode=0o700)
        if (
            not directory.is_dir()
            or len(list(directory.glob("*.dat"))) != index
        ):
            raise ValueError("incomplete_file")
        if (
            sum(p.stat().st_size for p in directory.glob("*.dat")) + size
            > self.config.max_bytes
        ):
            raise ValueError("too_large")
        source.rename(directory / f"{index}.dat")
        checksum.rename(directory / f"{index}.sha256")
        return StoredMember(index, filename, size)
