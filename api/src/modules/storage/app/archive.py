import asyncio

from src.modules.storage.interfaces import ArtifactObjects, IArtifactArchive


class ArtifactArchive(IArtifactArchive):
    def __init__(self, objects: ArtifactObjects):
        self.objects = objects

    async def persist(self, id: str, token: str, member_count: int) -> None:
        await asyncio.to_thread(self.objects.persist, id, token, member_count)
