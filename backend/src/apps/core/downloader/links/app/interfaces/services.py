from typing import Protocol

from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class ILinkResolution(Protocol):
    async def resolve(self, url: str) -> LinkTarget: ...
