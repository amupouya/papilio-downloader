import asyncio

from src.modules.storage.domain.collections import StoredMember
from src.modules.storage.interfaces import PlaylistFiles


class PlaylistArtifacts:
    def __init__(self, files: PlaylistFiles):
        self.files = files

    async def stage(
        self, id: str, token: str, index: int, filename: str, size: int
    ) -> StoredMember:
        task = asyncio.create_task(
            asyncio.to_thread(
                self.files.stage, id, token, index, filename, size
            )
        )
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            try:
                await task
            except Exception:
                pass
            raise
