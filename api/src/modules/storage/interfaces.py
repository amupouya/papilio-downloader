from typing import Protocol


class IArtifactCleanup(Protocol):
    async def remove(self, id: str, token: str) -> None: ...


class ArtifactFiles(Protocol):
    def remove(self, id: str, token: str) -> None: ...
