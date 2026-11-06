import asyncio
from uuid import UUID

from src.modules.recognition.interfaces import IRecognitionMaintenance
from src.modules.storage.domain.collections import ArtifactAttempt
from src.modules.storage.domain.retention import ArtifactDisposition
from src.modules.storage.interfaces import ArtifactFiles, IArtifactRetention


class ArtifactCleanup:
    def __init__(
        self,
        files: ArtifactFiles,
        recognition: IRecognitionMaintenance | None = None,
        retention: IArtifactRetention | None = None,
    ):
        self.files = files
        self.recognition = recognition
        self.retention = retention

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
        loop = asyncio.get_running_loop()

        async def permitted(id: str, token: str) -> bool:
            if self.recognition is not None:
                active = await self.recognition.protected_artifacts()
                if f"{id}-{token}" in active:
                    return False
            if self.retention is None:
                return True
            disposition = await self.retention.disposition(id, token)
            return disposition != ArtifactDisposition.RETAIN

        def can_remove(id: str, token: str) -> bool:
            future = asyncio.run_coroutine_threadsafe(
                permitted(id, token), loop
            )
            try:
                return future.result(timeout=30)
            finally:
                if not future.done():
                    future.cancel()

        pending = asyncio.create_task(
            asyncio.to_thread(
                self.files.sweep, protected, preserve_media, can_remove
            )
        )
        try:
            return await asyncio.shield(pending)
        except asyncio.CancelledError:
            try:
                await pending
            except Exception:
                pass
            raise

    async def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]:
        protected = await self._protected(protected)
        return await asyncio.to_thread(
            self.files.stale, protected, limit, age_seconds
        )
