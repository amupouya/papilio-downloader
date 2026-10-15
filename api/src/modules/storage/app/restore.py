import asyncio
import threading

from papilio.infra.db.tools.decorators import transactional

from src.config.settings import Runtime
from src.modules.storage.interfaces import ArchiveData, ArtifactObjects


class ArtifactRestore:
    def __init__(
        self, data: ArchiveData, objects: ArtifactObjects, config: Runtime
    ):
        self.repository, self.objects, self.config = data, objects, config

    @transactional
    async def _manifest(self, token):
        return await self.repository.get(token)

    async def restore(
        self, source_token, id, token, sizes, collection, progress
    ):
        if not self.objects.enabled:
            return False
        manifest = await self._manifest(source_token)
        if manifest is None:
            return False
        if (
            not 1 <= len(sizes) <= 50
            or tuple(x.bytes for x in manifest.objects) != sizes
            or any(size <= 0 for size in sizes)
            or (not collection and len(sizes) != 1)
        ):
            return False
        if sum(sizes) > self.config.max_bytes:
            raise ValueError("too_large")
        loop, stop = asyncio.get_running_loop(), threading.Event()

        def checkpoint(size):
            if stop.is_set():
                return False
            future = asyncio.run_coroutine_threadsafe(progress(size), loop)
            try:
                return future.result(timeout=30)
            except BaseException:
                future.cancel()
                raise

        pending = asyncio.create_task(
            asyncio.to_thread(
                self.objects.restore,
                manifest,
                id,
                token,
                collection,
                checkpoint,
            )
        )
        try:
            async with asyncio.timeout(self.config.transfer_seconds):
                await asyncio.shield(pending)
            return True
        except (asyncio.CancelledError, TimeoutError) as error:
            stop.set()
            try:
                await pending
            except Exception:
                pass
            if isinstance(error, TimeoutError):
                raise ValueError("transfer_failed") from None
            raise
        except ValueError as error:
            if str(error) == "storage_integrity_conflict":
                return False
            raise
