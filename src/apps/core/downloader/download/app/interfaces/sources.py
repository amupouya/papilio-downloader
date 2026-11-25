from typing import Protocol

from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.enums.channels import DownloadChannel
from src.shared.media.results import MediaCollection


class IDownloadSource(Protocol):
    @property
    def channel(self) -> DownloadChannel: ...

    async def select(self, target: LinkTarget) -> MediaCollection: ...
