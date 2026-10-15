import asyncio
from uuid import UUID

from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.interfaces import ArtifactFiles


class ArtifactCleanup:
    def __init__(self, files: ArtifactFiles):
        self.files = files

    async def remove(self, id: str, token: str) -> None:
        job, attempt = str(UUID(id)), str(UUID(token))
        pending = asyncio.create_task(
            asyncio.to_thread(self.files.remove, job, attempt)
        )
        try:
            await asyncio.shield(pending)
        except asyncio.CancelledError:
            try:
                await pending
            except Exception:
                pass
            raise

    async def sweep(
        self, protected: tuple[str, ...], *, preserve_media: bool = False
    ) -> int:
        removed = await asyncio.to_thread(
            self.files.sweep, protected, preserve_media
        )
        return removed

    async def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]:
        return await asyncio.to_thread(
            self.files.stale, protected, limit, age_seconds
        )
