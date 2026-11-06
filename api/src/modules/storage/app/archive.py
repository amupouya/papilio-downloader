import asyncio

from papilio.infra.db.tools.decorators import transactional

from src.modules.storage.domain.collections import ArchiveReceipt
from src.modules.storage.domain.retention import ArtifactDisposition
from src.modules.storage.interfaces import (
    ArchiveData,
    ArtifactFiles,
    ArtifactObjects,
    IArtifactArchive,
    IArtifactCleanup,
    IArtifactRetention,
)


class ArtifactArchive(IArtifactArchive):
    def __init__(
        self,
        files: ArtifactFiles,
        objects: ArtifactObjects,
        data: ArchiveData,
        retention: IArtifactRetention,
        cleanup: IArtifactCleanup,
    ):
        self.files, self.objects, self.data = files, objects, data
        self.retention, self.cleanup = retention, cleanup

    @property
    def enabled(self) -> bool:
        return self.objects.enabled

    async def persist(self, token: str) -> ArchiveReceipt | None:
        receipt = await self._get(token)
        attempt = None
        if receipt is not None:
            id = receipt.id
        else:
            attempt = await asyncio.to_thread(self.files.find_attempt, token)
            if attempt is None:
                # A retry may follow committed temporary-file cleanup, but a
                # missing eligible archive must still report lost integrity.
                disposition = await self.retention.disposition(None, token)
                if disposition == ArtifactDisposition.REMOVE:
                    return None
                raise ValueError("incomplete_file")
            id = attempt.id
        disposition = await self.retention.disposition(id, token)
        if disposition == ArtifactDisposition.RETAIN:
            raise ValueError("artifact_not_terminal")
        if disposition == ArtifactDisposition.REMOVE:
            await self.cleanup.remove(id, token)
            return None
        if receipt is not None:
            await asyncio.to_thread(self.objects.verify, receipt)
            return receipt
        if attempt is None:
            raise ValueError("incomplete_file")
        receipt = await asyncio.to_thread(self.objects.persist, attempt)
        await self._add(receipt)
        return receipt

    @transactional
    async def _get(self, token: str) -> ArchiveReceipt | None:
        return await self.data.get(token)

    @transactional
    async def _add(self, receipt: ArchiveReceipt) -> None:
        await self.data.add(receipt)
