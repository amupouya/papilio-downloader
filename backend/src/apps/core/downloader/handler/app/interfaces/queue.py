from typing import Protocol


class IDownloadJobQueue(Protocol):
    async def publish(self, ids: tuple[int, ...]) -> tuple[int, ...]: ...
