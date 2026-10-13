import asyncio
from uuid import UUID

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

    async def sweep(self, protected: tuple[str, ...]) -> int:
        removed = await asyncio.to_thread(self.files.sweep, protected)
        return removed
