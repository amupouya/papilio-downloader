from collections.abc import AsyncGenerator
from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class IDownload(Protocol):
    def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
    ) -> AsyncGenerator[DownloadItem]: ...
