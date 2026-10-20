import asyncio
import hashlib
import hmac
from pathlib import Path
from uuid import UUID

from src.config.settings import Runtime


class ArtifactInspection:
    def __init__(self, config: Runtime):
        self.root = config.artifact_root

    async def verified_path(self, id: str, token: str, size: int) -> Path:
        return await asyncio.to_thread(self._verify, id, token, size)

    def _verify(self, id: str, token: str, size: int) -> Path:
        path = self.root / f"{UUID(id)}-{UUID(token)}.dat"
        checksum = path.with_suffix(".sha256")
        if (
            path.is_symlink()
            or checksum.is_symlink()
            or not path.is_file()
            or not checksum.is_file()
            or path.stat().st_size != size
        ):
            raise ValueError("incomplete_file")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if not hmac.compare_digest(digest, checksum.read_text().strip()):
            raise ValueError("incomplete_file")
        return path
