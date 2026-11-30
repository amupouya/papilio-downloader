from typing import Protocol

from src.apps.core.downloader.links.domain.models.events import LinkTarget


class ILinkResolution(Protocol):
    async def resolve(self, url: str) -> LinkTarget: ...
