from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudSets(Protocol):
    async def collection(self, artist: str, slug: str) -> MediaCollection: ...

    async def from_url(self, url: str) -> MediaCollection: ...
