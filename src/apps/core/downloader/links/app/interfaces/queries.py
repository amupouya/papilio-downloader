from typing import Protocol

from src.apps.core.downloader.links.domain.results.targets import (
    LinkMatch,
    LinkTarget,
)


class ILinkQueries(Protocol):
    def resolve(self, url: str) -> LinkTarget: ...

    async def resolve_final(self, url: str) -> LinkTarget: ...

    def scan(self, text: str) -> tuple[LinkMatch, ...]: ...

    async def follow(self, target: LinkTarget) -> LinkTarget: ...
