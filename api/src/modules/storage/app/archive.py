import asyncio

from papilio.infra.db.tools.decorators import transactional

from src.modules.storage.domain.collections import ArchiveReceipt
from src.modules.storage.interfaces import (
    ArchiveData,
    ArtifactFiles,
    ArtifactObjects,
    IArtifactArchive,
)


class ArtifactArchive(IArtifactArchive):
    def __init__(
        self, files: ArtifactFiles, objects: ArtifactObjects, data: ArchiveData
    ):
        self.files, self.objects, self.data = files, objects, data

    @property
    def enabled(self) -> bool:
        return self.objects.enabled

    async def persist(self, token: str) -> ArchiveReceipt:
        receipt = await self._get(token)
        if receipt is not None:
            await asyncio.to_thread(self.objects.verify, receipt)
            return receipt
        attempt = await asyncio.to_thread(self.files.find_attempt, token)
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
