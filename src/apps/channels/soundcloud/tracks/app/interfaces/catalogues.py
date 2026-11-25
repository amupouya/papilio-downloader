from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudCatalogue(Protocol):
    async def track(self, url: str) -> MediaCollection: ...

    async def collection(self, url: str) -> MediaCollection: ...
