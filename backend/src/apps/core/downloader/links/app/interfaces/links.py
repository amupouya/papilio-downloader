from typing import Protocol

from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.downloader.links.domain.models.targets import LinkMatch


class ILinkInspectionService(Protocol):
    def resolve(self, url: str) -> LinkTarget: ...

    async def resolve_final(self, url: str) -> LinkTarget: ...

    def scan(self, text: str) -> tuple[LinkMatch, ...]: ...
