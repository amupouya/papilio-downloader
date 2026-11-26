from typing import Protocol


class ISoundCloudShareLinks(Protocol):
    async def resolve(self, code: str) -> str: ...
