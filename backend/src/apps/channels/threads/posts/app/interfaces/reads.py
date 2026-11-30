from typing import Protocol

from src.shared.media.results import MediaCollection


class IThreadsPosts(Protocol):
    async def post(self, code: str) -> MediaCollection: ...


class IThreadsPostGateway(Protocol):
    async def read(self, code: str) -> MediaCollection: ...
