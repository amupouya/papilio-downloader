from typing import Protocol

from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.media.results import MediaCollection


class IDownloadPreparation(Protocol):
    async def prepare(self, target: LinkTarget) -> MediaCollection: ...
