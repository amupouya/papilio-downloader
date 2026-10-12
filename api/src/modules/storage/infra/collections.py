"""Bounded expansion of collections produced by the owned extractor."""

import hashlib
import shutil
from pathlib import Path
from uuid import UUID
from zipfile import BadZipFile, ZipFile

from src.config.settings import Runtime
from src.modules.storage.domain.collections import (
    CollectionMember,
    StoredMember,
)


class LocalCollections:
    def __init__(self, config: Runtime):
        self.config = config

    def materialize(
        self,
        id: str,
        token: str,
        archive_bytes: int,
        members: tuple[CollectionMember, ...],
    ) -> tuple[StoredMember, ...]:
        if not 2 <= len(members) <= 50:
            raise ValueError("incomplete_file")
        if (
            any(m.bytes <= 0 for m in members)
            or sum(m.bytes for m in members) > self.config.max_bytes
        ):
            raise ValueError("too_large")
        stem = f"{UUID(id)}-{UUID(token)}"
        root = self.config.artifact_root
        archive_path = root / f"{stem}.dat"
        if (
            archive_path.is_symlink()
            or archive_path.stat().st_size != archive_bytes
        ):
            raise ValueError("incomplete_file")
        checksum = root / f"{stem}.sha256"
        with archive_path.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if checksum.is_symlink() or checksum.read_text().strip() != actual:
            raise ValueError("incomplete_file")
        directory = root / f"{stem}.items"
        directory.mkdir(mode=0o700)
        try:
            with ZipFile(archive_path) as archive:
                infos = archive.infolist()
                if len(infos) != len(members) or len(
                    {m.archive_name for m in members}
                ) != len(members):
                    raise ValueError("incomplete_file")
                for index, (info, member) in enumerate(
                    zip(infos, members, strict=True)
                ):
                    if (
                        info.filename != member.archive_name
                        or Path(info.filename).name != info.filename
                        or "\\" in info.filename
                        or info.file_size != member.bytes
                        or info.is_dir()
                        or (info.external_attr >> 16) & 0o170000 == 0o120000
                    ):
                        raise ValueError("incomplete_file")
                    path = directory / f"{index}.dat"
                    with (
                        archive.open(info) as source,
                        path.open("xb") as output,
                    ):
                        shutil.copyfileobj(source, output, length=65536)
                    if path.stat().st_size != member.bytes:
                        raise ValueError("incomplete_file")
                    with path.open("rb") as source:
                        digest = hashlib.file_digest(
                            source, "sha256"
                        ).hexdigest()
                    path.with_suffix(".sha256").write_text(digest)
            return tuple(
                StoredMember(i, m.filename, m.bytes)
                for i, m in enumerate(members)
            )
        except (BadZipFile, RuntimeError):
            shutil.rmtree(directory)
            raise ValueError("incomplete_file") from None
        except Exception:
            shutil.rmtree(directory)
            raise
