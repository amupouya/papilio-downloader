import asyncio

from src.modules.storage.domain.collections import (
    CollectionMember,
    StoredMember,
)
from src.modules.storage.interfaces import CollectionFiles


class CollectionArtifacts:
    def __init__(self, files: CollectionFiles):
        self.files = files

    async def materialize(
        self,
        id: str,
        token: str,
        archive_bytes: int,
        members: tuple[CollectionMember, ...],
    ) -> tuple[StoredMember, ...]:
        pending = asyncio.create_task(
            asyncio.to_thread(
                self.files.materialize, id, token, archive_bytes, members
            )
        )
        try:
            result = await asyncio.shield(pending)
            return result
        except asyncio.CancelledError:
            try:
                await pending
            except Exception:
                pass
            raise
