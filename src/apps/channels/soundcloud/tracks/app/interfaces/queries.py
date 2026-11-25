from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudTracks(Protocol):
    async def track(self, artist: str, slug: str) -> MediaCollection: ...

    async def collection(self, artist: str, slug: str) -> MediaCollection: ...

    async def short_link(self, code: str) -> MediaCollection: ...
