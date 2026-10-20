import asyncio
from uuid import UUID

from src.modules.recognition.interfaces import IRecognitionMaintenance
from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.interfaces import ArtifactFiles


class ArtifactCleanup:
    def __init__(
        self,
        files: ArtifactFiles,
        recognition: IRecognitionMaintenance | None = None,
    ):
        self.files = files
        self.recognition = recognition

    async def _protected(self, given: tuple[str, ...]) -> tuple[str, ...]:
        if self.recognition is None:
            return given
        active = await self.recognition.protected_artifacts()
        return tuple(dict.fromkeys((*given, *active)))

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
        protected = await self._protected(protected)
        removed = await asyncio.to_thread(
            self.files.sweep, protected, preserve_media
        )
        return removed

    async def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]:
        protected = await self._protected(protected)
        return await asyncio.to_thread(
            self.files.stale, protected, limit, age_seconds
        )
