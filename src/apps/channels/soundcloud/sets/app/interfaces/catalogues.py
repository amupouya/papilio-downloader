from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudSetCatalogue(Protocol):
    async def collection(self, url: str) -> MediaCollection: ...
