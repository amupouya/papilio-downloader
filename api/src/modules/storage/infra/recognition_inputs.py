import asyncio
import hashlib
import shutil
import time
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import UUID

from papilio.infra.files.writer import FileWriter

from src.config.settings import Runtime


class RecognitionInputs:
    def __init__(self, config: Runtime):
        self.root = config.artifact_root / "recognition-inputs"
        self.limit = config.recognition_upload_bytes

    def path(self, owner: int, id: str) -> Path:
        if owner <= 0:
            raise ValueError("not_found")
        return self.root / str(owner) / f"{UUID(id)}.dat"

    async def write(
        self, owner: int, id: str, chunks: AsyncIterator[bytes]
    ) -> str:
        path = self.path(owner, id)
        await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
        disk = await asyncio.to_thread(shutil.disk_usage, path.parent)
        if disk.free < 100_000_000:
            raise ValueError("storage_full")

        async def bounded():
            size = 0
            async for chunk in chunks:
                size += len(chunk)
                if size > self.limit:
                    raise ValueError("too_large")
                yield chunk
            if not size:
                raise ValueError("incomplete_file")

        try:
            async with asyncio.timeout(45):
                await FileWriter().write_stream(path, bounded(), mode="xb")
            return await asyncio.to_thread(self._checksum, path)
        except BaseException:
            await self.remove(owner, id)
            raise

    def _checksum(self, path: Path):
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        path.with_suffix(".sha256").write_text(digest)
        return digest

    async def get(self, owner: int, id: str) -> Path:
        path = self.path(owner, id)
        if not await asyncio.to_thread(path.is_file):
            raise ValueError("incomplete_file")
        return path

    async def remove(self, owner: int, id: str) -> None:
        path = self.path(owner, id)
        await asyncio.to_thread(path.unlink, missing_ok=True)
        await asyncio.to_thread(
            path.with_suffix(".sha256").unlink, missing_ok=True
        )

    async def sweep(self, protected: tuple[tuple[int, str], ...]) -> None:
        await asyncio.to_thread(self._sweep, protected)

    def _sweep(self, protected):
        if not self.root.is_dir():
            return
        cutoff = time.time() - 300
        keep = {(str(owner), str(UUID(id))) for owner, id in protected}
        for path in self.root.glob("*/*"):
            if (
                path.suffix in {".dat", ".sha256"}
                and (path.parent.name, path.stem) not in keep
                and not path.is_symlink()
                and path.stat().st_mtime < cutoff
            ):
                path.unlink(missing_ok=True)
